import csv
import io
import math
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.intelligence.common import YouTubeError
from app.intelligence.youtube_client import (
    INITIAL_LIMIT, REACH_METRICS, REACH_REPORT_TYPE, REPORT_PAGE_SIZE, RETENTION_DIMENSION, RETENTION_METRICS,
    TRAFFIC_SOURCE_DIMENSION, YouTubeClient,
)
from app.intelligence.evaluation_rules import PACIFIC, initial_window


RETENTION_WINDOWS = {"retention7": 7, "retention30": 30}
INITIAL_WINDOWS = {"first30": 30, "first7": 7}
TRAFFIC_WINDOWS = frozenset({"traffic_current", "traffic_previous", "traffic_day"})
REACH_KIND = "reach_day"
REACH_JOB_KIND = "reach_job"
REACH_KINDS = frozenset({REACH_KIND, REACH_JOB_KIND})
REACH_SOURCE = "youtube_reporting"
REACH_DEFINITION = REACH_REPORT_TYPE
REACH_LIMIT = 10
REACH_CSV_COLUMNS = frozenset({"date", "channel_id", "video_id", *REACH_METRICS})
RETENTION_DEFINITION = "youtube-retention-v1"
# Reports can silently truncate endDate. Allow the documented 48–72 hour
# processing delay after the last Pacific day has fully ended.
RETENTION_LAG_DAYS = 3
RETENTION_LIMIT = 20
RETENTION_MAX_ATTEMPTS = 3
RETENTION_RETRY_DAYS = 14
RETENTION_FINAL = "RETENTION_NOT_RETURNED_FINAL"


@dataclass
class ReportRequest:
    kind: str
    start: date
    end: date
    dimensions: str
    video_ids: list[str]

    def checkpoint(self) -> dict:
        return {"kind": self.kind, "start": str(self.start), "end": str(self.end),
                "dimensions": self.dimensions, "videoIds": self.video_ids}


@dataclass
class CollectedReport:
    kind: str
    start: date
    end: date
    rows: list[dict]
    video_id: str | None = None
    error: YouTubeError | None = None
    attempts: int | None = None
    missing_reason: str | None = None
    job_id: str | None = None
    report_id: str | None = None
    report_create_time: str | None = None


Rfc3339Timestamp = tuple[datetime, str]
_RFC3339_FRACTION_RE = re.compile(r"\.(\d+)(?=(?:[Zz]|[+-]\d{2}:?\d{2})$)")


def parse_rfc3339(value: Any) -> Rfc3339Timestamp:
    if not isinstance(value, str) or not value:
        raise ValueError("invalid timestamp")
    match = _RFC3339_FRACTION_RE.search(value)
    if match:
        fraction = match.group(1).rstrip("0")
        whole = value[:match.start()] + value[match.end():]
    else:
        fraction = ""
        whole = value
    if "." in whole or "," in whole:
        raise ValueError("invalid timestamp")
    parsed = datetime.fromisoformat(whole.replace("Z", "+00:00").replace("z", "+00:00"))
    if parsed.tzinfo is None or parsed.microsecond != 0:
        raise ValueError("missing timezone" if parsed.tzinfo is None else "invalid timestamp")
    return parsed.astimezone(UTC), fraction


def _parse_reach_date(value: str) -> date:
    if re.fullmatch(r"\d{8}", value):
        return date(int(value[:4]), int(value[4:6]), int(value[6:8]))
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    raise ValueError("invalid date")


