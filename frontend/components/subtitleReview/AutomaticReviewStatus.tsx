import Link from "next/link";
import type { SubtitleReviewClip, SubtitleReviewDocument } from "../../lib/types";
import { automaticReviewIsConfirmed, automaticReviewStopReasons, reviewFailureMessage } from "../../lib/subtitleReview/automaticStatus";

export function AutomaticReviewStatus({ review, error, selectedClip, onRetry, retryDisabled }: {
  review: SubtitleReviewDocument; error?: string | null; selectedClip?: SubtitleReviewClip | null;
  onRetry?: () => void; retryDisabled?: boolean;
}) {
  if (!review.subtitleOnlyAuto) return null;
  const hasOverlayRows = review.clips.some(clip => clip.overlayLayoutNotices?.length);
  const reasons = automaticReviewStopReasons(review).filter(reason => !hasOverlayRows || !reason.includes("文字が安全な表示範囲"));
  const stopped = review.state === "awaiting_review" && review.finalInspectionError;
  if (stopped) reasons.unshift(stopped);
  if (error && review.state !== "completed") reasons.unshift(reviewFailureMessage(review, error, selectedClip ?? undefined));
  if (reasons.length) return <div role="alert" className="border border-red-300 bg-red-50 p-3 text-sm text-red-900">
    {[...new Set(reasons)].map(reason => <p key={reason}>{reason}</p>)}
    {stopped && automaticReviewIsConfirmed(review) && <button
      type="button"
      className="mt-2 border border-red-300 bg-white px-3 py-2 disabled:opacity-50"
      onClick={onRetry}
      disabled={retryDisabled}
    >書き出しをやり直す</button>}
  </div>;
  if (!automaticReviewIsConfirmed(review)) return null;
  return <p role="status" className="border border-sky-200 bg-sky-50 p-3 text-sm">
    {review.state === "completed"
      ? <>完成しました → <Link className="underline" href={`/results/${review.jobId}`}>投稿セットへ</Link></>
      : "書き出し準備中（完成したら表示します）"}
  </p>;
}
