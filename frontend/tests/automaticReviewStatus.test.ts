import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AutomaticReviewStatus } from "../components/subtitleReview/AutomaticReviewStatus";
import { SubtitleReviewScreen } from "../components/subtitleReview/SubtitleReviewScreen";
import { ReviewRenderControls } from "../components/subtitleReview/ReviewActions";
import { automaticReviewStopReasons, loadReviewWithRenderStatus, reviewNeedsPolling } from "../lib/subtitleReview/automaticStatus";
import { startReviewPoll } from "../lib/subtitleReview/hooks/useReviewDocumentEffects";
import { loadStoredSuggestion } from "../lib/subtitleReview/hooks/useTitleHookSuggestionEffects";
import type { SubtitleReviewClip, SubtitleReviewDocument } from "../lib/types";
import type { SubtitleReviewContext, SubtitleReviewViewContext } from "../lib/subtitleReview/hooks/context";

Object.assign(globalThis, { React });
const normal = { id: "cand_normal_001", type: "normal", start: 100, end: 200, confirmed: true,
  segmentIds: ["seg_001"], automaticDecisionState: "ready", previewState: "ready" } as SubtitleReviewClip;
const short = { ...normal, id: "cand_short_002", type: "short", start: 300, end: 350,
  segmentIds: [], automaticDecisionState: "generating", previewState: "queued" } as SubtitleReviewClip;
const review = { jobId: "job-test", subtitleOnlyAuto: true, state: "awaiting_review", totalClipCount: 2,
  confirmedClipCount: 2, clips: [normal, short], segments: [{ id: "seg_001", start: 110, end: 115 }] } as SubtitleReviewDocument;
const settled = {
  ...review,
  clips: (["ready", "failed", "idle"] as const).map((automaticDecisionState, index) => ({
    ...normal,
    id: `settled-${index}`,
    automaticDecisionState,
    livePreviewVideoUrl: "/preview.mp4"
  })),
  confirmedClipCount: 3,
  totalClipCount: 3
};
assert.equal(reviewNeedsPolling(settled), false, "confirmed clips with settled work do not poll");
assert.equal(reviewNeedsPolling({ ...settled, pendingSubtitleClipIds: [normal.id] }), true);
const awaitingRender = { ...settled, clips: settled.clips.map(clip => ({ ...clip, automaticDecisionState: "ready" as const })) };
assert.equal(reviewNeedsPolling(awaitingRender), true, "all confirmed and settled without stop reasons waits for the render to start");
assert.equal(reviewNeedsPolling({ ...awaitingRender, automaticStopReasons: ["書き出し前の検証で停止"] }), false,
  "a stopped review does not keep polling");
assert.equal(reviewNeedsPolling({ ...awaitingRender, state: "completed" }), false);
assert.equal(reviewNeedsPolling({ ...awaitingRender, confirmedClipCount: 2 }), false,
  "an unconfirmed clip during review does not poll by itself");
for (const automaticDecisionState of ["queued", "generating"] as const) {
  assert.equal(reviewNeedsPolling({ ...settled, clips: [{ ...settled.clips[0], automaticDecisionState }] }), true);
}
for (const previewState of ["queued", "rendering"] as const) {
  assert.equal(reviewNeedsPolling({ ...settled, clips: [{ ...settled.clips[0], previewState }] }), true);
}
for (const state of ["render_queued", "rendering"] as const) {
  assert.equal(reviewNeedsPolling({ ...settled, state }), true, "document rendering alone keeps polling");
}
assert.equal(reviewNeedsPolling({ ...settled, clips: [{ ...settled.clips[0], livePreviewVideoUrl: null }] }), true);
assert.equal(reviewNeedsPolling({
  ...settled,
  clips: [{ ...settled.clips[0], livePreviewVideoUrl: null, previewState: "failed" }]
}), false, "failed previews without playback URLs do not poll");
const model = (value: SubtitleReviewDocument) => ({ review: value, jobId: value.jobId, selectedClip: normal }) as SubtitleReviewContext;
const render = (value: SubtitleReviewDocument, error?: string) => renderToStaticMarkup(React.createElement(AutomaticReviewStatus, {
  review: value, error, selectedClip: normal
}));

for (const state of ["awaiting_review", "render_queued", "rendering"] as const) {
  const value = { ...review, state };
  const html = renderToStaticMarkup(React.createElement(SubtitleReviewScreen, { model: model(value) }));
  assert.match(html, /書き出し準備中（完成したら表示します）/);
  assert.equal((html.match(/role="status"/g) ?? []).length, 1);
  assert.doesNotMatch(html, /字幕確定|準備完了|文言を自動決定中|正式プレビューを作成中|cand_|subtitle-review-grid/);
  assert.match(html, /詳細編集（任意）/, "optional corrections remain reachable");
  assert.ok(reviewNeedsPolling(value), "stay on this screen and poll through rendering");
}
const completed = { ...review, state: "completed" } as SubtitleReviewDocument;
assert.match(render(completed), /完成しました →/);
assert.match(render(completed), /href="\/results\/job-test"[^>]*>投稿セットへ/);
assert.equal(reviewNeedsPolling(completed), false);
assert.match(render(completed, "過去の保存エラー"), /投稿セットへ/);
assert.equal(render({ ...review, confirmedClipCount: 1 }), "", "no per-clip progress list before all subtitles are confirmed");
assert.equal(render({ ...review, subtitleOnlyAuto: false }), "");
assert.equal(renderToStaticMarkup(React.createElement(ReviewRenderControls, {
  context: { review } as SubtitleReviewViewContext
})), "", "old bottom progress list is removed");
assert.match(renderToStaticMarkup(React.createElement(ReviewRenderControls, {
  context: { review: { ...review, subtitleOnlyAuto: false }, rawDirtySegmentIds: new Set() } as SubtitleReviewViewContext
})), /プレビュー更新完了を待っています/, "manual flow retains render controls");

const failed = { ...review, clips: [normal, { ...short, automaticDecisionState: "failed",
  automaticDecisionError: `${short.id}（元動画 300.0〜350.0秒）: タイトル案の根拠を確認できませんでした。` }] } as SubtitleReviewDocument;
const errorMarkup = render(failed);
assert.match(errorMarkup, /role="alert"/);
assert.match(errorMarkup, /ショート1（元動画 5:00.0〜5:50.0）: タイトル案の根拠/);
assert.doesNotMatch(errorMarkup, /cand_|書き出し準備中|通常1/);
const gateFailed = { ...review, automaticStopReasons: [`完成動画の検証で停止: ${short.id}: 画角が表示範囲に収まりません`] };
assert.match(render(gateFailed), /ショート1（元動画 5:00.0〜5:50.0）: 画角/);
assert.doesNotMatch(render(gateFailed), /cand_|書き出し準備中/);
assert.match(render(review, "空の字幕です: seg_001"), /通常1の字幕（元動画 1:50.0〜1:55.0）/);
assert.doesNotMatch(render(review, "空の字幕です: seg_001"), /seg_001|書き出し準備中/);
const previewFailed = { ...review, clips: [normal, { ...short, automaticDecisionState: "ready", previewState: "failed",
  previewError: "映像を読み込めませんでした" }] } as SubtitleReviewDocument;
assert.match(render(previewFailed), /ショート1（元動画 5:00.0〜5:50.0）: 正式プレビューの作成に失敗/);
assert.deepEqual(automaticReviewStopReasons({ ...failed, state: "completed" }), [], "stale errors do not obscure completion");
assert.deepEqual(automaticReviewStopReasons({ ...failed, clips: [normal, { ...failed.clips[1], automaticDecisionState: "generating" }] }), [],
  "a stale error does not mark an active retry as stopped");
assert.doesNotMatch(render({ ...review, automaticStopReasons: ["cand_short_unknown で停止"] }), /cand_/);

async function verifyPolling() {
  const originalFetch = globalThis.fetch;
  const requests: string[] = [];
  let current = review;
  let jobStatus = "rendering_shorts";
  let statusFetchFails = false;
  globalThis.fetch = async input => {
    const path = new URL(String(input)).pathname;
    requests.push(path);
    if (!path.endsWith("subtitle-review") && statusFetchFails) throw new Error("Temporary network failure");
    return new Response(JSON.stringify(path.endsWith("subtitle-review") ? current : {
      status: jobStatus, error: { message: `${short.id} の動画を書き出せませんでした` }
    }), { status: 200, headers: { "Content-Type": "application/json" } });
  };
  try {
    await loadReviewWithRenderStatus(review.jobId);
    assert.deepEqual(requests.splice(0), ["/api/jobs/job-test/subtitle-review"]);
    current = { ...review, state: "rendering" };
    assert.match(render(await loadReviewWithRenderStatus(review.jobId)), /書き出し準備中/);
    assert.deepEqual(requests.splice(0), ["/api/jobs/job-test/subtitle-review", "/api/jobs/job-test"]);
    statusFetchFails = true;
    assert.equal((await loadReviewWithRenderStatus(review.jobId)).state, "rendering", "transient status errors keep the review usable");
    statusFetchFails = false;
    jobStatus = "failed";
    const stopped = render(await loadReviewWithRenderStatus(review.jobId));
    assert.match(stopped, /書き出しで停止: ショート1（元動画 5:00.0〜5:50.0）/);
    assert.doesNotMatch(stopped, /cand_|書き出し準備中/);
    current = completed;
    assert.match(render(await loadReviewWithRenderStatus(review.jobId)), /投稿セットへ/);
    current = { ...review, subtitleOnlyAuto: false, state: "rendering" };
    requests.length = 0;
    await loadReviewWithRenderStatus(review.jobId);
    assert.deepEqual(requests, ["/api/jobs/job-test/subtitle-review"], "no extra polling request in manual flow");
  } finally { globalThis.fetch = originalFetch; }
}
async function verifySingleFlight() {
  const timers = new Map<number, () => void>();
  let nextTimerId = 0;
  const originalWindow = globalThis.window;
  Object.assign(globalThis, {
    window: {
      setInterval(tick: () => void, delay: number) {
        assert.equal(delay, 1500);
        timers.set(++nextTimerId, tick);
        return nextTimerId;
      },
      clearInterval(id: number) { timers.delete(id); }
    }
  });
  const tick = () => { for (const callback of timers.values()) callback(); };
  let release!: () => void;
  let requests = 0;
  const inFlight = { current: false };
  const poll = () => {
    requests += 1;
    return new Promise<void>(resolve => { release = resolve; });
  };
  try {
    const stopFirst = startReviewPoll(inFlight, poll);
    tick();
    tick();
    assert.equal(requests, 1, "slow requests do not overlap across timer ticks");
    stopFirst();
    const stopNext = startReviewPoll(inFlight, poll, true);
    tick();
    assert.equal(requests, 1, "switching polling effects still waits for the request in flight");
    release();
    await Promise.resolve();
    tick();
    assert.equal(requests, 2, "polling resumes after the previous request settles");
    release();
    stopNext();
    tick();
    assert.equal(requests, 2, "cleanup removes the interval");
  } finally {
    Object.assign(globalThis, { window: originalWindow });
  }
}

async function verifyMissingSuggestion() {
  const originalFetch = globalThis.fetch;
  let requests = 0;
  let release!: (response: Response) => void;
  globalThis.fetch = () => {
    requests += 1;
    return new Promise<Response>(resolve => { release = resolve; });
  };
  try {
    const lookups = new Map<string, ReturnType<typeof loadStoredSuggestion>>();
    const request = loadStoredSuggestion(lookups, review.jobId, normal.id);
    assert.equal(loadStoredSuggestion(lookups, review.jobId, normal.id), request);
    assert.equal(requests, 1, "rerenders reuse the in-flight suggestion lookup");
    release(new Response(null, { status: 404 }));
    assert.equal(await request, null);
    assert.equal(await loadStoredSuggestion(lookups, review.jobId, normal.id), null);
    assert.equal(requests, 1, "a missing suggestion is not looked up again");
    const other = loadStoredSuggestion(lookups, review.jobId, short.id);
    assert.equal(requests, 2, "another clip still checks for stored suggestions");
    release(new Response(null, { status: 404 }));
    assert.equal(await other, null);
  } finally {
    globalThis.fetch = originalFetch;
  }
}

void verifyPolling().then(verifySingleFlight).then(verifyMissingSuggestion).then(() =>
  console.log("Automatic review: status, single-flight polling and missing-suggestion checks passed")
);


const inspectionStopped = { ...awaitingRender, finalInspectionError: "ショート5：Codexによる内容検査を完了できません。" };
const inspectionStoppedMarkup = renderToStaticMarkup(React.createElement(SubtitleReviewScreen, {
  model: model(inspectionStopped)
}));
assert.match(inspectionStoppedMarkup, /ショート5：Codexによる内容検査を完了できません。/);
assert.match(inspectionStoppedMarkup, /<button[^>]*>書き出しをやり直す<\/button>/);
assert.doesNotMatch(inspectionStoppedMarkup, /書き出し準備中/);
assert.ok(reviewNeedsPolling(inspectionStopped), "the screen can follow a delayed retry");
