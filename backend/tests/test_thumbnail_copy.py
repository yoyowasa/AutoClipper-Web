import json
from types import SimpleNamespace

import pytest

from test_api_routes import client as client
from test_thumbnail_text_styles import seed_thumbnail, real_test_renderer
from app.audio.transcribe_faster_whisper import TranscriptSegment
from app.candidates.merge_boundaries import Candidate
from app.candidates.select_candidates import CandidateSelection
from app.jobs.queue import get_enqueue_thumbnail_copy, get_enqueue_thumbnail_regeneration
from app.jobs.subtitle_review import build_subtitle_review, write_subtitle_review, subtitle_review_output_path
from app.jobs.thumbnail_copy import (
    build_copy_input,
    copy_state_path,
    generate_validated_copy,
    read_copy_state,
    run_thumbnail_copy_generation,
    write_copy_state,
)
from app.jobs.thumbnail_regeneration import run_export_thumbnail_regeneration
from app.main import app
from app.models import ExportItem, Job
from app.scoring.thumbnail_copy import (
    THUMBNAIL_COPY_PROMPT,
    THUMBNAIL_COPY_PROMPT_VERSION,
    ThumbnailCopyResult,
    THUMBNAIL_COPY_SCHEMA,
    CodexThumbnailCopyGenerator,
    ThumbnailCopySubjectError,
    validate_copy_subject,
)


def seed(client):  # noqa: F811 - imported pytest fixture is passed to this helper
    storage, factory, metadata_path, image, video = seed_thumbnail(client)
    selection = CandidateSelection(
        normalClips=[
            Candidate(
                id="normal",
                type="normal",
                start=10,
                end=30,
                duration=20,
                title="確定した公開タイトル",
                overlay_title="",
                hook_text="",
                transcript_text="旧文字",
            )
        ],
        shorts=[],
    )
    review = build_subtitle_review(
        "job_thumbnail_style",
        selection,
        [
            TranscriptSegment(start=11, end=14, text="２人でプリンを食べました。"),
            TranscriptSegment(start=35, end=38, text="動画の範囲外の宝くじ１００万円"),
        ],
    )
    review.state = "completed"
    review.segments[0].original_text = "２人でプリソを食べました。"
    review.segments[0].edited = True
    review_path = subtitle_review_output_path(storage.job_outputs(review.job_id))
    write_subtitle_review(review, review_path)
    queued = []
    app.dependency_overrides[get_enqueue_thumbnail_copy] = lambda: lambda *args: queued.append(args)
    return SimpleNamespace(
        storage=storage,
        factory=factory,
        metadata=metadata_path,
        image=image,
        video=video,
        review=review,
        review_path=review_path,
        queued=queued,
    )


def generated(payload):
    segment = payload["segments"][0]
    return ThumbnailCopyResult.model_validate(
        {
            "suggestions": [
                {
                    "id": f"copy_{i}",
                    "heading": "２人で",
                    "upper": "プリンを",
                    "lower": "食べました",
                    "reason": "保存済み字幕に基づく",
                    "evidence": [{"segmentId": segment["segmentId"], "quote": "プリンを食べました"}],
                }
                for i in range(1, 4)
            ],
            "recommendedId": "copy_2",
        }
    )


def test_completed_scope_corrected_text_and_empty_overlays(client):  # noqa: F811
    case = seed(client)
    with case.factory() as db:
        payload = build_copy_input(db, case.storage, db.get(ExportItem, "exp_thumbnail_style"))["payload"]
    assert [s["text"] for s in payload["segments"]] == ["２人でプリンを食べました。"]
    assert payload["segments"][0]["start"] == 1
    assert not {"overlayTitle", "hookText"}.intersection(payload)
    assert "プリソ" not in json.dumps(payload, ensure_ascii=False)


