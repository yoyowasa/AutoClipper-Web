import math
from collections.abc import Callable
from datetime import timedelta
from typing import Protocol

from redis import Redis
from rq import Queue, Retry
from rq.exceptions import DuplicateJobError
from rq.job import JobStatus

from app.config import get_settings
from app.jobs.timeouts import (
    job_media_timeout, thumbnail_candidates_timeout, automatic_thumbnail_copy_timeout, final_output_inspection_timeout,
)
from app.jobs.runner import (
    run_autoclipper_job,
    run_subtitle_review_preview,
    run_subtitle_review_hook_scene_update,
    run_subtitle_review_render,
)
from app.jobs.clip_plan_runner import (
    run_clip_plan_boundary_update,
    run_clip_plan_hook_scene_update,
    run_clip_plan_reselection,
)
from app.jobs.title_hook_suggestions import run_title_hook_suggestion_generation
from app.jobs.thumbnail_regeneration import run_export_thumbnail_regeneration
from app.jobs.thumbnail_copy import run_thumbnail_copy_generation

JobEnqueue = Callable[[str], None]
TerminalRetryAllowed = Callable[[], bool]
RetryJobEnqueue = Callable[[str, TerminalRetryAllowed], None]
ClipPlanReselectionEnqueue = Callable[[str], None]


class ClipPlanBoundaryUpdateEnqueue(Protocol):
    def __call__(self, job_id: str, clip_id: str, start: float, end: float, *, clip_type: str | None = None) -> None: ...


ClipPlanHookSceneUpdateEnqueue = Callable[
    [str, str, float | None, float | None],
    None,
]
SubtitleReviewHookSceneUpdateEnqueue = Callable[
    [str, str, float | None, float | None],
    None,
]
SubtitleReviewPreviewEnqueue = Callable[[str, str, str], None]
TitleHookSuggestionsEnqueue = Callable[[str, str, str], None]
RenderEnqueue = Callable[[str, int], None]
ThumbnailRegenerationEnqueue = Callable[[str, int], None]
ACTIVE_RETRY_RQ_STATUSES = {
    JobStatus.CREATED,
    JobStatus.QUEUED,
    JobStatus.STARTED,
    JobStatus.DEFERRED,
    JobStatus.SCHEDULED,
}
MAX_RETRY_RQ_ATTEMPTS = 1000


def get_redis_connection() -> Redis:
    return Redis.from_url(get_settings().redis_url)


def get_queue() -> Queue:
    settings = get_settings()
    return Queue(settings.rq_queue_name, connection=get_redis_connection())


def enqueue_autoclipper_job(job_id: str) -> None:
    queue = get_queue()
    queue.enqueue(run_autoclipper_job, job_id, job_timeout=job_media_timeout(job_id) + final_output_inspection_timeout(job_id))


def enqueue_autoclipper_retry_job(
    job_id: str,
    terminal_retry_allowed: TerminalRetryAllowed,
) -> None:
    queue = get_queue()
    base_rq_job_id = f"autoclipper_retry_{job_id}"
    terminal_attempt_found = False
    for attempt in range(MAX_RETRY_RQ_ATTEMPTS):
        rq_job_id = base_rq_job_id if attempt == 0 else f"{base_rq_job_id}_{attempt}"
        existing = queue.fetch_job(rq_job_id)
        if existing is not None:
            if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
                return
            terminal_attempt_found = True
            continue
        if terminal_attempt_found and not terminal_retry_allowed():
            return
        try:
            queue.enqueue(
                run_autoclipper_job,
                job_id,
                job_timeout=job_media_timeout(job_id) + final_output_inspection_timeout(job_id),
                job_id=rq_job_id,
                unique=True,
            )
            return
        except DuplicateJobError:
            existing = queue.fetch_job(rq_job_id)
            if existing is None:
                raise
            if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
                return
            terminal_attempt_found = True
    raise RuntimeError("retry RQ attempt limit exceeded")


def subtitle_review_render_rq_job_id(
    job_id: str,
    render_revision: int,
    attempt: int = 0,
) -> str:
    base_rq_job_id = f"subtitle_review_render-{job_id}-r{render_revision}"
    return base_rq_job_id if attempt == 0 else f"{base_rq_job_id}-a{attempt}"


