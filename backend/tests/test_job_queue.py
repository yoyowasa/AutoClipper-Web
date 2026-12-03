import re
from typing import Any

import pytest
from rq.exceptions import DuplicateJobError
from rq.job import JobStatus

from app.jobs import queue as queue_module


class FakeJob:
    def __init__(self, status: JobStatus) -> None:
        self.status = status
        self.deleted = False

    def get_status(self, *, refresh: bool = True) -> JobStatus:
        assert refresh is True
        return self.status

    def delete(self, *, remove_from_queue: bool = False) -> None:
        self.deleted = True


class FakeQueue:
    def __init__(self) -> None:
        self.jobs: dict[str, FakeJob] = {}
        self.calls: list[tuple[Any, tuple[Any, ...], dict[str, Any]]] = []
        self.duplicate_on_next_enqueue = False

    def fetch_job(self, job_id: str) -> FakeJob | None:
        return self.jobs.get(job_id)

    def get_job_ids(self) -> list[str]:
        return [
            job_id
            for job_id, job in self.jobs.items()
            if job.status == JobStatus.QUEUED and not job.deleted
        ]

    def remove(self, job_id: str) -> int:
        job = self.jobs.get(job_id)
        if job is None or job.status != JobStatus.QUEUED or job.deleted:
            return 0
        return 1

    def enqueue(self, function: Any, *args: Any, **kwargs: Any) -> None:
        self.calls.append((function, args, kwargs))
        job_id = str(kwargs["job_id"])
        if self.duplicate_on_next_enqueue:
            self.duplicate_on_next_enqueue = False
            self.jobs[job_id] = FakeJob(JobStatus.QUEUED)
            raise DuplicateJobError()
        self.jobs[job_id] = FakeJob(JobStatus.QUEUED)


@pytest.mark.parametrize("framing_only", [False, True])
def test_confirmed_decisions_reuses_queue_for_explicit_framing_reset(monkeypatch, framing_only):
    from app.jobs.confirmed_clip_decisions import run_confirmed_clip_decisions
    queue = FakeQueue()
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)
    monkeypatch.setattr(queue_module, "job_media_timeout", lambda *a, **kw: 3600)
    queue_module.enqueue_confirmed_clip_decisions("job", "clip", "revision", framing_only=framing_only)
    queue_module.enqueue_confirmed_clip_decisions("job", "clip", "revision", framing_only=framing_only)
    assert len(queue.calls) == 1
    function, args, kwargs = queue.calls[0]
    assert function is run_confirmed_clip_decisions and args == ("job", "clip", "revision")
    assert kwargs["job_timeout"] == 5400 + queue_module.thumbnail_copy_retry_allowance() and kwargs["unique"] is True
    assert kwargs.get("framing_only", False) is framing_only


def test_retry_enqueue_uses_unique_rq_job_id(monkeypatch: pytest.MonkeyPatch) -> None:
    queue = FakeQueue()
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_autoclipper_retry_job("job_retry", lambda: False)

    assert len(queue.calls) == 1
    function, args, kwargs = queue.calls[0]
    assert function is queue_module.run_autoclipper_job
    assert args == ("job_retry",)
    assert kwargs["job_id"] == "autoclipper_retry_job_retry"
    assert kwargs["unique"] is True
    assert kwargs["job_timeout"] == 3600


def test_retry_enqueue_keeps_active_rq_job(monkeypatch: pytest.MonkeyPatch) -> None:
    queue = FakeQueue()
    queue.jobs["autoclipper_retry_job_retry"] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_autoclipper_retry_job("job_retry", lambda: False)

    assert queue.calls == []


@pytest.mark.parametrize(
    "terminal_status",
    [JobStatus.FINISHED, JobStatus.FAILED, JobStatus.STOPPED, JobStatus.CANCELED],
)
def test_retry_enqueue_uses_next_attempt_after_terminal_rq_job(
    monkeypatch: pytest.MonkeyPatch,
    terminal_status: JobStatus,
) -> None:
    queue = FakeQueue()
    queue.jobs["autoclipper_retry_job_retry"] = FakeJob(terminal_status)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_autoclipper_retry_job("job_retry", lambda: True)

    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == "autoclipper_retry_job_retry_1"