def test_generation_selection_manual_edit_and_thumbnail_only_save(client):  # noqa: F811
    case = seed(client)
    review_before = case.review_path.read_bytes()
    metadata_before = case.metadata.read_bytes()
    video_before = case.video.read_bytes()
    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    assert client.get(endpoint).json()["state"] == "idle"
    response = client.post(endpoint)
    assert response.status_code == 202, response.text
    assert client.post(endpoint).json()["requestId"] == response.json()["requestId"]
    assert len(case.queued) == 1
    run_thumbnail_copy_generation(
        *case.queued[-1],
        session_factory=case.factory,
        paths=case.storage,
        generator=SimpleNamespace(generate=lambda payload, images: generated(payload)),
    )
    result = client.get(endpoint).json()
    assert result["state"] == "ready", result
    assert len(result["suggestions"]) == 3
    assert result["recommendedId"] == "copy_2"
    assert case.metadata.read_bytes() == metadata_before
    selected = result["suggestions"][1]
    render_queue = []
    app.dependency_overrides[get_enqueue_thumbnail_regeneration] = lambda: lambda *args: render_queue.append(args)
    text = {key: selected[key] for key in ("heading", "upper", "lower")}
    text["lower"] = "一緒に食べた"
    response = client.post("/api/exports/exp_thumbnail_style/thumbnail/regenerate", json={"frameSeconds": 4, "text": text})
    assert response.status_code == 202, response.text
    run_export_thumbnail_regeneration(
        *render_queue[-1], session_factory=case.factory, paths=case.storage, normal_renderer=real_test_renderer
    )
    saved = client.get("/api/jobs/job_thumbnail_style/results").json()["normalClips"][0]
    assert saved["thumbnailLine2"] == "一緒に食べた"
    assert saved["thumbnailKicker"] == "２人で"
    assert case.video.read_bytes() == video_before
    assert case.review_path.read_bytes() == review_before
    assert client.post(endpoint).json()["requestId"] == result["requestId"]
    assert client.post(endpoint + "?force=true").json()["requestId"] != result["requestId"]


@pytest.mark.parametrize("invalid", ["foreign_segment", "invented_quote", "invented_number", "new_video"])
def test_rejects_ungrounded_or_stale_generation(client, invalid):  # noqa: F811
    case = seed(client)

    def generate(payload, images):
        output = generated(payload)
        if invalid == "foreign_segment":
            for item in output.suggestions:
                item.evidence[0].segment_id = "foreign"
        elif invalid == "invented_quote":
            for item in output.suggestions:
                item.evidence[0].quote = "宝くじが当たった"
        elif invalid == "invented_number":
            for item in output.suggestions:
                item.heading = "１００万円"
        else:
            case.video.write_bytes(b"new published video")
        return output

    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    client.post(endpoint)
    before = case.metadata.read_bytes()
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    result = client.get(endpoint).json()
    assert result["state"] == "failed"
    assert result["suggestions"] == []
    assert case.metadata.read_bytes() == before


def test_generation_rejects_unfinished_job_and_missing_subtitles(client):  # noqa: F811
    case = seed(client)
    with case.factory() as db:
        db.get(Job, "job_thumbnail_style").status = "awaiting_subtitle_review"
        db.commit()
    assert client.post("/api/exports/exp_thumbnail_style/thumbnail/copy").status_code == 409
    assert not case.queued


def test_thumbnail_copy_bridge_schema_is_allowlisted(tmp_path):
    from launcher.codex_bridge import validate_request

    request = {
        "schemaVersion": 1,
        "task": "thumbnail_copy_suggestions",
        "requestId": "a" * 32,
        "prompt": "copy only",
        "responseSchema": THUMBNAIL_COPY_SCHEMA,
        "images": [],
        "threadScope": "job:thumb_exp",
    }
    parsed = validate_request(request, storage_root=tmp_path)
    assert parsed.task == "thumbnail_copy_suggestions"
    generator = CodexThumbnailCopyGenerator(storage_root=tmp_path, job_id="job", clip_id="thumb_exp")
    assert generator.task == parsed.task
    assert generator.response_schema == THUMBNAIL_COPY_SCHEMA
    assert "subjectName" in parsed.response_schema["required"]
    assert THUMBNAIL_COPY_PROMPT_VERSION == "thumbnail_copy_v5"
    assert THUMBNAIL_COPY_PROMPT_VERSION in generator.system_prompt