def enqueue_subtitle_review_render(job_id: str, render_revision: int) -> None:
    queue = get_queue()
    for attempt in range(MAX_RETRY_RQ_ATTEMPTS):
        rq_job_id = subtitle_review_render_rq_job_id(
            job_id,
            render_revision,
            attempt,
        )
        existing = queue.fetch_job(rq_job_id)
        if existing is not None:
            if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
                return
            continue
        try:
            queue.enqueue(
                run_subtitle_review_render,
                job_id,
                render_revision=render_revision,
                job_timeout=job_media_timeout(job_id) + automatic_thumbnail_copy_timeout(job_id) + final_output_inspection_timeout(job_id),
                job_id=rq_job_id,
                retry=Retry(max=2),
                unique=True,
            )
            return
        except DuplicateJobError:
            concurrent = queue.fetch_job(rq_job_id)
            if concurrent is None:
                raise
            if concurrent.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
                return
    raise RuntimeError("subtitle render RQ attempt limit exceeded")


def schedule_final_inspection_render_retry(job_id: str, render_revision: int, failure_stamp: str) -> None:
    get_queue().enqueue_in(
        timedelta(seconds=60),
        run_subtitle_review_render,
        job_id,
        render_revision=render_revision,
        final_inspection_retry_stamp=failure_stamp,
        job_timeout=job_media_timeout(job_id) + automatic_thumbnail_copy_timeout(job_id) + final_output_inspection_timeout(job_id),
    )


def subtitle_review_preview_rq_job_id(
    job_id: str,
    clip_id: str,
    spec_hash: str,
) -> str:
    return f"subtitle_review_preview-{job_id}-{clip_id}-{spec_hash}"


def _remove_superseded_queued_subtitle_review_previews(
    queue: Queue,
    *,
    job_id: str,
    clip_id: str,
    keep_rq_job_id: str,
) -> None:
    """Keep only the newest queued preview for one review clip.

    A subtitle edit produces a new content-addressed job ID. Without removing
    the older queued IDs, rapid split/merge operations render every obsolete
    intermediate document before the latest one.
    """
    rq_job_base = keep_rq_job_id.rsplit("-", 1)[0]
    for queued_job_id in queue.get_job_ids():
        if (
            queued_job_id == keep_rq_job_id
            or queued_job_id.rsplit("-", 1)[0] != rq_job_base
        ):
            continue
        stale_job = queue.fetch_job(queued_job_id)
        if stale_job is None:
            continue
        if stale_job.get_status(refresh=True) != JobStatus.QUEUED:
            continue
        # Remove from the Redis queue first. If a worker claimed the job in the
        # meantime, lrem returns 0 and we must leave the running job record alone.
        if queue.remove(queued_job_id):
            stale_job.delete(remove_from_queue=False)


def enqueue_subtitle_review_preview(
    job_id: str,
    clip_id: str,
    spec_hash: str,
) -> None:
    queue = get_queue()
    rq_job_id = subtitle_review_preview_rq_job_id(job_id, clip_id, spec_hash)
    from app.jobs.subtitle_review import load_subtitle_review, subtitle_review_output_path
    from app.storage.paths import get_storage_paths

    # Live-only work must not absorb an apply for the same immutable spec while
    # it is running. Keep separate IDs; both retain the old RQ entry point.
    try:
        document = load_subtitle_review(subtitle_review_output_path(get_storage_paths().job_outputs(job_id)))
        clip = next((item for item in document.clips if item.id == clip_id), None)
        if clip is not None and clip.preview_deferred:
            rq_job_id = "live_" + rq_job_id
    except (OSError, ValueError):
        pass
    _remove_superseded_queued_subtitle_review_previews(
        queue,
        job_id=job_id,
        clip_id=clip_id,
        keep_rq_job_id=rq_job_id,
    )
    existing = queue.fetch_job(rq_job_id)
    if existing is not None:
        if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
            return
        # A content-addressed artifact may have been removed after a completed or
        # failed RQ job. Retrying the same immutable spec must reuse the same ID.
        existing.delete()
    try:
        queue.enqueue(
            run_subtitle_review_preview,
            job_id,
            clip_id,
            spec_hash,
            job_timeout=job_media_timeout(job_id, clip_id=clip_id),
            job_id=rq_job_id,
            unique=True,
        )
    except DuplicateJobError:
        concurrent = queue.fetch_job(rq_job_id)
        if (
            concurrent is not None
            and concurrent.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES
        ):
            return
        raise


