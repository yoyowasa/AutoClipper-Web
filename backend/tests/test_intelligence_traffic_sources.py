import json
from datetime import date

import httpx
import pytest
from sqlalchemy import select

import app.intelligence.sync as sync
import app.intelligence.youtube_client as youtube_client
from app.intelligence.analysis_input import build_analysis_input
from app.intelligence.collection import TRAFFIC_WINDOWS
from app.intelligence.common import YouTubeError
from app.intelligence.dashboard import dashboard_data
from app.intelligence.models import ChannelConnection, SyncRun, VideoDailyStat
from app.intelligence.youtube_client import TRAFFIC_SOURCE_METRICS, YouTubeClient
from test_api_routes import client as client
from test_intelligence import CHANNEL_ID, CLOCK, enqueue, transport
from test_intelligence import environment as environment


def traffic_response(rows):
    if not rows:
        return httpx.Response(200, json={"rows": []})
    return httpx.Response(
        200,
        json={"columnHeaders": [{"name": key} for key in rows[0]], "rows": [list(row.values()) for row in rows]},
    )


def traffic_transport(calls, *, current_rows=None, previous_rows=None, day_rows=None, fail=None):
    default_current = [
        {"insightTrafficSourceType": "SHORTS", "views": 1200, "engagedViews": 900, "estimatedMinutesWatched": 450},
        {"insightTrafficSourceType": "YT_SEARCH", "views": 80, "engagedViews": None, "estimatedMinutesWatched": 120},
    ]
    default_previous = [
        {"insightTrafficSourceType": "SHORTS", "views": 1500, "engagedViews": 1100, "estimatedMinutesWatched": 510},
    ]
    default_day = [
        {"day": "2026-10-12", "insightTrafficSourceType": "SHORTS", "views": 300, "engagedViews": 220, "estimatedMinutesWatched": 110},
        {"day": "2026-10-13", "insightTrafficSourceType": "SHORTS", "views": 400, "engagedViews": 310, "estimatedMinutesWatched": 150},
        {"day": "2026-10-13", "insightTrafficSourceType": "YT_SEARCH", "views": 25, "engagedViews": 20, "estimatedMinutesWatched": 40},
    ]

    def mocked(request):
        calls.append(request)
        endpoint, params = request.url.path.rsplit("/", 1)[-1], request.url.params
        dimensions = params.get("dimensions", "")
        if endpoint == "reports" and dimensions in {"insightTrafficSourceType", "day,insightTrafficSourceType"}:
            if fail:
                response = fail(params)
                if response is not None:
                    return response
            if dimensions == "day,insightTrafficSourceType":
                return traffic_response(default_day if day_rows is None else day_rows)
            if params["endDate"] == "2026-10-13":
                return traffic_response(default_current if current_rows is None else current_rows)
            return traffic_response(default_previous if previous_rows is None else previous_rows)
        return transport(request)

    return mocked


def run_sync(environment, run_id, mocked):
    api = YouTubeClient("synthetic-access", transport=httpx.MockTransport(mocked), sleep=lambda _: None)
    sync.run_youtube_sync(
        run_id,
        session_factory=environment.factory,
        paths=environment.paths,
        config=environment.config,
        client=api,
    )
    environment.db.expire_all()
    return environment.db.get(SyncRun, run_id)