def test_prompt_v5_guides_diversity_and_previous_suggestions():
    assert THUMBNAIL_COPY_PROMPT_VERSION == "thumbnail_copy_v5"
    assert "3案のうち1案以上で、その人物名をupperかlower（主見出し）に入れる。" in THUMBNAIL_COPY_PROMPT
    assert "3案すべてを人物名で始めない。" in THUMBNAIL_COPY_PROMPT
    assert "公開タイトルにすでに出ている発言・言い回しを、主見出し（upper/lower）の中心にしない。" in THUMBNAIL_COPY_PROMPT
    assert "3案は、主見出しの軸にする字幕の発言・場面をそれぞれ別にする。" in THUMBNAIL_COPY_PROMPT
    assert "previousSuggestions" in THUMBNAIL_COPY_PROMPT


def subject_result(payload, *, name="イヴ・クライン"):
    result = generated(payload)
    result.subject_name = name
    for index, item in enumerate(result.suggestions):
        item.heading = "天才芸術家の素顔"
        item.upper = name if index != 1 else "絵の勉強より柔道!?"
        item.lower = "金屏風との接点" if index != 1 else f"{name}の青"
        item.evidence[0].quote = "絵の勉強より柔道"
    return result


@pytest.mark.parametrize("source", ["subtitle", "title"])
def test_subject_name_uses_exact_input_and_all_three_main_lines(source):
    payload = {
        "segments": [{"segmentId": "seg", "text": "イヴ・クラインは絵の勉強より柔道を選んだ。"}],
        "publicationTitle": "イヴ・クラインの人物紹介",
    }
    if source == "subtitle":
        payload["publicationTitle"] = "現代アートの紹介"
    else:
        payload["segments"][0]["text"] = "絵の勉強より柔道を選んだ。"
    result = subject_result(payload)
    validate_copy_subject(result, payload["segments"], payload["publicationTitle"])
    result.subject_name = "イブ・クライン"
    with pytest.raises(ThumbnailCopySubjectError, match="表記と一致"):
        validate_copy_subject(result, payload["segments"], payload["publicationTitle"])


@pytest.mark.parametrize("present_index", [0, 1, 2])
@pytest.mark.parametrize("main_line", ["upper", "lower"])
def test_subject_name_requires_at_least_one_main_line(present_index, main_line):
    payload = {"segments": [{"segmentId": "seg", "text": "イヴ・クラインは絵の勉強より柔道を選んだ。"}]}
    result = subject_result(payload)
    for index, item in enumerate(result.suggestions):
        if index == present_index:
            item.heading = "天才芸術家の素顔"
            item.upper = "イヴ・クライン" if main_line == "upper" else "青と金の正体"
            item.lower = "イヴ・クライン" if main_line == "lower" else "顔料まで開発!?"
        else:
            item.heading = "イヴ・クライン" if index == 0 else "展示の裏側"
            item.upper = "青と金の正体"
            item.lower = "顔料まで開発!?"
    validate_copy_subject(result, payload["segments"], "")
    result.suggestions[present_index].heading = "イヴ・クライン"
    result.suggestions[present_index].upper = "青と金の正体"
    result.suggestions[present_index].lower = "顔料まで開発!?"
    with pytest.raises(ThumbnailCopySubjectError, match="1案以上"):
        validate_copy_subject(result, payload["segments"], "")


def seed_subject(client):  # noqa: F811
    case = seed(client)
    case.review.segments[0].text = "イヴ・クラインは絵の勉強より柔道を選んだ。金屏風との接点もあります。"
    write_subtitle_review(case.review, case.review_path)
    with case.factory() as db:
        db.get(ExportItem, "exp_thumbnail_style").title = "イヴ・クラインの人物紹介"
        db.commit()
    return case