def title_hook_suggestions_rq_job_id(
    job_id: str,
    clip_id: str,
    input_hash: str,
) -> str:
    return f"ai_title_hook-{job_id}-{clip_id}-{input_hash}"


def enqueue_title_hook_suggestions(
    job_id: str,
    clip_id: str,
    input_hash: str,
) -> None:
    queue = get_queue()
    rq_job_id = title_hook_suggestions_rq_job_id(job_id, clip_id, input_hash)
    existing = queue.fetch_job(rq_job_id)
    if existing is not None:
        if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
            return
        existing.delete()
    try:
        queue.enqueue(
            run_title_hook_suggestion_generation,
            job_id,
            clip_id,
            input_hash,
            job_timeout=900,
            job_id=rq_job_id,
            unique=True,
        )
    except DuplicateJobError:
        concurrent = queue.fetch_job(rq_job_id)
        if (
            concurrent is not None
            and concurrent.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES
        ):
            return
        raise


def enqueue_export_thumbnail_regeneration(export_id: str, revision: int) -> None:
    queue = get_queue()
    rq_job_id = f"thumbnail-regeneration-{export_id}-r{revision}"
    existing = queue.fetch_job(rq_job_id)
    if existing is not None:
        if existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
            return
        existing.delete()
    try:
        queue.enqueue(
            run_export_thumbnail_regeneration,
            export_id,
            revision,
            job_timeout=900,
            job_id=rq_job_id,
            unique=True,
        )
    except DuplicateJobError:
        concurrent = queue.fetch_job(rq_job_id)
        if (
            concurrent is not None
            and concurrent.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES
        ):
            return
        raise


def enqueue_clip_plan_reselection(job_id: str) -> None:
    queue = get_queue()
    queue.enqueue(run_clip_plan_reselection, job_id, job_timeout=job_media_timeout(job_id, selection=True))


def enqueue_clip_plan_boundary_update(
    job_id: str,
    clip_id: str,
    start: float,
    end: float,
    *,
    clip_type: str | None = None,
) -> None:
    queue = get_queue()
    queue.enqueue(
        run_clip_plan_boundary_update,
        job_id,
        clip_id,
        start,
        end,
        **({"clip_type": clip_type} if clip_type is not None else {}),
        job_timeout=job_media_timeout(job_id, proposed_duration=end - start),
    )


def enqueue_clip_plan_hook_scene_update(
    job_id: str,
    clip_id: str,
    start: float | None,
    end: float | None,
) -> None:
    queue = get_queue()
    queue.enqueue(
        run_clip_plan_hook_scene_update,
        job_id,
        clip_id,
        start,
        end,
        job_timeout=job_media_timeout(job_id, clip_id=clip_id),
    )


def enqueue_subtitle_review_hook_scene_update(
    job_id: str,
    clip_id: str,
    start: float | None,
    end: float | None,
) -> None:
    queue = get_queue()
    queue.enqueue(
        run_subtitle_review_hook_scene_update,
        job_id,
        clip_id,
        start,
        end,
        job_timeout=job_media_timeout(job_id, clip_id=clip_id),
    )


def get_enqueue_job() -> JobEnqueue:
    return enqueue_autoclipper_job


def get_enqueue_retry_job() -> RetryJobEnqueue:
    return enqueue_autoclipper_retry_job


def get_enqueue_clip_plan_reselection() -> ClipPlanReselectionEnqueue:
    return enqueue_clip_plan_reselection


def get_enqueue_clip_plan_boundary_update() -> ClipPlanBoundaryUpdateEnqueue:
    return enqueue_clip_plan_boundary_update