def test_retry_enqueue_resolves_concurrent_duplicate_as_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    queue.duplicate_on_next_enqueue = True
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_autoclipper_retry_job("job_retry", lambda: False)

    assert len(queue.calls) == 1
    assert queue.fetch_job("autoclipper_retry_job_retry") is not None


def test_retry_enqueue_does_not_replace_terminal_job_when_db_disallows_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    queue.jobs["autoclipper_retry_job_retry"] = FakeJob(JobStatus.FINISHED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_autoclipper_retry_job("job_retry", lambda: False)

    assert queue.calls == []


def test_subtitle_render_enqueue_uses_revision_scoped_unique_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 3)

    assert len(queue.calls) == 1
    function, args, kwargs = queue.calls[0]
    assert function is queue_module.run_subtitle_review_render
    assert args == ("job_render",)
    assert kwargs["render_revision"] == 3
    assert kwargs["job_id"] == "subtitle_review_render-job_render-r3"
    assert kwargs["retry"].max == 2
    assert kwargs["retry"].intervals == [0]
    assert re.fullmatch(r"[A-Za-z0-9_-]+", kwargs["job_id"])
    assert kwargs["unique"] is True
    assert kwargs["job_timeout"] == 3600


def test_subtitle_render_enqueue_keeps_active_same_revision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    rq_job_id = queue_module.subtitle_review_render_rq_job_id("job_render", 2)
    queue.jobs[rq_job_id] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 2)

    assert queue.calls == []


def test_subtitle_render_enqueue_allows_next_revision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    previous_rq_job_id = queue_module.subtitle_review_render_rq_job_id(
        "job_render",
        2,
    )
    queue.jobs[previous_rq_job_id] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 3)

    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == "subtitle_review_render-job_render-r3"


def test_subtitle_render_enqueue_uses_next_id_after_terminal_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    rq_job_id = queue_module.subtitle_review_render_rq_job_id("job_render", 2)
    old_job = FakeJob(JobStatus.FAILED)
    queue.jobs[rq_job_id] = old_job
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 2)

    assert old_job.deleted is False
    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == f"{rq_job_id}-a1"


def test_subtitle_render_enqueue_skips_terminal_attempt_chain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    base_id = queue_module.subtitle_review_render_rq_job_id("job_render", 4)
    queue.jobs[base_id] = FakeJob(JobStatus.FAILED)
    queue.jobs[f"{base_id}-a1"] = FakeJob(JobStatus.FINISHED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 4)

    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == f"{base_id}-a2"


def test_subtitle_render_enqueue_dedupes_active_retry_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    base_id = queue_module.subtitle_review_render_rq_job_id("job_render", 4)
    queue.jobs[base_id] = FakeJob(JobStatus.FAILED)
    queue.jobs[f"{base_id}-a1"] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 4)

    assert queue.calls == []


def test_subtitle_render_enqueue_resolves_concurrent_duplicate_as_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    queue.duplicate_on_next_enqueue = True
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_render("job_render", 2)

    assert len(queue.calls) == 1
    rq_job_id = queue_module.subtitle_review_render_rq_job_id("job_render", 2)
    assert queue.fetch_job(rq_job_id) is not None


def test_subtitle_preview_enqueue_uses_content_addressed_unique_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)
    spec_hash = "a" * 64

    queue_module.enqueue_subtitle_review_preview(
        "job_preview",
        "candidate_short_1",
        spec_hash,
    )

    assert len(queue.calls) == 1
    function, args, kwargs = queue.calls[0]
    assert function is queue_module.run_subtitle_review_preview
    assert args == ("job_preview", "candidate_short_1", spec_hash)
    assert kwargs["job_id"] == (
        "subtitle_review_preview-job_preview-candidate_short_1-" + spec_hash
    )
    assert re.fullmatch(r"[A-Za-z0-9_-]+", kwargs["job_id"])
    assert kwargs["unique"] is True
    assert kwargs["job_timeout"] == 3600


def test_subtitle_preview_enqueue_keeps_active_same_spec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    spec_hash = "b" * 64
    rq_job_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1",
        spec_hash,
    )
    queue.jobs[rq_job_id] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_preview(
        "job_preview",
        "candidate_short_1",
        spec_hash,
    )

    assert queue.calls == []