@pytest.mark.parametrize("violation", ["unknown_name", "missing_name", "heading_only"])
@pytest.mark.parametrize("repair", ["success", "still_invalid", "empty_name"])
def test_subject_violation_retries_and_exposes_failure_reason(client, violation, repair):  # noqa: F811
    case = seed_subject(client)
    calls = []

    def generate(payload, images):
        assert images == []
        calls.append(payload)
        result = subject_result(payload)
        if len(calls) == 2 and repair == "success":
            return result
        if len(calls) >= 2 and repair == "empty_name":
            result.subject_name = ""
            for item in result.suggestions:
                item.heading = "人物紹介"
                item.upper = "絵の勉強より柔道!?"
                item.lower = "金屏風との接点"
            return result
        if violation == "unknown_name":
            result = subject_result(payload, name="イブ・クライン")
        else:
            for item in result.suggestions:
                item.heading = "イヴ・クライン" if violation == "heading_only" else "西洋彫刻のタブー"
                item.upper = "本物の人間から"
                item.lower = "型を取った？"
        return result

    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    assert client.post(endpoint).status_code == 202
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    assert len(calls) == (2 if repair == "success" else 5)
    assert calls[1]["segments"] == calls[0]["segments"]
    assert calls[1]["publicationTitle"] == calls[0]["publicationTitle"]
    assert calls[1]["correction"]["reason"]
    assert calls[1]["correction"]["previousResponse"]["subjectName"]
    assert "1案以上の upper か lower" in calls[1]["correction"]["instruction"]
    assert "heading だけの案があってもよい" in calls[1]["correction"]["instruction"]
    state = client.get(endpoint).json()
    if repair == "success":
        assert len(state["suggestions"]) == 3
        assert state["state"] == "ready", state
        assert state["subjectName"] == "イヴ・クライン"
        assert state["error"] is None
        assert any(state["subjectName"] in s["upper"] or state["subjectName"] in s["lower"] for s in state["suggestions"])
    else:
        assert state["state"] == "failed", state
        assert state["suggestions"] == []
        assert "人物名" in state["error"]
        assert "4回作り直し" in state["error"]


def test_no_subject_does_not_require_name_or_retry(client):  # noqa: F811
    case = seed(client)
    calls = []

    def generate(payload, images):
        calls.append(payload)
        return generated(payload)

    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    client.post(endpoint)
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    assert len(calls) == 1
    state = client.get(endpoint).json()
    assert state["state"] == "ready"
    assert state["subjectName"] == ""


@pytest.mark.parametrize("main_line", ["upper", "lower"])
def test_valid_subject_is_saved_without_retry(client, main_line):  # noqa: F811
    case = seed_subject(client)
    calls = []

    def generate(payload, images):
        calls.append(payload)
        result = subject_result(payload)
        for item in result.suggestions:
            item.upper = "イヴ・クライン" if main_line == "upper" else "絵の勉強より柔道!?"
            item.lower = "イヴ・クライン" if main_line == "lower" else "金屏風との接点"
        return result

    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    client.post(endpoint)
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    assert len(calls) == 1
    state = client.get(endpoint).json()
    assert state["state"] == "ready"
    assert state["subjectName"] == "イヴ・クライン"
    assert all(state["subjectName"] in item[main_line] for item in state["suggestions"])


