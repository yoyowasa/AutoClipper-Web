import re
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.intelligence.common import YouTubeError
from app.intelligence.models import SyncRun, VideoDailyStat, YouTubeVideo
from app.intelligence.policy import statistical_expiry
from app.intelligence.source_timing import SOURCE_TIMING, fresh_source_timing
from app.intelligence.collection import (
    REACH_DEFINITION, REACH_JOB_KIND, REACH_KIND, REACH_SOURCE, RETENTION_DEFINITION, RETENTION_WINDOWS, TRAFFIC_WINDOWS,
)
from app.intelligence.youtube_client import (
    METRICS, REACH_METRICS, RETENTION_METRICS, TRAFFIC_SOURCE_DIMENSION, TRAFFIC_SOURCE_METRICS,
)
from app.intelligence.video_formats import content_format


def ingest_video(db: Session, channel_id: int, item: dict[str, Any], observed: datetime) -> YouTubeVideo:
    video = db.get(YouTubeVideo, item["id"])
    if video is not None and video.channel_id != channel_id:
        raise YouTubeError("CHANNEL_MISMATCH")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", item["id"]):
        raise YouTubeError("INVALID_RESPONSE")
    if video is None:
        video = YouTubeVideo(id=item["id"], channel_id=channel_id)
        db.add(video)
    previous_publication = video.published_at
    video.title = item["snippet"]["title"]
    video.published_at = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00")).astimezone(UTC).replace(tzinfo=None)
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", item["contentDetails"]["duration"])
    if not match:
        raise YouTubeError("INVALID_RESPONSE")
    video.duration_seconds = sum(float(value or 0) * unit for value, unit in zip(match.groups(), (86400, 3600, 60, 1))) or None
    video.metadata_updated_at = observed
    video.availability = "available"
    if item.get("liveStreamingDetails"):
        video.format, video.format_source = "live", "youtube_public"
    elif video.format_source != "youtube_analytics":
        video.format, video.format_source = "unknown", "unknown"
    values, missing = {}, {}
    for name, api_name in {"views": "viewCount", "likes": "likeCount", "comments": "commentCount"}.items():
        raw = item.get("statistics", {}).get(api_name)
        values[name] = int(raw) if raw is not None else None
        if values[name] is not None and values[name] < 0:
            raise YouTubeError("INVALID_RESPONSE")
        if raw is None:
            missing[name] = "UNAVAILABLE"
    source_timing = fresh_source_timing(video, observed) if previous_publication == video.published_at else None
    video.public_statistics = {"source": "youtube_public", "values": values, "missingReasons": missing,
                               **({SOURCE_TIMING: source_timing} if source_timing else {})}
    video.public_observed_at = observed
    return video