def _parse_reach_csv(csv_text: str, external_id: str, tracked_video_ids: set[str],
                     report_id: str, create_time: str) -> tuple[list[dict], int]:
    try:
        reader = csv.reader(io.StringIO(csv_text.lstrip("\ufeff")), strict=True)
        header = next(reader, None)
        if not header:
            raise YouTubeError("INVALID_RESPONSE")
        columns = [col.strip() for col in header]
        if not REACH_CSV_COLUMNS.issubset(columns):
            raise YouTubeError("INVALID_RESPONSE")
        indices: dict[str, int] = {}
        for index, name in enumerate(columns):
            if name in REACH_CSV_COLUMNS:
                if name in indices:
                    raise YouTubeError("INVALID_RESPONSE")
                indices[name] = index
        min_len = max(indices.values()) + 1
        rows: list[dict] = []
        seen: set[tuple[str, str]] = set()
        raw_row_count = 0
        for raw_row in reader:
            if not raw_row:
                continue
            if len(raw_row) < min_len:
                raise YouTubeError("INVALID_RESPONSE")
            raw_row_count += 1
            try:
                day = _parse_reach_date(raw_row[indices["date"]].strip())
            except ValueError:
                raise YouTubeError("INVALID_RESPONSE") from None
            raw_impressions = raw_row[indices["video_thumbnail_impressions"]].strip()
            if raw_impressions == "":
                impressions = None
            elif re.fullmatch(r"\d+", raw_impressions):
                impressions = int(raw_impressions)
            else:
                raise YouTubeError("INVALID_RESPONSE")
            raw_ctr = raw_row[indices["video_thumbnail_impressions_ctr"]].strip()
            if raw_ctr == "":
                ctr = None
            else:
                try:
                    ctr = float(raw_ctr)
                except ValueError:
                    raise YouTubeError("INVALID_RESPONSE") from None
                if not math.isfinite(ctr) or ctr < 0:
                    raise YouTubeError("INVALID_RESPONSE")
            row_channel = raw_row[indices["channel_id"]].strip()
            row_video = raw_row[indices["video_id"]].strip()
            if row_channel != external_id or row_video not in tracked_video_ids:
                continue
            day_str = day.isoformat()
            key = (day_str, row_video)
            if key in seen:
                raise YouTubeError("INVALID_RESPONSE")
            seen.add(key)
            rows.append({
                "day": day_str,
                "video": row_video,
                "reportId": report_id,
                "reportCreateTime": create_time,
                "video_thumbnail_impressions": impressions,
                "video_thumbnail_impressions_ctr": ctr,
            })
    except csv.Error:
        raise YouTubeError("INVALID_RESPONSE") from None
    return rows, raw_row_count


def split_video_day_requests(video_ids: list[str], start: date, end: date) -> list[ReportRequest]:
    """Bound the Cartesian product, including empty days, to a single page."""
    if end < start:
        raise ValueError("end precedes start")
    requests = []
    begin = start
    while begin <= end:
        finish = min(end, begin + timedelta(days=REPORT_PAGE_SIZE - 1))
        batch_size = REPORT_PAGE_SIZE // ((finish - begin).days + 1)
        for offset in range(0, len(video_ids), batch_size):
            requests.append(ReportRequest("video_day", begin, finish, "day,video", video_ids[offset:offset + batch_size]))
        begin = finish + timedelta(days=1)
    return requests


def optional_requests(videos, start: date, end: date, last: date) -> list[ReportRequest]:
    ids = [video.id for video in videos]
    requests = split_video_day_requests(ids, start, end)
    for offset in range(0, len(ids), 100):
        for kind, dimensions in (("video_period", "video"), ("video_format", "video,creatorContentType")):
            requests.append(ReportRequest(kind, last - timedelta(days=27), last, dimensions, ids[offset:offset + 100]))
    requests.extend(initial_requests(videos, last))
    return requests


def initial_requests(videos, last):
    for video in videos:
        for kind, days in INITIAL_WINDOWS.items():
            begin, finish = initial_window(video.published_at, days)
            if finish <= last:
                yield ReportRequest(kind, begin, finish, "creatorContentType", [video.id])


def resume_requests(videos, last, previous_last, pending, saved_initial):
    available = {video.id for video in videos}
    initial, backlog = [], []
    eligible = {(request.kind, request.video_ids[0], request.start, request.end): request
                for request in initial_requests(videos, last)}
    for key in saved_initial:
        eligible.pop(key, None)
    for item in pending:
        kind = item["kind"]
        begin, finish = date.fromisoformat(item["start"]), date.fromisoformat(item["end"])
        ids = [video_id for video_id in item["videoIds"] if video_id in available]
        if kind in INITIAL_WINDOWS:
            for video_id in ids:
                request = eligible.pop((kind, video_id, begin, finish), None)
                if request is not None:
                    initial.append(request)
        elif ids:
            backlog.append(ReportRequest(kind, begin, finish, item["dimensions"], ids))
    fresh = split_video_day_requests([video.id for video in videos], last, last) if previous_last and last > previous_last else []
    # New windows take priority over daily collection. With no new windows,
    # retain the fresh daily slice before resuming older initial requests.
    if eligible:
        return initial + list(eligible.values()) + fresh + backlog
    return fresh + initial + backlog