def test_v2_heading_only_cache_is_regenerated_for_v3(client, monkeypatch):  # noqa: F811
    import app.jobs.thumbnail_copy as copy_jobs

    case = seed_subject(client)
    with case.factory() as db:
        export = db.get(ExportItem, "exp_thumbnail_style")
        with monkeypatch.context() as previous_version:
            previous_version.setattr(copy_jobs, "THUMBNAIL_COPY_PROMPT_VERSION", "thumbnail_copy_v2")
            old_request = build_copy_input(db, case.storage, export)
        result = subject_result(old_request["payload"])
        for item in result.suggestions:
            item.heading = "イヴ・クライン"
            item.upper = "絵の勉強より柔道!?"
            item.lower = "金屏風との接点"
        write_copy_state(
            copy_state_path(case.storage, export),
            {**old_request, **result.model_dump(by_alias=True), "state": "ready", "requestId": "old-v2"},
        )
    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    assert client.get(endpoint).json()["requestId"] == "old-v2"
    response = client.post(endpoint)
    assert response.status_code == 202
    assert response.json()["state"] == "queued"
    assert response.json()["requestId"] != "old-v2"
    assert len(case.queued) == 1


def test_old_saved_copy_without_subject_name_is_readable(client):  # noqa: F811
    case = seed(client)
    with case.factory() as db:
        export = db.get(ExportItem, "exp_thumbnail_style")
        payload = build_copy_input(db, case.storage, export)["payload"]
        old = generated(payload).model_dump(by_alias=True)
        old.pop("subjectName")
        assert ThumbnailCopyResult.model_validate(old).subject_name == ""
        path = copy_state_path(case.storage, export)
        write_copy_state(path, {**old, "state": "ready", "inputHash": "legacy-v1"})
        before = path.read_bytes()
    state = client.get("/api/exports/exp_thumbnail_style/thumbnail/copy").json()
    assert state["state"] == "ready"
    assert state["subjectName"] == ""
    assert len(state["suggestions"]) == 3
    assert path.read_bytes() == before


def test_accumulated_copy_ensures_subject_in_main_line_and_keeps_recommended():
    payload = {
        "publicationTitle": "イヴ・クラインの人物紹介",
        "segments": [{"segmentId": "seg", "text": "イヴ・クラインは絵の勉強より柔道を選んだ。金屏風との接点もあります。"}],
    }
    calls = 0

    def make_item(copy_id: str, heading: str, upper: str, lower: str) -> dict:
        return {
            "id": copy_id,
            "heading": heading,
            "upper": upper,
            "lower": lower,
            "reason": "字幕に基づく",
            "evidence": [{"segmentId": "seg", "quote": "絵の勉強より柔道"}],
        }

    def generate(current_payload, images):
        nonlocal calls
        calls += 1
        if calls == 1:
            return ThumbnailCopyResult.model_validate({
                "subjectName": "イヴ・クライン",
                "recommendedId": "copy_1",
                "suggestions": [
                    make_item("copy_1", "記録99回", "イヴ・クライン", "柔道を選んだ"),
                    make_item("copy_2", "意外な経歴", "絵の勉強より", "柔道を選んだ"),
                    make_item("copy_3", "日本との縁", "金屏風との", "意外な接点"),
                ],
            })
        if calls == 2:
            return ThumbnailCopyResult.model_validate({
                "subjectName": "イヴ・クライン",
                "recommendedId": "copy_3",
                "suggestions": [
                    make_item("copy_1", "記録88回", "イヴ・クライン", "柔道を選んだ"),
                    make_item("copy_2", "画家の選択", "選んだ道は", "まさかの柔道"),
                    make_item("copy_3", "最有力案", "金屏風と柔道", "意外な共通点"),
                ],
            })
        return ThumbnailCopyResult.model_validate({
            "subjectName": "イヴ・クライン",
            "recommendedId": "copy_2",
            "suggestions": [
                make_item("copy_1", "天才芸術家", "イヴ・クライン", "柔道を選んだ理由"),
                make_item("copy_2", "記録77回", "絵の勉強より", "柔道を選んだ"),
                make_item("copy_3", "最有力案", "金屏風と柔道", "意外な共通点"),
            ],
        })

    attempts = []
    result = generate_validated_copy(SimpleNamespace(generate=generate), payload, attempts=attempts)
    assert len(attempts) == 5
    assert result["subjectName"] == "イヴ・クライン"
    assert len(result["suggestions"]) == 3
    assert any("イヴ・クライン" in s["upper"] or "イヴ・クライン" in s["lower"] for s in result["suggestions"])
    recommended = next(s for s in result["suggestions"] if s["id"] == result["recommendedId"])
    assert recommended["heading"] == "最有力案"