def get_enqueue_clip_plan_hook_scene_update() -> ClipPlanHookSceneUpdateEnqueue:
    return enqueue_clip_plan_hook_scene_update


def get_enqueue_subtitle_review_hook_scene_update() -> SubtitleReviewHookSceneUpdateEnqueue:
    return enqueue_subtitle_review_hook_scene_update


def get_enqueue_subtitle_review_preview() -> SubtitleReviewPreviewEnqueue:
    return enqueue_subtitle_review_preview


def get_enqueue_title_hook_suggestions() -> TitleHookSuggestionsEnqueue:
    return enqueue_title_hook_suggestions


def get_enqueue_render_job() -> RenderEnqueue:
    return enqueue_subtitle_review_render


def get_enqueue_thumbnail_regeneration() -> ThumbnailRegenerationEnqueue:
    return enqueue_export_thumbnail_regeneration


def thumbnail_copy_generation_timeout() -> int:
    """Every bounded thumbnail-copy attempt may wait for one Codex response."""
    from app.scoring.codex_title_hook_suggestions import DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS
    from app.scoring.thumbnail_copy import THUMBNAIL_COPY_MAX_ATTEMPTS
    return max(360, math.ceil(THUMBNAIL_COPY_MAX_ATTEMPTS * DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS) + 60)


def thumbnail_copy_retry_allowance() -> int:
    """Extra wait for thumbnail-copy attempts beyond the original two in confirmed-clip decisions."""
    from app.scoring.codex_title_hook_suggestions import DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS
    from app.scoring.thumbnail_copy import THUMBNAIL_COPY_MAX_ATTEMPTS
    return math.ceil(max(0, THUMBNAIL_COPY_MAX_ATTEMPTS - 2) * DEFAULT_CODEX_RESPONSE_TIMEOUT_SECONDS)


def enqueue_thumbnail_copy(export_id: str, request_id: str) -> None:
    get_queue().enqueue(
        run_thumbnail_copy_generation, export_id, request_id,
        job_timeout=thumbnail_copy_generation_timeout(), job_id=f"thumbnail-copy-{request_id}",
    )


def get_enqueue_thumbnail_copy() -> Callable[[str, str], None]:
    return enqueue_thumbnail_copy


def enqueue_thumbnail_preview(export_id: str, request_id: str) -> None:
    from app.jobs.thumbnail_preview import run_thumbnail_preview_prepare
    get_queue().enqueue(run_thumbnail_preview_prepare, export_id, request_id, job_timeout=60, job_id=f"thumbnail-preview-{request_id}")


def get_enqueue_thumbnail_preview() -> Callable[[str, str], None]:
    return enqueue_thumbnail_preview


def enqueue_thumbnail_candidates(export_id: str, request_id: str) -> None:
    from app.jobs.thumbnail_candidates import run_thumbnail_candidate_extraction
    get_queue().enqueue(run_thumbnail_candidate_extraction, export_id, request_id,
                        job_timeout=thumbnail_candidates_timeout(export_id), job_id=f"thumbnail-candidates-{request_id}")


def get_enqueue_thumbnail_candidates() -> Callable[[str, str], None]:
    return enqueue_thumbnail_candidates


def enqueue_confirmed_clip_decisions(job_id: str, clip_id: str, revision: str, *, framing_only: bool = False) -> None:
    from app.jobs.confirmed_clip_decisions import run_confirmed_clip_decisions
    queue = get_queue()
    rq_id = f"confirmed-clip-{job_id}-{revision}"
    existing = queue.fetch_job(rq_id)
    if existing is not None and existing.get_status(refresh=True) in ACTIVE_RETRY_RQ_STATUSES:
        return
    try:
        queue.enqueue(run_confirmed_clip_decisions, job_id, clip_id, revision,
                      job_timeout=job_media_timeout(job_id, clip_id=clip_id) + 1800 + thumbnail_copy_retry_allowance(),
                      job_id=rq_id, unique=True,
                      **({"framing_only": True} if framing_only else {}))
    except DuplicateJobError:
        return


def get_enqueue_confirmed_clip_decisions() -> SubtitleReviewPreviewEnqueue:
    return enqueue_confirmed_clip_decisions