def collect_reports(client: YouTubeClient, external_id: str, videos, stamp: datetime, *,
                    pending: list[dict] | None = None, retention_states=None, retention_final=(),
                    previous_last=None, before_optional=None, saved_initial=(),
                    tracked_video_ids=None, reach_report_ids=(), reach_create_times=None):
    """The basic collect_self periods; no diagnosis/derived metrics/deep reports."""
    end = stamp.replace(tzinfo=UTC).astimezone(PACIFIC).date() - timedelta(days=1)
    start = end - timedelta(days=59)
    reports = []
    pending = [item for item in (pending or [])
               if item["kind"] not in RETENTION_WINDOWS and item["kind"] not in TRAFFIC_WINDOWS
               and item["kind"] not in REACH_KINDS]

    def fetch(kind, begin, finish, dimensions=""):
        rows = client.report(external_id, begin, finish, dimensions)
        reports.append(CollectedReport(kind, begin, finish, rows))
        return rows

    daily = fetch("daily", start, end, "day")
    last = max((date.fromisoformat(row["day"]) for row in daily), default=None)
    if last is None:
        if before_optional:
            before_optional()
        return start, end, None, reports, pending or []
    current = last - timedelta(days=27)
    fetch("current", current, last)
    fetch("previous", last - timedelta(days=55), last - timedelta(days=28))
    if before_optional:
        before_optional()
    if pending:
        requests = resume_requests(videos, last, previous_last, pending, saved_initial)
    else:
        requests = optional_requests(videos, start, end, last)
    checkpoint = []
    initial_count = 0
    for index, request in enumerate(requests):
        if request.kind in INITIAL_WINDOWS and initial_count >= INITIAL_LIMIT:
            checkpoint = [item.checkpoint() for item in requests[index:]]
            break
        error = None
        try:
            rows = client.report(external_id, request.start, request.end, request.dimensions, request.video_ids)
        except YouTubeError as failure:
            if failure.code == "SYNC_LIMIT":
                return start, end, last, reports, [item.checkpoint() for item in requests[index:]]
            if failure.code != "API_5XX":
                raise
            rows, error = [], failure
        initial_count += request.kind in INITIAL_WINDOWS
        for video_id in request.video_ids:
            video_rows = [row for row in rows if row.get("video", video_id) == video_id]
            reports.append(CollectedReport(request.kind, request.start, request.end, video_rows, video_id, error))
    reports.extend(collect_traffic_sources(client, external_id, start, end, last))
    tracked = set(tracked_video_ids) if tracked_video_ids is not None else {video.id for video in videos}
    reports.extend(collect_reach_reports(client, external_id, end, tracked, set(reach_report_ids), reach_create_times or {}))
    reports.extend(collect_retention(client, external_id, videos, end, last, retention_states or {}, retention_final))
    return start, end, last, reports, checkpoint


def collect_traffic_sources(client: YouTubeClient, external_id: str, start: date, end: date, last: date) -> list[CollectedReport]:
    requests = (
        ("traffic_current", last - timedelta(days=27), last, TRAFFIC_SOURCE_DIMENSION),
        ("traffic_previous", last - timedelta(days=55), last - timedelta(days=28), TRAFFIC_SOURCE_DIMENSION),
        ("traffic_day", start, end, f"day,{TRAFFIC_SOURCE_DIMENSION}"),
    )
    reports = []
    for kind, begin, finish, dimensions in requests:
        before = client.requests
        try:
            rows = client.report(external_id, begin, finish, dimensions)
        except YouTubeError as failure:
            if failure.code == "RECONNECT_REQUIRED":
                raise
            if failure.code == "SYNC_LIMIT":
                if client.requests > before:
                    reports.append(CollectedReport(kind, begin, finish, [], error=failure))
                return reports
            reports.append(CollectedReport(kind, begin, finish, [], error=failure))
            if failure.code == "QUOTA_EXCEEDED":
                return reports
            continue
        except ValueError:
            reports.append(CollectedReport(kind, begin, finish, [], error=YouTubeError("INVALID_RESPONSE")))
            continue
        reports.append(CollectedReport(kind, begin, finish, rows))
    return reports


