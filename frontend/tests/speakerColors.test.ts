import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { ReviewSubtitleSegments } from "../components/subtitleReview/ReviewSubtitleSegments";
import { contentDraftForClip } from "../lib/subtitleReview/drafts";
import { canReplaceSubtitleColors, commitSpeakerColorSlot, hasSpeakerColor, loadSpeakerColorSlots, paintSubtitles,
  replaceSubtitleColors, speakerColorOf, speakerColorsText, subtitlesBetween } from "../lib/subtitleReview/speakerColors";
import type { SubtitleReviewViewContext } from "../lib/subtitleReview/hooks/context";
import type { SubtitleReviewClip, SubtitleReviewDocument, SubtitleReviewSegment, SubtitleStyleOverride } from "../lib/types";
Object.assign(globalThis, { React });

const segments = [0, 1, 2, 3].map((index) => ({ id: `s${index}`, index, start: index * 3 + 1, end: index * 3 + 2,
  text: `字幕${index}`, affectedClipIds: ["clip"] })) as SubtitleReviewSegment[];
const pink = { primaryColor: "#FF66AA", outlineColor: "#330011" };
const blue = { primaryColor: "#3366FF" };

// A colour is only the colour part of a per-subtitle style.
assert.deepEqual(speakerColorOf({ primaryColor: "#ff66aa", outlineColor: "#330011", fontSize: 90, fontName: "Arial" }), pink);
assert.equal(speakerColorOf({ fontSize: 90 }), null);
assert.equal(speakerColorOf({ primaryColor: "red" }), null);

// One click paints one subtitle and keeps its other per-subtitle settings; a second click returns it to the common colour.
const sized: SubtitleStyleOverride[] = [{ start: 1, end: 2, style: { fontSize: 90 }, layoutAdjustment: { fontSize: 80 } }];
const painted = paintSubtitles(sized, [segments[0]], pink, true);
assert.deepEqual(painted, [{ start: 1, end: 2, style: { fontSize: 90, ...pink }, styleVersion: 2, layoutAdjustment: { fontSize: 80 } }]);
assert.equal(hasSpeakerColor(painted, segments[0], pink), true);
assert.deepEqual(paintSubtitles(painted, [segments[0]], pink, true).map((item) => item.style), [{ fontSize: 90 }]);
assert.deepEqual(paintSubtitles(paintSubtitles([], [segments[1]], pink, true), [segments[1]], pink, true), []);
// Another colour replaces the colour instead of mixing with it.
assert.deepEqual(paintSubtitles(painted, [segments[0]], blue, true)[0].style, { fontSize: 90, ...blue });

// Shift+click paints from the last painted subtitle to the clicked one, whichever comes first, and never toggles off.
assert.deepEqual(subtitlesBetween(segments, "s3", "s1").map((item) => item.id), ["s1", "s2", "s3"]);
assert.deepEqual(subtitlesBetween(segments, null, "s2").map((item) => item.id), ["s2"]);
assert.deepEqual(subtitlesBetween(segments, "gone", "s2").map((item) => item.id), ["s2"]);
const ranged = paintSubtitles(painted, subtitlesBetween(segments, "s0", "s2"), pink);
assert.deepEqual(ranged.map((item) => [item.start, hasSpeakerColor(ranged, item, pink)]).sort(), [[1, true], [4, true], [7, true]]);

// Initial slots use v1 first, then unused job colours in time order. Empty slots are retained.
const saved = new Map<string, string>();
const storage = { getItem: (key: string) => saved.get(key) ?? null, setItem: (key: string, value: string) => { saved.set(key, value); } };
const v1Key = "autoclipper.speakerColors.v1:キャラA";
const v2Key = "autoclipper.speakerColors.v2:キャラA";
const v1 = JSON.stringify([blue, blue, { primaryColor: "bad" }]);
saved.set(v1Key, v1);
const green = { primaryColor: "#00FF00" };
const jobStyles = [[{ start: 4, end: 5, style: green }, { start: 1, end: 2, style: pink }]];
const load = (styles = jobStyles, character = "キャラA") =>
  loadSpeakerColorSlots(speakerColorsText(storage, character, 2), speakerColorsText(storage, character, 1), styles);
const slots = load();
assert.deepEqual(slots, [blue, pink, green, null]);
assert.deepEqual(load([], "キャラB"), [null, null, null, null]);
assert.equal(saved.has(v2Key), false);

// Changing or cancelling the editor draft leaves the initial slots and localStorage alone.
let draft = { ...pink, primaryColor: "#AA0000" };
assert.deepEqual(load(), slots);
assert.equal(saved.has(v2Key), false);
draft = { ...draft, primaryColor: "#BB0000" };
assert.equal(saved.has(v2Key), false);
const committed = commitSpeakerColorSlot(storage, "キャラA", slots, 1, draft);
assert.deepEqual(committed, [blue, draft, green, null]);
assert.deepEqual(slots, [blue, pink, green, null]);
assert.deepEqual(load([[{ start: 0, end: 1, style: green }, ...jobStyles[0]]]), committed);
assert.equal(saved.get(v1Key), v1);
assert.deepEqual(load([], "キャラB"), [null, null, null, null]);

const cleared = commitSpeakerColorSlot(storage, "キャラA", committed, 0, null);
assert.deepEqual(load(), [null, draft, green, null]);
assert.deepEqual(cleared, load());
saved.set(v2Key, JSON.stringify([null, "x", { primaryColor: "bad" }, pink]));
assert.deepEqual(load(), [null, null, null, pink]);
saved.set(v2Key, "{broken");
assert.deepEqual(load(), slots);
saved.set(v2Key, "[]");
assert.deepEqual(load(), slots);
assert.deepEqual(loadSpeakerColorSlots("", "{broken", []), [null, null, null, null]);

// Recolour only exact matches, preserving non-colour styles and layout, and counting locked subtitles.
const matching = { ...painted[0], style: { ...painted[0].style, xPercent: 25 } };
const nonMatching = { start: 4, end: 5, style: { ...pink, outerOutlineColor: "#FFFFFF" } };
const editable = { id: "editable", editable: true, styles: [matching, nonMatching] };
const legacyMatching = { start: 7, end: 8, style: matching.style };
const second = { id: "second", editable: true, styles: [legacyMatching] };
const locked = { id: "locked", editable: false, styles: [matching, nonMatching] };
const result = replaceSubtitleColors([editable, second, locked], pink, blue);
assert.deepEqual(result.updates, [
  { id: "editable", subtitleStyles: [{ ...matching, style: { fontSize: 90, xPercent: 25, ...blue } }, nonMatching] },
  { id: "second", subtitleStyles: [{ ...legacyMatching, style: { fontSize: 90, xPercent: 25, ...blue } }] },
]);
assert.equal(result.skipped, 1);
assert.deepEqual(locked.styles, [matching, nonMatching]);
assert.equal(matching.style.primaryColor, pink.primaryColor);
assert.deepEqual(replaceSubtitleColors([editable, locked], pink, pink), { updates: [], skipped: 0 });
assert.equal(canReplaceSubtitleColors({ state: "awaiting_review" }, { confirmed: false }), true);
assert.equal(canReplaceSubtitleColors({ state: "awaiting_review" }, { confirmed: true }), false);
assert.equal(canReplaceSubtitleColors({ state: "rendering", subtitleOnlyAuto: true }, { confirmed: true }), true);
assert.equal(canReplaceSubtitleColors({ state: "rendering", subtitleOnlyAuto: true }, { confirmed: false }), false);

// The rows show one button per colour, mark the subtitle that has it, and follow the caption edit lock.
const clip = { id: "clip", type: "short", title: "題", confirmed: false, start: 0, end: 70, segmentIds: segments.map((s) => s.id),
  subtitleStyles: [{ start: 1, end: 2, style: pink }] } as unknown as SubtitleReviewClip;
const other = { ...clip, id: "other", subtitleStyles: [{ start: 4, end: 5, style: blue }] } as unknown as SubtitleReviewClip;
const review = { jobId: "job", state: "awaiting_review", characterPresetName: "キャラA", clips: [clip, other], segments } as SubtitleReviewDocument;
let update: { subtitleStyles?: SubtitleStyleOverride[] } | null = null;
const context = { jobId: "job", review, selectedClip: clip, selectedSegments: segments, selectedClipContentDraft: contentDraftForClip(clip),
  clipContentDrafts: {}, dirtySegmentIds: new Set<string>(), rawDrafts: {}, drafts: {}, isSubtitleEditable: true,
  hookSuppressionEnd: 0, hookSceneDuration: 0, clipDuration: 70, subtitleListRef: { current: null }, segmentRowRefs: { current: {} },
  updateClipContentDraft: (_id: string, value: { subtitleStyles?: SubtitleStyleOverride[] }) => { update = value; },
} as unknown as SubtitleReviewViewContext;
const html = renderToStaticMarkup(React.createElement(ReviewSubtitleSegments, { context }));
assert.equal((html.match(/aria-label="色1にする"/g) ?? []).length, 4);
assert.equal((html.match(/aria-label="色2にする"/g) ?? []).length, 4);
assert.equal((html.match(/aria-label="色1にする" aria-pressed="true"/g) ?? []).length, 1);
assert.match(html, /background-color:#FF66AA;border-color:#330011/);
assert.match(html, /Shift＋クリック/);
assert.equal(update, null);
context.isSubtitleEditable = false;
assert.match(renderToStaticMarkup(React.createElement(ReviewSubtitleSegments, { context })), /<button[^>]*disabled=""[^>]*aria-label="色1にする"/);
const none = { ...context, review: { ...review, clips: [{ ...clip, subtitleStyles: [] }] }, selectedClipContentDraft: contentDraftForClip({ ...clip, subtitleStyles: [] }) };
const empty = renderToStaticMarkup(React.createElement(ReviewSubtitleSegments, { context: none as unknown as SubtitleReviewViewContext }));
assert.doesNotMatch(empty, /色1にする/);
assert.match(html, /色ボタンを編集/);
assert.match(empty, /disabled=""[^>]*aria-expanded="false"[^>]*>色ボタンを編集/);
assert.doesNotMatch(renderToStaticMarkup(React.createElement(ReviewSubtitleSegments, { context, showStyleControls: false })), /色1にする/);
console.log("Speaker colours: one-click paint/toggle, Shift range, kept settings, fixed slots, v1 migration, commit-only storage, recolouring and row buttons passed");