def test_traffic_source_requests_use_channel_scope_periods_and_order(client, environment):
    run_id = enqueue(client, environment)
    calls = []
    saved = run_sync(environment, run_id, traffic_transport(calls))
    assert saved.status == "success"

    report_params = [
        request.url.params for request in calls
        if request.url.host == "youtubeanalytics.googleapis.com" and request.url.path.endswith("/reports")
    ]
    traffic_indices = [
        index for index, params in enumerate(report_params)
        if params.get("dimensions") in {"insightTrafficSourceType", "day,insightTrafficSourceType"}
    ]
    assert len(traffic_indices) == 3
    traffic_params = [report_params[index] for index in traffic_indices]
    assert [(p["dimensions"], p["startDate"], p["endDate"], p["metrics"]) for p in traffic_params] == [
        ("insightTrafficSourceType", "2026-09-16", "2026-10-13", ",".join(TRAFFIC_SOURCE_METRICS)),
        ("insightTrafficSourceType", "2026-08-19", "2026-09-15", ",".join(TRAFFIC_SOURCE_METRICS)),
        ("day,insightTrafficSourceType", "2026-08-16", "2026-10-14", ",".join(TRAFFIC_SOURCE_METRICS)),
    ]
    assert all("filters" not in params for params in traffic_params)

    last_normal = max(
        index for index, params in enumerate(report_params)
        if params.get("dimensions") not in {"insightTrafficSourceType", "day,insightTrafficSourceType", "elapsedVideoTimeRatio"}
    )
    first_retention = min(
        index for index, params in enumerate(report_params) if params.get("dimensions") == "elapsedVideoTimeRatio"
    )
    assert last_normal < traffic_indices[0] and traffic_indices[-1] < first_retention

    api = YouTubeClient("synthetic", transport=httpx.MockTransport(lambda _: pytest.fail("must reject before HTTP")))
    with pytest.raises(YouTubeError) as error:
        api.report(CHANNEL_ID, date(2026, 9, 16), date(2026, 10, 13), "insightTrafficSourceType", ["video000001"])
    assert error.value.code == "API_BAD_REQUEST"


def test_traffic_source_rows_saved_per_source_without_zero_fill_and_idempotent(client, environment):
    run_id = enqueue(client, environment)
    saved = run_sync(environment, run_id, traffic_transport([]))
    assert saved.status == "success"

    current_channel = environment.db.scalar(select(VideoDailyStat).where(VideoDailyStat.kind == "current"))
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind.in_(TRAFFIC_WINDOWS))).all()
    assert len(rows) == 6
    assert all(row.video_id is None for row in rows)
    assert all(
        (row.source, row.definition_version, row.report_timezone, row.observed_at, row.expires_at)
        == (current_channel.source, current_channel.definition_version, current_channel.report_timezone,
            current_channel.observed_at, current_channel.expires_at)
        for row in rows
    )

    by_kind = {}
    for row in rows:
        by_kind.setdefault(row.kind, []).append(row)
    assert {row.dimensions["insightTrafficSourceType"] for row in by_kind["traffic_current"]} == {"SHORTS", "YT_SEARCH"}
    assert {row.dimensions["insightTrafficSourceType"] for row in by_kind["traffic_previous"]} == {"SHORTS"}
    assert {(row.dimensions["day"], row.dimensions["insightTrafficSourceType"]) for row in by_kind["traffic_day"]} == {
        ("2026-10-12", "SHORTS"), ("2026-10-13", "SHORTS"), ("2026-10-13", "YT_SEARCH"),
    }
    search_row = next(row for row in by_kind["traffic_current"] if row.dimensions["insightTrafficSourceType"] == "YT_SEARCH")
    assert search_row.values == {"views": 80, "engagedViews": None, "estimatedMinutesWatched": 120}
    assert search_row.missing_reasons == {"engagedViews": "UNAVAILABLE"}

    # Re-syncing the same period replaces existing rows without duplicates.
    updated_current = [
        {"insightTrafficSourceType": "SHORTS", "views": 1250, "engagedViews": 940, "estimatedMinutesWatched": 470},
        {"insightTrafficSourceType": "YT_SEARCH", "views": 80, "engagedViews": None, "estimatedMinutesWatched": 120},
    ]
    next_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(environment, next_id, traffic_transport([], current_rows=updated_current)).status == "success"
    after = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind.in_(TRAFFIC_WINDOWS))).all()
    assert len(after) == 6
    shorts_row = next(
        row for row in after
        if row.kind == "traffic_current" and row.dimensions["insightTrafficSourceType"] == "SHORTS"
    )
    assert shorts_row.values["views"] == 1250 and shorts_row.sync_run_id == next_id


def test_traffic_source_empty_response_recorded_as_no_rows(client, environment):
    run_id = enqueue(client, environment)
    saved = run_sync(environment, run_id, traffic_transport([], current_rows=[], previous_rows=[], day_rows=[]))
    assert saved.status == "success"
    rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind.in_(TRAFFIC_WINDOWS))).all()
    assert len(rows) == 3
    for row in rows:
        assert row.video_id is None
        assert row.values == {metric: None for metric in TRAFFIC_SOURCE_METRICS}
        assert row.missing_reasons == {metric: "NO_ROWS" for metric in TRAFFIC_SOURCE_METRICS}
    no_rows = [item for item in saved.missing_reports if item["kind"] in TRAFFIC_WINDOWS and item["reason"] == "NO_ROWS"]
    assert len(no_rows) == 3


def test_traffic_source_failure_keeps_sync_partial_and_401_still_fails_sync(client, environment):
    run_id = enqueue(client, environment)

    def fail_503(params):
        if params.get("dimensions") == "insightTrafficSourceType" and params["endDate"] == "2026-10-13":
            return httpx.Response(
                503,
                json={"error": {"errors": [{"reason": "backendError"}], "message": "synthetic-private-body"}},
            )
        return None

    saved = run_sync(environment, run_id, traffic_transport([], fail=fail_503))
    assert saved.status == "partial" and saved.error_code == "API_5XX" and not saved.truncated
    missing = [item for item in saved.missing_reports if item["kind"] == "traffic_current"]
    assert len(missing) == 1 and missing[0]["reason"] == "API_5XX" and missing[0]["googleReasons"] == ["backendError"]
    assert "synthetic-private-body" not in json.dumps(saved.missing_reports)
    assert environment.db.scalar(select(VideoDailyStat).where(VideoDailyStat.kind == "traffic_previous")) is not None

    # Successful retry removes the null placeholder for traffic_current.
    recovered_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    assert run_sync(environment, recovered_id, traffic_transport([])).status == "success"
    current_rows = environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind == "traffic_current")).all()
    assert len(current_rows) == 2 and all(row.values["views"] is not None for row in current_rows)

    # 401 on traffic sources still fails the whole sync and marks reconnect_required.
    auth_id = client.post("/api/intelligence/channels/1/sync").json()["id"]

    def fail_401(params):
        return httpx.Response(401, json={"error": {"errors": [{"reason": "authError"}], "message": "synthetic-token"}})

    with pytest.raises(YouTubeError) as error:
        run_sync(environment, auth_id, traffic_transport([], fail=fail_401))
    assert error.value.code == "RECONNECT_REQUIRED"
    environment.db.expire_all()
    assert environment.db.get(SyncRun, auth_id).status == "failed"
    assert environment.db.get(ChannelConnection, 1).status == "reconnect_required"


def test_traffic_source_skipped_when_budget_exhausted_and_not_added_to_pending(client, environment, monkeypatch):
    # 11 requests cover identity/uploads/videos (3) + required (3) + optional/initial for 1 video (5), leaving 0 for traffic.
    monkeypatch.setattr(youtube_client, "MAX_REQUESTS", 11)
    run_id = enqueue(client, environment)
    calls = []
    saved = run_sync(environment, run_id, traffic_transport(calls))
    assert saved.status == "success" and saved.request_count == 11
    assert not any(
        request.url.params.get("dimensions") in {"insightTrafficSourceType", "day,insightTrafficSourceType"}
        for request in calls
    )
    assert environment.db.scalars(select(VideoDailyStat).where(VideoDailyStat.kind.in_(TRAFFIC_WINDOWS))).all() == []
    assert not any(item.get("kind") == "pending_reports" for item in saved.missing_reports)

    # When budget runs out earlier during optional reports, pending_reports never includes traffic_* kinds.
    monkeypatch.setattr(youtube_client, "MAX_REQUESTS", 10)
    next_id = client.post("/api/intelligence/channels/1/sync").json()["id"]
    partial = run_sync(environment, next_id, traffic_transport([]))
    assert partial.status == "partial" and partial.truncated
    pending = next(item["requests"] for item in partial.missing_reports if item["kind"] == "pending_reports")
    assert pending and all(item["kind"] not in TRAFFIC_WINDOWS for item in pending)