def test_accumulated_copy_rejects_subject_without_any_subject_suggestion():
    payload = {
        "publicationTitle": "イヴ・クラインの人物紹介",
        "segments": [{"segmentId": "seg", "text": "イヴ・クラインは絵の勉強より柔道を選んだ。"}],
    }

    def generate(current_payload, images):
        return ThumbnailCopyResult.model_validate({
            "subjectName": "イヴ・クライン",
            "recommendedId": "copy_2",
            "suggestions": [
                {
                    "id": "copy_1",
                    "heading": "記録99回",
                    "upper": "イヴ・クライン",
                    "lower": "柔道を選んだ",
                    "reason": "数値不正",
                    "evidence": [{"segmentId": "seg", "quote": "絵の勉強より柔道"}],
                },
                {
                    "id": "copy_2",
                    "heading": "意外な経歴",
                    "upper": "絵の勉強より",
                    "lower": "柔道を選んだ",
                    "reason": "人物名なし",
                    "evidence": [{"segmentId": "seg", "quote": "絵の勉強より柔道"}],
                },
                {
                    "id": "copy_3",
                    "heading": "画家の選択",
                    "upper": "選んだ道は",
                    "lower": "柔道だった",
                    "reason": "人物名なし",
                    "evidence": [{"segmentId": "seg", "quote": "絵の勉強より柔道"}],
                },
            ],
        })

    attempts = []
    with pytest.raises(ValueError, match="4回作り直し"):
        generate_validated_copy(SimpleNamespace(generate=generate), payload, attempts=attempts)


def test_force_regeneration_passes_previous_suggestions_without_changing_input_hash(client):  # noqa: F811
    case = seed(client)
    endpoint = "/api/exports/exp_thumbnail_style/thumbnail/copy"
    calls = []

    def generate(payload, images):
        calls.append(payload)
        result = generated(payload)
        if len(calls) == 1:
            for label, item in zip(("甲", "乙", "丙"), result.suggestions, strict=True):
                item.heading = f"初回見出し{label}"
                item.upper = f"初回上行{label}"
                item.lower = f"初回下行{label}"
        elif len(calls) == 2:
            result.suggestions[0].heading = "存在しない999円"
        else:
            for label, item in zip(("甲", "乙", "丙"), result.suggestions, strict=True):
                item.heading = f"再生成見出し{label}"
                item.upper = f"再生成上行{label}"
                item.lower = f"再生成下行{label}"
        return result

    assert client.post(endpoint).status_code == 202
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    assert "previousSuggestions" not in calls[0]
    with case.factory() as db:
        path = copy_state_path(case.storage, db.get(ExportItem, "exp_thumbnail_style"))
    first_state = read_copy_state(path)
    expected_previous = [
        {"heading": item["heading"], "upper": item["upper"], "lower": item["lower"]}
        for item in first_state["suggestions"]
    ]

    assert client.post(endpoint + "?force=true").status_code == 202
    run_thumbnail_copy_generation(
        *case.queued[-1], session_factory=case.factory, paths=case.storage, generator=SimpleNamespace(generate=generate)
    )
    assert len(calls) == 3
    assert calls[1]["previousSuggestions"] == expected_previous
    assert calls[2]["previousSuggestions"] == expected_previous
    assert "correction" in calls[2]
    second_state = read_copy_state(path)
    assert second_state["state"] == "ready"
    assert second_state["inputHash"] == first_state["inputHash"]
    assert "previousSuggestions" not in second_state["payload"]
    assert second_state["previousSuggestions"] == expected_previous
