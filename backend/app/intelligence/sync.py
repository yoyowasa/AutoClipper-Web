from collections.abc import Callable

from sqlalchemy import String, cast, select, update
from sqlalchemy.orm import Session
from rq.timeouts import JobTimeoutException

from app.config import Settings, get_settings
from app.db import SessionLocal
from app.intelligence.collection import (
    INITIAL_WINDOWS, REACH_KIND, RETENTION_DEFINITION, RETENTION_FINAL, RETENTION_WINDOWS, collect_reports, parse_rfc3339,
)
from app.intelligence.common import YouTubeError, now
from app.intelligence.credentials import load_credentials
from app.intelligence.dashboard_reports import native_window, valid_stat
from app.intelligence.ingest import ingest_video, save_report
from app.intelligence.models import Channel, ChannelConnection, SyncRun, VideoDailyStat, YouTubeVideo
from app.intelligence.policy import statistical_expiry
from app.intelligence.production_links import reconcile_safely
from app.intelligence.source_timing import refresh_source_timings
from app.intelligence.youtube_client import YouTubeClient
from app.storage.paths import StoragePaths, get_storage_paths


def mark_sync_failed(db: Session, run_id: str, code: str) -> None:
    db.execute(update(SyncRun).where(SyncRun.id == run_id, SyncRun.status.in_(["queued", "running"])).values(
        status="failed", error_code=code, finished_at=now(), active_channel_id=None))
    db.commit()


def record_rq_sync_failure(db: Session, rq_job) -> None:
    if getattr(rq_job, "func_name", None) == "app.intelligence.sync.run_youtube_sync" and rq_job.args:
        mark_sync_failed(db, str(rq_job.args[0]), "WORKER_INTERRUPTED")