def collect_reach_reports(client: YouTubeClient, external_id: str, end: date, tracked_video_ids: set[str],
                          saved_report_ids: set[str],
                          saved_create_times: dict[date, Rfc3339Timestamp]) -> list[CollectedReport]:
    before = client.requests
    try:
        jobs = client.reporting_jobs()
    except YouTubeError as failure:
        if failure.code == "RECONNECT_REQUIRED":
            raise
        if failure.code == "SYNC_LIMIT" and client.requests == before:
            return []
        return [CollectedReport(REACH_KIND, end, end, [], error=failure)]
    matching = [job for job in jobs if isinstance(job, dict) and job.get("reportTypeId") == REACH_REPORT_TYPE]
    if not matching:
        before = client.requests
        try:
            created = client.create_reporting_job()
        except YouTubeError as failure:
            if failure.code == "RECONNECT_REQUIRED":
                raise
            if failure.code == "SYNC_LIMIT" and client.requests == before:
                return []
            return [CollectedReport(REACH_KIND, end, end, [], error=failure)]
        job_id = created.get("id")
        if not isinstance(job_id, str) or not job_id:
            return [CollectedReport(REACH_KIND, end, end, [], error=YouTubeError("INVALID_RESPONSE"))]
        return [CollectedReport(REACH_JOB_KIND, end, end, [], missing_reason="JOB_CREATED", job_id=job_id)]
    try:
        selected_job = min(matching, key=lambda job: (parse_rfc3339(job.get("createTime")), str(job.get("id") or "")))
        job_id = selected_job.get("id")
        if not isinstance(job_id, str) or not job_id:
            raise ValueError("missing job id")
    except ValueError:
        return [CollectedReport(REACH_KIND, end, end, [], error=YouTubeError("INVALID_RESPONSE"))]
    before = client.requests
    try:
        raw_reports = client.reporting_job_reports(job_id)
    except YouTubeError as failure:
        if failure.code == "RECONNECT_REQUIRED":
            raise
        if failure.code == "SYNC_LIMIT" and client.requests == before:
            return []
        return [CollectedReport(REACH_KIND, end, end, [], error=failure)]
    by_period: dict[tuple[Rfc3339Timestamp, Rfc3339Timestamp], tuple[Rfc3339Timestamp, str, date, str, str]] = {}
    has_invalid_item = False
    for item in raw_reports:
        if not isinstance(item, dict):
            has_invalid_item = True
            continue
        report_id = item.get("id")
        download_url = item.get("downloadUrl")
        create_time_str = item.get("createTime")
        if not isinstance(report_id, str) or not report_id or not isinstance(download_url, str) or not download_url:
            has_invalid_item = True
            continue
        try:
            start_dt = parse_rfc3339(item.get("startTime"))
            end_dt = parse_rfc3339(item.get("endTime"))
            create_dt = parse_rfc3339(create_time_str)
        except ValueError:
            has_invalid_item = True
            continue
        if report_id in saved_report_ids:
            continue
        period_key = (start_dt, end_dt)
        current = by_period.get(period_key)
        candidate = (create_dt, report_id, start_dt[0].date(), create_time_str, download_url)
        if current is None or (create_dt, report_id) > (current[0], current[1]):
            by_period[period_key] = candidate
    candidates = []
    for (start_dt, _), (create_dt, report_id, report_day, create_time_str, download_url) in by_period.items():
        saved_time = saved_create_times.get(report_day)
        if saved_time is not None and create_dt <= saved_time:
            continue
        candidates.append((start_dt, create_dt, report_id, report_day, create_time_str, download_url))
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    reports: list[CollectedReport] = []
    if has_invalid_item:
        reports.append(CollectedReport(REACH_KIND, end, end, [], error=YouTubeError("INVALID_RESPONSE")))
    for _, _, report_id, report_day, create_time_str, download_url in candidates[:REACH_LIMIT]:
        before = client.requests
        try:
            csv_text = client.download_reporting_csv(download_url)
            rows, raw_row_count = _parse_reach_csv(csv_text, external_id, tracked_video_ids, report_id, create_time_str)
        except YouTubeError as failure:
            if failure.code == "RECONNECT_REQUIRED":
                raise
            if failure.code == "SYNC_LIMIT":
                if client.requests > before:
                    reports.append(CollectedReport(REACH_KIND, report_day, report_day, [], error=failure, report_id=report_id))
                return reports
            reports.append(CollectedReport(REACH_KIND, report_day, report_day, [], error=failure, report_id=report_id))
            if failure.code in {"QUOTA_EXCEEDED", "SERVICE_DISABLED"}:
                return reports
            continue
        except (ValueError, csv.Error):
            reports.append(CollectedReport(
                REACH_KIND, report_day, report_day, [], error=YouTubeError("INVALID_RESPONSE"), report_id=report_id,
            ))
            continue
        if rows:
            reports.append(CollectedReport(
                REACH_KIND, report_day, report_day, rows, report_id=report_id, report_create_time=create_time_str,
            ))
        else:
            reason = "NO_ROWS" if raw_row_count == 0 else "NO_TRACKED_VIDEO_ROWS"
            reports.append(CollectedReport(
                REACH_KIND, report_day, report_day, [], missing_reason=reason,
                report_id=report_id, report_create_time=create_time_str,
            ))
    return reports