def test_traffic_source_rows_do_not_affect_existing_dashboard_or_analysis_aggregates(client, environment):
    run_id = enqueue(client, environment)
    large_current = [
        {"insightTrafficSourceType": "SHORTS", "views": 99999, "engagedViews": 88888, "estimatedMinutesWatched": 77777},
    ]
    large_previous = [
        {"insightTrafficSourceType": "SHORTS", "views": 66666, "engagedViews": 55555, "estimatedMinutesWatched": 44444},
    ]
    large_day = [
        {"day": "2026-10-13", "insightTrafficSourceType": "SHORTS", "views": 33333, "engagedViews": 22222,
         "estimatedMinutesWatched": 11111},
    ]
    assert run_sync(
        environment,
        run_id,
        traffic_transport([], current_rows=large_current, previous_rows=large_previous, day_rows=large_day),
    ).status == "success"

    dash_all = dashboard_data(environment.db, environment.paths, environment.config, 1, "all", CLOCK)
    assert dash_all.current.metrics["views"].value == 1
    assert dash_all.previous.metrics["views"].value == 1
    day_row = next(item for item in dash_all.daily if item.start == date(2026, 10, 13))
    assert day_row.metrics["views"].value == 1

    dash_shorts = dashboard_data(environment.db, environment.paths, environment.config, 1, "shorts", CLOCK)
    assert dash_shorts.daily[-1].metrics["views"].value == 1

    ctx = build_analysis_input(environment.db, environment.paths, environment.config, 1, "analysis_traffic_test", CLOCK)
    assert {report["kind"] for report in ctx.payload["channel_reports"]} == {"daily", "current", "previous"}
    assert all(item.get("kind") not in TRAFFIC_WINDOWS for item in ctx.evidence.values())


def test_analysis_input_excludes_traffic_missing_reports_but_keeps_existing(client, environment):
    run_id = enqueue(client, environment)
    base = traffic_transport(
        [],
        fail=lambda params: httpx.Response(503, json={"error": {"errors": [{"reason": "backendError"}]}})
        if params.get("dimensions") == "insightTrafficSourceType" and params["endDate"] == "2026-10-13"
        else None,
    )

    def mocked(request):
        if request.url.path.endswith("/reports") and request.url.params.get("dimensions") == "elapsedVideoTimeRatio":
            return httpx.Response(503, json={"error": {"errors": [{"reason": "backendError"}]}})
        return base(request)

    saved = run_sync(environment, run_id, mocked)
    assert saved.status == "partial"
    assert any(item["kind"] == "traffic_current" for item in saved.missing_reports)
    assert any(item["kind"] == "retention7" for item in saved.missing_reports)

    ctx = build_analysis_input(environment.db, environment.paths, environment.config, 1, "analysis_missing_test", CLOCK)
    assert all(item.get("kind") not in TRAFFIC_WINDOWS for item in ctx.payload["missing_reports"])
    assert any(item.get("kind") == "retention7" for item in ctx.payload["missing_reports"])
    assert "traffic_sources" in ctx.payload["unavailable_reports"]


def test_traffic_source_invalid_day_keeps_sync_partial_and_records_failure(client, environment):
    run_id = enqueue(client, environment)
    invalid_day = [
        {"day": "not-a-date", "insightTrafficSourceType": "SHORTS", "views": 300, "engagedViews": 220,
         "estimatedMinutesWatched": 110},
    ]
    saved = run_sync(environment, run_id, traffic_transport([], day_rows=invalid_day))
    assert saved.status == "partial" and saved.error_code == "INVALID_RESPONSE" and not saved.truncated
    missing = [item for item in saved.missing_reports if item["kind"] == "traffic_day"]
    assert len(missing) == 1 and missing[0]["reason"] == "INVALID_RESPONSE"
    assert environment.db.scalar(select(VideoDailyStat).where(VideoDailyStat.kind == "traffic_current")) is not None
    assert environment.db.scalar(select(VideoDailyStat).where(VideoDailyStat.kind == "traffic_previous")) is not None
