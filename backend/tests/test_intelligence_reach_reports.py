import csv
import json
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy import select

import app.intelligence.sync as sync
import app.intelligence.youtube_client as youtube_client
from app.intelligence.analysis_input import build_analysis_input
from app.intelligence.collection import REACH_DEFINITION, REACH_JOB_KIND, REACH_KIND, REACH_KINDS, REACH_SOURCE
from app.intelligence.common import YouTubeError
from app.intelligence.dashboard import dashboard_data
from app.intelligence.models import ChannelConnection, SyncRun, VideoDailyStat
from app.intelligence.policy import statistical_expiry
from app.intelligence.youtube_client import MAX_REQUESTS, REACH_METRICS, REPORTING_HOST, YouTubeClient
from test_api_routes import client as client
from test_intelligence import CHANNEL_ID, CLOCK, OTHER_CHANNEL, VIDEO_ID, enqueue, transport
from test_intelligence import environment as environment


def report_meta(report_id: str, day: date, create_time: str, *, job_id: str = "job-1", download_url: str | None = None) -> dict:
    start = f"{day.isoformat()}T07:00:00Z"
    end = f"{(day + timedelta(days=1)).isoformat()}T07:00:00Z"
    return {
        "id": report_id,
        "jobId": job_id,
        "startTime": start,
        "endTime": end,
        "createTime": create_time,
        "downloadUrl": download_url or f"https://{REPORTING_HOST}/v1/media/{report_id}?alt=media",
    }


def csv_body(rows: list[tuple[str, str, str, str, str]], *, header=None) -> str:
    columns = header or [
        "date", "channel_id", "video_id", "video_thumbnail_impressions", "video_thumbnail_impressions_ctr",
    ]
    lines = [",".join(columns)]
    for row in rows:
        lines.append(",".join(row))
    return "\n".join(lines) + "\n"


def reach_transport(calls, *, jobs=None, reports_by_job=None, csv_by_url=None, created_job=None,
                    on_reporting=None, missing_jobs_key=False):
    default_jobs = [{
        "id": "job-1",
        "reportTypeId": "channel_reach_basic_a1",
        "name": "autoclipper-reach-basic",
        "createTime": "2026-10-01T00:00:00Z",
    }]
    job_list = default_jobs if jobs is None else jobs
    reports_map = reports_by_job or {}
    csv_map = csv_by_url or {}

    def mocked(request):
        calls.append(request)
        if request.url.host == REPORTING_HOST:
            if on_reporting:
                override = on_reporting(request)
                if override is not None:
                    return override
            path = request.url.path
            if path.endswith("/v1/jobs") and request.method == "GET":
                return httpx.Response(200, json={} if missing_jobs_key else {"jobs": job_list})
            if path.endswith("/v1/jobs") and request.method == "POST":
                body = json.loads(request.content.decode("utf-8"))
                assert body == {"reportTypeId": "channel_reach_basic_a1", "name": "autoclipper-reach-basic"}
                return httpx.Response(200, json=created_job or {
                    "id": "job-created-1",
                    "reportTypeId": body["reportTypeId"],
                    "name": body["name"],
                    "createTime": "2026-10-15T12:00:00Z",
                })
            if path.endswith("/reports") and request.method == "GET":
                job_id = path.split("/")[-2]
                return httpx.Response(200, json={"reports": reports_map.get(job_id, [])})
            url = str(request.url)
            if url in csv_map:
                value = csv_map[url]
                return value if isinstance(value, httpx.Response) else httpx.Response(200, text=value)
            return httpx.Response(404, json={"error": {"errors": [{"reason": "notFound"}]}})
        return transport(request)

    return mocked


def run_sync(environment, run_id, mocked, *, clock=None, budget_seconds=120):
    kwargs = {"budget_seconds": budget_seconds}
    if clock is not None:
        kwargs["clock"] = clock
    api = YouTubeClient("synthetic-access", transport=httpx.MockTransport(mocked), sleep=lambda _: None, **kwargs)
    sync.run_youtube_sync(
        run_id,
        session_factory=environment.factory,
        paths=environment.paths,
        config=environment.config,
        client=api,
    )
    environment.db.expire_all()
    return environment.db.get(SyncRun, run_id)