def run_youtube_sync(run_id: str, *, session_factory: Callable[[], Session] = SessionLocal,
                     paths: StoragePaths | None = None, config: Settings | None = None, client: YouTubeClient | None = None) -> None:
    settings, storage = config or get_settings(), paths or get_storage_paths()
    with session_factory() as db:
        claim = db.execute(update(SyncRun).where(SyncRun.id == run_id, SyncRun.status == "queued")
                           .values(status="running", started_at=now()))
        db.commit()
        if claim.rowcount != 1:
            return
        run = db.get(SyncRun, run_id)
        channel = db.get(Channel, run.channel_id)
        try:
            connection = db.get(ChannelConnection, channel.id)
            if not connection or connection.status != "connected":
                raise YouTubeError("RECONNECT_REQUIRED")
            if client is None:
                credentials = load_credentials(storage, channel.external_id)
                client = YouTubeClient(credentials.token, budget_seconds=settings.youtube_sync_budget_seconds)
            # Avoid holding SQLite write locks during network I/O. Stage ORM
            # changes without autoflush, then publish the whole batch at once.
            with db.no_autoflush:
                identity = client.identity()
                if identity["id"] != channel.external_id:
                    raise YouTubeError("CHANNEL_MISMATCH")
                ids, truncated = client.uploads(identity["contentDetails"]["relatedPlaylists"]["uploads"])
                # Refresh tracked older uploads too; the discovery cap does not exempt
                # metadata from the 30-day refresh/delete requirement.
                known = db.scalars(select(YouTubeVideo.id).where(YouTubeVideo.channel_id == channel.id)).all()
                ids = list(dict.fromkeys([*ids, *known]))
                own_ids = set(ids) | set(db.scalars(select(YouTubeVideo.id)))
                own_channels = set(db.scalars(select(Channel.external_id)))
                stamp = now()
                prepared, descriptions = [], {}
                for requested, items in client.videos(ids):
                    if any(item["snippet"]["channelId"] != channel.external_id or item["id"] not in requested for item in items):
                        raise YouTubeError("CHANNEL_MISMATCH")
                    returned = set()
                    for item in items:
                        if item.get("status", {}).get("privacyStatus") == "public":
                            prepared.append(ingest_video(db, channel.id, item, stamp))
                            descriptions[item["id"]] = item["snippet"].get("description") or ""
                            returned.add(item["id"])
                    for missing in set(requested) - returned:
                        old = db.get(YouTubeVideo, missing)
                        if old:
                            old.availability = "unavailable_unconfirmed"
                videos = sorted(prepared, key=lambda video: (video.published_at, video.id), reverse=True)
                previous = db.scalar(select(SyncRun).where(SyncRun.channel_id == channel.id, SyncRun.status.in_(["success", "partial"]))
                                     .order_by(SyncRun.queued_at.desc(), SyncRun.id.desc()).limit(1))
                pending = next((entry["requests"] for entry in previous.missing_reports if entry.get("kind") == "pending_reports"),
                               []) if previous else []
                saved_initial = set()
                if pending:
                    initial_rows = {}
                    for row in db.scalars(select(VideoDailyStat).where(
                        VideoDailyStat.channel_id == channel.id, VideoDailyStat.kind.in_(INITIAL_WINDOWS),
                        VideoDailyStat.expires_at > stamp,
                    )):
                        if valid_stat(row, settings, stamp):
                            key = (row.kind, row.video_id, row.period_start, row.period_end)
                            initial_rows.setdefault(key, []).append(row)
                    formats = {video.id: video.format for video in videos}
                    for key, rows in initial_rows.items():
                        kind, video_id, begin, finish = key
                        report = native_window(rows, kind, begin, finish, expected_format=formats.get(video_id))
                        if report.metrics["views"].value is not None:
                            saved_initial.add(key)
                states = {(row.kind, row.video_id, row.period_start, row.period_end): row
                             for row in db.scalars(select(VideoDailyStat).where(
                                 VideoDailyStat.channel_id == channel.id, VideoDailyStat.kind.in_(RETENTION_WINDOWS),
                                 VideoDailyStat.definition_version == RETENTION_DEFINITION,
                                 VideoDailyStat.expires_at > stamp))
                             if statistical_expiry(row.observed_at, settings) > stamp}
                # Technical failure records outlive the expiring Analytics
                # observations and keep exhausted windows out of later syncs.
                final_windows = {
                    (item.get("kind"), item.get("videoId"), item.get("start"), item.get("end"))
                    for items in db.scalars(select(SyncRun.missing_reports).where(
                        SyncRun.channel_id == channel.id,
                        cast(SyncRun.missing_reports, String).contains(RETENTION_FINAL, autoescape=True)))
                    for item in items if item.get("reason") == RETENTION_FINAL
                }
                reach_report_ids = set()
                reach_create_times = {}
                for row in db.scalars(select(VideoDailyStat).where(
                    VideoDailyStat.channel_id == channel.id, VideoDailyStat.kind == REACH_KIND,
                )):
                    dims = row.dimensions or {}
                    saved_report_id = dims.get("reportId")
                    if isinstance(saved_report_id, str) and saved_report_id:
                        reach_report_ids.add(saved_report_id)
                    saved_create_time = dims.get("reportCreateTime")
                    if isinstance(saved_create_time, str) and saved_create_time:
                        try:
                            parsed_time = parse_rfc3339(saved_create_time)
                        except ValueError:
                            continue
                        existing_time = reach_create_times.get(row.period_start)
                        if existing_time is None or parsed_time > existing_time:
                            reach_create_times[row.period_start] = parsed_time
                tracked_video_ids = set(known) | {video.id for video in videos}
                start, end, last, reports, pending = collect_reports(
                    client, channel.external_id, videos, stamp, pending=pending, saved_initial=saved_initial, retention_states=states,
                    retention_final=final_windows,
                    previous_last=previous.last_report_date if previous else None,
                    tracked_video_ids=tracked_video_ids,
                    reach_report_ids=reach_report_ids,
                    reach_create_times=reach_create_times,
                    before_optional=lambda: refresh_source_timings(
                        db, storage, client, videos, descriptions, stamp, own_channels, own_ids))
            db.flush()
            for report in reports:
                save_report(db, run, settings, report.kind, report.start, report.end, report.rows, stamp, report.video_id,
                            error=report.error, attempts=report.attempts, missing_reason=report.missing_reason,
                            job_id=report.job_id, report_id=report.report_id, report_create_time=report.report_create_time)
            if pending:
                run.missing_reports = [*run.missing_reports, {"kind": "pending_reports", "reason": "SYNC_LIMIT", "requests": pending}]
            channel.name, channel.metadata_updated_at, channel.last_sync_at = identity["snippet"]["title"], stamp, stamp
            run.requested_start, run.requested_end, run.last_report_date = start, end, last
            run.truncated = truncated or bool(pending)
            partial_failure = next((report.error for report in reports if report.error), None)
            run.error_code = partial_failure.code if partial_failure else "SYNC_LIMIT" if pending else None
            run.status = "partial" if run.truncated or partial_failure else "success"
            run.finished_at, run.active_channel_id = now(), None
            run.fetched_count, run.request_count = sum(len(report.rows) for report in reports), client.requests
            db.commit()
            reconcile_safely(db, storage)
            try:
                if settings.youtube_derived_allowed:
                    from app.intelligence.production_aggregation import build_production_aggregates, save_production_aggregates
                    save_production_aggregates(db, channel.id,
                        build_production_aggregates(db, storage, settings, channel.id, stamp), stamp)
                    db.commit()
            except Exception:
                db.rollback()
                run = db.get(SyncRun, run_id)
                run.missing_reports = [*run.missing_reports, {"kind": "choice_evaluation", "reason": "EVALUATION_FAILED"}]
                run.status = "partial"
                run.error_code = run.error_code or "EVALUATION_FAILED"
                db.commit()
        except Exception as error:
            db.rollback()
            if isinstance(error, YouTubeError):
                code = error.code
            elif isinstance(error, JobTimeoutException):
                code = "SYNC_LIMIT"
            else:
                code = "SYNC_FAILED"
            run = db.get(SyncRun, run_id)
            run.request_count = client.requests if client else 0
            if isinstance(error, YouTubeError):
                run.missing_reports = [*run.missing_reports, {"kind": "sync_failure", **error.details()}]
            if code == "RECONNECT_REQUIRED":
                connection = db.get(ChannelConnection, channel.id)
                if connection:
                    connection.status, connection.error_code = "reconnect_required", code
            mark_sync_failed(db, run_id, code)
            # RQ sees failure too; the exception contains only an allowlisted reason.
            raise YouTubeError(code) from None
