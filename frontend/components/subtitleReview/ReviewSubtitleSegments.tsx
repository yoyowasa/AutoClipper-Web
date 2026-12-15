"use client";

import { memo, useLayoutEffect, useId, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { canReplaceSubtitleColors, commitSpeakerColorSlot, hasSpeakerColor, loadSpeakerColorSlots, paintSubtitles,
  replaceSubtitleColors, SPEAKER_COLOR_KEYS, speakerColorOf, speakerColorsText, subtitlesBetween, type SpeakerColor,
  type SpeakerColorSlots } from "../../lib/subtitleReview/speakerColors";
import { captionRowKey } from "../../lib/subtitleReview/captionAutosave";
import { bulkEditableSegments, clipSegmentDrafts, sharedSubtitleNotice } from "../../lib/subtitleReview/sharedSegments";

import { SelectionWarnings } from "./SelectionWarnings";
import { SubtitleSegmentActions } from "../SubtitleSegmentActions";
import { SubtitleBulkCorrection } from "../SubtitleBulkCorrection";
import { formatTime, clipLabel, clamp } from "../../lib/subtitleReview/display";
import type { SubtitleReviewViewContext } from "../../lib/subtitleReview/hooks/context";
import { ReviewClipActions } from "./ReviewActions";
import type { SubtitleReviewSegment } from "../../lib/types";
import { longEditedSubtitleWarning } from "../../lib/subtitleTiming";

function colorStorage() {
  try {
    return typeof window === "undefined" ? undefined : window.localStorage;
  } catch {
    return undefined;
  }
}

const COLORS_CHANGED = "autoclipper-speaker-colors";
const watchColors = (notify: () => void) => {
  window.addEventListener(COLORS_CHANGED, notify);
  window.addEventListener("storage", notify);
  return () => { window.removeEventListener(COLORS_CHANGED, notify); window.removeEventListener("storage", notify); };
};

const colorLabels = { primaryColor: "文字色", outlineColor: "縁取り色", outerOutlineColor: "外側の縁取り色" };
const defaultColors = { primaryColor: "#FFFFFF", outlineColor: "#000000", outerOutlineColor: "#FFFFFF" };
type Props = { context: SubtitleReviewViewContext; showStyleControls?: boolean };

export function ReviewSubtitleSegments(props: Props) {
  const { review, selectedClip } = props.context;
  if (!review || !selectedClip) return null;
  return <SubtitleSegments key={JSON.stringify([review.jobId, review.characterPresetName])} {...props} />;
}

function SubtitleSegments({ context, showStyleControls = true }: Props) {
  const [captionInteraction, setCaptionInteraction] = useState(0);
  const colorAnchorRef = useRef<string | null>(null);
  const character = context.review.characterPresetName ?? "";
  const v1 = useSyncExternalStore(watchColors, () => speakerColorsText(colorStorage(), character, 1), () => "");
  const v2 = useSyncExternalStore(watchColors, () => speakerColorsText(colorStorage(), character, 2), () => "");
  const stylesFor = (clip: SubtitleReviewViewContext["review"]["clips"][number]) =>
    context.clipContentDrafts?.[clip.id]?.subtitleStyles ??
    (context.selectedClip?.id === clip.id ? context.selectedClipContentDraft?.subtitleStyles : undefined) ??
    clip.subtitleStyles ?? [];
  // Only the initial job styles seed empty browser storage. Individual formatting never changes the slots.
  const [initialStyles] = useState(() => context.review.clips.map(stylesFor));
  const [unsavedSlots, setUnsavedSlots] = useState<SpeakerColorSlots | null>(null);
  const storedSlots = useMemo(() => loadSpeakerColorSlots(v2, v1, initialStyles), [v2, v1, initialStyles]);
  const rowColors = unsavedSlots ?? storedSlots;
  const [colorEditorOpen, setColorEditorOpen] = useState(false);
  const [colorEdit, setColorEdit] = useState<{ index: number; color: SpeakerColor; replace: boolean } | null>(null);
  const [skippedColors, setSkippedColors] = useState(0);
  const colorEditorId = useId();

  function saveColorSlot(index: number, picked: SpeakerColor | null, replace = false) {
    if (!context.isSubtitleEditable) return;
    // Colour inputs give lowercase hex; slots and painted subtitles use the same uppercase form.
    const color = speakerColorOf(picked);
    const previous = rowColors[index];
    let skipped = 0;
    if (replace && previous && color) {
      const { review, updateClipContentDraft } = context;
      const result = replaceSubtitleColors(review.clips.map((clip) => ({
        id: clip.id, styles: stylesFor(clip), editable: canReplaceSubtitleColors(review, clip),
      })), previous, color);
      for (const { id, subtitleStyles } of result.updates) updateClipContentDraft(id, { subtitleStyles });
      skipped = result.skipped;
    }
    const storage = colorStorage();
    const next = commitSpeakerColorSlot(storage, character, rowColors, index, color);
    setUnsavedSlots(speakerColorsText(storage, character, 2) === JSON.stringify(next) ? null : next);
    setSkippedColors(skipped);
    setColorEdit(null);
    window.dispatchEvent(new Event(COLORS_CHANGED));
  }

  const {
    selectedClip,
    review,
    selectedSegments,
    pausedSubtitleDraft,
    setPausedSubtitleDraft,
    hookSuppressionEnd,
    clipDuration,
    hookSceneDuration,
    currentSourceTime,
    isSubtitleEditable,
    isSavingStructure,
    savePausedSubtitleDraft,
    bulkCorrectionSelection,
    setBulkCorrectionSelection,
    drafts,
    saveBulkCorrection,
    subtitleListRef,
    dirtySegmentIds,
    activeSegmentId,
    seekToSubtitle,
    isPlaying,
    setSegmentCursor,
    segmentCursor,
    absolutePlaybackTime,
    styledSegmentId,
    selectedClipContentDraft
  } = context;
  const clipId = selectedClip?.id;
  const confirmedBulkClip = Boolean(review.subtitleOnlyAuto && selectedClip?.confirmed);
  const bulkSegments = useMemo(() => clipId ? bulkEditableSegments(review, clipId) : [], [review, clipId]);
  const structureSegments = useMemo(() => {
    const editableIds = new Set(review.clips.filter(clip =>
      clip.id === clipId || (!confirmedBulkClip && !clip.confirmed)).map(clip => clip.id));
    return selectedSegments.map(segment => ({ ...segment,
      affectedClipIds: segment.affectedClipIds.filter(id => editableIds.has(id)),
    }));
  }, [selectedSegments, review.clips, clipId, confirmedBulkClip]);
  const orderedRows = useMemo(() => selectedSegments.map((segment, index) => ({
    segment, index, notice: clipId ? sharedSubtitleNotice(review, [segment], clipId) : "",
  })).sort((left, right) => left.segment.start - right.segment.start), [selectedSegments, review, clipId]);

  // Row events use the latest committed context without invalidating sibling rows.
  const committed = useRef(context);
  useLayoutEffect(() => { committed.current = context; }, [context]);
  const handlers = useMemo(() => ({
    registerRow: (id: string, element: HTMLDivElement | null) => {
      committed.current.segmentRowRefs.current[id] = element;
    },
    seekToSubtitle: (start: number) => committed.current.seekToSubtitle(start),
    updateDraft: (id: string, text: string) => committed.current.updateDraft(id, text),
    saveSubtitleStructure: async (request: Parameters<SubtitleReviewViewContext["saveSubtitleStructure"]>[0]) => {
      await committed.current.saveSubtitleStructure(request);
    },
    paintRow: (segment: SubtitleReviewSegment, color: SpeakerColor, range: boolean) => {
      const { selectedClip, selectedSegments, selectedClipContentDraft, updateClipContentDraft } = committed.current;
      if (!selectedClip || !selectedClipContentDraft) return;
      const targets = range ? subtitlesBetween(selectedSegments, colorAnchorRef.current, segment.id) : [segment];
      updateClipContentDraft(selectedClip.id, { subtitleStyles: paintSubtitles(
        selectedClipContentDraft.subtitleStyles, targets, color, !range) });
      colorAnchorRef.current = segment.id;
    },
    editStyle: (segment: SubtitleReviewSegment) => {
      const current = committed.current;
      current.setWorkspaceTab("style");
      current.setStyledSegmentId(segment.id);
      current.setSelectedTextStyleTarget("subtitle");
      current.seekToSubtitle(segment.start);
    },
  }), []);
  if (!selectedClip) return null;
  const insertionNotice = pausedSubtitleDraft?.clipId === selectedClip.id ? sharedSubtitleNotice(review, [{
    affectedClipIds: review.clips.filter(clip => clip.start < pausedSubtitleDraft.end && clip.end > pausedSubtitleDraft.start).map(clip => clip.id)
  }], selectedClip.id) : "";
  return (
    <div className="subtitle-review-captions flex min-h-[640px] min-w-0 flex-col bg-white lg:col-span-1 lg:col-start-3 lg:row-start-1 2xl:col-span-1 2xl:col-start-3 2xl:row-start-1 2xl:min-h-0">
                <div className="border-b border-neutral-300 bg-white px-4 py-3">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <h3 className="text-base font-semibold">
                        {clipLabel(selectedClip, review.clips)} の字幕
                      </h3>
                      <p className="mt-1 text-xs text-neutral-500">
                        再生中の字幕へ自動で追従します
                      </p>
                    </div>
                    <p className="text-xs font-medium text-neutral-600">
                      {selectedSegments.length}件
                    </p>
                  </div>
                  {showStyleControls && (
                    <div className="mt-2 space-y-2 text-xs text-neutral-700">
                      <p>1クリックで色を変更。Shift＋クリックで前に塗った字幕からまとめて変更。</p>
                      <button type="button" className="font-semibold text-sky-800 underline disabled:opacity-50"
                        disabled={!isSubtitleEditable} aria-expanded={colorEditorOpen} aria-controls={colorEditorId}
                        onClick={() => { setColorEditorOpen(!colorEditorOpen); setColorEdit(null); }}>
                        色ボタンを編集
                      </button>
                      {colorEditorOpen && <fieldset id={colorEditorId} aria-label="色ボタンの設定" disabled={!isSubtitleEditable} className="space-y-2">
                        {rowColors.map((color, index) => (
                          <div className="space-y-2 rounded border border-neutral-200 p-2" key={index}>
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-semibold">色{index + 1}</span>
                              {color ? <span className="h-5 w-5 rounded-full border-2" aria-hidden="true"
                                style={{ backgroundColor: color.primaryColor ?? defaultColors.primaryColor,
                                  borderColor: color.outlineColor ?? defaultColors.outlineColor }} /> : <span>未設定</span>}
                              {colorEdit?.index !== index && <button type="button" className="text-sky-800 underline"
                                aria-label={`色${index + 1}を編集`} disabled={colorEdit !== null}
                                onClick={() => setColorEdit({ index, color: color ?? defaultColors, replace: true })}>編集</button>}
                              {color && colorEdit?.index !== index && <button type="button" className="text-neutral-700 underline"
                                aria-label={`色${index + 1}の枠を空にする`} disabled={colorEdit !== null}
                                onClick={() => saveColorSlot(index, null)}>この枠を空にする</button>}
                            </div>
                            {colorEdit?.index === index && <>
                              <div className="flex flex-wrap gap-3">
                                {SPEAKER_COLOR_KEYS.map((key) => <label className="flex items-center gap-1" key={key}>
                                  {colorLabels[key]}
                                  <input type="color" value={colorEdit.color[key] ?? defaultColors[key]}
                                    onChange={(event) => setColorEdit({ ...colorEdit,
                                      color: { ...colorEdit.color, [key]: event.target.value } })} />
                                </label>)}
                              </div>
                              <label className="flex items-start gap-1">
                                <input type="checkbox" checked={colorEdit.replace}
                                  onChange={(event) => setColorEdit({ ...colorEdit, replace: event.target.checked })} />
                                この動画でこの色を使っている字幕も新しい色にする
                              </label>
                              <div className="flex gap-2">
                                <button type="button" className="rounded bg-sky-700 px-2 py-1 text-white"
                                  onClick={() => saveColorSlot(index, colorEdit.color, colorEdit.replace)}>決定</button>
                                <button type="button" className="rounded border border-neutral-300 px-2 py-1"
                                  onClick={() => setColorEdit(null)}>取消</button>
                              </div>
                            </>}
                          </div>
                        ))}
                      </fieldset>}
                      {skippedColors > 0 && <p role="status">編集できない字幕 {skippedColors} 件は変更しませんでした。</p>}
                    </div>
                  )}
                </div>

                <SelectionWarnings clip={selectedClip} seek={seekToSubtitle} />

                {pausedSubtitleDraft?.clipId === selectedClip.id ? (
                  <div className="border-b border-sky-300 bg-sky-50 px-3 py-3 text-sm">
                    <p className="font-semibold">プレビューの停止位置から字幕を追加</p>
                    <p className="mt-1 text-xs text-neutral-600">開始・終了は動画内の秒数です。重なる字幕は文字を残して区間を分け、編集中の文字も一緒に保存します。確定の操作は不要です。</p>
                    {insertionNotice && <p className="mt-1 text-xs text-violet-800">{insertionNotice}。確定済みの他のclipは変更しません。</p>}
                    <textarea
                      aria-label="追加する字幕"
                      className="mt-2 min-h-16 w-full border border-neutral-300 bg-white p-2"
                      maxLength={4000}
                      placeholder="抜けている字幕を入力"
                      value={pausedSubtitleDraft.text}
                      onChange={(event) => setPausedSubtitleDraft((current) => current ? { ...current, text: event.target.value } : current)}
                    />
                    {longEditedSubtitleWarning({ ...pausedSubtitleDraft, originalText: "" }) ? (
                      <p role="status" className="mt-2 text-xs font-medium text-amber-800">
                        区間が長すぎます。再生して分割してください
                      </p>
                    ) : null}
                    <div className="mt-2 grid grid-cols-2 gap-2">
                      {(["start", "end"] as const).map((field) => (
                        <div key={field}>
                          <label className="block text-xs font-medium" htmlFor={`paused-subtitle-${field}`}>
                            {field === "start" ? "開始" : "終了"}（秒）
                          </label>
                          <input
                            id={`paused-subtitle-${field}`}
                            className="mt-1 w-full border border-neutral-300 bg-white p-2 tabular-nums"
                            min={hookSuppressionEnd}
                            max={clipDuration}
                            step={0.05}
                            type="number"
                            value={Math.round((pausedSubtitleDraft[field] - selectedClip.start + hookSceneDuration) * 100) / 100}
                            onChange={(event) => setPausedSubtitleDraft((current) => current ? {
                              ...current, [field]: Math.round((selectedClip.start + Number(event.target.value) - hookSceneDuration) * 100) / 100,
                            } : current)}
                          />
                          <button
                            className="mt-1 text-xs font-medium text-sky-800 underline"
                            type="button"
                            onClick={() => {
                              const time = currentSourceTime();
                              if (time !== null) setPausedSubtitleDraft((current) => current ? { ...current, [field]: time } : current);
                            }}
                          >
                            今の再生位置を{field === "start" ? "開始" : "終了"}にする
                          </button>
                        </div>
                      ))}
                    </div>
                    <div className="mt-2 flex gap-2">
                      <button className="min-h-9 flex-1 bg-sky-700 px-2 font-semibold text-white disabled:opacity-50"
                        disabled={!isSubtitleEditable || isSavingStructure} type="button" onClick={() => void savePausedSubtitleDraft()}>
                        字幕を追加
                      </button>
                      <button className="min-h-9 border border-neutral-300 bg-white px-3" type="button"
                        onClick={() => setPausedSubtitleDraft(null)}>閉じる</button>
                    </div>
                  </div>
                ) : null}

                <div data-caption-edit-clip={selectedClip.id}><SubtitleBulkCorrection draftOnly
                  key={`${review.jobId}:${confirmedBulkClip ? selectedClip.id : "unconfirmed"}`} confirmedClipOnly={confirmedBulkClip}
                  selection={bulkCorrectionSelection} onSelection={setBulkCorrectionSelection}
                  captionInteraction={captionInteraction}
                  segments={bulkSegments} clips={review.clips}
                  drafts={confirmedBulkClip ? clipSegmentDrafts(selectedClip, bulkSegments, context.rawDrafts) : context.rawDrafts}
                  disabled={!(context.isSubtitleTextEditable ?? isSubtitleEditable)}
                  onSave={saveBulkCorrection}
                /></div>
                <div
                  aria-label="字幕一覧"
                  className="relative min-h-0 flex-1 overflow-y-auto overscroll-y-contain"
                  ref={subtitleListRef}
                >
                  {selectedSegments.length > 0 ? (
                    orderedRows.map(({ segment, index, notice }) => {
                      const next = selectedSegments[index + 1];
                      const isActive = activeSegmentId === segment.id;
                      return (
                        <SubtitleRow key={captionRowKey(selectedClip.id, segment)}
                          segment={segment} structureSegment={structureSegments[index]}
                          previous={structureSegments[index - 1]} next={structureSegments[index + 1]}
                          clipId={selectedClip.id} text={drafts[segment.id] ?? segment.text}
                          nextText={next ? drafts[next.id] ?? next.text : ""}
                          cursor={segmentCursor?.id === segment.id ? segmentCursor.offset : null}
                          origin={selectedClip.start - hookSceneDuration}
                          playhead={absolutePlaybackTime > segment.start && absolutePlaybackTime < segment.end
                            ? absolutePlaybackTime : segment.start}
                          relativeStart={clamp(Math.max(segment.start - selectedClip.start + hookSceneDuration,
                            hookSuppressionEnd), 0, clipDuration)}
                          notice={notice} isDirty={dirtySegmentIds.has(segment.id)}
                          isActive={isActive} isPlaying={isActive && isPlaying}
                          isSubtitleEditable={isSubtitleEditable}
                          isSubtitleTextEditable={context.isSubtitleTextEditable ?? isSubtitleEditable}
                          confirmedBulkClip={confirmedBulkClip} showStyleControls={showStyleControls}
                          isStyled={styledSegmentId === segment.id}
                          subtitleStyles={showStyleControls ? selectedClipContentDraft?.subtitleStyles : undefined}
                          rowColors={rowColors} handlers={handlers}
                          setCaptionInteraction={setCaptionInteraction}
                          setBulkCorrectionSelection={setBulkCorrectionSelection} setSegmentCursor={setSegmentCursor}
                        />
                      );
                    })
                  ) : (
                    <div className="px-4 py-8 text-sm text-neutral-600">
                      このclipに表示対象の字幕はありません。
                    </div>
                  )}
                </div>

                <ReviewClipActions context={context} />
                </div>
  );
}

type SubtitleRowProps = Pick<SubtitleReviewViewContext, "isSubtitleEditable" |
  "setBulkCorrectionSelection" | "setSegmentCursor"> & {
  segment: SubtitleReviewSegment;
  structureSegment: SubtitleReviewSegment;
  previous?: SubtitleReviewSegment;
  next?: SubtitleReviewSegment;
  clipId: string;
  text: string;
  nextText: string;
  cursor: number | null;
  origin: number;
  playhead: number;
  relativeStart: number;
  notice: string;
  isDirty: boolean;
  isActive: boolean;
  isPlaying: boolean;
  isSubtitleTextEditable: boolean;
  confirmedBulkClip: boolean;
  showStyleControls: boolean;
  isStyled: boolean;
  subtitleStyles?: NonNullable<SubtitleReviewViewContext["selectedClipContentDraft"]>["subtitleStyles"];
  rowColors: SpeakerColorSlots;
  setCaptionInteraction: React.Dispatch<React.SetStateAction<number>>;
  handlers: {
    registerRow: (id: string, element: HTMLDivElement | null) => void;
    seekToSubtitle: SubtitleReviewViewContext["seekToSubtitle"];
    updateDraft: SubtitleReviewViewContext["updateDraft"];
    saveSubtitleStructure: (request: Parameters<SubtitleReviewViewContext["saveSubtitleStructure"]>[0]) => Promise<void>;
    paintRow: (segment: SubtitleReviewSegment, color: SpeakerColor, range: boolean) => void;
    editStyle: (segment: SubtitleReviewSegment) => void;
  };
};

const SubtitleRow = memo(function SubtitleRow({
  segment, structureSegment, previous, next, clipId, text, nextText, cursor, origin, playhead, relativeStart,
  notice, isDirty, isActive, isPlaying, isSubtitleEditable, isSubtitleTextEditable, confirmedBulkClip,
  showStyleControls, isStyled, subtitleStyles, rowColors, handlers, setCaptionInteraction,
  setBulkCorrectionSelection, setSegmentCursor,
}: SubtitleRowProps) {
  const { seekToSubtitle, updateDraft, saveSubtitleStructure, paintRow, editStyle } = handlers;
  return (
    <div
      className={`border-b px-3 py-3 ${
        isActive
          ? "border-sky-300 bg-sky-50 shadow-[inset_4px_0_0_#0369a1]"
          : "border-neutral-200 bg-white"
      }`}
      ref={(element) => {
        handlers.registerRow(segment.id, element);
      }}
    >
      <div className="mb-2 flex items-center justify-between gap-3">
        <button
          className={`text-left text-sm font-semibold ${
            isActive ? "text-sky-800" : "text-sky-700"
          }`}
          type="button"
          onClick={() => seekToSubtitle(segment.start)}
        >
          {formatTime(relativeStart)} へ移動
        </button>
        <div className="flex flex-wrap justify-end gap-1 text-[11px]">
          {isActive ? (
            <span className="bg-sky-700 px-2 py-1 font-medium text-white">
              {isPlaying ? "再生中" : "現在位置"}
            </span>
          ) : null}
          {segment.repaired ? (
            <span className="rounded bg-cyan-950 px-2 py-0.5 text-xs text-cyan-200"
              title={segment.repairWindows?.map((window) =>
                `読み直した元動画の区間: ${formatTime(window.start)}〜${formatTime(window.end)}`).join("\n")}>
              補修
            </span>
          ) : null}
          {segment.edited ? (
            <span className="bg-sky-100 px-2 py-1 font-medium text-sky-800">
              修正済み
            </span>
          ) : null}
          {notice ? (
            <span className="bg-violet-100 px-2 py-1 font-medium text-violet-800">
              {notice}
            </span>
          ) : null}
          {isDirty ? (
            <span className="bg-amber-100 px-2 py-1 font-medium text-amber-800">
              未保存
            </span>
          ) : null}
        </div>
      </div>
      <textarea
        className={`min-h-20 w-full resize-y border px-3 py-2 text-sm leading-6 outline-none ${
          isDirty
            ? "border-amber-500 bg-amber-50"
            : "border-neutral-300 bg-white focus:border-sky-600"
        }`}
        disabled={!isSubtitleTextEditable}
        data-caption-edit-clip={clipId}
        value={text}
        onInput={(event) => {
          setCaptionInteraction(current => current + 1);
          // Typing over a selection means a direct edit, so drop the bulk-correction prompt.
          setBulkCorrectionSelection(null);
          // Mirror pre-edit text too, so an older save reply cannot replace an active IME composition.
          if ((event.nativeEvent as InputEvent).isComposing) updateDraft(segment.id, event.currentTarget.value);
        }}
        onChange={(event) => {
          if (!(event.nativeEvent as InputEvent).isComposing) updateDraft(segment.id, event.target.value);
        }}
        aria-label={`字幕 ${formatTime(segment.start)}`}
        onSelect={(event) => {
          const field = event.currentTarget;
          setSegmentCursor({ id: segment.id, offset: Array.from(field.value.slice(0, field.selectionStart)).length });
          const source = field.value.slice(field.selectionStart, field.selectionEnd).trim();
          if (source && source.length <= 200) {
            setCaptionInteraction(current => current + 1);
            setBulkCorrectionSelection((current) =>
              current?.segmentId === segment.id && current.source === source ? current
                : { segmentId: segment.id, source, replacement: "" });
          }
        }}
      />
      <div data-caption-edit-clip={clipId}><SubtitleSegmentActions segment={structureSegment} previous={previous}
        next={next}
        text={text}
        nextText={nextText}
        cursor={cursor}
        origin={origin} playhead={playhead}
        disabled={!isSubtitleEditable} onEdit={saveSubtitleStructure} /></div>
      {longEditedSubtitleWarning(segment, text) ? (
        <p role="status" className="mt-2 text-xs font-medium text-amber-800">
          区間が長すぎます。再生して分割してください
        </p>
      ) : null}
      <div className="mt-2 flex items-center justify-between gap-3">
        <span className="text-[11px] text-neutral-400">
          元動画 {formatTime(segment.start)}
        </span>
        {isDirty ? (
          <span className="text-[11px] font-semibold text-amber-700">
            {confirmedBulkClip ? "編集欄を離れると保存します" : "字幕の追加・確定でまとめて反映"}
          </span>
        ) : null}
        {showStyleControls && subtitleStyles ? <span className="flex items-center gap-1" aria-label="字幕の色">
          {rowColors.map((color, colorIndex) => {
            if (!color) return null;
            const pressed = hasSpeakerColor(subtitleStyles, segment, color);
            return <button type="button" key={colorIndex} disabled={!isSubtitleEditable}
              aria-label={`色${colorIndex + 1}にする`} aria-pressed={pressed}
              title="クリックでこの色（もう一度で戻す）。Shift＋クリックで前に塗った字幕からここまで"
              className={`h-6 w-6 rounded-full border-2 disabled:opacity-50 ${pressed ? "ring-2 ring-sky-600 ring-offset-1" : ""}`}
              style={{ backgroundColor: color.primaryColor ?? "#FFFFFF", borderColor: color.outlineColor ?? "#000000" }}
              onClick={(event) => {
                paintRow(segment, color, event.shiftKey);
              }} />;
          })}
        </span> : null}
        {showStyleControls && <button type="button" disabled={!isSubtitleEditable}
          className="border border-sky-600 px-2 py-1 text-xs text-sky-800"
          aria-pressed={isStyled}
          onClick={() => {
            editStyle(segment);
          }}>
          {subtitleStyles?.some((s) => s.start === segment.start && s.end === segment.end)
            ? "個別書式を編集" : "この字幕の書式"}
        </button>}
      </div>
    </div>
  );
});
