import { useState } from "react";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { ReviewSubtitleSegments } from "../components/subtitleReview/ReviewSubtitleSegments";
import { contentDraftForClip } from "../lib/subtitleReview/drafts";
import type { SubtitleReviewViewContext } from "../lib/subtitleReview/hooks/context";
import type { SubtitleReviewClip, SubtitleReviewDocument, SubtitleReviewSegment } from "../lib/types";

// Bundle with esbuild and load in Chromium. Read counts ignore initial mounting
// and observe the row body without depending on React internals or timing.
const reads = new Set<number>();
const segments = Array.from({ length: 163 }, (_, index) => ({
  id: String(index), index, start: index * 2, end: index * 2 + 2,
  text: "字幕", affectedClipIds: ["clip"],
  get repaired() { reads.add(index); return false; },
})) as SubtitleReviewSegment[];
const clip = {
  id: "clip", type: "normal", title: "Clip", start: 0, end: 326,
  subtitleStyles: [], segmentIds: segments.map(segment => segment.id),
} as unknown as SubtitleReviewClip;
const review = { jobId: "test", state: "awaiting_review", clips: [clip], segments } as SubtitleReviewDocument;
const content = contentDraftForClip(clip);
const segmentRowRefs = { current: {} };
let updates = 0;

function ReviewFixture() {
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [bulkCorrectionSelection, setBulkCorrectionSelection] =
    useState<SubtitleReviewViewContext["bulkCorrectionSelection"]>(null);
  const [segmentCursor, setSegmentCursor] = useState<SubtitleReviewViewContext["segmentCursor"]>(null);
  const context = {
    review, selectedClip: clip, selectedSegments: segments, selectedClipContentDraft: content,
    drafts, rawDrafts: drafts, dirtySegmentIds: new Set(Object.keys(drafts)), bulkCorrectionSelection,
    setBulkCorrectionSelection, segmentCursor, setSegmentCursor, isSubtitleEditable: true,
    hookSuppressionEnd: 0, hookSceneDuration: 0, clipDuration: 326, absolutePlaybackTime: 0, segmentRowRefs,
    updateDraft: (id: string, text: string) => { updates++; setDrafts(current => ({ ...current, [id]: text })); },
  } as unknown as SubtitleReviewViewContext;
  return <ReviewSubtitleSegments context={context} />;
}

const root = createRoot(document.getElementById("fixture")!);
try {
  flushSync(() => root.render(<ReviewFixture />));
  const fields = document.querySelectorAll<HTMLTextAreaElement>('[aria-label="字幕一覧"] textarea');
  if (fields.length !== 163) throw Error("Expected all 163 subtitle rows to mount");
  const field = fields[80];
  const setNativeValue = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")!.set!;
  for (const [index, isComposing] of [true, true, false, false].entries()) {
    reads.clear();
    const value = "字幕を編集中です".slice(0, 3 + index);
    flushSync(() => {
      setNativeValue.call(field, value);
      field.dispatchEvent(new InputEvent("input", { bubbles: true, isComposing }));
    });
    if (updates !== index + 1 || field.value !== value) throw Error("Input must update the draft exactly once");
    if (reads.size !== 2 || !reads.has(79) || !reads.has(80)) {
      throw Error(`Expected edited row and its merge neighbour. Rendered ${[...reads]}`);
    }
  }
  if (document.querySelectorAll('[aria-label="字幕一覧"] textarea')[80] !== field) {
    throw Error("Editing must preserve the mounted textarea");
  }
  document.body.dataset.result = "passed";
} catch (error) {
  document.body.dataset.result = "failed";
  document.body.append(String(error));
} finally {
  root.unmount();
}
