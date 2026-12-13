import type { ClipTextStyle, SubtitleReviewClip, SubtitleReviewDocument, SubtitleStyleOverride } from "../types";

// One-click colours for the subtitle rows. A colour is the colour part of a per-subtitle style;
// size, font and position stay with each subtitle.
export const SPEAKER_COLOR_KEYS = ["primaryColor", "outlineColor", "outerOutlineColor"] as const;
export type SpeakerColor = Partial<Pick<ClipTextStyle, (typeof SPEAKER_COLOR_KEYS)[number]>>;
export const MAX_SPEAKER_COLORS = 4;
const HEX = /^#[0-9A-Fa-f]{6}$/;
type Range = { start: number; end: number };

export function speakerColorOf(style?: Partial<ClipTextStyle> | null): SpeakerColor | null {
  const color: SpeakerColor = {};
  for (const key of SPEAKER_COLOR_KEYS) {
    const value = style?.[key];
    if (typeof value === "string" && HEX.test(value)) color[key] = value.toUpperCase();
  }
  return Object.keys(color).length ? color : null;
}

export const speakerColorKey = (color: SpeakerColor) => SPEAKER_COLOR_KEYS.map((key) => color[key] ?? "").join("|");

export type SpeakerColorSlots = [SpeakerColor | null, SpeakerColor | null, SpeakerColor | null, SpeakerColor | null];

function initialSpeakerColorSlots(styleLists: SubtitleStyleOverride[][], remembered: (SpeakerColor | null)[]): SpeakerColorSlots {
  const used = styleLists.flatMap((list) => [...list].sort((a, b) => a.start - b.start).map((item) => speakerColorOf(item.style)));
  const colors = [...new Map([...remembered, ...used].filter((color) => color !== null)
    .map((color) => [speakerColorKey(color), color])).values()];
  return [colors[0] ?? null, colors[1] ?? null, colors[2] ?? null, colors[3] ?? null];
}

/** Per-clip subtitle lock, with the caller checking the current review mutation/selection lock. */
export function canReplaceSubtitleColors(review: Pick<SubtitleReviewDocument, "state" | "subtitleOnlyAuto">,
  clip: Pick<SubtitleReviewClip, "confirmed">): boolean {
  if (clip.confirmed) {
    return Boolean(review.subtitleOnlyAuto && ["awaiting_review", "render_queued", "rendering", "completed"].includes(review.state));
  }
  return review.state === "awaiting_review";
}

export function replaceSubtitleColors(clips: { id: string; styles: SubtitleStyleOverride[]; editable: boolean }[],
  previous: SpeakerColor, next: SpeakerColor) {
  const updates: { id: string; subtitleStyles: SubtitleStyleOverride[] }[] = [];
  let skipped = 0;
  if (speakerColorKey(previous) === speakerColorKey(next)) return { updates, skipped };
  for (const clip of clips) {
    let changed = false;
    const subtitleStyles = clip.styles.map((item) => {
      const color = speakerColorOf(item.style);
      if (!color || speakerColorKey(color) !== speakerColorKey(previous)) return item;
      if (!clip.editable) {
        skipped++;
        return item;
      }
      changed = true;
      const style = { ...item.style };
      for (const key of SPEAKER_COLOR_KEYS) delete style[key];
      return { ...item, style: { ...style, ...next } };
    });
    if (changed) updates.push({ id: clip.id, subtitleStyles });
  }
  return { updates, skipped };
}

export function hasSpeakerColor(styles: SubtitleStyleOverride[], segment: Range, color: SpeakerColor): boolean {
  const current = speakerColorOf(styles.find((item) => item.start === segment.start && item.end === segment.end)?.style);
  return Boolean(current && speakerColorKey(current) === speakerColorKey(color));
}

/** Paint the subtitles with the colour. With toggle, a subtitle that already has it goes back to the common colour. */
export function paintSubtitles(styles: SubtitleStyleOverride[], segments: Range[], color: SpeakerColor,
  toggle = false): SubtitleStyleOverride[] {
  let next = styles;
  for (const segment of segments) {
    const same = (item: Range) => item.start === segment.start && item.end === segment.end;
    const existing = next.find(same);
    const style: Partial<ClipTextStyle> = { ...existing?.style };
    for (const key of SPEAKER_COLOR_KEYS) delete style[key];
    if (!(toggle && hasSpeakerColor(next, segment, color))) Object.assign(style, color);
    next = next.filter((item) => !same(item));
    if (Object.keys(style).length) next = [...next, { ...existing, start: segment.start, end: segment.end, style, styleVersion: 2 }];
  }
  return next;
}

/** Subtitles from the last painted one to the clicked one, in time order; only the clicked one without an anchor. */
export function subtitlesBetween<T extends Range & { id: string }>(segments: T[], anchorId: string | null, id: string): T[] {
  const ordered = [...segments].sort((a, b) => a.start - b.start);
  const to = ordered.findIndex((item) => item.id === id);
  const from = ordered.findIndex((item) => item.id === anchorId);
  if (to < 0) return [];
  return from < 0 ? [ordered[to]] : ordered.slice(Math.min(from, to), Math.max(from, to) + 1);
}

const storageKey = (character: string, version: 1 | 2) => `autoclipper.speakerColors.v${version}:${character}`;
type ColorStorage = Pick<Storage, "getItem" | "setItem">;

export function speakerColorsText(storage: ColorStorage | undefined, character: string, version: 1 | 2): string {
  try {
    return storage?.getItem(storageKey(character, version)) ?? "";
  } catch {
    return "";
  }
}

function parseColors(text: string): (SpeakerColor | null)[] | null {
  try {
    const parsed: unknown = JSON.parse(text);
    return Array.isArray(parsed) ? parsed.map((item) => speakerColorOf(item)) : null;
  } catch {
    return null;
  }
}

export function loadSpeakerColorSlots(v2: string, v1: string, styleLists: SubtitleStyleOverride[][]): SpeakerColorSlots {
  const slots = parseColors(v2);
  if (slots?.length === MAX_SPEAKER_COLORS) return [slots[0], slots[1], slots[2], slots[3]];
  return initialSpeakerColorSlots(styleLists, parseColors(v1) ?? []);
}

export function commitSpeakerColorSlot(storage: ColorStorage | undefined, character: string, slots: SpeakerColorSlots,
  index: number, color: SpeakerColor | null): SpeakerColorSlots {
  const next: SpeakerColorSlots = [...slots];
  next[index] = speakerColorOf(color);
  try {
    storage?.setItem(storageKey(character, 2), JSON.stringify(next));
  } catch {
    // The caller still uses the updated slots for this job when browser storage is unavailable.
  }
  return next;
}
