export type JobStatus =
  | "uploaded"
  | "queued"
  | "probing"
  | "extracting_audio"
  | "transcribing"
  | "correcting_subtitles"
  | "detecting_scenes"
  | "generating_candidates"
  | "scoring_candidates"
  | "selecting_clips"
  | "reselecting_clips"
  | "preparing_clip_review"
  | "awaiting_manual_edit"
  | "awaiting_clip_review"
  | "preparing_subtitle_review"
  | "awaiting_subtitle_review"
  | "rendering_normal_clips"
  | "rendering_shorts"
  | "packaging_zip"
  | "completed"
  | "failed";

export type ExportType = "normal" | "short";
export type WorkflowMode = "automatic" | "manual";
export type AutomationMode = "manual" | "shadow" | "guarded" | "auto";
export type AutomationGateState =
  | "passed"
  | "needs_attention"
  | "fallback_manual"
  | "evaluating";
export type AutomationGateStage = "selection" | "content" | "post_render";
export type AutomationGateOutcome = "pass" | "fail" | "unknown";
export type PostTitleIntent = "factual" | "engagement" | "concise";

export type PostTitleCandidate = {
  id: string;
  title: string;
  intent: PostTitleIntent;
  reason: string;
  evidenceSegmentIds: string[];
};

export type YouTubePostingProfile = {
  vspoPermissionNumber?: string;
  performerName: string;
  affiliation: string;
  baseHashtags: string[];
  shortHashtags: string[];
  baseTags: string[];
};

export type YouTubePostingProfileDocument = {
  version: 1;
  profile: YouTubePostingProfile;
};
export type ManualSubtitleMode = "auto" | "none" | "manual";

export type ClipSelectionPreset =
  | "auto"
  | "highlights"
  | "funny"
  | "important"
  | "emotional"
  | "informative";

export type ClipTimeRange = {
  startSeconds: number | null;
  endSeconds: number | null;
};

export type ClipSettings = {
  clipAllocationMode?: "ai" | "fixed";
  totalClipCount?: number | null;
  minNormalClipCount?: number;
  minShortCount?: number;
  keptClipIds?: string[];
  excludePreviousSelection?: boolean;
  characterPresetName?: string;
  audienceFamiliarity?: "known" | "unknown";
  usePerformanceHints?: boolean;
  characterPresetId?: string;
  channelName?: string;
  normalTitleSuffix?: string | null;
  normalThumbnailStyle?: NormalThumbnailStyle | null;
  shortTitleStyle?: ClipTextStyle;
  shortHookStyle?: ClipTextStyle;
  shortSubtitleStyle?: ClipTextStyle;
  normalTitleStyle?: ClipTextStyle;
  normalHookStyle?: ClipTextStyle;
  normalSubtitleStyle?: ClipTextStyle;

  workflowMode: WorkflowMode;
  automationMode: AutomationMode;
  manualSubtitleMode: ManualSubtitleMode;
  mode: "fast" | "high_quality";
  profile: "auto" | "talk" | "gameplay" | "lecture";
  normalClipCount: number;
  shortCount: number;
  normalMinDuration: number;
  normalMaxDuration: number;
  shortMinDuration: number;
  shortMaxDuration: number;
  normalClipSelectionPreset: ClipSelectionPreset;
  shortClipSelectionPreset: ClipSelectionPreset;
  normalClipGuidance: string;
  shortClipGuidance: string;
  normalClipTimeRanges: ClipTimeRange[];
  shortClipTimeRanges: ClipTimeRange[];
  excludeIntroOutro: boolean;
  excludePromotionalContent: boolean;
  selectionPolicy: "fill_requested" | "strict_quality";
  crossTypeOverlapDedupe: boolean;
  heatmapIntervalMode: boolean;
  initialSelectionProvider: "legacy" | "codex";
  enableBoundaryRefinement: boolean;
  boundaryLeadingPaddingSeconds: number;
  boundaryTrailingPaddingSeconds: number;
  maxBoundaryExpansionSeconds: number;
  allowBoundaryExpansionBeyondMaxDuration: boolean;
  burnSubtitles: boolean;
  pauseAfterSelection?: boolean;
  requireClipPlanReview: boolean;
  requireSubtitleReview: boolean;
  maxCharsPerLineShort: number;
  maxCharsPerLineNormal: number;
  maxLines: number;
  minSubtitleDuration: number;
  maxSubtitleDuration: number;
  minGapBetweenSubtitles: number;
  subtitleFontName?: string;
  subtitleFontSize?: number;
  subtitleOutline?: number;
  subtitleLowerMargin?: number;
  subtitleAlignment?: number;
  subtitlePrimaryColor?: string;
  subtitleOutlineColor?: string;
  shortSubtitleFontName?: string;
  shortSubtitleFontSize?: number;
  shortSubtitleOutline?: number;
  shortSubtitleLowerMargin?: number;
  shortSubtitleAlignment?: number;
  shortSubtitleXPercent?: number;
  shortSubtitleYPercent?: number;
  shortSubtitlePrimaryColor?: string;
  shortSubtitleOutlineColor?: string;
  normalSubtitleFontName?: string;
  normalSubtitleFontSize?: number;
  normalSubtitleOutline?: number;
  normalSubtitleLowerMargin?: number;
  normalSubtitleAlignment?: number;
  normalSubtitleXPercent?: number;
  normalSubtitleYPercent?: number;
  normalSubtitlePrimaryColor?: string;
  normalSubtitleOutlineColor?: string;
  shortLayout: "auto" | "face_tracking_crop" | "center_crop" | "blur_background";
  shortOverlayTitleMode: "auto" | "always" | "high_quality_only" | "never";
  shortTopBannerEnabled: boolean;
  shortTopBannerAssetId?: string;
  shortBottomBannerAssetId?: string;
  shortBannerPresetName?: string;
  shortBottomBannerEnabled: boolean;
  enableTranscriptPostProcessing?: boolean;
  transcriptNormalizeUnicode?: boolean;
  transcriptNormalizeWhitespace?: boolean;
  transcriptNormalizePunctuation?: boolean;
  transcriptNormalizeFullwidth?: boolean;
  useDefaultTranscriptDictionary?: boolean;
  transcriptReplacements?: Record<string, string>;
  whisperModelSize: "base" | "small" | "medium" | "large-v3" | "turbo";
  transcriptionLanguage: "ja";
  transcriptionDevice: "auto" | "cpu" | "cuda";
  transcriptionComputeType: "auto" | "int8" | "float16" | "int8_float16";
  youtubeSourceTitle: string;
  youtubeSourceUrl: string;
  youtubePostingProfile: YouTubePostingProfile;
};

export type VideoUploadResponse = {
  videoId: string;
  filename: string;
};

export type StorageStatusResponse = {
  storageBytes: number;
  storageLimitBytes: number;
  diskFreeBytes: number;
  diskTotalBytes: number;
  diskFreePercent: number;
  warning: boolean;
  reasons: string[];
  cleanupEligibleJobs: number;
  cleanupEligibleVideos: number;
};

export type StorageCleanupResponse = {
  removedJobs: number;
  removedVideos: number;
  removedFiles: number;
  reclaimedBytes: number;
  errors: string[];
};

export type CompletedVideoReeditResponse = {
  jobId: string;
  exportId: string;
  matchedClipId: string | null;
  clipType: "normal" | "short";
  title: string;
  reviewState: string;
};

export type JobCreateResponse = {
  jobId: string;
  status: JobStatus;
};

export type JobError = {
  code: string;
  message: string;
};

export type JobStatusDetails = Record<string, unknown> & {
  humanSubtitleReviewRequired?: boolean;
  automationMode?: AutomationMode;
  automationEffectiveMode?: AutomationMode;
  automationGateState?: AutomationGateState;
  automationGateStage?: AutomationGateStage;
  automationGateOutcome?: AutomationGateOutcome;
  automationGateReasonCodes?: string[];
  automationGateAttentionClipIds?: string[];
  automationGateAutoPassedClips?: number;
  automationGateAttentionClips?: number;
  initialSelectionProvider?: "legacy" | "codex";
  codexInitialSelectionSummaryAvailable?: boolean;
  codexInitialSelectionPhase?: "initial" | "reselection" | string | null;
  codexInitialSelectionStatus?: string | null;
  codexInitialSelectionFallbackUsed?: boolean;
  codexInitialSelectionFallbackReason?: string | null;
  codexInitialSelectionError?: string | null;
  codexInitialSelectionRequestedNormalCount?: number | null;
  codexInitialSelectionRequestedShortCount?: number | null;
  codexInitialSelectionSelectedNormalCount?: number | null;
  codexInitialSelectionSelectedShortCount?: number | null;
  codexInitialSelectionRetryCount?: number | null;
  codexInitialSelectionAttemptCount?: number | null;
  codexInitialSelectionAttempt?: number | null;
  codexInitialSelectionHostErrorCode?: string | null;
  codexInitialSelectionErrorCode?: string | null;
  codexInitialSelectionErrorMessage?: string | null;
  codexInitialSelectionPromptVersion?: string | null;
  codexInitialSelectionRequestId?: string | null;
};

export type JobStatusResponse = {
  id: string;
  status: JobStatus;
  progress: number;
  currentStep: string;
  details: JobStatusDetails;
  error: JobError | null;
};

export type ResultExportItem = {
  thumbnailDesign?: NormalThumbnailStyle["design"];
  thumbnailCanUseCustomBackground?: boolean;
  thumbnailTextStyles?: ThumbnailTextStyles | null;
  thumbnailKicker?: string;
  thumbnailLine1?: string;
  thumbnailLine2?: string;
  thumbnailCropMode?: "standard" | "close";
  thumbnailSubjectPlacement?: ThumbnailSubjectPlacement;
  id: string;
  type: ExportType;
  candidateId: string | null;
  title: string;
  titleSource: string | null;
  titleCandidates: PostTitleCandidate[];
  recommendedTitleId: string | null;
  selectedTitleId: string | null;
  youtubeDescription: string;
  youtubeHashtags: string[];
  youtubeTags: string[];
  descriptionEvidenceSegmentIds: string[];
  postMetadataSource: string | null;
  duration: number;
  score: number;
  finalScore: number | null;
  ruleScore: number | null;
  aiScore: number | null;
  selectionReason: string | null;
  belowQualityThreshold: boolean | null;
  qualityWarning: string | null;
  openaiScoreSource: string | null;
  boundaryRefined: boolean | null;
  overlayTitleExpected: boolean | null;
  overlayTitleRendered: boolean | null;
  start: number | null;
  end: number | null;
  originalStart: number | null;
  originalEnd: number | null;
  refinedStart: number | null;
  refinedEnd: number | null;
  resolution: {
    width?: number | null;
    height?: number | null;
    source?: string | null;
  } | null;
  auditWarnings: string[];
  subtitlePath: string | null;
  subtitleUrl: string | null;
  metadataPath: string | null;
  metadataUrl: string | null;
  videoUrl: string;
  downloadUrl: string;
  thumbnailUrl: string | null;
  thumbnailDownloadUrl: string | null;
  thumbnailStatus: "not_generated" | "generating" | "ready" | "failed" | null;
  thumbnailErrorCode?: string | null;
  thumbnailFilename: string | null;
  downloadFilename?: string | null;
  downloadNameTruncated?: boolean;
  thumbnailFrameSeconds: number | null;
  thumbnailSubjectAnchorX: number | null;
  thumbnailRenderRevision: number;
  thumbnailSubjectSource?: "video" | "asset" | "legacy";
  thumbnailSubjectReason?: string | null;
  thumbnailFrameCandidateId?: string | null;
  thumbnailSubjectFaceIndex?: number | null;
  thumbnailSubjectPoint?: ThumbnailSubjectPoint | null;
  thumbnailCharacterAssetId?: string | null;
  thumbnailEmotion?: import("./characterAssets").CharacterEmotion | null;
  thumbnailEmotionReason?: string | null;
  thumbnailEmotionSelectionSource?: string | null;
  thumbnailWarnings?: string[];
};

export type ThumbnailFrameCandidate = { id: string; second: number; score: number; closeAvailable: boolean; imageUrl: string };
export type ThumbnailCandidateState = { state: "idle" | "queued" | "ready" | "failed"; candidates: ThumbnailFrameCandidate[]; reason?: string | null };

export type ThumbnailPerson = { index: number; x: number; y: number; width: number; height: number; closeAvailable: boolean };

/** A face center tapped on the saved still, 0-1 of its width and height. */
export type ThumbnailSubjectPoint = { x: number; y: number };

export type ThumbnailSubjectSelection = {
  frameCandidateId?: string;
  /** Person inside the saved still; 0 or absent is the automatic choice. */
  subjectFaceIndex?: number;
  /** Overrides subjectFaceIndex when set. */
  subjectPoint?: ThumbnailSubjectPoint;
  subjectSource: "video" | "asset";
  characterAssetId?: string;
  emotion?: import("./characterAssets").CharacterEmotion;
};

export type ThumbnailRegenerationResponse = {
  exportId: string;
  status: "generating";
  revision: number;
};

export type ThumbnailSubjectPlacement = {
  scale: number;
  offsetX: number;
  offsetY: number;
};

export type JobAuditSummary = {
  available: boolean;
  generatedNormalCount: number | null;
  generatedShortCount: number | null;
  clipsRequiringHumanVisualInspectionCount: number | null;
  warningsByType: Record<string, Record<string, number>>;
  warningCounts: Record<string, number>;
};

export type JobResultsResponse = {
  publication?: PublicationSummary | null;
  jobId: string;
  zipDownloadUrl: string;
  canReopenForEditing: boolean;
  reeditSourceJobId: string | null;
  auditSummary: JobAuditSummary | null;
  normalClips: ResultExportItem[];
  shorts: ResultExportItem[];
};

export type SubtitleReviewSegment = {
  clipScoped?: boolean;
  words?: import("./subtitleTiming").SubtitleWord[] | null;
  repaired?: boolean;
  repairWindows?: { start: number; end: number }[];
  sourceIndices?: number[];
  preserveSegmentation?: boolean;
  singleLine?: boolean;
  id: string;
  index: number;
  start: number;
  end: number;
  originalText: string;
  text: string;
  confidence: number | null;
  edited: boolean;
  affectedClipIds: string[];
};

export type ThumbnailCopyText = { heading: string; upper: string; lower: string };
export type ThumbnailCopySuggestion = ThumbnailCopyText & {
  id: string; reason: string; evidence: { segmentId: string; quote: string }[];
};
export type ThumbnailCopyState = {
  state: "idle" | "queued" | "generating" | "ready" | "failed";
  subjectName?: string;
  requestId?: string | null; suggestions: ThumbnailCopySuggestion[]; recommendedId?: string | null; error?: string | null;
};

export type SubtitleStructureRequest = {
  edits?: Array<{ segmentId: string; before: string; text: string }>;
  action: "merge" | "split" | "insert" | "insert_at_time" | "delete" | "line";
  segments: Array<{ segmentId: string; before: string; text: string }>;
  clipId?: string;
  start?: number;
  end?: number;
  text?: string;
  splitOffset?: number;
  splitTime?: number;
  insertPosition?: "before" | "after";
  singleLine?: boolean;
};

export type ClipTextFontPreset =
  | "chikara_yowaku" | "keifont" | "mushin" | "ankoku_zonji" | "killgo_nb" | "tanuki_magic"
  | "genei_kiwami_go" | "genei_mono_go" | "genei_antique"
  | "gochi_kakutto" | "nikkyou_sans"
  | "sans"
  | "sans_bold"
  | "noto_black"
  | "heavy"
  | "mplus_extrabold"
  | "mplus_rounded_extrabold"
  | "chikara"
  | "dela_gothic"
  | "corporate_logo"
  | "serif"
  | "mono";

export type ClipTextStyle = {
  fontPreset: ClipTextFontPreset | null;
  fontName: string | null;
  bold: boolean | null;
  fontSize: number;
  primaryColor: string;
  outlineColor: string;
  outlineWidth: number;
  outerOutlineWidth?: number;
  outerOutlineColor?: string;
  xPercent: number;
  yPercent: number;
  positionMode: "explicit" | "layout";
};

export type ResolvedClipTextStyle = {
  fontPreset: ClipTextFontPreset | null;
  fontName: string;
  fontSize: number;
  primaryColor: string;
  outlineColor: string;
  outlineWidth: number;
  outerOutlineWidth?: number;
  outerOutlineColor?: string;
  shadow: number;
  bold: boolean;
  alignment: number;
  marginX: number;
  marginV: number;
  xPercent: number;
  yPercent: number;
  positionMode: "explicit" | "layout";
  positionOverride: boolean;
};

export type OverlayLayoutNotice = { role: string; start: number; end: number; text: string; failed: boolean;
  boundary: string; overflowPx: number; fontSizeBefore: number; fontSizeAfter: number; shiftPx: number };

export type SubtitleStyleOverride = { start: number; end: number; style: Partial<ClipTextStyle>; styleVersion?: number; layoutAdjustment?: Partial<ClipTextStyle>; layoutAdjustmentInput?: string };

export type SelectionReviewWarning = { code: string; message: string; scope: "clip"; start: number; end: number };

export type SubtitleReviewClip = {
  overlayLayoutNotices?: OverlayLayoutNotice[];
  selectionWarnings?: SelectionReviewWarning[];
  automaticDecisionState?: "idle" | "queued" | "generating" | "ready" | "failed";
  automaticDecisionError?: string | null;
  automaticDecisionInputs?: Record<string, string>;
  automaticDecisionTargets?: string[] | null;
  automaticDecisionRevision?: string | null;
  manualDecisionFields?: string[];
  subtitleStyles?: SubtitleStyleOverride[];
  id: string;
  type: ExportType;
  title: string;
  publicationTitle?: string | null;
  titleCandidates: PostTitleCandidate[];
  recommendedTitleId: string | null;
  selectedTitleId: string | null;
  youtubeDescription: string;
  youtubeHashtags: string[];
  youtubeTags: string[];
  descriptionEvidenceSegmentIds: string[];
  postMetadataSource: string | null;
  postMetadataRevisionHash: string | null;
  originalTitle: string | null;
  titleEdited: boolean;
  overlayTitleExpected: boolean;
  hookText: string;
  hookDurationSeconds: number;
  hookSceneStart: number | null;
  hookSceneEnd: number | null;
  thumbnailKicker: string;
  thumbnailLine1: string;
  thumbnailLine2: string;
  thumbnailFrameSeconds: number | null;
  titleStyle: ClipTextStyle | null;
  hookStyle: ClipTextStyle | null;
  subtitleStyle: ClipTextStyle | null;
  framingOffsetX: number;
  framingOffsetY: number;
  framingZoom: number;
  previewFraming?: {
    framing_offset_x: number;
    framing_offset_y: number;
    framing_zoom: number;
    short_layout: ClipSettings["shortLayout"] | null;
  } | null;
  shortLayout?: "auto" | "face_tracking_crop" | "center_crop" | "blur_background" | null;
  resolvedTitleStyle: ResolvedClipTextStyle | null;
  resolvedHookStyle: ResolvedClipTextStyle | null;
  resolvedSubtitleStyle: ResolvedClipTextStyle | null;
  resolvedDefaultTitleStyle: ResolvedClipTextStyle | null;
  resolvedDefaultHookStyle: ResolvedClipTextStyle | null;
  resolvedDefaultSubtitleStyle: ResolvedClipTextStyle | null;
  subtitleMaxCharsPerLine: number | null;
  subtitleMaxLines: number | null;
  subtitleMinDurationSeconds: number | null;
  subtitleMaxDurationSeconds: number | null;
  subtitleMinGapSeconds: number | null;
  previewWidth: number | null;
  previewHeight: number | null;
  start: number;
  end: number;
  duration: number;
  previewState: "stale" | "queued" | "rendering" | "ready" | "failed";
  previewDeferred?: boolean;
  previewSpecHash: string | null;
  previewError: string | null;
  previewVideoUrl: string | null;
  livePreviewSpecHash: string | null;
  livePreviewVideoUrl: string | null;
  livePreviewHookDurationSeconds?: number | null;
  segmentIds: string[];
  confirmed: boolean;
  editedSegmentCount: number;
};

export type SubtitleReviewDocument = {
  finalInspectionError?: string;
  characterPresetName?: string | null;
  renderClipIds?: string[] | null;
  subtitleOnlyAuto?: boolean;
  automaticStopReasons?: string[];
  pendingSubtitleClipIds?: string[];
  previewGeneration?: string | null;
  hasSavedReviewChanges?: boolean | null;
  returnToClipPlanAllowed?: boolean;
  version: number;
  jobId: string;
  state: "awaiting_review" | "render_queued" | "rendering" | "completed";
  renderRevision: number;
  reopenedAt: string | null;
  reeditSourceJobId: string | null;
  reeditSourceClipId: string | null;
  sourceVideoUrl: string;
  renderMode: string;
  shortMaxDuration: number;
  shortOverlayTitleMode: "auto" | "always" | "high_quality_only" | "never";
  shortLayout: ClipSettings["shortLayout"];
  shortTopBannerEnabled: boolean;
  shortBottomBannerEnabled: boolean;
  clips: SubtitleReviewClip[];
  segments: SubtitleReviewSegment[];
  confirmedClipCount: number;
  totalClipCount: number;
  editedSegmentCount: number;
  createdAt: string;
  updatedAt: string;
};

export type SubtitleReviewShortBannerSettings = Pick<
  SubtitleReviewDocument,
  "shortLayout" | "shortTopBannerEnabled" | "shortBottomBannerEnabled"
> & { shortTopBannerAssetId?: string; shortBottomBannerAssetId?: string; characterPresetName?: string };

export type SubtitleReviewClipFramingUpdateRequest = Pick<
  SubtitleReviewClip,
  "framingOffsetX" | "framingOffsetY" | "framingZoom"
> & { shortLayout?: SubtitleReviewDocument["shortLayout"] };

export type SubtitleReviewFinalizeResponse = {
  jobId: string;
  status: JobStatus;
};

export type TitleHookSuggestion = {
  id: string;
  intent: PostTitleIntent;
  publicationTitle: string;
  overlayTitle: string;
  hookText: string;
  hookDurationSeconds: number;
  hookSceneStart: number | null;
  hookSceneEnd: number | null;
  thumbnailKicker: string;
  thumbnailLine1: string;
  thumbnailLine2: string;
  thumbnailFrameSeconds: number | null;
  reason: string;
  evidenceSegmentIds: string[];
};

export type TitleHookSuggestionResponse = {
  clipId: string;
  state: "queued" | "generating" | "ready" | "failed";
  inputHash: string | null;
  draftHash?: string | null;
  revisionHash?: string | null;
  model: string | null;
  provider: string | null;
  threadId?: string | null;
  recommendedSuggestionId: string | null;
  youtubeDescription: string;
  hashtags: string[];
  descriptionEvidenceSegmentIds: string[];
  suggestions: TitleHookSuggestion[];
  error: string | null;
  generatedAt: string | null;
};

export type ClipPlanClip = {
  publicationDecision?: "publish" | "skip" | "unknown" | null;
  id: string;
  type: ExportType;
  title: string;
  start: number;
  end: number;
  duration: number;
  previewVideoUrl: string | null;
  transcriptExcerpt: string;
  finalScore: number | null;
  ruleScore: number | null;
  aiScore: number | null;
  selectionReason: string | null;
  longformReason?: string;
  boundaryRefined: boolean;
  recommendedStart: number | null;
  recommendedEnd: number | null;
  manuallyAdjusted: boolean;
  hookSceneStart: number | null;
  hookSceneEnd: number | null;
};

export type ClipPlanDocument = {
  publicationDecisions?: PublicationDecision[];
  requestedTotal?: number | null;
  selectedTotal?: number | null;
  selectedByType?: { normal: number; short: number };
  shortfallReasons?: Record<string, number>;
  minimumShortfall?: Record<string, number>;
  version: number;
  jobId: string;
  state: "preparing" | "manual_editing" | "awaiting_review" | "reselecting" | "approved";
  revision: number;
  boundaryReedit?: boolean;
  sourceVideoUrl: string;
  editorVideoUrl?: string | null;
  sourceDuration: number | null;
  workflowMode?: WorkflowMode;
  clips: ClipPlanClip[];
  settings: ClipSettings;
  createdAt: string;
  updatedAt: string;
};

export type ClipRejectionReason = "no_content" | "missing_context" | "weak_highlight" | "other" | "unspecified";
export type ClipRejectionRequest = { clipId: string; reason: ClipRejectionReason; note?: string | null };
export type ClipRejectionRead = {
  id: string; jobId: string; videoId: string; sourceKey: string | null;
  clipPlanRevision: number; clipId: string; clipType: ExportType;
  start: number; end: number; reason: ClipRejectionReason; note: string | null; createdAt: string;
};

export type ClipPlanReselectionRequest = Pick<
  ClipSettings,
  | "clipAllocationMode"
  | "totalClipCount"
  | "minNormalClipCount"
  | "minShortCount"
  | "normalClipSelectionPreset"
  | "shortClipSelectionPreset"
  | "normalClipGuidance"
  | "shortClipGuidance"
  | "normalMinDuration"
  | "normalMaxDuration"
  | "excludeIntroOutro"
  | "excludePromotionalContent"
  | "selectionPolicy"
  | "heatmapIntervalMode"
> & { excludePreviousSelection?: boolean; keptClipIds?: string[]; rejections?: ClipRejectionRequest[] };

export type ClipPlanActionResponse = {
  jobId: string;
  status: JobStatus;
};

export type ClipPlanBoundaryUpdateRequest = {
  start: number;
  end: number;
  type?: ExportType;
};

export type ClipPlanTypeUpdateRequest = {
  type: ExportType;
};

export type ClipPlanClipCreateRequest = ClipPlanBoundaryUpdateRequest & {
  type: ExportType;
};

export type ClipPlanHookSceneUpdateRequest = {
  start: number | null;
  end: number | null;
};

export type ClipPlanTranscriptSegment = {
  start: number;
  end: number;
  text: string;
  confidence: number | null;
};

export type NormalThumbnailStyle = {
  design: "raden" | "sopia" | "plain" | "custom";
  backgroundAssetId?: string | null;
  backgroundColor: string;
  titleColor: string;
  secondTitleColor: string;
  outlineColor: string;
  textStyles?: ThumbnailTextStyles | null;
};

export type ThumbnailFontPreset = Extract<ClipTextFontPreset,
  "noto_black" | "heavy" | "mplus_extrabold" | "mplus_rounded_extrabold" | "chikara" |
  "chikara_yowaku" | "keifont" | "mushin" | "ankoku_zonji" | "tanuki_magic" |
  "genei_kiwami_go" | "genei_mono_go" | "genei_antique" | "gochi_kakutto" | "nikkyou_sans" |
  "dela_gothic" | "corporate_logo">;
export type ThumbnailTextStyle = { fontPreset: ThumbnailFontPreset; fontSize: number; color: string; autoFit?: boolean; offsetX?: number; offsetY?: number };
export type ThumbnailTextStyles = { heading: ThumbnailTextStyle; upper: ThumbnailTextStyle; lower: ThumbnailTextStyle };
export type ThumbnailTextRegion = { x: number; y: number; width: number; height: number; targetCenterX: number };
export type ThumbnailTextRegions = Partial<Record<keyof ThumbnailTextStyles, ThumbnailTextRegion>>;


export type PublicationDecision = {
  candidateId: string; type: ExportType; start: number; end: number; title: string;
  decision: "publish" | "skip" | "unknown"; source: "automatic" | "manual";
  policyVersion: string; reasons: string[]; originalDecision?: "publish" | "skip" | "unknown" | null;
  evidence: { score?: number | null; scoreSource?: string | null; charactersPerSecond?: number | null;
    hardGatePassed?: boolean | null; selectionReason?: string | null; transcriptHash?: string | null };
};
export type PublicationSummary = {
  outcome: "publish" | "partial" | "no_publication" | "needs_review";
  policyVersion: string; selectedCount: number; criteriaValidated: false; decisions: PublicationDecision[];
};