def collect_retention(client, external_id, videos, end, last, states, final_windows):
    today = end + timedelta(days=1)
    latest = min(last, end - timedelta(days=RETENTION_LAG_DAYS))
    reports, attempted = [], 0
    for video in videos:
        for kind, days in RETENTION_WINDOWS.items():
            begin, finish = initial_window(video.published_at, days)
            if finish > latest or (kind, video.id, str(begin), str(finish)) in final_windows:
                continue
            state = states.get((kind, video.id, begin, finish))
            if state and (any(state.values.values()) or RETENTION_FINAL in state.missing_reasons.values()):
                continue
            attempts = state.dimensions.get("attempts", 1) if state else 0
            deadline = finish + timedelta(days=RETENTION_RETRY_DAYS)
            # Historical backfill gets one first attempt. Only retries have a
            # calendar deadline, so old clips can still contribute evidence.
            if attempts and (attempts >= RETENTION_MAX_ATTEMPTS or today > deadline):
                reports.append(CollectedReport(kind, begin, finish, [], video.id, attempts=attempts,
                                               missing_reason=RETENTION_FINAL))
                continue
            if attempted >= RETENTION_LIMIT:
                continue
            before = client.requests
            error = None
            try:
                rows = client.report(external_id, begin, finish, RETENTION_DIMENSION, [video.id])
            except YouTubeError as failure:
                if failure.code == "SYNC_LIMIT" and client.requests == before:
                    return reports
                if failure.code in {"QUOTA_EXCEEDED", "RECONNECT_REQUIRED"}:
                    reports.append(CollectedReport(kind, begin, finish, [], video.id, failure, attempts))
                    return reports
                rows, error = [], failure
            attempted += 1
            attempts += 1
            curves = {metric: {row[RETENTION_DIMENSION]: row[metric] for row in rows if row[metric] is not None}
                      for metric in RETENTION_METRICS}
            values = [{metric: curve or None for metric, curve in curves.items()}] if any(curves.values()) else []
            final = not values and (attempts >= RETENTION_MAX_ATTEMPTS or today >= deadline)
            reports.append(CollectedReport(kind, begin, finish, values, video.id, error, attempts,
                                           RETENTION_FINAL if final else None))
            if error and error.code == "SYNC_LIMIT":
                return reports
    return reports