def save_report(db: Session, run: SyncRun, config: Settings, kind, start, end, rows, observed, video_id=None,
                *, error: YouTubeError | None = None, attempts: int | None = None, missing_reason: str | None = None,
                job_id: str | None = None, report_id: str | None = None, report_create_time: str | None = None) -> None:
    if kind == REACH_JOB_KIND:
        run.missing_reports = [*run.missing_reports, {
            "kind": REACH_JOB_KIND, "reason": missing_reason or "JOB_CREATED", "jobId": job_id,
        }]
        return
    if kind == REACH_KIND:
        if error:
            record = {"kind": REACH_KIND, "start": str(start), "end": str(end), **error.details()}
            if report_id:
                record["reportId"] = report_id
            run.missing_reports = [*run.missing_reports, record]
            return
        days = {date.fromisoformat(row["day"]) for row in rows} if rows else {start}
        for day in days:
            db.execute(delete(VideoDailyStat).where(
                VideoDailyStat.channel_id == run.channel_id, VideoDailyStat.kind == REACH_KIND,
                VideoDailyStat.period_start == day, VideoDailyStat.period_end == day,
            ))
        db.flush()
        expiry = statistical_expiry(observed, config)
        if rows:
            for row in rows:
                day = date.fromisoformat(row["day"])
                selected_id = row["video"]
                db.add(VideoDailyStat(
                    channel_id=run.channel_id, video_id=selected_id, sync_run_id=run.id, kind=REACH_KIND,
                    dimension_key=f'{row["day"]}:{selected_id}:', period_start=day, period_end=day,
                    source=REACH_SOURCE, definition_version=REACH_DEFINITION,
                    dimensions={"day": row["day"], "video": selected_id,
                                "reportId": row["reportId"], "reportCreateTime": row["reportCreateTime"]},
                    values={metric: row.get(metric) for metric in REACH_METRICS},
                    missing_reasons={metric: "UNAVAILABLE" for metric in REACH_METRICS if row.get(metric) is None},
                    observed_at=observed, expires_at=expiry,
                ))
        else:
            missing = missing_reason or "NO_ROWS"
            db.add(VideoDailyStat(
                channel_id=run.channel_id, video_id=None, sync_run_id=run.id, kind=REACH_KIND,
                dimension_key=f"{start}::", period_start=start, period_end=start,
                source=REACH_SOURCE, definition_version=REACH_DEFINITION,
                dimensions={"reportId": report_id, "reportCreateTime": report_create_time},
                values={metric: None for metric in REACH_METRICS},
                missing_reasons={metric: missing for metric in REACH_METRICS},
                observed_at=observed, expires_at=expiry,
            ))
        return
    metrics = RETENTION_METRICS if kind in RETENTION_WINDOWS else TRAFFIC_SOURCE_METRICS if kind in TRAFFIC_WINDOWS else METRICS
    if error:
        details = error.details()
        if missing_reason:
            details.update(reason=missing_reason, lastError=error.code)
        run.missing_reports = [*run.missing_reports, {"kind": kind, "videoId": video_id, "start": str(start), "end": str(end),
                                                    **details}]
    elif rows and kind in TRAFFIC_WINDOWS:
        placeholder = db.scalar(select(VideoDailyStat).where(
            VideoDailyStat.channel_id == run.channel_id, VideoDailyStat.kind == kind,
            VideoDailyStat.dimension_key == ":",
            VideoDailyStat.period_start == start, VideoDailyStat.period_end == end))
        if placeholder and not any(value is not None for value in placeholder.values.values()):
            db.delete(placeholder)
            db.flush()
    elif rows and video_id and kind not in RETENTION_WINDOWS:
        # A successful retry supersedes the null placeholder for that range.
        placeholder = db.scalar(select(VideoDailyStat).where(
            VideoDailyStat.channel_id == run.channel_id, VideoDailyStat.kind == kind,
            VideoDailyStat.dimension_key == f":{video_id}:",
            VideoDailyStat.period_start == start, VideoDailyStat.period_end == end))
        if placeholder and set(placeholder.missing_reasons.values()) == {"API_5XX"}:
            db.delete(placeholder)
            db.flush()
    if kind in {"first7", "first30", "video_format"} and video_id:
        video = db.get(YouTubeVideo, video_id)
        content_types = {content_format(row.get("creatorContentType")) for row in rows}
        if video and len(content_types) == 1:
            detected = next(iter(content_types))
            if detected != "unknown":
                video.format, video.format_source = detected, "youtube_analytics"
    # Persist a null report row instead of inventing zeroes when no rows return.
    for row in rows or [{}]:
        selected_id = row.get("video", video_id)
        dimensions = {key: value for key, value in row.items() if key not in metrics}
        key_names = ("day", TRAFFIC_SOURCE_DIMENSION) if kind in TRAFFIC_WINDOWS else ("day", "video", "creatorContentType")
        key = ":".join(str(dimensions.get(name, selected_id if name == "video" else "")) for name in key_names)
        period_start = date.fromisoformat(row["day"]) if "day" in row else start
        period_end = date.fromisoformat(row["day"]) if "day" in row else end
        saved = db.scalar(select(VideoDailyStat).where(
            VideoDailyStat.channel_id == run.channel_id, VideoDailyStat.kind == kind,
            VideoDailyStat.dimension_key == key, VideoDailyStat.period_start == period_start, VideoDailyStat.period_end == period_end))
        if saved is not None and error and (attempts is None or any(saved.values.values())):
            # A transient failure must not erase previously returned statistics.
            continue
        if saved is None:
            saved = VideoDailyStat(channel_id=run.channel_id, kind=kind, dimension_key=key,
                                   period_start=period_start, period_end=period_end)
            db.add(saved)
        saved.video_id, saved.sync_run_id = selected_id, run.id
        if kind in RETENTION_WINDOWS:
            saved.definition_version = RETENTION_DEFINITION
        saved.dimensions = {**dimensions, **({"attempts": attempts} if attempts is not None else {})}
        saved.values = {metric: row.get(metric) for metric in metrics}
        missing = missing_reason or (error.code if error else "NO_ROWS")
        saved.missing_reasons = {metric: "UNAVAILABLE" if rows else missing for metric in metrics if row.get(metric) is None}
        saved.observed_at, saved.expires_at = observed, statistical_expiry(observed, config)
        if not rows and not error:
            record = {"kind": kind, "videoId": video_id, "reason": missing}
            if attempts is not None:
                record.update(start=str(start), end=str(end))
            run.missing_reports = [*run.missing_reports, record]