def test_reach_job_reuses_oldest_and_creates_when_missing_without_importing(client, environment):
    run_id = enqueue(client, environment)
    jobs = [
        {"id": "job-other", "reportTypeId": "channel_basic_a2", "name": "other", "createTime": "2026-09-01T00:00:00Z"},
        {"id": "job-newer", "reportTypeId": "channel_reach_basic_a1", "name": "new", "createTime": "2026-10-05T00:00:00Z"},
        {"id": "job-oldest", "reportTypeId": "channel_reach_basic_a1", "name": "old", "createTime": "2026-10-01T00:00:00.123456789Z"},
    ]
    meta = report_meta("rep-1", date(2026, 10, 12), "2026-10-13T08:00:00Z", job_id="job-oldest")
    calls = []
    saved = run_sync(
        environment,
        run_id,
        reach_transport(
            calls,
            jobs=jobs,
            reports_by_job={"job-oldest": [meta]},
            csv_by_url={meta["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "120", "0.05")])},
        ),
    )
    assert saved.status == "success"
    reporting_calls = [(r.method, r.url.path) for r in calls if r.url.host == REPORTING_HOST]
    assert reporting_calls == [
        ("GET", "/v1/jobs"),
        ("GET", "/v1/jobs/job-oldest/reports"),
        ("GET", "/v1/media/rep-1"),
    ]
    # Order check: traffic sources -> reach -> retention.
    last_traffic = max(
        i for i, r in enumerate(calls)
        if r.url.params.get("dimensions") in {"insightTrafficSourceType", "day,insightTrafficSourceType"}
    )
    reach_indices = [i for i, r in enumerate(calls) if r.url.host == REPORTING_HOST]
    first_retention = min(i for i, r in enumerate(calls) if r.url.params.get("dimensions") == "elapsedVideoTimeRatio")
    assert last_traffic < reach_indices[0] and reach_indices[-1] < first_retention

    # When no matching job exists (even with missing jobs key), create once and do not list reports in that sync.
    next_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    create_calls = []
    created = run_sync(environment, next_id, reach_transport(create_calls, missing_jobs_key=True))
    assert created.status == "success" and created.error_code is None
    assert [(r.method, r.url.path) for r in create_calls if r.url.host == REPORTING_HOST] == [
        ("GET", "/v1/jobs"),
        ("POST", "/v1/jobs"),
    ]
    assert {"kind": REACH_JOB_KIND, "reason": "JOB_CREATED", "jobId": "job-created-1"} in created.missing_reports
    ctx = build_analysis_input(environment.db, environment.paths, environment.config, 1, "analysis_reach_job_test", CLOCK)
    assert all(item.get("kind") not in REACH_KINDS for item in ctx.payload["missing_reports"])


def test_reach_imports_oldest_ten_skips_saved_ids_and_continues_next_sync(client, environment):
    run_id = enqueue(client, environment)
    days = [date(2026, 10, 1) + timedelta(days=i) for i in range(12)]
    metas = [report_meta(f"rep-{i:02d}", day, f"2026-10-14T{i:02d}:00:00Z") for i, day in enumerate(days)]
    csvs = {
        meta["downloadUrl"]: csv_body([(day.strftime("%Y%m%d"), CHANNEL_ID, VIDEO_ID, str(100 + i), "0.04")])
        for i, (meta, day) in enumerate(zip(metas, days))
    }
    # Reverse the API order to confirm we sort by startTime ascending.
    calls = []
    first = run_sync(
        environment,
        run_id,
        reach_transport(calls, reports_by_job={"job-1": list(reversed(metas))}, csv_by_url=csvs),
    )
    assert first.status == "success"
    downloaded_first = [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path]
    assert downloaded_first == [f"/v1/media/rep-{i:02d}" for i in range(10)]
    assert not any(item.get("kind") == "pending_reports" for item in first.missing_reports)
    saved_rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(saved_rows) == 10

    # Second sync skips the 10 already-saved report IDs and fetches the remaining 2.
    calls.clear()
    second_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    second = run_sync(
        environment,
        second_id,
        reach_transport(calls, reports_by_job={"job-1": metas}, csv_by_url=csvs),
    )
    assert second.status == "success"
    downloaded_second = [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path]
    assert downloaded_second == ["/v1/media/rep-10", "/v1/media/rep-11"]
    assert len(environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()) == 12

    # Third sync downloads nothing because all report IDs are already saved.
    calls.clear()
    third_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    third = run_sync(
        environment,
        third_id,
        reach_transport(calls, reports_by_job={"job-1": metas}, csv_by_url=csvs),
    )
    assert third.status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == []
    # The first sync also returns more regular report rows, so only a lower bound holds there.
    assert first.fetched_count >= third.fetched_count + 10
    assert second.fetched_count == third.fetched_count + 2


def test_reach_regenerated_report_replaces_same_day_and_ignores_older(client, environment):
    run_id = enqueue(client, environment)
    day = date(2026, 10, 12)
    old_meta = report_meta("rep-v1", day, "2026-10-13T08:00:00Z")
    mid_meta = report_meta("rep-v2", day, "2026-10-13T12:00:00Z")
    new_meta = report_meta("rep-v3", day, "2026-10-14T08:00:00Z")
    csvs = {
        old_meta["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "100", "0.02")]),
        mid_meta["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "200", "0.03")]),
        new_meta["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "350", "0.06125")]),
    }

    # Same period with two reports in one listing: only downloads the newer createTime.
    calls = []
    assert run_sync(
        environment,
        run_id,
        reach_transport(calls, reports_by_job={"job-1": [old_meta, mid_meta]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == ["/v1/media/rep-v2"]
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1 and rows[0].values["video_thumbnail_impressions"] == 200
    assert rows[0].dimensions["reportId"] == "rep-v2"

    # Next sync returns an older report with an unseen ID: ignored because createTime <= saved reportCreateTime.
    calls.clear()
    older_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(
        environment,
        older_id,
        reach_transport(calls, reports_by_job={"job-1": [old_meta]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == []

    # Later sync returns a newer regenerated report: replaces the day's rows.
    calls.clear()
    newer_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(
        environment,
        newer_id,
        reach_transport(calls, reports_by_job={"job-1": [mid_meta, new_meta]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == ["/v1/media/rep-v3"]
    after = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(after) == 1
    assert after[0].values == {"video_thumbnail_impressions": 350, "video_thumbnail_impressions_ctr": 0.06125}
    assert after[0].dimensions["reportId"] == "rep-v3"
    assert after[0].dimensions["reportCreateTime"] == "2026-10-14T08:00:00Z"


def test_reach_filters_untracked_videos_and_other_channels_and_marks_no_tracked(client, environment):
    run_id = enqueue(client, environment)
    day1 = report_meta("rep-mixed", date(2026, 10, 11), "2026-10-12T08:00:00Z")
    day2 = report_meta("rep-untracked", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    csvs = {
        day1["downloadUrl"]: csv_body([
            ("20261011", CHANNEL_ID, VIDEO_ID, "500", "0.08"),
            ("20261011", CHANNEL_ID, "untracked01", "999", "0.50"),
            ("20261011", OTHER_CHANNEL, VIDEO_ID, "888", "0.40"),
        ]),
        day2["downloadUrl"]: csv_body([
            ("20261012", CHANNEL_ID, "untracked01", "100", "0.10"),
            ("20261012", OTHER_CHANNEL, VIDEO_ID, "200", "0.20"),
        ]),
    }
    saved = run_sync(environment, run_id, reach_transport([], reports_by_job={"job-1": [day1, day2]}, csv_by_url=csvs))
    assert saved.status == "success"
    rows = environment.db.scalars(
        select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND).order_by(VideoDailyStat.period_start)
    ).all()
    assert len(rows) == 2
    assert rows[0].video_id == VIDEO_ID and rows[0].dimension_key == f"2026-10-11:{VIDEO_ID}:"
    assert rows[0].values == {"video_thumbnail_impressions": 500, "video_thumbnail_impressions_ctr": 0.08}
    assert rows[1].video_id is None and rows[1].dimension_key == "2026-10-12::"
    assert rows[1].values == {metric: None for metric in REACH_METRICS}
    assert rows[1].missing_reasons == {metric: "NO_TRACKED_VIDEO_ROWS" for metric in REACH_METRICS}
    assert rows[1].dimensions == {"reportId": "rep-untracked", "reportCreateTime": "2026-10-13T08:00:00Z"}


def test_reach_header_only_csv_records_no_rows_marker_without_zeroes(client, environment):
    run_id = enqueue(client, environment)
    meta = report_meta("rep-empty", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    csvs = {meta["downloadUrl"]: csv_body([])}
    calls = []
    saved = run_sync(environment, run_id, reach_transport(calls, reports_by_job={"job-1": [meta]}, csv_by_url=csvs))
    assert saved.status == "success"
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1
    row = rows[0]
    assert row.video_id is None and row.dimension_key == "2026-10-12::"
    assert row.period_start == row.period_end == date(2026, 10, 12)
    assert row.values == {metric: None for metric in REACH_METRICS}
    assert row.missing_reasons == {metric: "NO_ROWS" for metric in REACH_METRICS}
    assert row.dimensions == {"reportId": "rep-empty", "reportCreateTime": "2026-10-13T08:00:00Z"}

    # Already-imported empty report is not re-downloaded on the next sync.
    calls.clear()
    next_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(environment, next_id, reach_transport(calls, reports_by_job={"job-1": [meta]}, csv_by_url=csvs)).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == []


def test_reach_preserves_raw_ctr_column_order_iso_date_and_blank_unavailable(client, environment):
    run_id = enqueue(client, environment)
    day1 = report_meta("rep-ctr", date(2026, 10, 11), "2026-10-12T08:00:00Z")
    day2 = report_meta("rep-blank", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    reordered_header = [
        "video_thumbnail_impressions_ctr", "video_id", "date", "video_thumbnail_impressions", "channel_id",
    ]
    csvs = {
        day1["downloadUrl"]: csv_body(
            [("0.0456789", VIDEO_ID, "2026-10-11", "1234", CHANNEL_ID)],
            header=reordered_header,
        ),
        day2["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "0", "")]),
    }
    saved = run_sync(environment, run_id, reach_transport([], reports_by_job={"job-1": [day1, day2]}, csv_by_url=csvs))
    assert saved.status == "success"
    rows = environment.db.scalars(
        select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND).order_by(VideoDailyStat.period_start)
    ).all()
    assert len(rows) == 2
    first, second = rows
    assert first.source == REACH_SOURCE and first.definition_version == REACH_DEFINITION
    assert first.report_timezone == "America/Los_Angeles"
    assert first.expires_at == statistical_expiry(CLOCK, environment.config)
    assert first.values == {"video_thumbnail_impressions": 1234, "video_thumbnail_impressions_ctr": 0.0456789}
    assert first.missing_reasons == {}
    assert first.dimensions == {
        "day": "2026-10-11", "video": VIDEO_ID, "reportId": "rep-ctr", "reportCreateTime": "2026-10-12T08:00:00Z",
    }
    assert second.values == {"video_thumbnail_impressions": 0, "video_thumbnail_impressions_ctr": None}
    assert second.missing_reasons == {"video_thumbnail_impressions_ctr": "UNAVAILABLE"}


@pytest.mark.parametrize("error_body", [
    {"error": {"details": [{"reason": "SERVICE_DISABLED"}], "message": "synthetic-private"}},
    {"error": {"errors": [{"reason": "accessNotConfigured"}], "message": "synthetic-private"}},
])
def test_reach_service_disabled_keeps_sync_partial(client, environment, error_body):
    run_id = enqueue(client, environment)
    saved = run_sync(
        environment,
        run_id,
        reach_transport([], on_reporting=lambda _: httpx.Response(403, json=error_body)),
    )
    assert saved.status == "partial" and saved.error_code == "SERVICE_DISABLED" and not saved.truncated
    reach_errors = [item for item in saved.missing_reports if item["kind"] == REACH_KIND]
    assert len(reach_errors) == 1 and reach_errors[0]["reason"] == "SERVICE_DISABLED"
    assert "synthetic-private" not in json.dumps(saved.missing_reports)


def test_reach_invalid_csv_keeps_sync_partial_and_401_fails_whole_sync(client, environment):
    run_id = enqueue(client, environment)
    bad_header = report_meta("rep-bad-header", date(2026, 10, 10), "2026-10-11T08:00:00Z")
    bad_date = report_meta("rep-bad-date", date(2026, 10, 11), "2026-10-12T08:00:00Z")
    bad_num = report_meta("rep-bad-num", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    good = report_meta("rep-good", date(2026, 10, 13), "2026-10-14T08:00:00Z")
    csvs = {
        bad_header["downloadUrl"]: "date,video_id\n20261010,video000001\n",
        bad_date["downloadUrl"]: csv_body([("not-a-date", CHANNEL_ID, VIDEO_ID, "10", "0.1")]),
        bad_num["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "12.5", "0.1")]),
        good["downloadUrl"]: csv_body([("20261013", CHANNEL_ID, VIDEO_ID, "42", "0.07")]),
    }
    saved = run_sync(
        environment,
        run_id,
        reach_transport([], reports_by_job={"job-1": [bad_header, bad_date, bad_num, good]}, csv_by_url=csvs),
    )
    assert saved.status == "partial" and saved.error_code == "INVALID_RESPONSE"
    reach_errors = [item for item in saved.missing_reports if item["kind"] == REACH_KIND]
    assert [item["reportId"] for item in reach_errors] == ["rep-bad-header", "rep-bad-date", "rep-bad-num"]
    assert all(item["reason"] == "INVALID_RESPONSE" for item in reach_errors)
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1 and rows[0].dimensions["reportId"] == "rep-good"

    # 401 on Reporting API fails the whole sync and marks reconnect_required.
    auth_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    with pytest.raises(YouTubeError) as error:
        run_sync(
            environment,
            auth_id,
            reach_transport([], on_reporting=lambda _: httpx.Response(401, json={"error": {"errors": [{"reason": "authError"}]}})),
        )
    assert error.value.code == "RECONNECT_REQUIRED"
    environment.db.expire_all()
    assert environment.db.get(SyncRun, auth_id).status == "failed"
    assert environment.db.get(ChannelConnection, 1).status == "reconnect_required"


def test_reach_rejects_untrusted_download_url_without_sending_token(client, environment):
    run_id = enqueue(client, environment)
    evil = report_meta("rep-evil", date(2026, 10, 11), "2026-10-12T08:00:00Z", download_url="https://evil.example/report.csv")
    http_url = report_meta(
        "rep-http", date(2026, 10, 12), "2026-10-13T08:00:00Z",
        download_url=f"http://{REPORTING_HOST}/v1/media/rep-http",
    )
    good = report_meta("rep-ok", date(2026, 10, 13), "2026-10-14T08:00:00Z")
    calls = []
    saved = run_sync(
        environment,
        run_id,
        reach_transport(
            calls,
            reports_by_job={"job-1": [evil, http_url, good]},
            csv_by_url={good["downloadUrl"]: csv_body([("20261013", CHANNEL_ID, VIDEO_ID, "50", "0.05")])},
        ),
    )
    assert saved.status == "partial" and saved.error_code == "INVALID_RESPONSE"
    assert all(r.url.host != "evil.example" for r in calls)
    assert all(r.url.scheme == "https" for r in calls)
    bad_ids = [item["reportId"] for item in saved.missing_reports if item["kind"] == REACH_KIND]
    assert bad_ids == ["rep-evil", "rep-http"]
    assert len(environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()) == 1

    # Existing get() endpoint allowlist is not broadened.
    api = YouTubeClient("synthetic", transport=httpx.MockTransport(lambda _: pytest.fail("must reject before HTTP")))
    with pytest.raises(YouTubeError) as rejected:
        api.get("jobs", {})
    assert rejected.value.code == "API_REJECTED"


def test_reach_respects_max_requests_time_budget_and_skips_on_normal_sync_limit(client, environment, monkeypatch):
    # 14 requests cover identity/uploads/videos (3) + required (3) + optional/initial (5) + traffic (3), leaving 0 for reach.
    monkeypatch.setattr(youtube_client, "MAX_REQUESTS", 14)
    run_id = enqueue(client, environment)
    calls = []
    saved = run_sync(environment, run_id, reach_transport(calls))
    assert saved.status == "success" and saved.request_count == 14
    assert not any(r.url.host == REPORTING_HOST for r in calls)
    assert not any(item.get("kind") == "pending_reports" for item in saved.missing_reports)

    # Time budget expiring during reach stops reach without failing the sync.
    monkeypatch.setattr(youtube_client, "MAX_REQUESTS", MAX_REQUESTS)
    clock = [0.0]
    meta1 = report_meta("rep-t1", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    meta2 = report_meta("rep-t2", date(2026, 10, 13), "2026-10-14T08:00:00Z")
    base = reach_transport(
        [],
        reports_by_job={"job-1": [meta1, meta2]},
        csv_by_url={
            meta1["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "10", "0.05")]),
            meta2["downloadUrl"]: csv_body([("20261013", CHANNEL_ID, VIDEO_ID, "20", "0.06")]),
        },
    )

    def slow_on_reach(request):
        response = base(request)
        if request.url.host == REPORTING_HOST and "/media/rep-t1" in request.url.path:
            clock[0] = 120.0
        return response

    timed_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    timed = run_sync(environment, timed_id, slow_on_reach, clock=lambda: clock[0], budget_seconds=120)
    assert timed.status == "partial" and timed.error_code == "SYNC_LIMIT"
    assert not any(item.get("kind") == "pending_reports" for item in timed.missing_reports)
    assert any(item["kind"] == REACH_KIND and item["reason"] == "SYNC_LIMIT" for item in timed.missing_reports)

    # When budget runs out during normal optional reports, reach is skipped and never added to pending_reports.
    monkeypatch.setattr(youtube_client, "MAX_REQUESTS", 10)
    calls.clear()
    partial_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    partial = run_sync(environment, partial_id, reach_transport(calls))
    assert partial.status == "partial" and partial.truncated
    assert not any(r.url.host == REPORTING_HOST for r in calls)
    pending = next(item["requests"] for item in partial.missing_reports if item["kind"] == "pending_reports")
    assert pending and all(item["kind"] not in REACH_KINDS for item in pending)


def test_reach_rows_and_missing_reports_excluded_from_analysis_and_dashboard(client, environment):
    run_id = enqueue(client, environment)
    good = report_meta("rep-big", date(2026, 10, 13), "2026-10-14T08:00:00Z")
    bad = report_meta("rep-bad", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    csvs = {
        good["downloadUrl"]: csv_body([("20261013", CHANNEL_ID, VIDEO_ID, "999999", "0.99")]),
        bad["downloadUrl"]: "broken_header\n1\n",
    }
    saved = run_sync(environment, run_id, reach_transport([], reports_by_job={"job-1": [bad, good]}, csv_by_url=csvs))
    assert saved.status == "partial"
    assert any(item["kind"] == REACH_KIND for item in saved.missing_reports)

    dash = dashboard_data(environment.db, environment.paths, environment.config, 1, "all", CLOCK)
    assert dash.current.metrics["views"].value == 1
    assert dash.videos[0].current.metrics["views"].value == 1

    ctx = build_analysis_input(environment.db, environment.paths, environment.config, 1, "analysis_reach_test", CLOCK)
    assert all(item.get("kind") not in REACH_KINDS for item in ctx.payload["missing_reports"])
    assert all(item.get("kind") != REACH_KIND and item.get("source") != REACH_SOURCE for item in ctx.evidence.values())
    assert "impressions" in ctx.payload["unavailable_reports"] and "CTR" in ctx.payload["unavailable_reports"]


def test_reach_csv_error_and_unclosed_quote_do_not_fail_sync(client, environment):
    run_id = enqueue(client, environment)
    too_long = report_meta("rep-too-long", date(2026, 10, 10), "2026-10-11T08:00:00Z")
    unclosed_quote = report_meta("rep-unclosed", date(2026, 10, 11), "2026-10-12T08:00:00Z")
    good = report_meta("rep-after-csv-err", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    oversized = "x" * (csv.field_size_limit() + 1)
    csvs = {
        too_long["downloadUrl"]: csv_body([("20261010", CHANNEL_ID, oversized, "10", "0.1")]),
        unclosed_quote["downloadUrl"]: csv_body([]) + f'20261011,{CHANNEL_ID},{VIDEO_ID},10,"0.1\n',
        good["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "77", "0.07")]),
    }
    saved = run_sync(
        environment,
        run_id,
        reach_transport([], reports_by_job={"job-1": [too_long, unclosed_quote, good]}, csv_by_url=csvs),
    )
    assert saved.status == "partial" and saved.error_code == "INVALID_RESPONSE"
    reach_errors = [item for item in saved.missing_reports if item["kind"] == REACH_KIND]
    assert [(item["reportId"], item["reason"]) for item in reach_errors] == [
        ("rep-too-long", "INVALID_RESPONSE"),
        ("rep-unclosed", "INVALID_RESPONSE"),
    ]
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1 and rows[0].dimensions["reportId"] == "rep-after-csv-err"
    assert rows[0].values == {"video_thumbnail_impressions": 77, "video_thumbnail_impressions_ctr": 0.07}


def test_reach_malformed_list_items_record_once_and_import_valid(client, environment):
    run_id = enqueue(client, environment)
    missing_url = {
        "id": "rep-no-url",
        "startTime": "2026-10-10T07:00:00Z",
        "endTime": "2026-10-11T07:00:00Z",
        "createTime": "2026-10-11T08:00:00Z",
    }
    bad_time = report_meta("rep-bad-time", date(2026, 10, 11), "not-a-timestamp")
    good = report_meta("rep-valid", date(2026, 10, 12), "2026-10-13T08:00:00Z")
    saved = run_sync(
        environment,
        run_id,
        reach_transport(
            [],
            reports_by_job={"job-1": ["not-a-dict", missing_url, bad_time, good]},
            csv_by_url={good["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "88", "0.08")])},
        ),
    )
    assert saved.status == "partial" and saved.error_code == "INVALID_RESPONSE"
    reach_errors = [item for item in saved.missing_reports if item["kind"] == REACH_KIND]
    assert len(reach_errors) == 1 and reach_errors[0]["reason"] == "INVALID_RESPONSE"
    assert "reportId" not in reach_errors[0]
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1 and rows[0].dimensions["reportId"] == "rep-valid"
    assert rows[0].values == {"video_thumbnail_impressions": 88, "video_thumbnail_impressions_ctr": 0.08}


def test_reach_nanosecond_create_time_selects_submicrosecond_newer_report(client, environment):
    run_id = enqueue(client, environment)
    day = date(2026, 10, 12)
    older = report_meta("rep-z", day, "2026-10-13T08:00:00.123456700Z")
    newer = report_meta("rep-a", day, "2026-10-13T08:00:00.123456800Z")
    newest = report_meta("rep-b", day, "2026-10-13T08:00:00.123456900Z")
    stale = report_meta("rep-c", day, "2026-10-13T08:00:00.123456850Z")
    csvs = {
        older["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "100", "0.02")]),
        newer["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "200", "0.04")]),
        newest["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "300", "0.06")]),
        stale["downloadUrl"]: csv_body([("20261012", CHANNEL_ID, VIDEO_ID, "250", "0.05")]),
    }

    calls = []
    assert run_sync(
        environment,
        run_id,
        reach_transport(calls, reports_by_job={"job-1": [older, newer]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == ["/v1/media/rep-a"]
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(rows) == 1 and rows[0].dimensions["reportId"] == "rep-a"
    assert rows[0].dimensions["reportCreateTime"] == "2026-10-13T08:00:00.123456800Z"
    assert rows[0].values == {"video_thumbnail_impressions": 200, "video_thumbnail_impressions_ctr": 0.04}

    calls.clear()
    second_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(
        environment,
        second_id,
        reach_transport(calls, reports_by_job={"job-1": [newer, newest]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == ["/v1/media/rep-b"]
    after = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == REACH_KIND)).all()
    assert len(after) == 1 and after[0].dimensions["reportId"] == "rep-b"
    assert after[0].dimensions["reportCreateTime"] == "2026-10-13T08:00:00.123456900Z"
    assert after[0].values == {"video_thumbnail_impressions": 300, "video_thumbnail_impressions_ctr": 0.06}

    calls.clear()
    third_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(
        environment,
        third_id,
        reach_transport(calls, reports_by_job={"job-1": [stale]}, csv_by_url=csvs),
    ).status == "success"
    assert [r.url.path for r in calls if r.url.host == REPORTING_HOST and "/media/" in r.url.path] == []