def test_subtitle_preview_enqueue_removes_older_queued_specs_for_same_clip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    old_same_clip_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1",
        "a" * 64,
    )
    other_clip_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_2",
        "b" * 64,
    )
    prefix_collision_clip_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1-extra",
        "e" * 64,
    )
    started_same_clip_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1",
        "c" * 64,
    )
    old_same_clip = FakeJob(JobStatus.QUEUED)
    other_clip = FakeJob(JobStatus.QUEUED)
    prefix_collision_clip = FakeJob(JobStatus.QUEUED)
    started_same_clip = FakeJob(JobStatus.STARTED)
    queue.jobs[old_same_clip_id] = old_same_clip
    queue.jobs[other_clip_id] = other_clip
    queue.jobs[prefix_collision_clip_id] = prefix_collision_clip
    queue.jobs[started_same_clip_id] = started_same_clip
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    newest_hash = "d" * 64
    queue_module.enqueue_subtitle_review_preview(
        "job_preview",
        "candidate_short_1",
        newest_hash,
    )

    assert old_same_clip.deleted is True
    assert other_clip.deleted is False
    assert prefix_collision_clip.deleted is False
    assert started_same_clip.deleted is False
    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1",
        newest_hash,
    )


def test_subtitle_preview_enqueue_reuses_id_after_terminal_job(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    spec_hash = "c" * 64
    rq_job_id = queue_module.subtitle_review_preview_rq_job_id(
        "job_preview",
        "candidate_short_1",
        spec_hash,
    )
    old_job = FakeJob(JobStatus.FAILED)
    queue.jobs[rq_job_id] = old_job
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_subtitle_review_preview(
        "job_preview",
        "candidate_short_1",
        spec_hash,
    )

    assert old_job.deleted is True
    assert len(queue.calls) == 1
    assert queue.calls[0][2]["job_id"] == rq_job_id


def test_title_hook_enqueue_uses_content_addressed_unique_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)
    input_hash = "d" * 64

    queue_module.enqueue_title_hook_suggestions(
        "job_title_hook",
        "short_1",
        input_hash,
    )

    assert len(queue.calls) == 1
    function, args, kwargs = queue.calls[0]
    assert function is queue_module.run_title_hook_suggestion_generation
    assert args == ("job_title_hook", "short_1", input_hash)
    assert kwargs["job_id"] == (
        "ai_title_hook-job_title_hook-short_1-" + input_hash
    )
    assert re.fullmatch(r"[A-Za-z0-9_-]+", kwargs["job_id"])
    assert kwargs["unique"] is True
    assert kwargs["job_timeout"] == 900


def test_title_hook_enqueue_reuses_id_after_terminal_job(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    input_hash = "e" * 64
    rq_job_id = queue_module.title_hook_suggestions_rq_job_id(
        "job_title_hook",
        "short_1",
        input_hash,
    )
    old_job = FakeJob(JobStatus.FINISHED)
    queue.jobs[rq_job_id] = old_job
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_title_hook_suggestions(
        "job_title_hook",
        "short_1",
        input_hash,
    )

    assert old_job.deleted is True
    assert len(queue.calls) == 1


def test_title_hook_enqueue_keeps_active_same_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queue = FakeQueue()
    input_hash = "f" * 64
    rq_job_id = queue_module.title_hook_suggestions_rq_job_id(
        "job_title_hook",
        "short_1",
        input_hash,
    )
    queue.jobs[rq_job_id] = FakeJob(JobStatus.STARTED)
    monkeypatch.setattr(queue_module, "get_queue", lambda: queue)

    queue_module.enqueue_title_hook_suggestions(
        "job_title_hook",
        "short_1",
        input_hash,
    )

    assert queue.calls == []


def test_thumbnail_copy_timeouts_cover_every_attempt():
    from app.jobs import queue as queue_module
    from app.scoring.codex_title_hook_suggestions import DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS
    from app.scoring.thumbnail_copy import THUMBNAIL_COPY_MAX_ATTEMPTS

    assert queue_module.thumbnail_copy_generation_timeout() >= THUMBNAIL_COPY_MAX_ATTEMPTS * DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS
    assert queue_module.thumbnail_copy_retry_allowance() == (THUMBNAIL_COPY_MAX_ATTEMPTS - 2) * DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS
