# AutoClipper Web Status

## 運用メモ

日付のない既存節は初期の記録を原文のまま残しています。現在の運用では以下と10月以降の記録を参照してください。

- 有料のOpenAI Platform APIは使わず、AI選定・文言生成はChatGPTログインのCodex経路を使います。冒頭に残るAPI採点・キー受け渡しの記述は当時の状態です。[元の記録（task-166）](docs/status_archive/STATUS_2026-09.md#2026-09-30-jst-有料platform-apiの呼び出し経路を削除task-166)。
- キルゴUかなNBはローカル限定で、別PCへの同梱やイメージ配布をしません。[元の記録（ローカル限定フォント）](docs/status_archive/STATUS_2026-09.md#2026-09-07-字幕1件ごとの書式二重縁取りショート顔アップ)。
- 同じ元動画の使用済み区間の台帳はジョブ削除後も残ります。過去と動画尺が1秒超異なる場合は`source_history_timeline_changed`で停止します。同じ尺の編集による時間ずれは検出対象外です。[元の記録（使用済み区間）](docs/status_archive/STATUS_2026-09.md#2026-09-11-同じ元動画の再アップロード時に使用済み区間を除外)。
- 字幕確認から尺調整へ戻る際、未保存の変更があると移動できません。保存済みの字幕・タイトル・フック・書式を保持し、尺が変わったclipの確認状態とプレビューを更新します。[元の記録（尺調整）](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-字幕編集から尺調整へ戻る導線を追加)。

## 目的

AutoClipper Web の開発状態、実装履歴、修正履歴、仕様変更、未解決事項をタスク単位で記録する。

## 現在状態

- Task 01 Repository scaffold の実装完了。
- Git repository 初期化と GitHub remote 接続完了。
- GitHub Actions backend ruff F401 修正完了。
- Docker Desktop 導入と docker compose 起動検証完了。
- Task 17 Runtime verification and real video E2E hardening の実装完了。
- Task 18 Real sample video E2E validation の実装完了。
- Task 19 Real spoken-video E2E without fixture transcript の実装完了。
- Task 20 Add early failure for silent or unusable audio の実装完了。
- Task 21 Add generation diagnostic summaries の実装完了。
- Task 22 Make normal clip duration settings configurable from UI/API の実装完了。
- 初期 FastAPI backend data model / API routes の実装完了。
- RQ worker と real AutoClipper pipeline の実装完了。
- Next.js frontend upload flow の実装完了。
- FFmpeg / ffprobe wrapper の実装完了。
- faster-whisper transcription wrapper の実装完了。
- scene/audio feature extraction wrapper の実装完了。
- candidate generation の実装完了。
- rule-based scoring / candidate deduplication の実装完了。
- OpenAI Structured Outputs candidate scoring の実装完了。
- quality gate / final candidate selection の実装完了。
- ASS subtitle generation の実装完了。
- selected normal candidates to FFmpeg rendering の実装完了。
- automatic short rendering の実装完了。
- app hardening の実装完了。
- CI / Codex運用ルール の実装完了。
- OpenAI API key の docker compose pass-through 設定完了。
- 実動画処理のend-to-end worker pipeline連結を実装済み。

## 実装履歴

- 2026-06-28: GitHub repo 初期化、remote接続、初回pushを実施。`.gitignore` に `*.tsbuildinfo` を追加。
- 2026-06-28: Next.js + TypeScript + Tailwind frontend scaffold を作成。
- 2026-06-28: FastAPI backend scaffold と `/health` / `/api/health` を作成。
- 2026-06-28: `docker-compose.yml` に backend / frontend / redis を定義。
- 2026-06-28: `storage/uploads`, `storage/temp`, `storage/outputs` を作成。
- 2026-06-28: SQLite-backed `Video` / `Job` / `ExportItem` モデルと初期 API routes を作成。
- 2026-06-28: RQ worker と dummy AutoClipper job を作成。fake exports と ZIP を生成。
- 2026-06-28: `/upload`、`/jobs/[jobId]`、`/results/[jobId]` と upload flow components を作成。
- 2026-06-28: FFmpeg / ffprobe wrappers を作成。metadata probe、audio extraction、normal render、short render の command construction を追加。
- 2026-06-28: faster-whisper transcription wrapper と transcription engine interface を作成。
- 2026-06-28: scene detection、silence detection、audio features、black screen quality wrappers を作成。
- 2026-06-28: short / normal candidate generation と boundary merge helper を作成。
- 2026-06-28: rule-based scoring と candidate deduplication を作成。
- 2026-06-28: OpenAI Structured Outputs scoring、retry、cache、batch scoring を作成。
- 2026-06-28: quality gate と final candidate selection、`selected_clips.json` 保存を作成。
- 2026-06-28: ASS subtitle generation を作成。選定済み clip ごとの ASS 保存に対応。
- 2026-06-28: selected normal candidates をFFmpeg renderへ接続し、`ExportItem` 作成に対応。
- 2026-06-28: automatic short rendering を作成。face tracking / center crop / blur background fallback と `ExportItem` 作成に対応。
- 2026-06-28: dummy worker enqueue を real AutoClipper pipeline enqueue へ差し替え。中間JSON、render、metadata、ZIP生成を連結。
- 2026-06-28: known failure error codes、upload validation、temp cleanup、OpenAI fallback、failed UI表示を追加。
- 2026-06-28: GitHub Actions CI、backend ruff、frontend build、Codex運用ルールを追加。
- 2026-06-28: `OPENAI_API_KEY` を backend / worker コンテナへ渡す docker compose 設定を追加。
- 2026-06-28: Docker Desktop を導入し、`docker compose up -d --build` で backend / frontend / redis / worker 起動を確認。
- 2026-06-28: `scripts/smoke_runtime.py` と runtime README を追加し、Docker runtime / ffmpeg / ffprobe / shared storage smoke を実装。
- 2026-06-28: `scripts/generate_sample_video.py` と `scripts/e2e_sample_video.py` を追加し、synthetic MP4 の real runtime E2E 導線を実装。
- 2026-06-28: `scripts/e2e_real_video.py` を追加し、ユーザー supplied spoken video の faster-whisper E2E 導線を実装。
- 2026-06-28: silent / unusable audio と unusable transcript の早期失敗を worker pipeline に追加。
- 2026-06-28: completed / failed job の generation diagnostic summary JSON 出力を追加。
- 2026-06-28: normal / short duration settings を API schema、UI、E2E script から指定可能にした。

## 修正履歴

- 2026-06-28: GitHub Actions backend ruff F401 failure を修正。
- 2026-06-28: Git 初回commit対象から TypeScript incremental build artifact を除外。
- 2026-06-28: `OPENAI_API_KEY` が `.env` にある前提で、`docker-compose.yml` の backend / worker environment に `${OPENAI_API_KEY}` を追加。

## 仕様変更履歴

未記録。

## 未解決事項

- `npm audit --omit=dev` は Next.js 最新 `16.2.9` 内包 PostCSS 由来の moderate 警告あり。現時点で通常更新では解消不可。

## 更新ルール

- 変更時は必ずこのファイルを更新する。
- 新しい作業は `## YYYY-MM-DD ...` 見出しで追記する。
- 目的、変更ファイル、検証結果、未解決事項を短く残す。
- 秘密情報、API key、個人情報は書かない。

## アーカイブ索引

2026-09-30以前の作業記録を月別に保存しています。各月の見出し一覧は元の記録順です。

### [2026-06（40件）](docs/status_archive/STATUS_2026-06.md)

<details>
<summary>見出し一覧（40件）</summary>

- [2026-06-28 Task 01 Repository scaffold](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-01-repository-scaffold)
- [2026-06-28 Initial FastAPI data model and API routes](docs/status_archive/STATUS_2026-06.md#2026-06-28-initial-fastapi-data-model-and-api-routes)
- [2026-06-28 RQ worker and dummy AutoClipper job](docs/status_archive/STATUS_2026-06.md#2026-06-28-rq-worker-and-dummy-autoclipper-job)
- [2026-06-28 Next.js frontend upload flow](docs/status_archive/STATUS_2026-06.md#2026-06-28-nextjs-frontend-upload-flow)
- [2026-06-28 FFmpeg and ffprobe wrappers](docs/status_archive/STATUS_2026-06.md#2026-06-28-ffmpeg-and-ffprobe-wrappers)
- [2026-06-28 faster-whisper transcription wrapper](docs/status_archive/STATUS_2026-06.md#2026-06-28-faster-whisper-transcription-wrapper)
- [2026-06-28 Scene and audio feature extraction](docs/status_archive/STATUS_2026-06.md#2026-06-28-scene-and-audio-feature-extraction)
- [2026-06-28 Candidate generation](docs/status_archive/STATUS_2026-06.md#2026-06-28-candidate-generation)
- [2026-06-28 Rule scoring and candidate deduplication](docs/status_archive/STATUS_2026-06.md#2026-06-28-rule-scoring-and-candidate-deduplication)
- [2026-06-28 OpenAI Structured Outputs candidate scoring](docs/status_archive/STATUS_2026-06.md#2026-06-28-openai-structured-outputs-candidate-scoring)
- [2026-06-28 Quality gate and final candidate selection](docs/status_archive/STATUS_2026-06.md#2026-06-28-quality-gate-and-final-candidate-selection)
- [2026-06-28 ASS subtitle generation](docs/status_archive/STATUS_2026-06.md#2026-06-28-ass-subtitle-generation)
- [2026-06-28 Selected normal candidates to FFmpeg rendering](docs/status_archive/STATUS_2026-06.md#2026-06-28-selected-normal-candidates-to-ffmpeg-rendering)
- [2026-06-28 Automatic short rendering](docs/status_archive/STATUS_2026-06.md#2026-06-28-automatic-short-rendering)
- [2026-06-28 Real AutoClipper worker pipeline](docs/status_archive/STATUS_2026-06.md#2026-06-28-real-autoclipper-worker-pipeline)
- [2026-06-28 App hardening](docs/status_archive/STATUS_2026-06.md#2026-06-28-app-hardening)
- [2026-06-28 CI and Codex operation rules](docs/status_archive/STATUS_2026-06.md#2026-06-28-ci-and-codex-operation-rules)
- [2026-06-28 GitHub initial repository setup](docs/status_archive/STATUS_2026-06.md#2026-06-28-github-initial-repository-setup)
- [2026-06-28 CI ruff F401 fix](docs/status_archive/STATUS_2026-06.md#2026-06-28-ci-ruff-f401-fix)
- [2026-06-28 Docker Desktop install and compose verification](docs/status_archive/STATUS_2026-06.md#2026-06-28-docker-desktop-install-and-compose-verification)
- [2026-06-28 Task 17 Runtime verification and real video E2E hardening](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-17-runtime-verification-and-real-video-e2e-hardening)
- [2026-06-28 Task 18 Real sample video E2E validation](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-18-real-sample-video-e2e-validation)
- [2026-06-28 Task 19 Real spoken-video E2E without fixture transcript](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-19-real-spoken-video-e2e-without-fixture-transcript)
- [2026-06-28 Task 20 Add early failure for silent or unusable audio](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-20-add-early-failure-for-silent-or-unusable-audio)
- [2026-06-28 Task 21 Add generation diagnostic summaries](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-21-add-generation-diagnostic-summaries)
- [2026-06-28 Task 22 Make normal clip duration settings configurable from UI/API](docs/status_archive/STATUS_2026-06.md#2026-06-28-task-22-make-normal-clip-duration-settings-configurable-from-uiapi)
- [2026-06-29 Task 23 Separate Hard Gate and Soft Score Selection](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-23-separate-hard-gate-and-soft-score-selection)
- [2026-06-29 Task 24 10-minute real video E2E validation](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-24-10-minute-real-video-e2e-validation)
- [2026-06-29 Task 25 OpenAI Structured Outputs scoring real API validation](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-25-openai-structured-outputs-scoring-real-api-validation)
- [2026-06-29 OpenAI scoring default model correction](docs/status_archive/STATUS_2026-06.md#2026-06-29-openai-scoring-default-model-correction)
- [2026-06-29 Task 26 30-minute real video E2E validation](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-26-30-minute-real-video-e2e-validation)
- [2026-06-29 Task 27 Improve selection count fulfillment and overlap diversity](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-27-improve-selection-count-fulfillment-and-overlap-diversity)
- [2026-06-29 Task 28: 30-minute high_quality limited OpenAI scoring E2E](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-28-30-minute-high_quality-limited-openai-scoring-e2e)
- [2026-06-29 Task 29: Ensure OpenAI scoring affects final selection](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-29-ensure-openai-scoring-affects-final-selection)
- [2026-06-29 Task 30: Add low_cost vs high_quality comparison report](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-30-add-low_cost-vs-high_quality-comparison-report)
- [2026-06-29 Task 31: Bounded streaming candidate generation for long videos](docs/status_archive/STATUS_2026-06.md#2026-06-29-task-31-bounded-streaming-candidate-generation-for-long-videos)
- [2026-06-30 Task 32: 58-minute full render E2E validation](docs/status_archive/STATUS_2026-06.md#2026-06-30-task-32-58-minute-full-render-e2e-validation)
- [2026-06-30 Task 33: Output quality audit and review report](docs/status_archive/STATUS_2026-06.md#2026-06-30-task-33-output-quality-audit-and-review-report)
- [2026-06-30 Task 35: Improve subtitle readability and reduce subtitle density warnings](docs/status_archive/STATUS_2026-06.md#2026-06-30-task-35-improve-subtitle-readability-and-reduce-subtitle-density-warnings)
- [2026-06-30 Task 35b: Validate subtitle burn-in after readability improvements](docs/status_archive/STATUS_2026-06.md#2026-06-30-task-35b-validate-subtitle-burn-in-after-readability-improvements)

</details>

### [2026-07（74件）](docs/status_archive/STATUS_2026-07.md)

<details>
<summary>見出し一覧（74件）</summary>

- [2026-07-01 Task 35c: Validate overlay title burn-in for high_quality shorts](docs/status_archive/STATUS_2026-07.md#2026-07-01-task-35c-validate-overlay-title-burn-in-for-high_quality-shorts)
- [2026-07-01 Task 34: Fix title fallback and propagation](docs/status_archive/STATUS_2026-07.md#2026-07-01-task-34-fix-title-fallback-and-propagation)
- [2026-07-01 Task 36a: Move subtitle sidecar files away from rendered MP4 files](docs/status_archive/STATUS_2026-07.md#2026-07-01-task-36a-move-subtitle-sidecar-files-away-from-rendered-mp4-files)
- [2026-07-02 Task 36: Improve abrupt start and end boundaries](docs/status_archive/STATUS_2026-07.md#2026-07-02-task-36-improve-abrupt-start-and-end-boundaries)
- [2026-07-02 Task 37: Clarify short overlay title policy and audit semantics](docs/status_archive/STATUS_2026-07.md#2026-07-02-task-37-clarify-short-overlay-title-policy-and-audit-semantics)
- [2026-07-02 Task 38: Display clip metadata and audit warnings in results UI](docs/status_archive/STATUS_2026-07.md#2026-07-02-task-38-display-clip-metadata-and-audit-warnings-in-results-ui)
- [2026-07-03 Task 39 v1 release smoke checklist](docs/status_archive/STATUS_2026-07.md#2026-07-03-task-39-v1-release-smoke-checklist)
- [2026-07-04 Task 40 v1 release smoke execution](docs/status_archive/STATUS_2026-07.md#2026-07-04-task-40-v1-release-smoke-execution)
- [2026-07-04 v1 implementation status confirmation](docs/status_archive/STATUS_2026-07.md#2026-07-04-v1-implementation-status-confirmation)
- [2026-07-04 high_quality OpenAI smoke execution](docs/status_archive/STATUS_2026-07.md#2026-07-04-high_quality-openai-smoke-execution)
- [2026-07-04 Task 41 short composition improvement](docs/status_archive/STATUS_2026-07.md#2026-07-04-task-41-short-composition-improvement)
- [2026-07-04 Task 42 subtitle mistranscription post-processing](docs/status_archive/STATUS_2026-07.md#2026-07-04-task-42-subtitle-mistranscription-post-processing)
- [2026-07-05 Task 43 no-face short composition fallback improvement](docs/status_archive/STATUS_2026-07.md#2026-07-05-task-43-no-face-short-composition-fallback-improvement)
- [2026-07-05 Task 44 subject-aware short composition](docs/status_archive/STATUS_2026-07.md#2026-07-05-task-44-subject-aware-short-composition)
- [2026-07-05 Task 45 person-aware short composition](docs/status_archive/STATUS_2026-07.md#2026-07-05-task-45-person-aware-short-composition)
- [2026-07-05 Task 46 dialogue-aware short composition](docs/status_archive/STATUS_2026-07.md#2026-07-05-task-46-dialogue-aware-short-composition)
- [2026-07-07 Task 47-75 local sample editing triage](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-47-75-local-sample-editing-triage)
- [2026-07-07 Task 48 configurable subtitle style](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-48-configurable-subtitle-style)
- [2026-07-07 Task 49 subtitle style UI](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-49-subtitle-style-ui)
- [2026-07-07 Task 49b duration input validation fix](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-49b-duration-input-validation-fix)
- [2026-07-07 Task 50 breath-cut deliverable script triage](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-50-breath-cut-deliverable-script-triage)
- [2026-07-07 Task 51 insert-image deliverable script triage](docs/status_archive/STATUS_2026-07.md#2026-07-07-task-51-insert-image-deliverable-script-triage)
- [2026-07-08 Task 52 deliverable helper actual render validation](docs/status_archive/STATUS_2026-07.md#2026-07-08-task-52-deliverable-helper-actual-render-validation)
- [2026-07-09 Task 53 transcript work triage](docs/status_archive/STATUS_2026-07.md#2026-07-09-task-53-transcript-work-triage)
- [2026-07-10 Task 54 normal clip quality warning improvements](docs/status_archive/STATUS_2026-07.md#2026-07-10-task-54-normal-clip-quality-warning-improvements)
- [2026-07-10 Task 55 normal clip warning reduction](docs/status_archive/STATUS_2026-07.md#2026-07-10-task-55-normal-clip-warning-reduction)
- [2026-07-10 Task 56 representative normal warning regeneration check](docs/status_archive/STATUS_2026-07.md#2026-07-10-task-56-representative-normal-warning-regeneration-check)
- [2026-07-10 Task 58 subtitle font selector](docs/status_archive/STATUS_2026-07.md#2026-07-10-task-58-subtitle-font-selector)
- [2026-07-10 Task 59 transcription accuracy benchmark](docs/status_archive/STATUS_2026-07.md#2026-07-10-task-59-transcription-accuracy-benchmark)
- [2026-07-11 Task 60 OpenAI subtitle correction](docs/status_archive/STATUS_2026-07.md#2026-07-11-task-60-openai-subtitle-correction)
- [2026-07-11 Task 61 subtitle correction progress reporting](docs/status_archive/STATUS_2026-07.md#2026-07-11-task-61-subtitle-correction-progress-reporting)
- [2026-07-12 Task 62 local transcript suspicion filter](docs/status_archive/STATUS_2026-07.md#2026-07-12-task-62-local-transcript-suspicion-filter)
- [2026-07-16 Task 62 final 58-minute API replay retry](docs/status_archive/STATUS_2026-07.md#2026-07-16-task-62-final-58-minute-api-replay-retry)
- [2026-07-16 Task 62 excluded-change classification](docs/status_archive/STATUS_2026-07.md#2026-07-16-task-62-excluded-change-classification)
- [2026-07-16 Task 62 P2 targeted rescue signals](docs/status_archive/STATUS_2026-07.md#2026-07-16-task-62-p2-targeted-rescue-signals)
- [2026-07-17 Task 62 P2 OpenAI API connectivity probe](docs/status_archive/STATUS_2026-07.md#2026-07-17-task-62-p2-openai-api-connectivity-probe)
- [2026-07-17 Task 62 P2 final real-API validation](docs/status_archive/STATUS_2026-07.md#2026-07-17-task-62-p2-final-real-api-validation)
- [2026-07-18 Task 63 Windows launcher MVP refresh](docs/status_archive/STATUS_2026-07.md#2026-07-18-task-63-windows-launcher-mvp-refresh)
- [2026-07-18 Task 64 subtitle correction model / reasoning benchmark](docs/status_archive/STATUS_2026-07.md#2026-07-18-task-64-subtitle-correction-model--reasoning-benchmark)
- [2026-07-18 Task 65 default vs none long-form quality audit preparation](docs/status_archive/STATUS_2026-07.md#2026-07-18-task-65-default-vs-none-long-form-quality-audit-preparation)
- [2026-07-19 Task 67 GPU transcription benchmark](docs/status_archive/STATUS_2026-07.md#2026-07-19-task-67-gpu-transcription-benchmark)
- [2026-07-20 Task 66 compact subtitle response schema rejection](docs/status_archive/STATUS_2026-07.md#2026-07-20-task-66-compact-subtitle-response-schema-rejection)
- [2026-07-20 Task 68 local subtitle correction model benchmark](docs/status_archive/STATUS_2026-07.md#2026-07-20-task-68-local-subtitle-correction-model-benchmark)
- [2026-07-21 Task 69 launcher GPU recommended profile](docs/status_archive/STATUS_2026-07.md#2026-07-21-task-69-launcher-gpu-recommended-profile)
- [2026-07-23 Task 70 Windows distribution acceptance](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-70-windows-distribution-acceptance)
- [2026-07-23 Task 71 large-video upload limit](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-71-large-video-upload-limit)
- [2026-07-23 Task 72 upload feedback and subtitle preview](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-72-upload-feedback-and-subtitle-preview)
- [2026-07-23 Task 73 subtitle review workflow](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-73-subtitle-review-workflow)
- [2026-07-23 Task 74 Source Han Sans JP Heavy font](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-74-source-han-sans-jp-heavy-font)
- [2026-07-23 Task 75 output selection and per-type subtitle styles](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-75-output-selection-and-per-type-subtitle-styles)
- [2026-07-23 Task 76 clip-based subtitle review workspace](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-76-clip-based-subtitle-review-workspace)
- [2026-07-23 Task 77 guided clip selection](docs/status_archive/STATUS_2026-07.md#2026-07-23-task-77-guided-clip-selection)
- [2026-07-24 Task 78 subtitle review preview proxies](docs/status_archive/STATUS_2026-07.md#2026-07-24-task-78-subtitle-review-preview-proxies)
- [2026-07-24 Task 79 manual clip time ranges](docs/status_archive/STATUS_2026-07.md#2026-07-24-task-79-manual-clip-time-ranges)
- [2026-07-24 Task 80 clip plan review stage](docs/status_archive/STATUS_2026-07.md#2026-07-24-task-80-clip-plan-review-stage)
- [2026-07-25 Task 81 subtitle style presets](docs/status_archive/STATUS_2026-07.md#2026-07-25-task-81-subtitle-style-presets)
- [2026-07-25 Task 82 clip plan boundary adjustment](docs/status_archive/STATUS_2026-07.md#2026-07-25-task-82-clip-plan-boundary-adjustment)
- [2026-07-26 Task 82 範囲調整欄の表示位置修正](docs/status_archive/STATUS_2026-07.md#2026-07-26-task-82-範囲調整欄の表示位置修正)
- [2026-07-26 Task 82 入力範囲の文字起こし同期](docs/status_archive/STATUS_2026-07.md#2026-07-26-task-82-入力範囲の文字起こし同期)
- [2026-07-26 Task 82 予定確認画面の文字起こし配置](docs/status_archive/STATUS_2026-07.md#2026-07-26-task-82-予定確認画面の文字起こし配置)
- [2026-07-26 Task 83 clip別タイトル・冒頭フック編集](docs/status_archive/STATUS_2026-07.md#2026-07-26-task-83-clip別タイトル冒頭フック編集)
- [2026-07-26 Task 84 完成jobの再編集・再レンダリング](docs/status_archive/STATUS_2026-07.md#2026-07-26-task-84-完成jobの再編集再レンダリング)
- [2026-07-27 Task 85 完成MP4の再アップロード再編集](docs/status_archive/STATUS_2026-07.md#2026-07-27-task-85-完成mp4の再アップロード再編集)
- [2026-07-28 Task 86 clip別タイトル・フック・字幕スタイル](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-86-clip別タイトルフック字幕スタイル)
- [2026-07-28 Task 86 推奨字幕フォント分類](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-86-推奨字幕フォント分類)
- [2026-07-28 Task 86 文字位置プリセット](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-86-文字位置プリセット)
- [2026-07-28 Task 87 ショート冒頭への見せ場複製](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-87-ショート冒頭への見せ場複製)
- [2026-07-28 Task 88 字幕スタイル設定の横長レイアウト化](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-88-字幕スタイル設定の横長レイアウト化)
- [2026-07-28 Task 89 破損動画の事前検出とエラー表示改善](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-89-破損動画の事前検出とエラー表示改善)
- [2026-07-28 Task 90 文字起こし品質検出とGPU自動再試行](docs/status_archive/STATUS_2026-07.md#2026-07-28-task-90-文字起こし品質検出とgpu自動再試行)
- [2026-07-29 Task 91 再編集画面の文字スタイル操作改善](docs/status_archive/STATUS_2026-07.md#2026-07-29-task-91-再編集画面の文字スタイル操作改善)
- [2026-07-29 Task 92 小型文字スタイルプレビューの縮尺修正](docs/status_archive/STATUS_2026-07.md#2026-07-29-task-92-小型文字スタイルプレビューの縮尺修正)
- [2026-07-29 Task 93 字幕確認ヘッダーの省スペース化](docs/status_archive/STATUS_2026-07.md#2026-07-29-task-93-字幕確認ヘッダーの省スペース化)
- [2026-07-29 Task 95 字幕確認画面の全幅領域削減](docs/status_archive/STATUS_2026-07.md#2026-07-29-task-95-字幕確認画面の全幅領域削減)

</details>

### [2026-08（59件）](docs/status_archive/STATUS_2026-08.md)

<details>
<summary>見出し一覧（59件）</summary>

- [2026-08-02 Task 96 YouTube人気区間sidecar連携](docs/status_archive/STATUS_2026-08.md#2026-08-02-task-96-youtube人気区間sidecar連携)
- [2026-08-03 Task 97 GPU workerのCUDAライブラリ欠落修正](docs/status_archive/STATUS_2026-08.md#2026-08-03-task-97-gpu-workerのcudaライブラリ欠落修正)
- [2026-08-03 Task 98 切り抜き予定画面の動画優先配置](docs/status_archive/STATUS_2026-08.md#2026-08-03-task-98-切り抜き予定画面の動画優先配置)
- [2026-08-03 Task 99 切り抜き予定画面の全幅化](docs/status_archive/STATUS_2026-08.md#2026-08-03-task-99-切り抜き予定画面の全幅化)
- [2026-08-03 Task 100 切り抜き予定画面の一画面4列配置](docs/status_archive/STATUS_2026-08.md#2026-08-03-task-100-切り抜き予定画面の一画面4列配置)
- [2026-08-04 Task 101 デスクトップ一括起動](docs/status_archive/STATUS_2026-08.md#2026-08-04-task-101-デスクトップ一括起動)
- [2026-08-04 Task 102 TOP画面の高密度ワークスペース化](docs/status_archive/STATUS_2026-08.md#2026-08-04-task-102-top画面の高密度ワークスペース化)
- [2026-08-04 Task 103 TOP画面の情報整理](docs/status_archive/STATUS_2026-08.md#2026-08-04-task-103-top画面の情報整理)
- [2026-08-04 Task 104 切り抜き予定画面の重複整理と文字起こし誤認識補正](docs/status_archive/STATUS_2026-08.md#2026-08-04-task-104-切り抜き予定画面の重複整理と文字起こし誤認識補正)
- [2026-08-04 Task 105 切り抜き調整パネルの縦幅圧縮](docs/status_archive/STATUS_2026-08.md#2026-08-04-task-105-切り抜き調整パネルの縦幅圧縮)
- [2026-08-05 Task 106 JSON区間モード](docs/status_archive/STATUS_2026-08.md#2026-08-05-task-106-json区間モード)
- [2026-08-06 Task 107 文字起こし言語の日本語固定](docs/status_archive/STATUS_2026-08.md#2026-08-06-task-107-文字起こし言語の日本語固定)
- [2026-08-10 Task 108 ショート上下帯のON/OFF](docs/status_archive/STATUS_2026-08.md#2026-08-10-task-108-ショート上下帯のonoff)
- [2026-08-10 Task 109 上部柄帯OFF時のタイトル保持](docs/status_archive/STATUS_2026-08.md#2026-08-10-task-109-上部柄帯off時のタイトル保持)
- [2026-08-11 Task 110 再選定時のJSON区間モード切替](docs/status_archive/STATUS_2026-08.md#2026-08-11-task-110-再選定時のjson区間モード切替)
- [2026-08-17 Task 111 長尺文字起こし自動復旧と1クリック再処理](docs/status_archive/STATUS_2026-08.md#2026-08-17-task-111-長尺文字起こし自動復旧と1クリック再処理)
- [2026-08-17 Task 112 完成表示一致プレビューと通常・ショート編集分離](docs/status_archive/STATUS_2026-08.md#2026-08-17-task-112-完成表示一致プレビューと通常ショート編集分離)
- [2026-08-17 Task 113 Chrome低高さ表示のプレイヤー操作列修正](docs/status_archive/STATUS_2026-08.md#2026-08-17-task-113-chrome低高さ表示のプレイヤー操作列修正)
- [2026-08-17 Task 114 字幕スタイルの即時プレビュー復旧](docs/status_archive/STATUS_2026-08.md#2026-08-17-task-114-字幕スタイルの即時プレビュー復旧)
- [2026-08-18 Task 115 メインプレイヤーへの即時文字編集統合](docs/status_archive/STATUS_2026-08.md#2026-08-18-task-115-メインプレイヤーへの即時文字編集統合)
- [2026-08-18 Task 116 即時確認後の一括OK保存](docs/status_archive/STATUS_2026-08.md#2026-08-18-task-116-即時確認後の一括ok保存)
- [2026-08-22 Task 117 即時文字プレビューのlibass寸法補正](docs/status_archive/STATUS_2026-08.md#2026-08-22-task-117-即時文字プレビューのlibass寸法補正)
- [2026-08-23 Task 118 通常切り抜きのタイトル・冒頭フック編集](docs/status_archive/STATUS_2026-08.md#2026-08-23-task-118-通常切り抜きのタイトル冒頭フック編集)
- [2026-08-24 Task 119 通常切り抜きの動画内タイトル編集](docs/status_archive/STATUS_2026-08.md#2026-08-24-task-119-通常切り抜きの動画内タイトル編集)
- [2026-08-24 Task 120 通常切り抜き用YouTubeサムネ2枚](docs/status_archive/STATUS_2026-08.md#2026-08-24-task-120-通常切り抜き用youtubeサムネ2枚)
- [2026-08-24 Task 121 normal_01の縦型ショート切り出し](docs/status_archive/STATUS_2026-08.md#2026-08-24-task-121-normal_01の縦型ショート切り出し)
- [2026-08-25 Task 122 元動画から手動作成](docs/status_archive/STATUS_2026-08.md#2026-08-25-task-122-元動画から手動作成)
- [2026-08-25 Task 123 派生ショート専用実装の撤回](docs/status_archive/STATUS_2026-08.md#2026-08-25-task-123-派生ショート専用実装の撤回)
- [2026-08-25 Task 124 字幕確認中のAIタイトル・フック選定](docs/status_archive/STATUS_2026-08.md#2026-08-25-task-124-字幕確認中のaiタイトルフック選定)
- [2026-08-27 Task 125 手動ショートの画角変更と自動人物優先](docs/status_archive/STATUS_2026-08.md#2026-08-27-task-125-手動ショートの画角変更と自動人物優先)
- [2026-08-27 Task 126 完成動画の1本限定再編集・通常からショートへの変換](docs/status_archive/STATUS_2026-08.md#2026-08-27-task-126-完成動画の1本限定再編集通常からショートへの変換)
- [2026-08-27 Task 127 旧再編集Jobの1本分離互換](docs/status_archive/STATUS_2026-08.md#2026-08-27-task-127-旧再編集jobの1本分離互換)
- [2026-08-27 Task 128 ショート帯の安全領域とclip別画角調整](docs/status_archive/STATUS_2026-08.md#2026-08-27-task-128-ショート帯の安全領域とclip別画角調整)
- [2026-08-27 Task 129 字幕編集previewの重なり解消・タイトル／フック手動2行](docs/status_archive/STATUS_2026-08.md#2026-08-27-task-129-字幕編集previewの重なり解消タイトルフック手動2行)
- [2026-08-28 storage容量整理](docs/status_archive/STATUS_2026-08.md#2026-08-28-storage容量整理)
- [2026-08-28 完了済みJobのsource-only整理](docs/status_archive/STATUS_2026-08.md#2026-08-28-完了済みjobのsource-only整理)
- [2026-08-28 完成済みID146 project退避](docs/status_archive/STATUS_2026-08.md#2026-08-28-完成済みid146-project退避)
- [2026-08-28 Git履歴MP4除去](docs/status_archive/STATUS_2026-08.md#2026-08-28-git履歴mp4除去)
- [2026-08-28 新規作業前source-only全整理](docs/status_archive/STATUS_2026-08.md#2026-08-28-新規作業前source-only全整理)
- [2026-08-28 AutoClipper保存ライフサイクル改善](docs/status_archive/STATUS_2026-08.md#2026-08-28-autoclipper保存ライフサイクル改善)
- [2026-08-28 Docker Desktop更新後の再確認](docs/status_archive/STATUS_2026-08.md#2026-08-28-docker-desktop更新後の再確認)
- [2026-08-28 loopback容量表示・archive filename修復](docs/status_archive/STATUS_2026-08.md#2026-08-28-loopback容量表示archive-filename修復)
- [2026-08-28 Windows LauncherのGPU起動待機短縮](docs/status_archive/STATUS_2026-08.md#2026-08-28-windows-launcherのgpu起動待機短縮)
- [2026-08-29 Codex初期clip選定をアップロード工程へ統合](docs/status_archive/STATUS_2026-08.md#2026-08-29-codex初期clip選定をアップロード工程へ統合)
- [2026-08-29 ショート候補の重複防止と自動補充](docs/status_archive/STATUS_2026-08.md#2026-08-29-ショート候補の重複防止と自動補充)
- [2026-08-29 自動化モード契約と判断manifest（Phase 1）](docs/status_archive/STATUS_2026-08.md#2026-08-29-自動化モード契約と判断manifestphase-1)
- [2026-08-29 Guarded品質ゲート（Phase 2）](docs/status_archive/STATUS_2026-08.md#2026-08-29-guarded品質ゲートphase-2)
- [2026-08-29 内容確認証拠と再レンダー排他（Phase 3）](docs/status_archive/STATUS_2026-08.md#2026-08-29-内容確認証拠と再レンダー排他phase-3)
- [2026-08-29 投稿用タイトル群・YouTube説明欄の自動生成](docs/status_archive/STATUS_2026-08.md#2026-08-29-投稿用タイトル群youtube説明欄の自動生成)
- [2026-08-29 frontend依存脆弱性の解消](docs/status_archive/STATUS_2026-08.md#2026-08-29-frontend依存脆弱性の解消)
- [2026-08-30 完全自動化 Phase 4 と68分実動画受入](docs/status_archive/STATUS_2026-08.md#2026-08-30-完全自動化-phase-4-と68分実動画受入)
- [2026-08-30 YouTube説明欄テンプレートと投稿タグ](docs/status_archive/STATUS_2026-08.md#2026-08-30-youtube説明欄テンプレートと投稿タグ)
- [2026-08-31 `normal_01` YouTubeサムネイル作成](docs/status_archive/STATUS_2026-08.md#2026-08-31-normal_01-youtubeサムネイル作成)
- [2026-08-31 `normal_02` YouTubeサムネイル作成](docs/status_archive/STATUS_2026-08.md#2026-08-31-normal_02-youtubeサムネイル作成)
- [2026-08-31 `normal_02` サムネイル文字訴求強化](docs/status_archive/STATUS_2026-08.md#2026-08-31-normal_02-サムネイル文字訴求強化)
- [2026-08-31 `normal_02` サムネイル斜め文字化](docs/status_archive/STATUS_2026-08.md#2026-08-31-normal_02-サムネイル斜め文字化)
- [2026-08-31 `normal_01` サムネイル斜め文字強化](docs/status_archive/STATUS_2026-08.md#2026-08-31-normal_01-サムネイル斜め文字強化)
- [2026-08-31 通常切り抜き公開タイトルの固定末尾](docs/status_archive/STATUS_2026-08.md#2026-08-31-通常切り抜き公開タイトルの固定末尾)
- [2026-08-31 YouTube説明欄の内容要約・チャプター強化](docs/status_archive/STATUS_2026-08.md#2026-08-31-youtube説明欄の内容要約チャプター強化)

</details>

### [2026-09（134件）](docs/status_archive/STATUS_2026-09.md)

<details>
<summary>見出し一覧（134件）</summary>

- [2026-09-01 切り抜き境界の時分秒入力と双方向調整](docs/status_archive/STATUS_2026-09.md#2026-09-01-切り抜き境界の時分秒入力と双方向調整)
- [2026-09-01 予定確認でショート1本を通常切り抜きへ変更](docs/status_archive/STATUS_2026-09.md#2026-09-01-予定確認でショート1本を通常切り抜きへ変更)
- [2026-09-01 動画内タイトルの空欄保存・非表示対応](docs/status_archive/STATUS_2026-09.md#2026-09-01-動画内タイトルの空欄保存非表示対応)
- [2026-09-01 動画内タイトル空欄時の保存ボタン修正](docs/status_archive/STATUS_2026-09.md#2026-09-01-動画内タイトル空欄時の保存ボタン修正)
- [2026-09-01 再編集後Resultsから元の完成動画一覧へ戻る導線](docs/status_archive/STATUS_2026-09.md#2026-09-01-再編集後resultsから元の完成動画一覧へ戻る導線)
- [2026-09-01 Chrome ERR_BLOCKED_BY_CLIENTの同一オリジンダウンロード対応](docs/status_archive/STATUS_2026-09.md#2026-09-01-chrome-err_blocked_by_clientの同一オリジンダウンロード対応)
- [2026-09-01 高校美術・美学切り抜き用YouTubeサムネイル](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術美学切り抜き用youtubeサムネイル)
- [2026-09-01 高校美術サムネイルv2・文字階層と背景修正](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術サムネイルv2文字階層と背景修正)
- [2026-09-01 高校美術サムネイルv3・参照画像に合わせた文字バランス修正](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術サムネイルv3参照画像に合わせた文字バランス修正)
- [2026-09-01 高校美術サムネイルv4・行間圧縮と主見出し強調](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術サムネイルv4行間圧縮と主見出し強調)
- [2026-09-01 高校美術サムネイルv5・文字重なり解消](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術サムネイルv5文字重なり解消)
- [2026-09-01 高校美術サムネイルv6・主見出し斜め配置](docs/status_archive/STATUS_2026-09.md#2026-09-01-高校美術サムネイルv6主見出し斜め配置)
- [2026-09-01 分かりやすく話す2つのこと・YouTubeサムネイル](docs/status_archive/STATUS_2026-09.md#2026-09-01-分かりやすく話す2つのことyoutubeサムネイル)
- [2026-09-01 らでんだけ見てて・YouTubeサムネイル](docs/status_archive/STATUS_2026-09.md#2026-09-01-らでんだけ見ててyoutubeサムネイル)
- [2026-09-02 完成時サムネイル自動生成](docs/status_archive/STATUS_2026-09.md#2026-09-02-完成時サムネイル自動生成)
- [2026-09-03 JSONを人気度参考へ限定した内容選定](docs/status_archive/STATUS_2026-09.md#2026-09-03-jsonを人気度参考へ限定した内容選定)
- [2026-09-03 Codex選定失敗の可視化とBridge互換性復旧](docs/status_archive/STATUS_2026-09.md#2026-09-03-codex選定失敗の可視化とbridge互換性復旧)
- [2026-09-03 尺収束廃止・通常Short分離・長尺二段階Codex選定](docs/status_archive/STATUS_2026-09.md#2026-09-03-尺収束廃止通常short分離長尺二段階codex選定)
- [2026-09-03 通常サムネの実績テンプレ化と単体再生成](docs/status_archive/STATUS_2026-09.md#2026-09-03-通常サムネの実績テンプレ化と単体再生成)
- [2026-09-03 通常サムネの胴体誤検出修正・顔寄り選択](docs/status_archive/STATUS_2026-09.md#2026-09-03-通常サムネの胴体誤検出修正顔寄り選択)
- [2026-09-07 承認済み旧Jobの容量整理](docs/status_archive/STATUS_2026-09.md#2026-09-07-承認済み旧jobの容量整理)
- [2026-09-07 字幕1件ごとの書式・二重縁取り・ショート顔アップ](docs/status_archive/STATUS_2026-09.md#2026-09-07-字幕1件ごとの書式二重縁取りショート顔アップ)
- [2026-09-08 字幕個別書式のPUSH・再起動試行](docs/status_archive/STATUS_2026-09.md#2026-09-08-字幕個別書式のpush再起動試行)
- [2026-09-08 Docker実行用ソケット復旧・更新版起動](docs/status_archive/STATUS_2026-09.md#2026-09-08-docker実行用ソケット復旧更新版起動)
- [2026-09-10 Codex更新後の投稿案生成エラー対策](docs/status_archive/STATUS_2026-09.md#2026-09-10-codex更新後の投稿案生成エラー対策)
- [2026-09-11 保存時に投稿用セットが欠落する不具合](docs/status_archive/STATUS_2026-09.md#2026-09-11-保存時に投稿用セットが欠落する不具合)
- [2026-09-11 同じ元動画の再アップロード時に使用済み区間を除外](docs/status_archive/STATUS_2026-09.md#2026-09-11-同じ元動画の再アップロード時に使用済み区間を除外)
- [2026-09-12 アップロード設定の10枠保存・字幕/フック/タイトル書式](docs/status_archive/STATUS_2026-09.md#2026-09-12-アップロード設定の10枠保存字幕フックタイトル書式)
- [2026-09-12 外縁カラーを色欄へ移動](docs/status_archive/STATUS_2026-09.md#2026-09-12-外縁カラーを色欄へ移動)
- [2026-09-12 名前付きショート帯の保存と確認・長さ設定の横並び](docs/status_archive/STATUS_2026-09.md#2026-09-12-名前付きショート帯の保存と確認長さ設定の横並び)
- [2026-09-12 キャラ別の投稿情報・帯・タイトル末尾・サムネイル一括保存](docs/status_archive/STATUS_2026-09.md#2026-09-12-キャラ別の投稿情報帯タイトル末尾サムネイル一括保存)
- [2026-09-12 キャラ設定・アップロード設定と未送信修正のPUSH](docs/status_archive/STATUS_2026-09.md#2026-09-12-キャラ設定アップロード設定と未送信修正のpush)
- [2026-09-12 帯単独の呼び出し・保存UIを削除](docs/status_archive/STATUS_2026-09.md#2026-09-12-帯単独の呼び出し保存uiを削除)
- [2026-09-13 字幕修正画面で選択語句を一括修正](docs/status_archive/STATUS_2026-09.md#2026-09-13-字幕修正画面で選択語句を一括修正)
- [2026-09-13 文字起こしを既定で全角へ統一](docs/status_archive/STATUS_2026-09.md#2026-09-13-文字起こしを既定で全角へ統一)
- [2026-09-13 選定画面の文字起こしスクロールを維持](docs/status_archive/STATUS_2026-09.md#2026-09-13-選定画面の文字起こしスクロールを維持)
- [2026-09-13 動画種別の切替を選定画面へ集約](docs/status_archive/STATUS_2026-09.md#2026-09-13-動画種別の切替を選定画面へ集約)
- [2026-09-13 字幕確認の作業配置と区間編集](docs/status_archive/STATUS_2026-09.md#2026-09-13-字幕確認の作業配置と区間編集)
- [2026-09-13 通常サムネイルの３段書式設定](docs/status_archive/STATUS_2026-09.md#2026-09-13-通常サムネイルの３段書式設定)
- [2026-09-13 サムネ文言の生成・選択・手動編集を結果画面へ集約](docs/status_archive/STATUS_2026-09.md#2026-09-13-サムネ文言の生成選択手動編集を結果画面へ集約)
- [2026-09-13 サムネのプレビュー・文言・書式を横並びに変更](docs/status_archive/STATUS_2026-09.md#2026-09-13-サムネのプレビュー文言書式を横並びに変更)
- [2026-09-13 サムネ編集中の画像と画面全体を固定](docs/status_archive/STATUS_2026-09.md#2026-09-13-サムネ編集中の画像と画面全体を固定)
- [2026-09-13 サムネの文言・書式を保存前に自動プレビュー](docs/status_archive/STATUS_2026-09.md#2026-09-13-サムネの文言書式を保存前に自動プレビュー)
- [2026-09-13 サムネの手動サイズが自動縮小で変化しない問題を修正](docs/status_archive/STATUS_2026-09.md#2026-09-13-サムネの手動サイズが自動縮小で変化しない問題を修正)
- [2026-09-13 ショート画角を枠の直接操作と即時プレビューで調整](docs/status_archive/STATUS_2026-09.md#2026-09-13-ショート画角を枠の直接操作と即時プレビューで調整)
- [2026-09-13 編集画面修正のコミット準備](docs/status_archive/STATUS_2026-09.md#2026-09-13-編集画面修正のコミット準備)
- [2026-09-13 編集画面修正をPUSH](docs/status_archive/STATUS_2026-09.md#2026-09-13-編集画面修正をpush)
- [2026-09-14 main統合と日本語Windows導入手順](docs/status_archive/STATUS_2026-09.md#2026-09-14-main統合と日本語windows導入手順)
- [2026-09-15 画角・基本配置の試し表示で再生成待ちを減らす](docs/status_archive/STATUS_2026-09.md#2026-09-15-画角基本配置の試し表示で再生成待ちを減らす)
- [2026-09-15 画角調整に標準上下帯の目安を表示](docs/status_archive/STATUS_2026-09.md#2026-09-15-画角調整に標準上下帯の目安を表示)
- [2026-09-15 投稿案生成のhost bridge停止から復旧](docs/status_archive/STATUS_2026-09.md#2026-09-15-投稿案生成のhost-bridge停止から復旧)
- [2026-09-15 人気度JSONの空データを選択時に明示](docs/status_archive/STATUS_2026-09.md#2026-09-15-人気度jsonの空データを選択時に明示)
- [2026-09-15 編集再開したジョブでも帯画像を変更](docs/status_archive/STATUS_2026-09.md#2026-09-15-編集再開したジョブでも帯画像を変更)
- [2026-09-15 字幕確認でキャラ別一括設定を呼び出す](docs/status_archive/STATUS_2026-09.md#2026-09-15-字幕確認でキャラ別一括設定を呼び出す)
- [2026-09-15 ショート画角再生成の重複処理削減と編集映像拡大](docs/status_archive/STATUS_2026-09.md#2026-09-15-ショート画角再生成の重複処理削減と編集映像拡大)
- [2026-09-15 ショートのタイトル・フック欄のホイール停止を修正](docs/status_archive/STATUS_2026-09.md#2026-09-15-ショートのタイトルフック欄のホイール停止を修正)
- [2026-09-15 編集再開・画角プレビュー修正のPUSH準備](docs/status_archive/STATUS_2026-09.md#2026-09-15-編集再開画角プレビュー修正のpush準備)
- [2026-09-16 基本配置・画角の保存をクリップごとに分離](docs/status_archive/STATUS_2026-09.md#2026-09-16-基本配置画角の保存をクリップごとに分離)
- [2026-09-15 文字色テンプレートを10色へ拡張](docs/status_archive/STATUS_2026-09.md#2026-09-15-文字色テンプレートを10色へ拡張)
- [2026-09-15 内縁の色テンプレートの追加漏れを修正](docs/status_archive/STATUS_2026-09.md#2026-09-15-内縁の色テンプレートの追加漏れを修正)
- [2026-09-16 結果画面で説明欄とタグをまとめてコピー](docs/status_archive/STATUS_2026-09.md#2026-09-16-結果画面で説明欄とタグをまとめてコピー)
- [2026-09-16 説明欄ボタンへ一括コピーを統合](docs/status_archive/STATUS_2026-09.md#2026-09-16-説明欄ボタンへ一括コピーを統合)
- [2026-09-16 Codex初期選定の時刻丸めによる入力エラーを修正](docs/status_archive/STATUS_2026-09.md#2026-09-16-codex初期選定の時刻丸めによる入力エラーを修正)
- [2026-09-16 キャラ文字書式を含むプレビューの生成失敗を修正](docs/status_archive/STATUS_2026-09.md#2026-09-16-キャラ文字書式を含むプレビューの生成失敗を修正)
- [2026-09-16 色欄にユーザー保存パレットを追加](docs/status_archive/STATUS_2026-09.md#2026-09-16-色欄にユーザー保存パレットを追加)
- [2026-09-16 古い投稿案による字幕保存の拒否を修正](docs/status_archive/STATUS_2026-09.md#2026-09-16-古い投稿案による字幕保存の拒否を修正)
- [2026-09-17 再選定で提示済み区間を避ける設定を追加](docs/status_archive/STATUS_2026-09.md#2026-09-17-再選定で提示済み区間を避ける設定を追加)
- [2026-09-17 候補キープと残りだけ再選定](docs/status_archive/STATUS_2026-09.md#2026-09-17-候補キープと残りだけ再選定)
- [2026-09-17 指定5本・実候補4本で全キープすると不足1本を再選定できない問題](docs/status_archive/STATUS_2026-09.md#2026-09-17-指定5本実候補4本で全キープすると不足1本を再選定できない問題)
- [2026-09-17 ぶいすぽっ！許諾番号入力](docs/status_archive/STATUS_2026-09.md#2026-09-17-ぶいすぽっ許諾番号入力)
- [2026-09-17 キープ再選定で新候補が繰り返し0件になる原因修正](docs/status_archive/STATUS_2026-09.md#2026-09-17-キープ再選定で新候補が繰り返し0件になる原因修正)
- [2026-09-17 通常動画の字幕確認プレビュー拡大](docs/status_archive/STATUS_2026-09.md#2026-09-17-通常動画の字幕確認プレビュー拡大)
- [2026-09-17 字幕確認の上部clip切替・字幕欄縮小・黒余白除去](docs/status_archive/STATUS_2026-09.md#2026-09-17-字幕確認の上部clip切替字幕欄縮小黒余白除去)
- [2026-09-17 字幕確認の通常編集を4列へ再配置](docs/status_archive/STATUS_2026-09.md#2026-09-17-字幕確認の通常編集を4列へ再配置)
- [2026-09-17 通常字幕画面の書式設定を映像下へ配置](docs/status_archive/STATUS_2026-09.md#2026-09-17-通常字幕画面の書式設定を映像下へ配置)
- [2026-09-17 通常プレビュー左右の空白を黒帯表示](docs/status_archive/STATUS_2026-09.md#2026-09-17-通常プレビュー左右の空白を黒帯表示)
- [2026-09-17 PUSH前検証](docs/status_archive/STATUS_2026-09.md#2026-09-17-push前検証)
- [2026-09-17 通常動画の投稿案生成を復旧](docs/status_archive/STATUS_2026-09.md#2026-09-17-通常動画の投稿案生成を復旧)
- [2026-09-17 Codex連携の例外停止対策と診断記録](docs/status_archive/STATUS_2026-09.md#2026-09-17-codex連携の例外停止対策と診断記録)
- [2026-09-17 16:55 JST 連携の親プロセス寿命依存を修正](docs/status_archive/STATUS_2026-09.md#2026-09-17-1655-jst-連携の親プロセス寿命依存を修正)
- [2026-09-18 JST タイトル・フック生成プロンプトの試用](docs/status_archive/STATUS_2026-09.md#2026-09-18-jst-タイトルフック生成プロンプトの試用)
- [2026-09-18 JST サムネイル文言生成プロンプトの試用](docs/status_archive/STATUS_2026-09.md#2026-09-18-jst-サムネイル文言生成プロンプトの試用)
- [2026-09-21 JST Codex選定・生成をSol highに統一](docs/status_archive/STATUS_2026-09.md#2026-09-21-jst-codex選定生成をsol-highに統一)
- [2026-09-21 JST 画角保存時の動画再生成を停止](docs/status_archive/STATUS_2026-09.md#2026-09-21-jst-画角保存時の動画再生成を停止)
- [2026-09-21 JST URLによる文字起こし設定の意図しない低下を修正](docs/status_archive/STATUS_2026-09.md#2026-09-21-jst-urlによる文字起こし設定の意図しない低下を修正)
- [2026-09-21 18:28 JST 画角変更後の編集画面で動画を確認可能に修正](docs/status_archive/STATUS_2026-09.md#2026-09-21-1828-jst-画角変更後の編集画面で動画を確認可能に修正)
- [2026-09-21 20:07 JST 編集中のDocker停止を復旧](docs/status_archive/STATUS_2026-09.md#2026-09-21-2007-jst-編集中のdocker停止を復旧)
- [2026-09-21 AutoClipper × Clip Intelligence 構想 v0.1 既存仕様比較](docs/status_archive/STATUS_2026-09.md#2026-09-21-autoclipper--clip-intelligence-構想-v01-既存仕様比較)
- [2026-09-21 AutoClipper × Clip Intelligence 統合目標の解釈更新](docs/status_archive/STATUS_2026-09.md#2026-09-21-autoclipper--clip-intelligence-統合目標の解釈更新)
- [2026-09-23 AutoClipper × Clip Intelligence 統合構想 v1 大枠合意版を保存](docs/status_archive/STATUS_2026-09.md#2026-09-23-autoclipper--clip-intelligence-統合構想-v1-大枠合意版を保存)
- [2026-09-24 JST 編集後ショートの時間上限超過を保存可能に修正](docs/status_archive/STATUS_2026-09.md#2026-09-24-jst-編集後ショートの時間上限超過を保存可能に修正)
- [2026-09-24 JST カスタム帯付き再編集のレンダリング失敗を修正](docs/status_archive/STATUS_2026-09.md#2026-09-24-jst-カスタム帯付き再編集のレンダリング失敗を修正)
- [2026-09-25 JST 長すぎる文字起こし区間と字幕行の追加・削除を修正](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-長すぎる文字起こし区間と字幕行の追加削除を修正)
- [2026-09-25 JST 字幕分割・結合後のプレビュー待ちを短縮](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-字幕分割結合後のプレビュー待ちを短縮)
- [2026-09-25 JST 字幕分割後に保持プレビューが404になる不具合を修正](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-字幕分割後に保持プレビューが404になる不具合を修正)
- [2026-09-25 JST ショート用タイトル・フック生成基準を強化](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-ショート用タイトルフック生成基準を強化)
- [2026-09-25 JST 現行仕様と統合後の到達仕様を整理](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-現行仕様と統合後の到達仕様を整理)
- [2026-09-25 JST 未コミット変更の整理とmain統合前検証](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-未コミット変更の整理とmain統合前検証)
- [2026-09-25 JST 源暎フォント3書体を追加](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-源暎フォント3書体を追加)
- [2026-09-25 JST 851ゴチカクットとNikkyou Sansを追加](docs/status_archive/STATUS_2026-09.md#2026-09-25-jst-851ゴチカクットとnikkyou-sansを追加)
- [2026-09-26 JST 話題選定のブロックID混入による全件仮選定を修正](docs/status_archive/STATUS_2026-09.md#2026-09-26-jst-話題選定のブロックid混入による全件仮選定を修正)
- [2026-09-27 JST 宙科そぴあ用の通常サムネイルテンプレ](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-宙科そぴあ用の通常サムネイルテンプレ)
- [2026-09-27 JST 宙科サムネ背景を明るいロケット案へ変更](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-宙科サムネ背景を明るいロケット案へ変更)
- [2026-09-27 JST 完成動画ごとの通常サムネテンプレ切り替え](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-完成動画ごとの通常サムネテンプレ切り替え)
- [2026-09-27 JST Codexによる通常サムネの人物・場面選別](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-codexによる通常サムネの人物場面選別)
- [2026-09-27 JST 宙科サムネの人物が画角から切れる問題を修正](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-宙科サムネの人物が画角から切れる問題を修正)
- [2026-09-26 JST HyperFrames検討チェックリストを保存](docs/status_archive/STATUS_2026-09.md#2026-09-26-jst-hyperframes検討チェックリストを保存)
- [2026-09-27 JST タイトル案の再生成で同案が繰り返される問題を修正](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-タイトル案の再生成で同案が繰り返される問題を修正)
- [2026-09-27 JST 選定・本数・尺の確定事項を別文書に保存](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-選定本数尺の確定事項を別文書に保存)
- [2026-09-27 JST 通常サムネ新機能をローカル稼働環境へ反映](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-通常サムネ新機能をローカル稼働環境へ反映)
- [2026-09-27 JST サムネ人物画角修正のローカル稼働反映](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-サムネ人物画角修正のローカル稼働反映)
- [2026-09-27 JST 宙科サムネの人物検出と切り抜き配置を修正](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-宙科サムネの人物検出と切り抜き配置を修正)
- [2026-09-27 JST 通常サムネの人物が出る時刻を動画全体から探索](docs/status_archive/STATUS_2026-09.md#2026-09-27-jst-通常サムネの人物が出る時刻を動画全体から探索)
- [2026-09-28 JST 再生停止位置から字幕の欠落行を追加](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-再生停止位置から字幕の欠落行を追加)
- [2026-09-28 JST 字幕編集時のプレビュー更新による作業中断を軽減](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-字幕編集時のプレビュー更新による作業中断を軽減)
- [2026-09-28 JST 通常サムネの文字位置をフォント・サイズから独立](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-通常サムネの文字位置をフォントサイズから独立)
- [2026-09-28 JST 通常サムネの枠線整合と文字の直接配置](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-通常サムネの枠線整合と文字の直接配置)
- [2026-09-28 JST 字幕編集から尺調整へ戻る導線を追加](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-字幕編集から尺調整へ戻る導線を追加)
- [2026-09-28 JST 添付プレビュー動画の文字起こし](docs/status_archive/STATUS_2026-09.md#2026-09-28-jst-添付プレビュー動画の文字起こし)
- [2026-09-29 JST 未使用の字幕確認APIを整理（task-156）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-未使用の字幕確認apiを整理task-156)
- [2026-09-29 JST 未使用の全job字幕確認reopenを整理（task-157）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-未使用の全job字幕確認reopenを整理task-157)
- [2026-09-29 JST 保留中の記録と資料をmainへ整理（task-158）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-保留中の記録と資料をmainへ整理task-158)
- [2026-09-29 JST 旧reopen状態のテスト準備を共通化（task-159）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-旧reopen状態のテスト準備を共通化task-159)
- [2026-09-29 JST OpenAIキーの既定Compose受け渡しを停止（task-160）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-openaiキーの既定compose受け渡しを停止task-160)
- [2026-09-29 JST 未使用コードを整理（task-161）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-未使用コードを整理task-161)
- [2026-09-29 JST CIのPythonとfrontendテスト範囲を拡大（task-162）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-ciのpythonとfrontendテスト範囲を拡大task-162)
- [2026-09-29 JST JSON保存を共通の原子的書き込みへ変更（task-163）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-json保存を共通の原子的書き込みへ変更task-163)
- [2026-09-29 JST clip plan操作のjob状態を先に確保（task-164）](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-clip-plan操作のjob状態を先に確保task-164)
- [2026-09-29 JST 再選定の過去候補除外OFFと通常候補8〜10分の再生成](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-再選定の過去候補除外offと通常候補810分の再生成)
- [2026-09-29 JST 長尺再選定でほぼ同じ場面を再提示する問題](docs/status_archive/STATUS_2026-09.md#2026-09-29-jst-長尺再選定でほぼ同じ場面を再提示する問題)
- [2026-09-30 JST 添付ショート動画の全文文字起こし](docs/status_archive/STATUS_2026-09.md#2026-09-30-jst-添付ショート動画の全文文字起こし)
- [2026-09-30 JST 長尺再選定の過去提案重複防止を完成（task-165）](docs/status_archive/STATUS_2026-09.md#2026-09-30-jst-長尺再選定の過去提案重複防止を完成task-165)
- [2026-09-30 JST 有料Platform APIの呼び出し経路を削除（task-166）](docs/status_archive/STATUS_2026-09.md#2026-09-30-jst-有料platform-apiの呼び出し経路を削除task-166)
- [2026-09-30 JST 候補確認・再選定の処理を分割（task-167）](docs/status_archive/STATUS_2026-09.md#2026-09-30-jst-候補確認再選定の処理を分割task-167)

</details>

### [2026-10（89件）](docs/status_archive/STATUS_2026-10.md)

<details>
<summary>見出し一覧</summary>

- [2026-10-01 JST 切り抜きの尺ルールを統一（task-168）](docs/status_archive/STATUS_2026-10.md#2026-10-01-jst-切り抜きの尺ルールを統一task-168)
- [2026-10-01 JST 不採用理由の記録と再選定への反映（task-169）](docs/status_archive/STATUS_2026-10.md#2026-10-01-jst-不採用理由の記録と再選定への反映task-169)
- [2026-10-01 task-170 合計本数とAIによる形式配分](docs/status_archive/STATUS_2026-10.md#2026-10-01-task-170-合計本数とaiによる形式配分)
- [2026-10-01 JST PyAVの互換性を固定（task-171）](docs/status_archive/STATUS_2026-10.md#2026-10-01-jst-pyavの互換性を固定task-171)
- [2026-10-01 JST キャラごとの表情素材の登録・管理（task-172）](docs/status_archive/STATUS_2026-10.md#2026-10-01-jst-キャラごとの表情素材の登録管理task-172)
- [2026-10-01 JST 元動画全体からのキャラ素材候補収集（task-173）](docs/status_archive/STATUS_2026-10.md#2026-10-01-jst-元動画全体からのキャラ素材候補収集task-173)
- [2026-10-02 JST テスト起動時のDB・storage隔離（task-176）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-テスト起動時のdbstorage隔離task-176)
- [2026-10-02 JST 表情素材を通常動画のサムネに適用（task-174）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-表情素材を通常動画のサムネに適用task-174)
- [2026-10-02 JST 素材画像全体を人物枠に収める構図（task-177）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-素材画像全体を人物枠に収める構図task-177)
- [2026-10-02 JST 動画の半身候補を優先し、表情素材を予備にする（task-178）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-動画の半身候補を優先し表情素材を予備にするtask-178)
- [2026-10-02 JST task-178の稼働環境への反映（運用）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-task-178の稼働環境への反映運用)
- [2026-10-02 JST backend依存のロック（task-179）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-backend依存のロックtask-179)
- [2026-10-02 JST 完成後のプレビュー整理と管理コマンド（task-181）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-完成後のプレビュー整理と管理コマンドtask-181)
- [2026-10-02 JST task-181の反映・dry-run・承認後の実削除（運用）](docs/status_archive/STATUS_2026-10.md#2026-10-02-jst-task-181の反映dry-run承認後の実削除運用)
- [2026-10-02 task-182: 投稿用タイトルでの保存・投稿セット・都度ZIP](docs/status_archive/STATUS_2026-10.md#2026-10-02-task-182-投稿用タイトルでの保存投稿セット都度zip)
- [2026-10-02 task-180: 主フォルダでのruffの誤検出を除外](docs/status_archive/STATUS_2026-10.md#2026-10-02-task-180-主フォルダでのruffの誤検出を除外)
- [2026-10-02 task-183 内容に応じた通常切り抜きの長尺](docs/status_archive/STATUS_2026-10.md#2026-10-02-task-183-内容に応じた通常切り抜きの長尺)
- [2026-10-02 運用: main b0f6402（task-183）の稼働環境への反映](docs/status_archive/STATUS_2026-10.md#2026-10-02-運用-main-b0f6402task-183の稼働環境への反映)
- [2026-10-03 task-184: サムネ文言に話の中心人物名を残す](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-184-サムネ文言に話の中心人物名を残す)
- [2026-10-03 task-184 の稼働環境への反映（運用作業）](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-184-の稼働環境への反映運用作業)
- [2026-10-03 task-185: 人物名をサムネの主見出しに入れる](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-185-人物名をサムネの主見出しに入れる)
- [2026-10-03 task-185 の稼働環境への反映（運用作業）](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-185-の稼働環境への反映運用作業)
- [2026-10-03 task-187: 字幕確認で音ありの空白区間を示す](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-187-字幕確認で音ありの空白区間を示す)
- [2026-10-03 task-186: 同じ元動画で文字起こし5方式を比較](docs/status_archive/STATUS_2026-10.md#2026-10-03-task-186-同じ元動画で文字起こし5方式を比較)
- [2026-10-05 task-188: サムネ候補が見つかると保存に失敗する不具合を修正](docs/status_archive/STATUS_2026-10.md#2026-10-05-task-188-サムネ候補が見つかると保存に失敗する不具合を修正)
- [2026-10-05 task-189 文字起こしの音あり空白を1回補修](docs/status_archive/STATUS_2026-10.md#2026-10-05-task-189-文字起こしの音あり空白を1回補修)
- [2026-10-05 task-188 の稼働環境への反映（運用作業）](docs/status_archive/STATUS_2026-10.md#2026-10-05-task-188-の稼働環境への反映運用作業)
- [2026-10-05 task-189 の稼働環境への反映（運用作業）](docs/status_archive/STATUS_2026-10.md#2026-10-05-task-189-の稼働環境への反映運用作業)
- [2026-10-06 task-191 ショート冒頭評価とキャラ別認知度](docs/status_archive/STATUS_2026-10.md#2026-10-06-task-191-ショート冒頭評価とキャラ別認知度)
- [2026-10-06 task-192 知名度低モードのタイトル・フック](docs/status_archive/STATUS_2026-10.md#2026-10-06-task-192-知名度低モードのタイトルフック)
- [2026-10-06 task-191・192 稼働環境への反映（運用）](docs/status_archive/STATUS_2026-10.md#2026-10-06-task-191192-稼働環境への反映運用)
- [2026-10-07 task-193 RQで失敗した仕事と孤立ジョブの状態同期](docs/status_archive/STATUS_2026-10.md#2026-10-07-task-193-rqで失敗した仕事と孤立ジョブの状態同期)
- [2026-10-08 task-194 ショート親区間の比率補正](docs/status_archive/STATUS_2026-10.md#2026-10-08-task-194-ショート親区間の比率補正)
- [2026-10-09 task-195 人物素材の自動・手動収集を削除](docs/status_archive/STATUS_2026-10.md#2026-10-09-task-195-人物素材の自動手動収集を削除)
- [2026-10-13 task-196 同一文字・単語の暴走も方式Dで読み直す](docs/status_archive/STATUS_2026-10.md#2026-10-13-task-196-同一文字単語の暴走も方式dで読み直す)
- [2026-10-13 task-197 ショートの本編上限とフック映像を分離](docs/status_archive/STATUS_2026-10.md#2026-10-13-task-197-ショートの本編上限とフック映像を分離)
- [2026-10-14 task-198 完成動画ごとの制作記録](docs/status_archive/STATUS_2026-10.md#2026-10-14-task-198-完成動画ごとの制作記録)
- [2026-10-14 task-199 backfillのcreatedAtを書き出し時刻へ修正](docs/status_archive/STATUS_2026-10.md#2026-10-14-task-199-backfillのcreatedatを書き出し時刻へ修正)
- [2026-10-14 task-200 古い作業記録を月別アーカイブへ移動](docs/status_archive/STATUS_2026-10.md#2026-10-14-task-200-古い作業記録を月別アーカイブへ移動)
- [2026-10-14 task-201 字幕確認画面の補助関数と型をlibへ切り出す](docs/status_archive/STATUS_2026-10.md#2026-10-14-task-201-字幕確認画面の補助関数と型をlibへ切り出す)
- [2026-10-15 task-202 字幕確認画面の本体をコンポーネントとフックへ分割](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-202-字幕確認画面の本体をコンポーネントとフックへ分割)
- [2026-10-15 task-203 字幕空白の確認操作と一覧表示を廃止](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-203-字幕空白の確認操作と一覧表示を廃止)
- [2026-10-15 task-204 字幕確認を下書き編集と1回の確定へ変更](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-204-字幕確認を下書き編集と1回の確定へ変更)
- [2026-10-15 task-205 Clip Intelligence統合① YouTube接続と自チャンネル同期](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-205-clip-intelligence統合①-youtube接続と自チャンネル同期)
- [2026-10-15 task-206 YouTube動画別日次の分割と一時障害の扱い](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-206-youtube動画別日次の分割と一時障害の扱い)
- [2026-10-15 task-207 制作記録とYouTube動画のDB内結び付け](docs/status_archive/STATUS_2026-10.md#2026-10-15-task-207-制作記録とyoutube動画のdb内結び付け)
- [2026-10-16 task-208 Clip Intelligence統合③ Codexによる自己分析](docs/status_archive/STATUS_2026-10.md#2026-10-16-task-208-clip-intelligence統合③-codexによる自己分析)
- [2026-10-16 task-208追加 同期・自己分析の専用worker分離](docs/status_archive/STATUS_2026-10.md#2026-10-16-task-208追加-同期自己分析の専用worker分離)
- [2026-10-16 task-208追加② Codex中継の分析レーン](docs/status_archive/STATUS_2026-10.md#2026-10-16-task-208追加②-codex中継の分析レーン)
- [2026-10-17 task-208 PR #142のマージと稼働環境への反映](docs/status_archive/STATUS_2026-10.md#2026-10-17-task-208-pr-142のマージと稼働環境への反映)
- [2026-10-17 task-209 YouTube形式判定と自己分析の部分採用・診断](docs/status_archive/STATUS_2026-10.md#2026-10-17-task-209-youtube形式判定と自己分析の部分採用診断)
- [2026-10-17 task-210 伸びた単語の読み直しと発話時刻による字幕分割](docs/status_archive/STATUS_2026-10.md#2026-10-17-task-210-伸びた単語の読み直しと発話時刻による字幕分割)
- [2026-10-18 task-211 切り抜きの範囲と種類を同時に保存](docs/status_archive/STATUS_2026-10.md#2026-10-18-task-211-切り抜きの範囲と種類を同時に保存)
- [2026-10-18 task-212 字幕確認を破棄して切り抜き確認へ戻る](docs/status_archive/STATUS_2026-10.md#2026-10-18-task-212-字幕確認を破棄して切り抜き確認へ戻る)
- [2026-10-18 task-213 Windows共有フォルダで切り抜き確認へ戻れない不具合](docs/status_archive/STATUS_2026-10.md#2026-10-18-task-213-windows共有フォルダで切り抜き確認へ戻れない不具合)
- [2026-10-18 task-215 文字起こしの言いよどみ記号を統一](docs/status_archive/STATUS_2026-10.md#2026-10-18-task-215-文字起こしの言いよどみ記号を統一)
- [2026-10-19 task-214 字幕確認の空白マーカーを削除](docs/status_archive/STATUS_2026-10.md#2026-10-19-task-214-字幕確認の空白マーカーを削除)
- [2026-10-21 task-216 自己分析の入力を要約し、動画増加時も文字数を制限](docs/status_archive/STATUS_2026-10.md#2026-10-21-task-216-自己分析の入力を要約し動画増加時も文字数を制限)
- [2026-10-21 task-217 統合④ 制作属性の独自集計と実績ヒント](docs/status_archive/STATUS_2026-10.md#2026-10-21-task-217-統合④-制作属性の独自集計と実績ヒント)
- [2026-10-22 task-218 統合⑤ チャンネル分析画面と改善試験](docs/status_archive/STATUS_2026-10.md#2026-10-22-task-218-統合⑤-チャンネル分析画面と改善試験)
- [2026-10-22 task-219 現行・到達仕様の更新と残り作業の順序固定](docs/status_archive/STATUS_2026-10.md#2026-10-22-task-219-現行到達仕様の更新と残り作業の順序固定)
- [2026-10-22 task-220 運用ルールの更新と残り作業1のタスク分割案](docs/status_archive/STATUS_2026-10.md#2026-10-22-task-220-運用ルールの更新と残り作業1のタスク分割案)
- [2026-10-22 task-221 残り作業1-A 制作記録の選択履歴](docs/status_archive/STATUS_2026-10.md#2026-10-22-task-221-残り作業1-a-制作記録の選択履歴)
- [2026-10-23 task-222 残り作業1-B 自動決定から人の字幕確認へ](docs/status_archive/STATUS_2026-10.md#2026-10-23-task-222-残り作業1-b-自動決定から人の字幕確認へ)
- [2026-10-23 task-223 通常サムネの最終決定（残り作業1-C）](docs/status_archive/STATUS_2026-10.md#2026-10-23-task-223-通常サムネの最終決定残り作業1-c)
- [2026-10-23 task-224 既存の画角・文字収まりと演出なしの記録（残り作業1-D）](docs/status_archive/STATUS_2026-10.md#2026-10-23-task-224-既存の画角文字収まりと演出なしの記録残り作業1-d)
- [2026-10-23 task-225 残り作業1-E：一連の動作と制作記録の受入確認](docs/status_archive/STATUS_2026-10.md#2026-10-23-task-225-残り作業1-e一連の動作と制作記録の受入確認)
- [2026-10-24 task-222 確定済みclipの共有字幕を保護](docs/status_archive/STATUS_2026-10.md#2026-10-24-task-222-確定済みclipの共有字幕を保護)
- [2026-10-24 task-226: 新規autoをclipごとの字幕確定から自動書き出しへつなぐ（PR1）](docs/status_archive/STATUS_2026-10.md#2026-10-24-task-226-新規autoをclipごとの字幕確定から自動書き出しへつなぐpr1)
- [2026-10-24 task-227 字幕確定後の画角・文字サイズ・行別強調の自動決定（PR2）](docs/status_archive/STATUS_2026-10.md#2026-10-24-task-227-字幕確定後の画角文字サイズ行別強調の自動決定pr2)
- [2026-10-24 task-227 PR #162追加修正：設定した文字サイズを維持](docs/status_archive/STATUS_2026-10.md#2026-10-24-task-227-pr-162追加修正設定した文字サイズを維持)
- [2026-10-24 task-228 PR3：採用履歴から文言基準と通常サムネ候補を修正](docs/status_archive/STATUS_2026-10.md#2026-10-24-task-228-pr3採用履歴から文言基準と通常サムネ候補を修正)
- [2026-10-25 task-229: 新autoの選定品質検査と字幕確認への注意の引き継ぎ](docs/status_archive/STATUS_2026-10.md#2026-10-25-task-229-新autoの選定品質検査と字幕確認への注意の引き継ぎ)
- [2026-10-26 task-230：自動画角の追従証拠と安全な画角への再書き出し](docs/status_archive/STATUS_2026-10.md#2026-10-26-task-230自動画角の追従証拠と安全な画角への再書き出し)
- [2026-10-26 task-229 追加：字幕確定後の状態表示を1行に整理](docs/status_archive/STATUS_2026-10.md#2026-10-26-task-229-追加字幕確定後の状態表示を1行に整理)
- [2026-10-26 task-231: 字幕確定で未変更の値を手動選択として記録しない](docs/status_archive/STATUS_2026-10.md#2026-10-26-task-231-字幕確定で未変更の値を手動選択として記録しない)
- [2026-10-26 task-232：確定字幕と代表コマからショートの画角を選ぶ](docs/status_archive/STATUS_2026-10.md#2026-10-26-task-232確定字幕と代表コマからショートの画角を選ぶ)
- [2026-10-27 task-232追加修正：内容による画角判断の失敗時も既存の選択で続行](docs/status_archive/STATUS_2026-10.md#2026-10-27-task-232追加修正内容による画角判断の失敗時も既存の選択で続行)
- [2026-10-28 task-233：字幕確定後だけ手動画角を受け付け、人の承認と対象clipの再書き出しを記録する](docs/status_archive/STATUS_2026-10.md#2026-10-28-task-233字幕確定後だけ手動画角を受け付け人の承認と対象clipの再書き出しを記録する)
- [2026-10-29 task-233追加：手動画角を明示操作で自動に戻す](docs/status_archive/STATUS_2026-10.md#2026-10-29-task-233追加手動画角を明示操作で自動に戻す)
- [2026-10-29 task-234：定時同期・自己分析と、制作上の選択ごとの30日評価](docs/status_archive/STATUS_2026-10.md#2026-10-29-task-234定時同期自己分析と制作上の選択ごとの30日評価)
- [2026-10-29 task-235：30日観測で許可した選び方だけを更新し、版固定と悪化時の巻き戻しを行う](docs/status_archive/STATUS_2026-10.md#2026-10-29-task-23530日観測で許可した選び方だけを更新し版固定と悪化時の巻き戻しを行う)
- [2026-10-30 task-236：完成MP4の独立検査と上限付き局所修復](docs/status_archive/STATUS_2026-10.md#2026-10-30-task-236完成mp4の独立検査と上限付き局所修復)
- [2026-10-31 task-237 弱い素材の投稿見送りと根拠の永続記録](docs/status_archive/STATUS_2026-10.md#2026-10-31-task-237-弱い素材の投稿見送りと根拠の永続記録)
- [2026-10-27 運用：PR #167・#168の反映と手動選択の誤記録16件の修復](docs/status_archive/STATUS_2026-10.md#2026-10-27-運用pr-167168の反映と手動選択の誤記録16件の修復)
- [2026-10-29 運用：PR #169（task-233）のマージと反映](docs/status_archive/STATUS_2026-10.md#2026-10-29-運用pr-169task-233のマージと反映)
- [2026-10-29 運用：PR #170（task-234）のマージと反映](docs/status_archive/STATUS_2026-10.md#2026-10-29-運用pr-170task-234のマージと反映)
- [2026-10-29 task-235 稼働反映（PR #171）](docs/status_archive/STATUS_2026-10.md#2026-10-29-task-235-稼働反映pr-171)
- [2026-10-30 task-236 稼働反映（PR #172）](docs/status_archive/STATUS_2026-10.md#2026-10-30-task-236-稼働反映pr-172)

</details>

## 2026-11-01 task-238：未保存・確定済みでも字幕を追加・訂正する

- 目的: 字幕のみ確認autoで「未保存なので追加不可→保存には確定が必要→確定すると編集不可」となる行き止まりを解消する。字幕の追加のために保存・確定・自動処理解除を要求しない。
- 原因とAPI: `useSubtitleEditing.ts` の未保存／重複拒否と、字幕にも共用していた確定後の `isEditable` を分離。既存の構成変更APIへ任意の `edits`、字幕一括更新APIへ任意の `clipId` を追加し、楽観ロックの `before` を全件検証して下書きと構成変更を一括保存する。古いリクエストは従来どおり受け付ける。
- 文字の保護: `subtitle_insert.py` で重なる既存字幕の文字を残して時間を分割する。既存文字は一度だけ残し、区間全体を覆う場合は追加字幕と既存字幕へ時間を分配する。0.1秒ずつに分けられない極小区間は文字を改行で併記し、文字の消失と重なるcueを作らない。手動の行スタイルも分割後の区間へ引き継ぐ。未確定clipの追加は確定・自動決定を開始しない。
- 確定後: `api/subtitle_editing.py`、`subtitle_review_edits.py` と既存copy-on-writeを使い、autoの確定済みclipは選んだclipだけ編集して確認済みのまま保つ。他の確定済み・未確定clipの字幕、正式プレビュー、手動指定値を保護する。未確定同士の共有と一括修正の対象制限は維持し、追加欄にも反映先を表示する。
- 自動処理: `subtitle_decision_inputs.py` に既存生成処理の入力ハッシュを記録し、字幕・タイトル等の入力が変わる処理だけ既存の `confirmed_clip_decisions` で更新する。タイトル／フック／投稿文、サムネ文言、内容による画角、行強調を必要に応じて更新する。範囲だけに依存するサムネ動画コマの再走査は行わず、文字サイズの上限とmanualDecisionFieldsを保持する。自動値を先に消さず、処理結果が揃ってから対象clipだけ差し替え、正式プレビューを更新する。プレビューのキュー登録失敗でも字幕の確定を解除せず、プレビューだけ失敗表示として再処理できるようにする。
- 書き出しとの競合: 実行中の書き出しスナップショットは変更せず、`paths.py` 経由の `subtitle_review_pending_edits.json` に原子的に変更を保存する。GETには変更を重ね、書き出しの終了後／既存worker保守処理で世代を照合して字幕だけ反映する。完成済みの場合は既存 `renderClipIds` で対象だけ再書き出す。新しいworker・キュー・DBテーブルは追加しない。
- 画面と下書き: 字幕用の編集可否を独立させ、確定後の文字訂正は600msの入力待ちで自動保存する。全clip確定後も「字幕を編集」で開け、確定操作の直後は編集欄を保つ。「字幕を直し直す」は明示的な解除用として残す。背景のタイトル・画角更新では入力中の字幕を消さず、変更していない内容欄だけ新しい自動値へ追従させる。サーバーで字幕そのものが変わった場合の下書き無効化は維持する。
- 回帰検証: 未保存の重なる／離れた行の一括保存、確定後の追加・修正・分割・結合・削除、他clipの字幕・正式プレビュー・ASSの不変、手動スタイル、入力依存の判定、完成後の部分再書き出し・制作記録更新、書き出し中の変更保持と世代違いの不適用をテストした。frontendは実際のaction・リクエスト・SSRの編集可否・共有先表示・下書きの追従を検証した。
- 隔離した画面確認: 専用DB／storage、API18340・Next.js18341と10秒の合成MP4で、文字を手直し→重なる停止位置に追加→確定→確定後にもう一度追加→確定後の文字訂正の自動保存を操作した。追加前の保存・追加前の確定・確定解除は要求されず、他clipの字幕は元のまま。画面は実APIを使用し、Codex／RQ実行は接続せず登録先をスタブ化した。実Codexと実素材での生成・再書き出しの受入は未確認。検証サーバーは停止した。
- 検証結果: Ruff 0.16.10成功、backend全件2543件成功・2件skip、その後の最終関連backend193件成功、frontend47ファイルのtest・lint・typecheck・build成功。backend全件とCIの結果はPR本文に記載する。稼働DBのサイズ・更新時刻と主フォルダの既存STATUS.mdのSHA256は開始時と一致。主フォルダの未コミット運用記録はこのPRへ混ぜない。
- 制限: 品質・尺・根拠の検証と最終検査は維持。launcher・Codex契約・プロンプト・依存・DB構造の変更なし。中継再起動は不要。CI成功後もPRをマージせず、Dockerへ反映しない。


## 2026-11-01 task-238追補：字幕入力中の自動保存と入力ロックを解消

- 原因: PR #174の600ms待ち保存は、文章の途中や日本語変換中の間にも送信を始め、`isSavingBulkCorrection`→`hasReviewMutationInFlight`→`isSubtitleEditable`でtextareaまで無効にしていた。さらに保存応答で送信対象の下書きを無条件に消し、共有字幕のcopy-on-writeによるID変更で入力欄を作り直していた。前回の追加・確定の画面確認には、文章を打ち続けるケースと遅い応答の検証が不足していた。
- 変更: `useConfirmedSubtitleAutosave.ts` の600msタイマーを廃止。auto確定済みclipでも、字幕欄にフォーカスがある間とIME変換中は送信しない。字幕欄を離れた時点でまとめて保存する。追加・分割等の操作へ移るときは、その操作に下書きを同梱する既存の仕組みを使う。未確定・旧モードの保存タイミングは変えない。
- 入力の保護: 保存中の状態を字幕の入力可否から分離し、HTTP待ちの間も入力できるようにした。`useCaptionDraftState.ts` で最新の入力を同期的に保持し、`captionAutosave.ts` で送信後に入力された続き・取り消しを応答後にも残す。COWでIDが変わっても区間の同一性でtextareaを維持し、カーソル・フォーカスを失わせない。構成変更・確定との並行送信は引き続き制限する。保存先のjobIdも照合する。
- 画面確認: 専用DB／storage、API18344・Next.js18345、10秒の合成MP4で実APIを操作した。入力を途中で休んでもフォーカス中の保存は0件。欄を離れたときだけ1回保存し、応答を4秒遅らせた間と、共有字幕のID変更後にも、日本語の続きを入力できた。全文・フォーカス・カーソルが維持され、書きかけを含む字幕追加も成功。最後の文章が保存され、他clipの元の字幕と確定状態は不変だった。Codex／RQは登録記録のスタブを使用し、実生成は起動していない。Windows実IMEによる変換操作の自動検証は未実施で、変換状態の送信抑止は単体テストで検証した。
- テスト: 新しい `subtitleTypingAutosave.test.ts` と既存の `subtitleAnytime.test.ts` で、フォーカス／変換中の送信抑止、遅い応答と入力の継続、COWのID変更、送信中のundo、他clipの下書き、保存中のtextareaの有効状態、従来の追加を検証。backend全件2545成功・2skip、Ruff 0.16.10成功。frontend48ファイルのtest・lint・typecheck・build成功。CIの結果は追補PRに記載する。
- 範囲と未反映: frontendとこの記録だけ変更。backend・launcher・API契約・依存・品質検証は変更せず、稼働DB／ジョブ・コンテナ・Codex中継を操作していない。主フォルダの未コミット運用記録は保護し、このPRに混ぜない。追補PRのCI成功後にレビュー待ちで止め、今回の指摘を前のPRの反映許可だけで新しいPRのマージ・Docker反映の許可とは扱わない。


## 2026-11-01 task-238追補：確定後の字幕の一括修正を復旧

- 原因: 個別の字幕編集を確定後にも許可した一方、一括修正欄は内容全体の`isEditable`に接続したままで、`bulkEditableSegments`も確定済みclipを一律に除外していた。さらに、確定後の下書きはclip別キーなのに、一括修正は共通キーだけを読み書きしていた。PR #175では文字入力の保存割り込みを直したが、この一括修正の経路の確認が不足していた。
- 変更: autoの確定済みclipを開いているときは、そのclip内だけを一括修正できるようにした。字幕用の入力可否とclip別下書きを使い、対象clip名・件数と「他のclipは変更しない」を表示する。未確定clipからの一括修正は従来の未確定clip全体、旧モードは従来の範囲のまま。他の確定済みclipの保護は維持する。
- 保存と取り消し: 一括修正の入力・確認中は字幕編集と同じフォーカス領域として扱い、入力途中に自動保存を始めない。確定後の反映は既存の字幕保存APIとcopy-on-writeを利用し、確定解除を要求しない。下書きへの反映直後も「取り消す」を使えるようにし、保存で共有字幕のIDが変わった場合も同じ時刻・番号の区間だけを追従する。区間が変わった／曖昧な場合は推測して取り消さず、別の文字に変わった場合も上書きしない。取り消しはjob、選んだ確定済みclip、未確定clip全体という対象範囲が変わったら引き継がない。
- 回帰検証: `subtitleBulkAnytime.test.ts`は修正前mainで失敗し、修正後成功。実際のコンポーネントの入力欄・ボタンの有効状態、編集中の文章を使った一致判定、clip別下書き、他の確定／未確定clipの保護、従来の共有対象、COW後の取り消し対象と曖昧な区間の拒否を確認した。
- 隔離画面: 専用DB／storage、API18346・Next.js18347、10秒の合成MP4で、確定済みショートの「アカネ」2か所を選択・一括修正・保存・取り消し・再適用まで操作した。書きかけの文末を保持し、共有する通常clipの2行と双方の確定状態は変わらない。置換語の入力中の保存割り込みはなく、保存リクエストは反映・取り消し・再適用の3回だった。API応答は4秒遅延し、Codex／RQは登録記録のみのスタブ。実生成・再書き出し・稼働ジョブの編集は行っていない。検証用サーバーは停止した。
- 検証結果: Ruff 0.16.10成功、backend全件2545成功・2skip、frontend49ファイルのtest・lint・typecheck・build成功。CI結果はPR本文に記載する。frontendとこの記録のみ変更し、backend・launcher・API・依存・品質検証は変えない。主フォルダの未コミット運用記録は保護してこのPRへ混ぜない。CI成功後にレビュー待ちで止め、マージ・Docker反映は行わない。


## 2026-11-01 task-238追補：確定済みclipの字幕を確定ボタンから保存できるように修正

- 症状と原因: ユーザーの画像では、確定済みautoの通常clipで「未保存の変更4件」があるのに「この動画の字幕を確定」が無効だった。`ReviewClipActions`が字幕用ではなく内容全体の`isEditable`で確定ボタンを止め、確定済みautoは常にfalseになるため。直前の調査でAPIの200だけを確認して、画面上の保存ボタンの問題を特定できていなかった。画像の確定ボタンが保存操作であることを踏まえ、入力欄を離れる自動保存とは別に、そのボタンからも保存できるようにした。
- 修正: `ReviewActions.tsx`で、autoの確定済みclipに字幕の変更があれば、同じボタンを「字幕の変更を保存」として有効にする。字幕以外の保存・構成変更が実行中なら引き続き無効にし、二重送信を防ぐ。保存中は「字幕を保存中…」、変更がなくなれば「このclipは確定済み」を表示する。未確定clipの確定、旧モード、失敗した自動決定の再試行は従来どおり。
- 保存経路: `useReviewConfirmation.ts`から既存の`saveConfirmedSubtitles`へ渡し、選択clipの字幕だけをPATCHする。applyでclip全体を再確定せず、タイトル・フック・画角など別の下書きを送信・破棄しない。確定状態、manualDecisionFields、他clipの字幕の保護と、変更後の自動処理・プレビュー・部分書き出しは既存経路を維持する。API・backend・launcher・依存・尺／品質検証は変更していない。
- 回帰検証: 新しい`confirmedCaptionSaveButton.test.ts`は修正前mainで失敗し、修正後成功。通常／ショート、字幕確認待ち／書き出し待ち／書き出し中／完了の確定済みclipで変更4件のボタンが有効になること、字幕だけのPATCH、共有字幕のCOW、並行送信の拒否、別の内容下書きの保護、保存失敗時の4件の保持とボタンからの再試行を確認した。
- 隔離画面: 専用DB／storage、API18348・Next.js18349、10秒の合成MP4と4行を共有する通常／ショートで、通常の4行を修正し、画像と同じ未保存4件から保存ボタンを押した。4件が一度に保存され、応答を4秒遅らせた間の追加入力も残り、同じボタンで続きを保存できた。最終的に未保存0件、双方の確定状態を維持し、他方のショートの元の4行は不変。Codex／RQ登録はスタブで、実生成・書き出しの検証とは区別する。検証用サーバーは停止済み。
- 検証結果と範囲: Ruff 0.16.10成功、backend全件2545成功・2skip、frontend50ファイルのtest・lint・typecheck・build成功。frontend2ファイルと回帰テスト、この記録だけ変更。CI結果はPR本文へ記載し、CI成功後は未マージ・未反映でレビュー待ちとする。主フォルダの未コミット運用記録と稼働ジョブの字幕は変更していない。

## 2026-11-02 task-238追補：字幕保存後の下書き同期と編集用映像の更新条件を修正

- 症状と再現: `job_ac031265d2224d82b1d5535fcd944b8a` のDB・字幕確認JSON・プレビューをコピーして検証。通常1には他clipと共有する字幕が3行あり、投稿文／タイトル案の根拠にも使われていた。修正前は字幕PATCHが200でも未保存2件が残り、自動決定でフックが変わると動画URLが変わって再生も停止した。前のボタン修正の合成データには投稿文の根拠・タイトル案がなく、キュー登録もスタブだったため、この条件を確認できていなかった。
- 下書きの原因と変更: COWが字幕IDと投稿文／タイトル案の根拠IDを変更するが、自分の保存応答では内容下書きのrebaseを省略していた。`usePersistedReviewDrafts`で自分の応答も未変更の内容だけ保存済み値へ同期する。既にブラウザへ残った古い根拠IDも、同じindex・時刻・元字幕indicesを持つ一意のCOW先だけへ置換する。字幕や手で書いたタイトル等は破棄せず、曖昧な根拠は推測しない。未保存表示を隠す変更ではない。
- 動画の原因と変更: 編集用の文字なしMP4にもフックを焼き込み、その区間をキャッシュキーへ含めていた。加えてプレイヤーがフックの変更で再生成・pause・先頭seekを行っていた。編集用映像を本編だけの`live-subtitle-review-v5`とし、既存のブラウザ再生時計で本編からフックを再生する。時計の区間更新では本編の元映像時刻と再生／停止状態を維持する。書き出し待ち／書き出し中への遷移でも編集プレイヤーを切り替えず、完成後は従来どおり正式動画を表示する。
- 互換と検証の維持: `livePreviewHookDurationSeconds`を追加（新しい映像は0、項目のない旧映像は既存のフック長）。実際の再生元と再開用キーを同じ解決結果から作る。範囲・画角・元動画などが変わればキャッシュを更新する。正式プレビュー／完成動画のフック・尺・字幕・品質検査は変更しない。初回のv5映像生成までは旧映像の時刻を保持し、フック付きShortsで正式版と本編映像の両方を新規作成するときは別々に生成する（既にある本編は再利用する）。launcher／Codex契約／依存は変更せず、中継再起動は不要。
- 隔離画面の結果: API18350・Next.js18351、コピーDB/storageで通常1の共有字幕1行を保存→未保存0件、続けて共有字幕2行をまとめて保存→未保存0件を確認。実際の自動決定関数も実行し、フック2.58秒→3秒の更新後も編集用動画のURLが変わらず再生が継続した。停止中の複数行保存でも元映像の128.322218秒を維持した。字幕の確定状態と他clipの字幕・内容は維持。コピーでは元動画の参照とプレビューキーを隔離先へ変更している。Codex・サムネ抽出・正式動画の再生成はモックであり、実Codex／本番の書き出し受入とは区別する。
- 隔離の訂正と稼働データ: 初回のフロント起動でメディア用プロキシの環境変数が不足し、稼働APIへGET1件が届いて404となった。停止後、公開APIとプロキシの両方を隔離APIへ設定して再開。対象ジョブのJSON全件のSHA-256、コピー取得時と現在のjobs／export_items／source_clip_usage／clip_rejectionsの行の一致、全件テスト前後の稼働DBのサイズ・更新時刻の不変を確認した。稼働字幕の編集・ジョブの再試行・サービス反映は行っていない。検証サーバーは停止済み。
- 検証: Ruff 0.16.10、backend全件2547成功・2skipと追加のCOW根拠保護回帰1件が成功。frontend51ファイルのtest・lint・typecheck・buildも成功（CI結果はPR本文に記録）。COW後の下書き／古い根拠IDの回復／本当の手直しの保持／本編映像の再利用／実際の範囲変更での更新／旧フック時刻互換を回帰テストで固定。主フォルダの未コミットSTATUS運用記録は保護し、このPRには混ぜない。CI成功後も未マージ・Docker未反映でレビュー待ちとする。
## 2026-11-02 task-238追補：旧下書きの復元による未保存の再発を解消

- 原因と再現: PR #178で保存応答の根拠IDと編集映像を修正したが、旧ブラウザ下書きの`content`は詳細設定の全量で、ポーリングによって`baseContent`だけが新しくなり、自動更新と人の編集を区別できなかった。対象ジョブ`job_ac031265d2224d82b1d5535fcd944b8a`の旧・現行JSONを使い、実Reactフックで公開タイトル・タイトル候補・表示タイトル・サムネ文言2項目・字幕強調の6項目が保存応答後も未保存に残る経路を隔離環境で再現した。稼働ブラウザの現在の下書き自体は取得しておらず、その内容まで確認済みとはしない。
- 修正: `contentDraftSync.ts`と下書きフックで、操作時に変更した項目をブラウザ専用の`_editedFields`へ記録する。確定済みautoの保存応答・背景処理・ポーリングでは、未編集の値はサーバーに追従し、実際の手入力だけを保護する。保存と一致した項目は編集印も解除する。APIへは既存の明示的な項目だけを送信し、API・DB・launcherは変更しない。未保存件数と保存可否の比較も同じ関数へ揃える。
- 旧下書きの保護: 出所を判別できない旧詳細値は、字幕・元の比較基準・画角を含む下書き全体を同じブラウザのjob/clip別保護領域へ退避し、字幕の未保存入力は通常どおり引き継ぐ。詳細編集には保護した値を明示的に復元する欄を置き、復元は既存の編集可能条件に従う。退避に失敗した場合は入力を破棄せずエラーを出す。手動・未確定の旧編集経路は移行しない。他ジョブの下書きは触らない。
- 隔離画面: API18352・Next.js18353、コピーDB/storage、実ジョブJSONとコピーしたMP4を使用。旧下書きの字幕を復元→字幕を入力して保存→実際の`run_confirmed_clip_decisions`の結果を取得するまで操作し、保存した文字と「未保存の変更0件」を確認した。編集用MP4のURLと停止位置125.1秒も維持した。Codex・サムネ抽出・動画再生成はモックであり、実Codex/本番書き出しの受入ではない。旧詳細値を保護欄から復元できること、新しく手入力したタイトルが背景更新後も残ることも確認した。証拠は`.codex_tmp/q238sync3/`。一時画面・検証サーバーは撤去・停止済み。
- 検証: Ruff 0.16.10の`check . ../launcher ../scripts`、backend全件2548成功・2skip、frontend52ファイルのtest・lint・typecheck・build成功。旧全量下書き・退避と重複防止・退避失敗・手編集の保持・保存応答/取り消し・旧モードの不変・job別破棄を回帰テストで固定。全件pytestの前後で稼働DBのサイズと更新時刻は不変。稼働環境・ユーザーの画面・稼働データは変更していない。
- 状態: CIはPRで確認し、成功後もマージ・Docker反映せずレビュー待ちで止める。主フォルダの未コミットSTATUS運用記録は保護し、この変更には混ぜない。
## 2026-11-02 task-236追補：完成検査のフレーム時刻とフック継ぎ目の誤判定を修正

- 症状・調査: `job_ac031265d2224d82b1d5535fcd944b8a`は2026-11-01 19:01:58 UTCに`final_output_incomplete`で字幕確認へ戻っていた。両RQキュー・実行中登録は0件。全7本が字幕画素不一致、通常1・ショート1/5は冒頭音声も不一致。各1回の同一条件再書き出しでも同じ出力ハッシュと不合格が残っていた。停止した未公開MP4は既存の後片付けで削除されている。
- 字幕の原因・修正: 従来は実MP4だけ`fps=5`で変換し、参照は0.2秒間隔の別時計で描いていた。実データの7.4秒の字幕は一致率1.0だが、旧検査が選んだ約7.5秒のコマは切替後で0.01997となることを再現。`inspection/subtitles.py`で選んだ実フレームを分岐し、同じPTSの透明面に確定字幕を描く方式へ変更した。NUT/PyAVでPTSを保持し、Windowsのpipeは前方読み取りだけを公開する。字幕切替±1msのlibass丸めでは内部サンプルを検証し、短いcueは中点へ1回シークして追加照合。検査時間上限は全サンプル共通。画素RGB差60・各色群72%以上は不変で、観測できないcueを合格にしない。
- 音声の原因・修正: 小数秒フックのconcatで、音声が映像の端数フレームへパディングされる。通常1/ショート1/5は本編先頭の約3.375/10/6.625msを揃えると同じ音声と確認できた。`inspection/media.py`では本編の比較だけ正方向の最大1出力フレーム・50ms以下でPCMを整列し、相関0.90は維持。フック自身・フック無しの冒頭は整列しない。生の相関、整列量、上限を検査根拠へ追加した。字幕・映像・設定値は書き換えない。
- コピー検証: DB/JSONのコピーと、読み取り専用にマウントした保存済み正式プレビュー7本・元音声を、CPU上限2/ネットワークなしの独立コンテナで照合。今回停止した字幕画素・冒頭音声の検査は全7本で通った。検査時間は通常1約44秒、通常2約143秒、ショート約8〜13秒（ショート2の短いcueは追加サンプル1件）。証拠は`.codex_tmp/q238inspection/`。これは保存済みプレビューの当該検査であり、削除済みの最終MP4・全技術検査・実Codex内容検査・公開完了の受入ではない。稼働ジョブの再試行、DB/字幕の編集、Docker反映は行っていない。対象の主要JSON4ファイルのSHA-256と稼働DBのサイズ/更新時刻は不変。
- 検証: Ruff 0.16.10成功、backend全件2556成功・2skipに加え、最後の境界/追加サンプル処理を含む関連62件が成功。25/59.94/60fpsで隣接字幕の切替、小数秒フック4条件、誤った場面・整列上限、短い字幕の追加観測と欠落検出、観測不能、既存の局所修復・手動値保護を確認。frontend52ファイルのtest・lint・typecheck・buildも成功（ビルドは作業ツリーへlock通りの依存を導入して実施）。最終版の全件CIはPRで確認する。
- 範囲・状態: 完成検査の契約文書へ時刻保持と整列の根拠を追記。launcher/Codex契約/依存は変更せず、中継再起動は不要。主フォルダの未コミット運用記録は混ぜない。PRを作成し、CI成功後もマージ・反映・稼働ジョブの再試行はせずレビュー待ちで止める。


## 2026-11-05 task-240 確定済み字幕の個別書式を保存

- 原因: 個別書式ボタン・書式タブが clip 全体の isEditable に従い、確定後の字幕 PATCH は文字だけを保存していた。
- 変更: 個別字幕の編集だけ isSubtitleEditable を使用。共通書式・タイトル・フック・画角等の編集可否は維持。既存 segments PATCH に clipId、subtitleStyles、beforeSubtitleStyles を追加し、空の文字差分でも書式だけを保存できる。変更前書式の一致・対象字幕の区間・区間重複の禁止を検証する。
- 保存: 書式は既存の clip 別 subtitleStyles に保存。文字との同時保存は従来の copy-on-write、処理中は pending_edits、完成後は renderClipIds を利用。確定・他 clip の字幕/書式/正式プレビュー・manualDecisionFields を維持する。
- 書式だけの変更は自動決定の対象を空にし、既存 worker で正式プレビューと部分再書き出しだけを継続する。進行中の自動決定は中断せず pending に保存し、完了後に反映する。
- 回帰検証: 修正前 main 0b77cd5 で backend 5件と frontend の有効ボタン検査が失敗し、変更後は関連検査が成功。隔離 DB/storage・18440/13440 の画面で確定済みショート1行を Noto Serif CJK JP / #FF4040 に変更し保存。再読み込み後も確認済み・未保存0件、プレビュー ASS と書き出し用 ASS への反映、他 clip・共有字幕の不変を確認した。
- 検証: backend 全件 2537 passed / 30 skipped、追加7件・既存関連テスト、Ruff 0.16.10、frontend test/lint/typecheck/build 成功。最終 CI 結果は [PR #181](https://github.com/yoyowasa/AutoClipper-Web/pull/181) を参照。
- 制限: 画面は合成動画の隔離環境、書き出しの継続は偽エンジンの統合テストで確認。稼働環境への反映・実ジョブの操作は行わない。launcher・Codex契約は変更なし、中継の再起動不要。

## 2026-11-05 task-241：帯・安全範囲からはみ出す文字の自動修復と、個別書式の継承

- 目的: 個別書式で色だけを変えた字幕行に、当時の標準書式（縦位置75.5%・110px）が一式保存されて手の指定扱いになり、自動調整から外れて下の帯にかかり、`overlay_layout_outside_safe_area` で止まっていた（job_969023d3… のショート3本・計18行、人は色だけを変更）。原因に関係なく、はみ出しをシステムが自動で直して先へ進める。
- 正本との差分（ユーザー承認済み）: 手の指定がある書式でも、帯・安全範囲に収めるための位置・サイズの補正は自動で行う。色・フォント・縁取り・手で入れた改行・文字は変えない。
- 自動修復: `jobs/overlay_layout_repair.py` で、品質ゲートと同じ幾何計算（`overlay_geometry.py` に共通化）ではみ出す字幕行・タイトル・フックを特定し、①文字サイズを下限まで下げる、②それでも収まらなければ縦位置を最小量だけ動かす。自動の見た目決定・保存・プレビュー・最終検査の修復の前に実行し、修復後に同じ計算で検査し直す。検査の基準は変えない。修復できない行だけ失敗として残す。修復は choiceHistory（`overlay-layout-repair-v1`）と clip の `overlayLayoutNotices` に記録する。
- 個別書式の継承: 行の書式は人が変えた項目だけを保存し（`styleVersion: 2`）、未指定の項目は clip の自動調整後の字幕書式から継承する（`cue_styles.py`）。旧来の一式保存は読み込み時に、保存時の標準書式と一致する項目を未指定へ移行する。manualDecisionFields は `subtitle_styles.primaryColor` のように変えた項目だけを記録する。
- 画面: `OverlayLayoutNotices.tsx` で、修復した行・修復できない行を clip・秒数・文字・内容（縮小px／移動px／はみ出し量と相手）で一覧表示し、押すとその時刻と行の書式を開く。書式エディタは行の変更を差分だけ保存する。
- 実データのコピーでの確認: job_969023d3ad7e4f93aea2d9159c7708e5 の字幕確認JSONをscratchへコピーして読み込み・修復・品質ゲートを実行。ショート2・3・5の色（#9BFF9B 等）は保持され、行の縦位置は clip と同じ72.92%に揃い、2行の下端は最大1548px（許容1560px）で overlay_layout は pass。手の指定は `subtitle_styles.primaryColor` だけになった。稼働DB・storageは変更していない。
- 検証: backend 全件 2547 passed / 30 skipped、Ruff 0.16.10 成功、frontend test・lint・typecheck・build 成功。CI 結果は PR を参照。
- 制限: 隔離環境の実画面での操作確認と、実ジョブの再処理は未実施。既存の job_969023d3… は反映後にユーザーの指示で再処理する。launcher・Codex契約・依存の変更なし、中継の再起動不要。

## 2026-11-06 task-243：人の字幕修正の学習（キャラ別・完全一致の語のみ）

- 目的: 字幕は人の修正が最も多く、同じ語の直しが繰り返される（実データ: 923行中121行を修正。「ラデン→らでん」15回、「リグロス→ＲｅＧＬＯＳＳ」5回、「ソピ→そぴ」3回など）。人が実際に直した語だけを、次回の字幕生成時に自動で置換する。
- 正本（現行・到達仕様§3.3-3）の例外として、2026-11-06にユーザー承認（キャラ単位）。詳細は [字幕の語の学習](docs/SUBTITLE_TERM_LEARNING.md)。意味・文脈・タイミングの補正や新しい語の提案は行わない。
- 学習: `subtitle_terms.py`。字幕保存時（`write_subtitle_review`）に、人が直した行の差分から「元の語→直した語」を取り、ジョブごとの状態として `storage/subtitle_terms/<キャラ>.json` へ保存（idempotent）。レビュー文書に `characterPresetName` を追加。
- 有効条件: 3回以上（2本以上、または1本だけなら5回以上）、直し先の最多が80%以上、直さず残した例を含めて80%以上、元へ戻された回数2回未満、「使わない」でない。※1本だけの扱い（5回）は、承認された「3回」に加えた安全側の条件。
- 適用: `run_autoclipper_job` が字幕レビュー作成の直前に、そのキャラの有効な語を1パスで置換（長い語優先、単語時刻も更新）。置換は人の修正として数えず、`learned_subtitle_terms.json` に記録。失敗しても元の文字起こしで続行。
- 画面・API: 設定画面に「字幕の語の学習（キャラ別）」、GET `/api/subtitle-terms` と POST `.../disable|enable`（Origin確認）。語ごとに止められる。
- 検証: backend `test_subtitle_terms.py` 14件（語の抽出、3回/5回の条件、キャラ別、残した例、戻し、無効化、長い語優先と連鎖なし、単語時刻、保存時の学習・outputs外では学習しない、runner適用と記録、置換が人の修正にならない、API とOrigin）、frontend `subtitleTerms.test.ts`。実データの字幕レビュー（コピーせず読み取りのみ、学習先はscratch）で学習を実行: 現時点で有効になる語は「ラデン→らでん」（らでんキャラ・そぴあキャラ）と「リグロス→ＲｅＧＬＯＳＳ」。稼働の storage は変更していない。
- 制限: 確認していない行は「残した」と数えない。誤置換はキャラ別一覧から語ごとに止められるが、効果は未確認。launcher・Codex契約・DB構造の変更なし、中継の再起動不要。
## 2026-11-06 task-242：手動の選択・人の修正も選び方の学習に使う

- 目的: 手で直した動画を、動画ごと学習から外していた（`MIXED_PROVENANCE`）のをやめる。ch1 は手直しが混在するという理由で判定が保留されていた。人の修正そのものも、30日を待たずに許可リストの1項目へ反映する。
- 正本（docs/INTELLIGENCE_CHOICE_POLICIES.md）の変更（2026-11-06ユーザー承認）: 基準1を「自動・手動・fallbackのすべてを使用、出所は群の属性として保存・表示」へ、基準5「人の修正から学習」を追加、「手動と自動の混在は次回評価から外す」を「項目ごとの出所として記録し評価に使う」へ変更。
- 比較群: `choice_policy_evidence.py` で動画単位の除外（mixed）を廃止し、`pure` は出所が自動／手動／fallbackの群を使う。出所未記録の群は使わない。30日評価・20%改善・到達率・最小5本・1項目最大10%・重み0.5〜2.0・巻き戻し・再採用防止は不変。
- 人の修正: `choice_evaluation.py` の `record_corrections` が、制作記録の選択履歴から「自動の適用値→手動の最終値」の変更を集める（タイトルは推薦案と選択案のintent、文字スタイルはbold、画角・演出・範囲は既存の許可項目）。色やフォント名など許可リストに対応しない差は設定値にならず、`key` なしで記録だけ残る。集計 `choice_evaluations.corrections` に保存される。
- 反映: `choice_policy_corrections.py`。同じチャンネル・キャラ・形式で、前回更新以降の同じ方向の修正が5本以上そろったとき、`choice_policy_engine.py` が1項目を最大10%動かす（理由 `HUMAN_CORRECTIONS`）。他の更新と同じ「1回の分析で1項目」の上限と、巻き戻した組み合わせの再採用防止、同じ根拠の再更新防止を適用。修正由来の版は、その版で作った動画（30日判定済み5本以上）と他の版の動画の中央値で判定し、20%以上悪化したら直前の版へ戻す。5本そろうまでは次の更新を保留する。
- 画面: 分析画面の「選び方の版」に、比較群の出所（自動／手動／代替）と、修正由来の更新の根拠（変更前→変更後）を表示する。旧 `MIXED_PROVENANCE` の履歴は「旧基準」と表示する。
- 検証: backend `test_choice_policies.py` に、manual/fallbackが根拠になること、別項目の手動で動画が除外されないこと、5本の同方向修正で1項目だけ+10%、4本・色のみ・自動→自動では動かないこと、悪化判定と巻き戻し後の再採用防止を追加（旧テストの「manualは保留」は新基準に更新）。frontend `choicePolicies.test.ts` を更新。稼働DBのコピーで分析を実行した結果、ch1・ch2とも `hold / INSUFFICIENT_OR_UNCONFIRMED`（MIXED_PROVENANCEは解消。30日判定済み動画がまだなく、ch1の修正は5本未満: タイトル→factual 2件）。
- 制限: 修正由来の学習は、公開して制作記録と結び付いた動画に限る（結び付く前の修正は数えない）。許可リストに対応する修正だけが対象で、1人の操作者の癖が反映される。実際の30日後の効果は未確認。launcher・Codex契約・DB構造の変更なし、中継の再起動不要。

## 2026-11-06 task-244：既存ジョブの字幕修正も学習する（キャラ名の補完）

- 症状: task-243の反映前に作った字幕確認の文書は `characterPresetName` を持たず、作業中の7件で字幕を直しても学習されなかった。
- 変更: `subtitle_review.py` の学習フックが、文書にキャラ名がなければジョブの設定（`characterPresetName`）から補い、文書にも保存する。ジョブ・キャラ名がなければ従来どおり学習しない。保存済みの修正（`edited` 行）は次の保存で一度に取り込まれる。
- 検証: `test_subtitle_terms.py` に、キャラ名のない文書が保存時にジョブ設定から補われて学習されること、ジョブがなければ補わないことを追加。backend `test_subtitle_terms.py`・`test_subtitle_review.py` 35件成功、Ruff成功。backend 全件 2567 passed / 30 skipped。frontend は変更なし。
## 2026-11-01 運用：PR #174（task-238）のマージとDocker反映

- 許可とマージ: ユーザーの「merge commitでマージして、いつもの手順でDockerへ反映」に従い実施。Python3.11／3.12・frontendのCI成功を確認したhead `3efa131` をPR #174からmerge commit `24c460a` でmainへ取り込み、ブランチは削除していない。mainのtreeはCI成功headと一致。
- 事前確認: 主フォルダの未コミットSTATUS.mdの運用記録47行を原文・追記部分・SHA256付きで保全し、取り込みとbuild時はmain・未コミット変更なしを確認。切り抜き／分析の両RQキュー・実行中登録・scheduled／deferred／intermediateは0件、DBの実行中ジョブなし、中継requests／processingも0件。実行コンテナのCompose作業フォルダとstorageのbind mountが主フォルダを参照することを確認した。
- バックアップ: SQLiteのConnection.backup()で `storage/backups/autoclipper-20261101-025922-before-pr174.db` を作成。integrity_check=ok、jobs16件・export_items11件が元DBと一致。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend` 成功。4サービスを再作成。backendはhealthy、worker／intelligence-worker／frontendはrunning。RedisはコンテナIDと起動時刻が不変。
- 動作とコード: backendの `/health`・`/api/health`、frontendの `/upload`・`/settings` が200。workerのav18.1.0／faster-whisper1.2.1を確認。backend／worker／intelligence-worker各15ファイル、frontend17ファイルの変更対象ソースがmainの作業ツリーとSHA256一致。照合スクリプトは最初に誤った `/app/app` を指定して失敗したため、Dockerfileと実際のmodule位置 `/app/backend/app` を確認して指定を直し、全件照合し直した。アプリの起動後ログではERROR／CRITICAL／Traceback／Exceptionは0件。
- データと中継: jobs16件（切り抜き確認待ち7・字幕確認待ち7・completed2）とexport_items11件はバックアップと全行・全項目一致、DBのintegrity_check=ok。両キュー・実行中登録、中継requests／processingは反映後も0件。Codex中継は再起動せず、ready・PID21444の生存・契約／コードの指紋とmainの一致・反映前からの不変を確認。
- 記録の保護: 退避した既存の運用記録47行をバイト単位で維持してmainのSTATUS.mdへ戻し、この記録だけ追記した。既存記録は削除・改変・コミットしていない。照合結果は `.codex_tmp/pr174-deploy/` に保存。
- 未確認・実施しないこと: 状態更新を伴い得るジョブGET・字幕確認GET・結果GET、実ジョブの新規実行／再試行、字幕編集・確定・再生成は呼んでいない。稼働ジョブでの字幕追加・自動決定・部分再書き出しの受入はユーザー操作で今後確認する。アプリコードの追加変更なし。今回の差分は未コミットの運用記録だけとする。


## 2026-11-01 運用：PR #175のマージと字幕入力の修正の反映

- 許可と反映元: ユーザー指示によりPR #175をmerge commit `53513e6`でマージし、mainをDockerへ反映した。CIはPython 3.11／3.12各2543成功・4skip、frontend成功。アプリコードの追加修正は行っていない。
- 事前確認: main `24c460a`、未コミット変更は既存のSTATUS.md運用記録59行だけ。原文と追記分を`.codex_tmp/pr175-deploy/`へ保護し、main更新後に追記分をバイト一致で復元した。両RQキューのqueued／running／scheduled／deferred／intermediateはすべて0、実行中のアプリジョブ・同期・分析はなし、中継requests／processingも0だった。
- バックアップ: SQLiteのbackup()で`storage/backups/autoclipper-20261031-185724-before-pr175.db`を作成（ファイル名の時刻はUTC）。integrity_check=ok、jobs 16件／export_items 11件で元DBと一致。
- Docker: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend`成功。frontendを再作成し、変更のないbackend／worker／intelligence-workerはビルドキャッシュと既存コンテナを利用。RedisのID・起動時刻は不変。全サービスrunning、backend healthy。
- 反映確認: `/health`・`/api/health`・`/upload`・`/settings`は200。変更したfrontendソース10ファイルのSHA-256がmainと一致。workerのav 18.1.0／faster-whisper 1.2.1。反映後のログ検査にエラーなし。Codex中継はready、PID 21444・契約／コード指紋はmainと一致し、再起動していない。
- データと残る確認: jobs 16件（切り抜き確認待ち7、字幕確認待ち7、completed 2）とexport_items 11件は全行のハッシュが反映前と一致。両キューと中継依頼は反映後も0。状態更新を起こし得るジョブ／字幕確認API、実ジョブの再試行・編集は実行していない。入力と遅い応答の確認はPR #175の隔離環境で実施済みだが、稼働環境での実IME入力は未確認。既存の運用記録を保持し、この追記も未コミットで残す。


## 2026-11-01 運用：PR #176のマージと字幕の一括修正の反映

- 許可と反映元: ユーザー指示によりPR #176をmerge commit `c3d5aec`でマージし、mainをDockerへ反映した。CIはPython 3.11／3.12各2543成功・4skip、frontend成功。マージ後のtreeはCI済みhead `377cb45`と一致する。アプリコードの追加変更は行っていない。
- 事前確認と文書保護: main `53513e6`、未コミット変更は既存のSTATUS.md運用記録69行のみ。原文と追記分を`.codex_tmp/pr176-deploy/`へ保護し、main更新後に追記分をバイト一致で復元した。切り抜き／分析の両RQキューのqueued／running／scheduled／deferred／intermediateはすべて0。実行中のアプリジョブ・同期・分析はなく、中継requests／processingも0だった。
- DBバックアップ: SQLiteのbackup()で`storage/backups/autoclipper-20261101-084439-before-pr176.db`を作成（日本時間のファイル名）。integrity_check=ok、jobs 16件／export_items 11件で元DBと一致した。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend`成功。frontendを再作成し、変更のないbackend／worker／intelligence-workerはビルドキャッシュと既存コンテナを利用した。RedisのID・起動時刻は不変。全サービスrunning、backend healthy。
- 反映後の確認: `/health`・`/api/health`・`/upload`・`/settings`は200。変更したfrontendソース5ファイルのSHA-256がmainと一致し、workerのavは18.1.0、faster-whisperは1.2.1。反映後のログ検査にエラーなし。中継はreadyでPID 21444・契約／コード指紋は不変かつmainと一致し、再起動していない。
- データと受入の区別: jobs 16件（切り抜き確認待ち7、字幕確認待ち7、completed 2）とexport_items 11件は全行のハッシュが反映前と一致。両キューと中継依頼は反映後も0。状態更新を起こし得るジョブ／字幕確認APIや、実ジョブの編集・再試行は実行していない。一括修正・取り消し・再適用の操作確認はPR #176の隔離環境で実施済みで、稼働ジョブ上の操作受入は未実施。既存の運用記録を保ち、この追記も未コミットで残す。


## 2026-11-01 運用：PR #177のマージと字幕保存ボタンの修正の反映

- 許可と反映元: ユーザー指示によりPR #177をmerge commit `0ebfbd2`でマージし、mainをDockerへ反映した。CIはPython 3.11／3.12各2543成功・4skip、frontend成功。マージ後のtreeはCI済みhead `61745c6`と一致。アプリコードの追加変更はない。
- 事前確認と文書保護: main `c3d5aec`、未コミット変更は既存のSTATUS.md運用記録79行のみ。原文と追記分を`.codex_tmp/pr177-deploy/`へ保護し、main更新後に追記分をバイト一致で復元した。切り抜き／分析の両RQキューのqueued／running／scheduled／deferred／intermediateはすべて0。実行中のアプリジョブ・同期・分析はなく、中継requests／processingも0だった。
- DBバックアップ: SQLiteのbackup()で`storage/backups/autoclipper-20261101-235706-before-pr177.db`を作成（日本時間のファイル名）。integrity_check=ok、jobs 16件／export_items 11件で元DBと一致した。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend`成功。frontendを再作成し、変更のないbackend／worker／intelligence-workerはビルドキャッシュと既存コンテナを利用。RedisのID・起動時刻は不変。全サービスrunning、backend healthy。
- 反映後の確認: `/health`・`/api/health`・`/upload`・`/settings`は200。変更したfrontendソース2ファイルのSHA-256がmainと一致。workerのavは18.1.0、faster-whisperは1.2.1。反映後のログ検査にエラーなし。中継はreadyでPID 21444・契約／コード指紋は不変かつmainと一致し、再起動していない。
- データと受入の区別: jobs 16件（切り抜き確認待ち7、字幕確認待ち7、completed 2）とexport_items 11件は全行のハッシュが反映前と一致。両キューと中継依頼は反映後も0。状態更新を起こし得るジョブ／字幕確認API、実ジョブの保存・再試行は実行していない。保存ボタンの操作確認はPR #177の隔離環境で実施済みで、稼働ジョブでの保存受入とは区別する。既存の運用記録を保ち、この追記も未コミットで残す。


## 2026-11-02 運用：PR #178のマージと字幕保存・編集映像の同期修正の反映

- 許可と反映元: ユーザーの「マージして反映」に従い、Python 3.11／3.12各2546成功・4skip、frontendのCI成功head `448c320` をmerge commit `f3a3fdc`でmainへ取り込んだ。マージ後のtreeはCI済みheadと一致。アプリコードの追加変更は行っていない。
- 事前確認と文書保護: main `0ebfbd2`、未コミット変更は既存STATUS運用記録89行だけ。`.codex_tmp/pr178-deploy/`へ原文・追記分・SHA-256を保護し、main更新・build開始時は変更なしにした。反映後に89行をバイト一致で復元した。両RQキューのqueued／running／scheduled／deferred／intermediate、DBの実行中ジョブ・同期・分析、中継requests／processingは事前にすべて0。Compose作業フォルダと3サービスのstorage bind mountが主フォルダを参照することも確認した。
- DBバックアップ: SQLiteのbackup()で`storage/backups/autoclipper-20261102-011008-before-pr178.db`を作成（日本時間）。integrity_check=ok、jobs16件／export_items11件が元DBと一致。
- Docker: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend`が成功。4サービスを再作成し、backend healthy、他サービスrunning。RedisのID・起動時刻は不変。
- 反映確認: `/health`・`/api/health`・`/upload`・`/settings`は200。backend／worker／intelligence-workerそれぞれ変更ソース3ファイル、frontend7ファイルのSHA-256がmainと一致。workerの編集映像rendererはv5、av18.1.0／faster-whisper1.2.1。4サービスの起動後ログにERROR／例外なし。Codex中継は再起動せず、ready・PID21444・契約／コード指紋のmainとの一致と反映前からの不変を確認した。
- 反映後のキューの変化: 最終のidle確認は切り抜きキュー6待ち・1実行中で停止した。読み取り調査で、起動直後から続く`job_ac031265d2224d82b1d5535fcd944b8a`の字幕確認GETにより、新しいv5編集映像を用意するプレビュー7件が登録されたことを確認。PRに記載した初回の作成に当たり、新規ジョブ／再選定ではない。処理を止めたり取消・再試行したりせず、正常起動とコード照合を別途確認した。確認時点では1件完了、5待ち・1実行中、分析キューは0。反映後キュー0件の確認が通ったとは記録しない。
- データと受入の区別: jobs16件（切り抜き確認待ち7・字幕確認待ち7・completed2）とexport_items11件は全行・全項目のハッシュが反映前と一致、DBのintegrity_check=ok。こちらから状態更新を起こすジョブ／字幕確認API、実ジョブの保存・再試行は行っていない。稼働中のプレビュー初回生成の完了と、稼働画面での字幕保存の受入は未確認。コピー環境での保存0件・再生継続の検証と区別する。既存の運用記録を保ち、この追記も未コミットで残す。


## 2026-11-02 運用：PR #179をマージしてDockerへ反映

- 許可・マージ: ユーザー指示でPR #179をmerge commitでマージ。CIはPython 3.11/3.12・frontend全3件成功、head `5357ef5`を確認し、mainは`686e7a1d78d0ead7b581e57605e1219517539b17`。launcher/Codex契約に変更はなく、中継の再起動は行っていない。
- 事前確認: 通常1の正式プレビュー1件が実行中だったため、終了を待って再確認した。両キューのqueued/running/scheduled/deferred/intermediate、DBの実行中ジョブ・同期/分析、中継requests/processingはすべて0件。未コミットSTATUSの運用記録100行は`.codex_tmp/pr179-deploy/`へSHA-256付きで保護し、main更新後に同じバイト列のまま戻した。既存の運用記録はコミットへ混ぜていない。
- バックアップ: SQLiteのbackup()で`storage/backups/autoclipper-20261102-020927-before-pr179.db`を作成。integrity_check=ok、元とjobs 16件・export_items 11件で一致。
- 反映: GPU構成で`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build backend worker intelligence-worker frontend`成功。変更のあるfrontendを再作成し、変更のないbackend/worker/intelligence-workerはビルドキャッシュ・既存コンテナを利用した。RedisのコンテナID・起動時刻は不変。
- 反映後: 4サービスrunning、backend healthy。backend `/health`・`/api/health`、frontend `/upload`・`/settings`は200。変更したfrontendソース9ファイルのSHA-256がmainと一致。workerはav 18.1.0/faster-whisper 1.2.1、編集映像はlive-subtitle-review-v5。ログのエラー0件、両キューと実行中登録は0件。
- データ・中継: DBのintegrity_check=ok。jobs/export_itemsの全行ハッシュ・件数・状態内訳は反映前後で不変（切り抜き確認待ち7、字幕確認待ち7、completed 2）。中継はready、pid 21444と契約/コード指紋は不変でmainと一致。ジョブ取得API・字幕取得API・再試行は呼ばず、ユーザーのブラウザの下書きにも触れていない。稼働画面での保存操作そのものの受入は未実施（コピー環境の確認とは区別する）。


## 2026-11-02 運用：PR #180の反映と対象ジョブ7本の再書き出し完了

- 許可・マージ: ユーザー指示でPR #180をmerge commitでマージし、main `0b77cd57f0ee3f059270c51b0ffd388d9b15b511`を反映。CIはhead `e95256b`のPython 3.11/3.12・frontend全3件成功。Codex中継の再起動は行っていない。
- 事前確認・保護: 両RQキューのqueued/running/scheduled/deferred/intermediate、DB実行状態・同期/分析、中継requests/processingは0件。未コミットSTATUS運用記録110行をSHA-256付きで退避し、main更新後に同じバイト列で復元した。既存記録はコミットに混ぜていない。
- バックアップ: SQLite backup()で`storage/backups/autoclipper-20261102-050152-before-pr180.db`を作成。integrity_check=ok、元とjobs 16件・export_items 11件で一致。対象ジョブのJSON115ファイルも`storage/backups/pr180-job_ac031265d2224d82b1d5535fcd944b8a-20261102-050152/`へ相対パスで退避し、SHA-256を照合。
- 反映: GPU構成の`up -d --build backend worker intelligence-worker frontend`成功。backend/worker/intelligence-workerを再作成し、変更のないfrontendは既存コンテナを利用。全サービスrunning、backend healthy。backend `/health`・`/api/health`、frontend `/upload`・`/settings`は200。変更した検査コード2ファイルのSHA-256は3サービスともmainと一致。av 18.1.0/faster-whisper 1.2.1を確認。起動ログのエラー0件。反映前後のjobs/export_items全行は不変。
- 再書き出し: `job_ac031265d2224d82b1d5535fcd944b8a`について、退避後に字幕確認JSONが変わっていないことと、全7本の字幕確定・自動決定readyを確認。既存の`POST /api/jobs/{id}/subtitle-review/finalize`を1回呼び出し、202で再開。2026-11-01 20:04:04 UTCに開始し、20:19:05 UTCにcompleted/100%/error_codeなしで完了した（約15分）。
- 完成物: 通常2本・ショート5本のMP4、サムネ7枚、制作記録7件を確認。各MP4のSHA-256は最新検査記録と一致し、7本とも修正前に誤判定されたMP4とも同一だった。全15項目×7本（実Codexの内容/サムネ判定を含む）がpassで、今回の追加修復は0回。サムネは画像として読み取り検証、制作記録のrecordId/jobId/完成尺はExportItemと一致。結果APIは200で通常2本・ショート5本を返す。
- 不変と稼働: 確定字幕の文字/区間/対象clip、タイトル・フック・画角・文字スタイル・投稿文・manualDecisionFieldsは退避時と一致。他15ジョブと既存11書き出しの全行も不変。DBはjobs 16件・export_items 18件、状態は切り抜き確認待ち7・字幕確認待ち6・completed 3。終了後は両キュー/実行中登録/中継依頼0件。RedisのID/起動時刻と、中継のready・pid 21444・契約/コード指紋は不変。証拠は`.codex_tmp/pr180-deploy/`。この1ジョブの実運用確認と、他の動画での検査精度の一般的な受入は区別する。


## 2026-11-05 PR #181 反映（task-240 確定済み字幕の個別書式）

- PR #181 を merge commit でマージし、main `1271170` を backend / worker / intelligence-worker / frontend へ GPU 構成で再build・反映。Redis と Codex中継は再起動していない。
- 事前・事後: 両 RQ キューと実行中/待機登録は0、DBに実行中ジョブ・同期/分析なし、中継 requests/processing は0、ready と指紋・PIDの不変を確認。
- SQLite backup(): `storage/backups/autoclipper-20261105-150746-before-pr181.db`。integrity_check=ok、jobs=17 / export_items=7 が一致。反映前後の両テーブル全行ハッシュも一致。
- 反映後: backend healthy、他3サービス稼働、/health・/api/health・/upload・/settings は200、worker av=18.1.0、起動ログのエラー0。変更対象 frontend 7ファイル、backend 4ファイル（3サービス）の SHA-256 が main と一致。字幕個別書式の保存フィールドが稼働APIで利用可能。
- 既存の未コミット運用記録121行はバイト単位で保護・復元。稼働ジョブの字幕/個別書式の書き換え・再実行は行っていない。実画面での個別書式操作は先の隔離検証まで。

## 2026-11-05 PR #182（task-241）反映

- 反映前: 両キューLLEN/WIP 0、実行中ジョブ・同期・分析なし、Codex中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper_pre_task241_deploy_20261105T135037Z.db`（integrity ok・主要表の件数一致）。
- マージ: PR #182 を merge commit（a218256）。初回CIは `test_overflow_repairs_instead_of_stopping_before_export` が実Redisへ書き出しを登録して失敗。ローカル実行時にはテスト用ジョブID宛ての書き出し依頼3件が稼働Redisへ入り、稼働workerが `job not found` で即失敗（DB・storageの変化なし、RQの失敗記録が3件増えたのみ）。テストで登録をスタブ化して再CI成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health ok、/settings・/intelligence・字幕確認画面 200、worker/backendで新モジュールのimport成功、直近ログにエラーなし。
- Codex中継: ensure が False だったため stop→ensure で再起動し ready（14:00Z）。待ち依頼なし。※訂正: False は「すでに準備完了で起動不要」の意味で、status.jsonのupdatedAtは起動時の時刻。停止ではなく、再起動は不要だった。
- 未実施: job_969023d3ad7e4f93aea2d9159c7708e5 の再処理（ユーザー指示待ち）。

## 2026-11-06 Codex上限回復後の書き出し再試行（運用）

- 対象: `job_969023d3ad7e4f93aea2d9159c7708e5`。ユーザーの上限回復連絡を受け、保存済みの確定内容で subtitle-review/finalize を再実行。コード変更・Docker反映・中継再起動なし。
- 直前確認: 両RQキューと実行中登録は0件。5clipとも confirmed / automaticDecisionState=ready / previewState=ready。
- バックアップ: `storage/backups/before-codex-review-retry-20261105-151014/autoclipper.db`（SQLite backup、integrity_check=ok）と同フォルダの `subtitle_review.json`。
- 結果: 2026-11-06 00:15:30 JST に completed（100%）、書き出し5件。完成検査5本すべて pass、エラーなし。字幕セグメントは再試行前と一致。前回のCodex失敗が利用上限によるものだったかは記録不足のため未確定。

## 2026-11-06 PR #183（task-242）・PR #184（task-243）反映

- 反映前: 両キューLLEN/WIP 0、実行中ジョブ・同期・分析なし、Codex中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper_pre_task242_243_20261106T040743Z.db`（integrity ok・主要表の件数一致）。
- マージ: PR #183（選び方の学習: 手動も使う・人の修正）を merge commit。PR #184（字幕の語の学習）はSTATUS.mdが競合したため、mainを取り込んで両方の記録を残し（b27acfc）、CI再実行で成功後に merge commit（f040bf3）。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health ok、/settings・/intelligence・字幕確認画面 200、`GET /api/subtitle-terms` は `[]`（学習済みの語は反映後の字幕保存から溜まる）、worker/backendで新モジュールのimport成功、直近ログにエラーなし。
- Codex中継: ensure が False だったため stop→ensure で再起動し ready。待ち依頼なし。※訂正: False は「すでに準備完了で起動不要」の意味で、再起動は不要だった。
- 注意: 既存ジョブの字幕レビューは `characterPresetName` を持たないため、反映前に作った字幕の修正は学習されない。学習は反映後に作ったジョブから始まる。

## 2026-11-06 PR #185（task-244）反映

- 反映前: 両キューLLEN/WIP 0、実行中ジョブ・同期・分析なし、Codex中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper_pre_task244_20261106T044149Z.db`（integrity ok・主要表の件数一致）。
- マージ: PR #185 を merge commit（66c4ebd）。CI 3件成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。backend/worker/intelligence-worker を再作成（frontendは変更なしで継続）。/health ok、/settings・/intelligence・字幕確認画面 200、worker/backendで `_job_character` のimport成功、直近ログにエラーなし。
- Codex中継: ensure は False（`codex_bridge_ready()` が真で起動不要）、PID 58336 の稼働を確認。再起動はしていない。待ち依頼なし。
- 未実施: 既存ジョブの修正の取り込みは、そのジョブの次の字幕保存で行われる。一括取り込みは実施していない。

## 2026-11-06 字幕の語の学習：既存ジョブの取り込み

- ユーザー指示で、字幕確認待ち7件と完成済み2件（job_ac031265…、job_969023d3…）の修正を `storage/subtitle_terms/` へ取り込んだ。字幕の文書は変更なし（ハッシュ一致）。キュー投入なし。
- 有効になった語: 儒烏風亭らでん「ラデン→らでん」15回・「リグロス→ＲｅＧＬＯＳＳ」5回、宙科そぴあ「ラデン→らでん」5回。「ソピ→そぴ」は3回・1本のため学習中。

## 2026-11-07 task-245 リポジトリ棚卸・10月記録アーカイブ

- 目的: Git管理漏れ、統合済みworktreeと古い一時作業物を整理し、10月の作業記録を月別アーカイブへ移す。
- Git管理: `.gitignore` の Runtime storage に `storage/subtitle_terms/` を追加。主フォルダの未コミット運用記録166行は、内容を変えず本ブランチへ写して先にコミットした。主フォルダの `STATUS.md` と `storage/subtitle_terms/` は作業前後でバイト列・ファイルハッシュが一致。
- worktree: 指定27本は各解除直前に `git rev-list --count main..HEAD` が0、`git status --porcelain --untracked-files=all` が空であることを確認し、`git worktree remove` で解除。27ブランチは全て元のHEADのまま残存。指定対象外5本も登録を維持した。
- リンク: task145の `frontend/node_modules` と `.next/standalone/frontend/node_modules` のjunction、他worktreeのworkspaceリンクを先に外した。古い作業物の `task65_xlsx/node_modules` もリンクだけを外した。リンク先へ再帰削除していない。
- 古い作業物: 再走査の候補351項目（棚卸時348項目と差あり）を削除。前回334項目に続き、ユーザーが指定した残り17項目を、非worktree・絶対パス・リンクの再確認後に削除した（17項目にリンクなし）。全名称をPR本文に記録。`STATUS.md` / `docs` が参照する `.codex_tmp/storage` は追加保護し、明示除外27項目（当初の除外17項目を含む）と対象外worktree5本は全て残存。
- フォント関連4フォルダの記録訂正: `font-downloads` / `fonts-20260907` / `font_add_20260925` / `genei_fonts` は指定の削除条件を満たし、棚卸348項目にも含まれていた。当初の指示の「フォント」は稼働用を指す意図だったが範囲が曖昧で、途中で対象外削除と判断して処理を止めた。ユーザーの再確認により、この点を未解決の誤削除としては扱わない。
- 影響確認: 41件のパス・サイズ・日時の一覧は棚卸時CSVに残っており、「削除前のファイル別一覧はない」という前回記録は誤り。ユーザーのCSVと実物の照合で、12件は稼働フォルダに同名・同サイズの実体、8件は同サイズの別名ファイルがあり、残る21件は同じものなし（配布zip、可変フォント2種、キルゴの別ウェイト2種 KanaNA / KanaO、説明文等）。照合はファイル名・サイズまででハッシュは未比較。棚卸時のSTATUS / docsからの参照は0件（本作業記録を除く）。稼働用フォントは残存し、確認できる範囲で実害なし。アプリに不要のため、ユーザー判断により復元は不要とし実施しない。
- 容量: 残り17項目 86,234,062 bytesを追加削除。解除worktree内の通常ファイル合計 17,701,076,093 bytes、古い作業物351項目 1,555,729,965 bytes、総計 19,256,806,058 bytes（17.934 GiB）。リンク先は集計から除外。削除ファイルの論理サイズであり、ディスク空き容量の実増分は未計測。
- node_modulesの記録訂正: 棚卸の22,076件はルート `node_modules` のファイル数で、`frontend/node_modules` との不一致ではない。ルート22,076ファイル・frontend27ファイル、Codex実行環境側8,531ファイルが作業前後で不変。
- アーカイブ: `docs/status_archive/STATUS_2026-10.md` へ89節を移動し索引追加。本文は相対リンク7か所の修正だけを除きバイト単位で一致。10月見出しは89→89、STATUS内は0。元の全見出しと既存11月本文、冒頭の運用メモ・現在状態は保持。相対リンク/アンカー413件に不達なし。
- 検証: `git check-ignore storage/subtitle_terms/probe.json`、worktree/ブランチ照合、非リンク走査、17項目の消失、保護対象の残存、node_modules件数、主フォルダのSTATUS / subtitle_terms不変、本文・見出し・リンクのスクリプト照合。`git diff --check` は移動元から保持した末尾空行の警告1件のみ（blank-at-eofを除いた検査は成功）。アプリのローカル全件テストは文書・ignore変更のため省略、既存CIの結果はPRに記録する。
- 制限: フォントの同一内容はハッシュ未比較。Docker操作・稼働反映・マージ・フォント復元・保持設定の変更は実施しない。

## 2026-11-10 task-246 維持率と週別の傾向を自己分析へ追加

- 既存のYouTube同期で公開翌日から7・30暦日の維持率曲線を動画ごとに取得する。太平洋時間で期間末終了後3暦日かつ日次の最終返却日以前を対象とし、通常取得とその繰り越しを先に処理する。維持率は1同期最大20窓で、90要求・時間予算を共有し、`pending_reports` には入れず `video_daily_stats` の保存状態から毎回組み直す。
- レビュー修正で未返却・失敗の取り直しは初回を含め3回、または窓末から14日までとした。過去分も初回は対象とし、上限後はNULLと `RETENTION_NOT_RETURNED_FINAL` を保存する。163本・326窓の初回取得は最短17回、通常取得を含む日次同期の模擬では20回（約20日）。実際の所要日数は共有予算と返却状況に依存する。
- 元配信は制作記録のURLを優先し、説明文では見出し語に依存せず、`videos.list` で自チャンネル外と確認できる動画が1件だけの場合に特定する。候補の未返却・外部動画複数は未判定。実配信開始日時を優先し、投稿日までの暦日差を保存する。説明文の原文は保持しない。
- 自己分析へ維持率の時点別要約、元配信日数、結び付いた制作記録の作成日時を根拠ID付きで渡す。直近90日の投稿週×形式の中央値・件数・日数分布は個別動画の省略前に独自集計し、引用には週別独自集計と表示する。
- プロンプトは `channel_self_analysis_v5`。冒頭の離脱を観測値で比較し、表示・流入機会は推測として扱う。中継の依頼と返答の契約は同じため、反映時の中継再起動は不要。
- 検証は隔離DB・storageのモック同期と保存済み分析スナップショット、見出しなしの説明文、自チャンネル・複数外部リンク・未返却の除外、再要求の回数・日数上限、維持率取得中の通常取得、入力予算を超えた動画の週別集計保持。backend・frontend・CIの結果はPRに記録する。
- 2026-11-10取得の説明文コピー163本・リンク先32本・自チャンネルID2件を修正後の抽出・判定関数で再集計し、161本を特定、残る2本は外部動画リンクなし。コピーはGit管理外。
- 正本§2・同期・自己分析文書を更新。公式仕様の出典とAPI要求の見込みは同期文書に記載。実データでのAPI返却と分析結果の受入は未確認。

## 2026-11-10 task-248 冒頭検査のフック後を出力フレームに整列

- 最終検査のフック後の本編だけ、出力側の読み始めを次のフレーム境界に整列する。concat後の平均fpsは公称値とずれるため、出力の公称fpsを使う。許容幅は1フレームと50msの小さい方、相関の合格ラインは0.90。
- 整列前の相関、実際の読み始め、整列量と上限を検査記録に残す。フック自身・フックなし・フレーム境界に一致する本編の読み始めは従来どおり。
- 短い合成MP4で60fps・2.38秒フックの修正前の不合格（相関0.705）を再現し、143/60秒からの読み込みで0.9997を確認。別場面の本編は不合格。2.40秒フック・フックなしと50ms上限も検証する。全件テストとCIの結果はPRに記録する。

## 2026-11-11 task-249 中継エンジンに Claude Code を追加

- 目的: Codex の利用上限中も選定・文言生成・最終検査・自己分析を止めないため、ホスト側中継の実行エンジンを Codex／Claude Code から選べるようにした。既定は Codex のまま。
- 変更: `launcher/claude_engine.py` を新設（CLI探索、サブスクリプションのログイン確認、コマンドと標準入力の組み立て、stream-json の解析）。`launcher/codex_bridge.py` は `storage/codex_bridge/engine.json`（または `AUTOCLIPPER_BRIDGE_ENGINE`）でエンジンを選び、状態ファイルに engine・model・effort を出す。ビルド指紋は `claude_engine.py` も含む。スレッド台帳に作成エンジンを記録し、他エンジンのスレッドは再開せず新規セッションで処理する。`launcher/controller.py` は設定と稼働中のエンジンが違う中継を再起動する。
- Claude の実行条件: `claude-opus-5-5`・effort medium、`--tools ""`・`--safe-mode`・MCPなし、`--json-schema` で構造化出力。子プロセスへ `ANTHROPIC_*` 等を渡さず、APIキー経由・構造化出力以外のツール使用・出力なしは失敗にする。自己分析はセッションを保存しない。
- 正本: AGENTS.md（Current Product and Operation／Architecture）と現行・到達仕様 §1 の中継の記述を、ユーザー承認の修正案どおり更新。切替手順は `docs/WINDOWS_LAUNCHER.md`。
- 検証: 新規 `backend/tests/test_claude_bridge_engine.py`（18件）と既存の中継・launcherテスト、ruff 0.16.10。隔離した一時プロジェクトで実CLIの往復を確認（画像付きの最終検査、タイトル生成、同じセッションの再開）。全件テストとCIの結果はPRに記録する。
- 未確認: 実ジョブでの初期選定（長いプロンプト・600秒枠）と週次の自己分析の Claude での品質・所要時間、サブスクリプションの利用上限に達した時の挙動（`claude_rate_limited` で失敗する想定）。

## 2026-11-12 task-250 大きい制作記録が結び付けから外れる不具合の修正

- 目的: 選択の評価に使える動画を失わない。制作記録が1MBを超えると `INVALID_RECORD` として読まれず、YouTube動画との結び付けと選択ごとの評価から外れていた。
- 原因: 各記録の `choiceHistory` にジョブ全体の選択履歴が入り、実記録1件が1,018,860バイト（履歴330件）になっていた。記録自体は正常。
- 変更: `backend/app/intelligence/production_catalog.py` の上限を `MAX_RECORD_BYTES`（8MB）にした。照合条件・手動結合・記録形式は変更なし。`docs/INTELLIGENCE_PRODUCTION_LINKS.md` に上限を記載。
- 検証: `backend/tests/test_production_links.py` に1MB超の記録が結び付くこと、上限超過は従来どおり注意になることを追加。稼働DBのbackup()コピーと記録のコピーで照合し、結び付きが54→55（該当1件の追加のみ、解除・変更0、読込の問題0）。全件テストとCIの結果はPRに記録する。
- 未解決: 履歴はジョブ内の再書き出しで増え続ける。8MBは当面の余裕で、履歴の持ち方の見直しは別タスク。旧記録（選択履歴なし）の評価利用と、YouTube側でハッシュタグを足したタイトルの自動結合は正本の変更が必要なため未実装。
## 2026-11-10 PR #187（task-246）反映

- 反映前: 両RQキューLLEN/WIP 0、同期・分析の実行中なし、Codex中継のrequests/processing空。主フォルダがPR branchのまま（未コミットなし）だったため main へ戻してから作業。SQLite backup() で `storage/backups/autoclipper_pre_task246_20261109T174752Z.db`（integrity_check=ok、jobs/videos/youtube_videos/video_daily_stats/sync_runs の件数一致）。
- マージ: PR #187 を merge commit（380ae95）。CI 3件成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health 200、/intelligence・/settings 200。backend・intelligence-worker で新モジュールのimport、PROMPT_VERSION=channel_self_analysis_v5、RETENTION_LIMIT=20 を確認。中継の再起動は不要（プロンプトはbackend側で生成）。
- 未確認: 実同期での維持率取得・元配信日の特定・週別集計を含む分析（次の日次同期 12:00 JST と月曜の定時分析で確認）。初回の維持率取得は1回20窓までで、約20日以上かかる見込み。

## 2026-11-10 PR #189（task-248）反映

- 背景: job_b06b1902818549cfa8922df2f11ab962 のショート1（60fps・2.38秒フック）が最終検査 OPENING_MISMATCH（本編相関0.874）で毎回不合格になり、字幕確定が完了しなかった。本編はフレーム境界143/60秒から照合すると0.9994で一致し、検査側の誤検出だった。
- 反映前: 両RQキューLLEN/WIP 0、DBの実行中ジョブなし、同期・分析の実行中なし、Codex中継のrequests/processing空。主フォルダがtask-247のbranchだったため main へ戻した。SQLite backup() で `storage/backups/autoclipper_pre_task248_20261110T130714Z.db`（integrity_check=ok、jobs/videos/youtube_videos/video_daily_stats/sync_runs の件数一致）。
- マージ: PR #189 を merge commit（c7dd3cb）。CI 3件成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health 200。worker・backend で新しい照合関数を確認。エラーログなし。中継の再起動は不要。
- 未確認: 対象ジョブは自動で再検査されない。clipを1件確定し直したときの合格は未確認。

## 2026-11-11 PR #190（task-249）反映

- 反映前: 両RQキューLLEN/WIP 0、DBの実行中ジョブなし、同期・分析の実行中なし、中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper_pre_task249_20261110T161751Z.db`（integrity_check=ok、jobs/videos/youtube_videos/video_daily_stats/sync_runs の件数一致）。
- マージ: PR #190 を merge commit（bcba902）。CI 3件成功。
- 反映: `storage/codex_bridge/engine.json` に `{"engine": "claude"}` を置き、`LauncherController.ensure_codex_bridge_running()` で中継を再起動（旧pid停止、新pid起動）。状態は ready・engine=claude・model=claude-opus-5-5・effort=medium。backend・コンテナの再buildは不要（中継のみの変更）。
- 未確認: 実ジョブでの Claude 応答（最終検査・初期選定・自己分析）。Codexへ戻す場合は engine.json を `{"engine": "codex"}` にして中継を再起動する。

## 2026-11-12 PR #191（task-250）反映

- 反映前: 両RQキュー・実行中ジョブ・同期／分析の実行中・中継のrequests/processingが空であることを確認。SQLite backup() で `storage/backups/autoclipper-pre-pr191-20261112-023118.db`。
- マージ: PR #191 を merge commit（3b4195d）。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。中継の再起動は不要。
- 未確認: 結び付きの追加（54→55）は次の同期／照合で反映される。稼働環境では未観測。

## 2026-11-12 task-251：学習の基準を減らし、7日の成績で仮判定する

- 目的: 字幕以外の自動化と学習の循環を早く回す。旧基準（30日待ち・両群5本・同じ尺帯／実装版／方針版・出所未記録は不使用・到達率非悪化）では、稼働データで比較できる組が1つも無かった。ユーザー承認の見直し表に合わせて正本と実装を改めた。
- 変更（判定）: `backend/app/intelligence/choice_policy_evidence.py`、`choice_policy_engine.py`、`choice_policy_corrections.py`。群はキャラ・形式・項目・記録された値だけで分ける。30日が両群5本以上で確定、無ければ7日が両群3本以上で仮判定。中央値20%以上の改善で1項目を最大10%更新（1分析1項目・重複防止・戻した値の再採用防止は維持）。更新後の版は、その版IDが付いた動画で7日3本／30日5本から判定し、20%以上の悪化で自動巻き戻し。到達率の条件、根拠期限切れの保留、7日の警告は廃止。
- 変更（記録の利用）: `backend/app/intelligence/choice_evaluation.py`。選択履歴の無い旧記録は、記録に残る投稿タイトル候補のintentだけを出所未記録の観測として使う（題名が一致し許可値のときのみ）。記録に無い値は推定しない。旧記録に低知名度設定は保存されていないため、冒頭点の学習には使っていない。
- 変更（画面・文書）: `frontend/lib/choicePolicies.ts`、`frontend/components/intelligence/ChoicePolicyHistory.tsx`（仮判定／確定と両群の本数・中央値を表示、説明文を新基準に更新、旧理由は旧基準として残す）。`docs/INTELLIGENCE_CHOICE_POLICIES.md` の基準1〜5、現行・到達仕様の現在欄と残り作業3の現在欄、`docs/INTELLIGENCE_SCHEDULING_EVALUATION.md`。§3は変更なし。
- 検証: `backend/tests/test_choice_policies.py` に仮判定3本・2本／20%未満の保留・旧記録のintent利用・編集済み題名は不使用・7日／30日悪化の巻き戻しを追加・更新。稼働DBのbackup()コピーと記録のコピーで実際の更新処理を実行し、チャンネル1（ショート）9本 中央値310 → 4本 中央値552.5、チャンネル2（ショート）7本 中央値155 → 3本 中央値1327 で、どちらも `title_hook.factual` の仮更新が1件、以後は新版の成績待ちで保留になることを確認。全件テスト・CIの結果はPRに記録する。
- 反映時: launcher・プロンプト・返答の形は変えていないため中継の再起動は不要。DBスキーマ変更なし。
- 未解決: 仮判定は3〜9本の少数比較で、因果効果は未確認。版IDが付くのは版を固定したautoジョブの動画だけなので、更新後の判定はその動画が7日の成績で3本そろうまで進まない。YouTube側でハッシュタグを足した題名の結び付き、形式不一致で対象外になる動画、記録の無い動画のタイトル分類は未対応。

## 2026-11-12 PR #192（task-251）反映

- 反映前: 両RQキューLLEN/WIP 0、DBに実行中のジョブ・同期・分析なし、中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper-pre-pr192-20261112-030736.db`（integrity_check=ok、jobs/youtube_videos/video_daily_stats/sync_runs/choice_policy_versions/choice_policy_decisions の件数一致）。
- マージ: PR #192 を merge commit（dbf1e30）。CI 3件成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health 200、/intelligence 200。backend・intelligence-worker で新しい判定関数のimportを確認。エラーログなし。中継の再起動は不要。
- 未確認: 稼働環境での最初の仮更新（次の自己分析の完了時に判定される。定時は月曜 12:00 JST）。

## 2026-11-14 中継の実行エンジンを Codex へ戻す

- ユーザー指示。反映前: 両RQキューLLEN/WIP 0、中継のrequests/processing空、Codex CLIのログイン設定済みを確認。
- 変更: `storage/codex_bridge/engine.json` を `{"engine": "codex"}` にし、`LauncherController.ensure_codex_bridge_running()` で中継を再起動（旧pid停止、新pid起動）。状態は ready・engine=codex・model=gpt-5.6-sol・effort=high。コード・コンテナの変更なし。
- 未確認: 切り替え後の実ジョブでの Codex 応答。Claude へ戻す場合は engine.json を `{"engine": "claude"}` にして中継を再起動する。

## 2026-11-14 task-252：Codexのモデル変更と、分析レーンだけのエンジン指定

- 目的（ユーザー指示）: Codexを `gpt-6.1-sol` / `medium` にし、自己分析だけ Claude（`claude-opus-5-5` / `medium`）で動かす。
- 変更: `launcher/codex_bridge.py` の通常・自己分析のCodexモデルを `gpt-6.1-sol`、推論を `medium` に変更（以前は `gpt-5.6-sol` / `gpt-6-astra`、`high`）。`backend/app/intelligence/analysis_bridge.py`・`models.py` の記録値と画面表記も合わせた。`storage/codex_bridge/engine.json` に任意の `analysisEngine` を追加し、自己分析レーンだけ別エンジンを選べるようにした（未指定は従来どおり全体のエンジン）。使うエンジンはすべて起動時にCLIとログインを確認し、設定と稼働中の中継が食い違えばランチャーが再起動する。`docs/WINDOWS_LAUNCHER.md`、`docs/INTELLIGENCE_SELF_ANALYSIS.md` に記載。
- 検証: `backend/tests/test_claude_bridge_engine.py` にレーン別の設定・両方のログイン確認・レーンごとのエンジン・再起動判定を追加。全件テスト・CIの結果はPRに記録する。
- 反映時: launcherを変えたため中継の再起動が必要。依頼・返答の形とスキーマ指紋は変更なし。
- 未解決: 分析の記録に残るモデル名は依頼時のCodex用の値で、Claudeで実行しても `gpt-6.1-sol` と表示される（表示の修正は別タスク）。`gpt-6.1-sol` / `medium` での実ジョブの品質は未確認。

## 2026-11-14 PR #193（task-252）反映

- 反映前: 両RQキューLLEN/WIP 0、DBに実行中のジョブ・同期・分析なし、中継のrequests/processing空。SQLite backup() で `storage/backups/autoclipper-pre-pr193-20261114-004004.db`（integrity_check=ok、jobs/youtube_videos/video_daily_stats/sync_runs/channel_analysis_runs の件数一致）。
- マージ: PR #193 を merge commit（a599637）。CI 3件成功。
- 反映: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。5コンテナ running、/health 200、/settings 200。backend・intelligence-worker で分析の記録値 `gpt-6.1-sol` / `medium` を確認。エラーログなし。
- 中継: `storage/codex_bridge/engine.json` を `{"engine": "codex", "analysisEngine": "claude"}` にし、`LauncherController.ensure_codex_bridge_running()` で再起動。状態は ready・engine=codex・analysisEngine=claude・model=gpt-6.1-sol・effort=medium。
- 未確認: 新しいモデル・推論での実ジョブの Codex 応答と、レーン別設定での実際の自己分析（次の定時分析は月曜 12:00 JST）。

## 2026-11-16 task-253：字幕の色ボタン（1クリックと範囲まとめ）

- 目的（ユーザー要望）: 2人が出る切り抜きで、字幕ごとに「個別書式 → 色選択」を毎回行う手間を減らす。
- 変更: `frontend/lib/subtitleReview/speakerColors.ts`（新規）、`frontend/components/subtitleReview/ReviewSubtitleSegments.tsx`。字幕の各行に色ボタン（最大4色）を出し、1クリックで色を変更・解除、Shift＋クリックで直前に塗った字幕からまとめて変更する。色はジョブ内で使った色と、キャラ名ごとにブラウザへ記憶した色から出す。変えるのは色だけで、サイズ・位置・収まり調整は保つ。保存は既存の `subtitleStyles` の経路で、backend・APIの変更なし。仕様は `docs/SUBTITLE_SPEAKER_COLORS.md`。
- 検証: `frontend/tests/speakerColors.test.ts`（1クリックの変更と解除、範囲、他の個別設定の保持、色の並びと上限、記憶と壊れた値、行のボタン表示と編集ロック）。frontendの test / lint / typecheck / build 成功。backendは未変更のためローカルの全件テストは省略し、CIで確認する。
- 未確認: 実ブラウザでのクリック操作と、色を付けた字幕の実際の書き出し。
- 未解決: 話者の自動判定は未実装（精度検証は別タスク）。色の記憶はブラウザごとで、キャラ設定には保存していない。
- CI修正（同PR）: `test_real_bridge_envelope_and_parser_without_codex_execution` が固定時計（2026-10-15）+30日の期限を実時刻と比べており、2026-11-14 12:00 UTC以降は必ず失敗していた（今回の変更とは無関係、mainでも同じ）。テスト内で中継側の時計を固定時計に合わせた。本体コードは未変更。

## 2026-11-16 task-253 稼働反映（PR #194）
- 目的: 字幕の色ボタンを稼働環境へ反映する。
- 反映前確認: 両キュー（待ち・実行中）0、中継のrequests／processing空、ジョブ・同期・分析に実行中なし。DB変更が無いためバックアップは取っていない。
- 実施: PR #194をmerge commit `1acac30` でマージし、`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。作り直されたのはfrontendのみ。中継の再起動なし。
- 検証（稼働環境）: `/health` 200、frontend応答あり、frontendのビルド結果に色ボタンのコードを確認。CIはbackend 3.11／3.12・frontendとも成功。
- 未確認: 実ブラウザでのクリック操作と、色を付けた字幕の実際の書き出し。

## 2026-11-16 task-254 学習で選んだタイトルを書き出し前の検証で正しく扱う

- 目的: 学習の版（らでんショートで事実型を1.1倍）で推薦と違うタイトル案が選ばれると、書き出し前の検証が `title_hook_evidence_inconsistent`（`applied_suggestion_mismatch`）でジョブ全体を止めていた不具合を直す。実例は job_059a…（7本中ショート2本が該当）。
- 変更: `backend/app/jobs/quality_gate.py` の自動タイトル検証が、ジョブに固定された版で選ばれる案（`choose_title_suggestion`、版が無ければ推薦）と一致することを求めるようにした。根拠字幕・説明文根拠・期限切れの確認はその案に対して従来どおり行い、元の推薦IDは記録に残す。`backend/app/jobs/runner.py` の自動の最初の生成も同じ選び方にそろえた（以前は版を無視して推薦を適用しており、修正後の検証と食い違うため）。文書は `docs/INTELLIGENCE_CHOICE_POLICIES.md`。
- 検証: `tests/test_guarded_quality_gate.py` に、版が選んだ案は通る・版が無ければ推薦が必要・どちらでもない案は止まる、のテストを追加。停止したジョブのコピー（字幕確認ファイル・タイトル案・設定）で検証を再実行し、修正前は2本不一致、修正後は7本とも通過を確認（ローカル・コピー環境）。ruff成功、backend全件テスト 2606 passed / 33 skipped（ローカル）。
- 未確認: 稼働環境で停止したジョブを再度書き出して完走するか。

## 2026-11-16 task-254 稼働反映（PR #195）
- 反映前確認: 両キュー（待ち・実行中）0、中継のrequests／processing空、ジョブ・同期・分析に実行中なし。DB変更が無いためバックアップは取っていない。
- 実施: PR #195をmerge commit `a36e733` でマージし、`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。backend・worker・intelligence-workerを作り直した。中継の再起動なし。
- 検証（稼働環境）: `/health` 200、frontend応答あり、3コンテナで新しい検証コードの読み込みを確認、workerはキュー待機中。CIはbackend 3.11／3.12・frontendとも成功。
- 未確認: 停止していたジョブ job_059a… の書き出し直しで完走するか。

## 2026-11-16 task-255 映らないほど短い字幕を作らない

- 目的: 文字起こしが作った0.02秒の字幕（job_059a…の通常2、「うん」）がどのコマにも映らず、最終出力の検査が `SUBTITLE_SAMPLE_UNAVAILABLE` でジョブを止めた。同じ停止を起こさないようにする。検査は弱めない。
- 原因: 字幕を作る処理の最短表示時間（1.1秒）の調整は、区切りを保つ字幕（現在はほぼ全部）を対象外にしていたため、極端に短い字幕がそのまま残っていた。
- 変更: `backend/app/render/subtitles_ass.py` の字幕作成の最後に、0.2秒未満の字幕を0.2秒まで伸ばす処理を追加。前後の空き時間を先に使い、足りなければ0.5秒以上残る隣の字幕から借りる。どちらもできない字幕は変えず、検査で従来どおり止める。字幕の文字・区切り・色は変えない。書き出しと検査の参照字幕は同じ処理を使う。文書は `docs/FINAL_OUTPUT_INSPECTION_CONTRACT_v1.md`。
- 検証: `tests/test_subtitles_ass.py` に、実例と同じ並び（隣から借りる）・空き時間を使う・借りられない場合は変えない、のテストを追加。停止したジョブの修正前コピーで通常2の字幕を作り直し、0.2秒未満の字幕が2件（0.02秒・0.16秒）→0件になることを確認（コピー環境）。ruff成功、backend全件テスト 2608 passed / 33 skipped（ローカル）。ローカルではffmpegが無く飛ばされていた `tests/test_final_output_pixels.py` がCIで失敗（0.018秒の字幕が伸びて映るようになったため）。検査が映らない字幕を合格にしないことは、伸ばせない並び（両隣も短い）で確かめる形に直し、単独の短い字幕が伸びて検査を通るテストを追加。ffmpeg入りの使い捨てコンテナで同ファイルと字幕テスト 50 passed。
- 未確認: 稼働環境での書き出しと検査の通過。

## 2026-11-16 task-255 稼働反映（PR #196）
- 反映前確認: 両キュー（待ち・実行中）0、中継のrequests／processing空、ジョブ・同期・分析に実行中なし。DB変更が無いためバックアップは取っていない。
- 実施: PR #196をmerge commit `105ab76` でマージし、`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。backend・worker・intelligence-workerを作り直した。中継の再起動なし。
- 検証（稼働環境）: `/health` 200、frontend応答あり、3コンテナで新しい字幕処理の読み込みを確認。CIはbackend 3.11／3.12・frontendとも成功。
- 補足: job_059a… は task-254反映後、通常2の0.02秒字幕を手で消して書き出し、2026-11-16 13:38 UTCに完了。
- 未確認: 新しい処理で作った字幕の実際の書き出しと検査の通過。

## 2026-11-18 字幕の自動置換「戦闘→尖頭」を取り消し（稼働データ）
- 内容: ユーザーの指示で、らでんの学習済み置換「戦闘→尖頭」（1本の動画で6回の修正から有効化）を、画面と同じAPI（`/api/subtitle-terms/{id}/disable`）で無効にした。ゲーム配信などで本当の「戦闘」まで置き換わるため。
- 確認: 一覧で無効を確認。有効な置換は らでん4件・そぴあ2件。作成済みジョブの字幕は変えていない。

## 2026-11-23 task-256 TOP画面でAI・モデル・深さを切り替える
- 目的: 中継が使うAI（Codex／Claude）・モデル・思考の深さを、「通常の作業」と「自己分析」の2つの作業ごとに、TOP画面で選べるようにする。中継の再起動なしで切り替える。
- 変更:
  - 中継（`launcher/bridge_engine_settings.py` 新規、`launcher/codex_bridge.py`、`launcher/claude_engine.py`）は、依頼ごとに `storage/codex_bridge/engine.json` を読み直し、作業ごとのAI・モデル・深さで実行する。
    - 選択肢は、CodexがCLI自身のモデル一覧キャッシュ（IDと深さだけを読む）、Claudeが固定の4モデル。一覧外の値は既定（gpt-6.1-sol／claude-opus-5-5、medium）に戻す。依頼本文からはモデルを指定できない（従来どおり）。
    - 途中で切り替えたAIは、最初の依頼の前にCLIとサブスクリプションのログインを確認する。無ければ実行せず `*_login_missing` 等で失敗させる。
    - 状態ファイルに、作業ごとの使用中の値と選択肢を出す。旧形式の `{"engine","analysisEngine"}` も読める。
  - ランチャー（`launcher/controller.py`）は、エンジンの違いでは中継を再起動しない。処理中の依頼を止めないため。版の違いは従来どおり再起動する。新モジュールも版の指紋に含めた。
  - backend: `GET/PUT /api/bridge-engine`（`backend/app/bridge_engine.py`、`backend/app/api/bridge_engine.py`）。保存は `write_json_atomic`、Origin確認あり、一覧外の値は422。自己分析の記録のモデル・推論に、依頼時の自己分析の設定を残すようにした（以前はClaudeで実行しても gpt-6.1-sol と記録されていた）。
  - frontend: TOP画面（`/upload`）の左欄に「AIの設定」を追加（`frontend/components/BridgeEngineSettingsPanel.tsx`、`frontend/lib/bridgeEngine.ts`）。保存した値と中継が使っている値が違うときは「反映待ち」と表示する。
  - 文書: `docs/WINDOWS_LAUNCHER.md`、`docs/INTELLIGENCE_SELF_ANALYSIS.md`。テストではCODEX_HOMEを隔離し、開発者のモデル一覧を読まない。
- 検証（ローカル・隔離環境）: 新規テスト（依頼ごとの切り替え、ログイン未確認時の失敗、状態の出力、旧／新形式の読み込み、API保存・拒否、分析記録のモデル）、既存の中継・ランチャーのテストを更新。隔離したbackend（一時DB・storage・別ポート）とfrontendで、保存・一覧外の拒否と、TOP画面の表示を確認した。ヘッドレスEdgeの画面撮影で、欄を開いた表示も見た。ruff成功、backend全件テスト 2617 passed / 34 skipped、frontend test・lint・typecheck・build成功（ローカル）。
- 反映時の注意: 中継のコードが変わるため、反映時に中継の再起動が1回必要（ランチャーが版の違いで再起動する）。現在の `engine.json`（通常Codex・分析Claude）は旧形式のまま読まれ、通常 gpt-6.1-sol／medium、分析 claude-opus-5-5／medium になり、今と同じ。
- 未確認: 稼働環境での実際の切り替えと、切り替え後のジョブ・分析の応答。

## 2026-11-23 task-256 稼働反映（PR #197）
- 反映前確認: 両キュー（待ち・実行中）0、中継のrequests／processing空、ジョブ・同期・分析に実行中なし。DB変更が無いためバックアップは取っていない。
- 実施: PR #197をmerge commit `78aad69` でマージし、`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。ランチャーの `ensure_codex_bridge_running` で中継を再起動した（版の違いによる再起動）。
- 検証（稼働環境）: `/health` 200、frontend応答あり。中継は ready で、通常は Codex gpt-6.1-sol／medium、分析は Claude claude-opus-5-5／medium（反映前と同じ）。状態ファイルにCodexのモデル10種の選択肢が出ている。`GET /api/bridge-engine` で保存値と使用中の値が一致。workerとintelligence-workerで新しいコードの読み込みを確認。CIはbackend 3.11／3.12・frontendとも成功（初回はテストのimportパス不足で失敗、`10bd970` で修正）。
- 未確認: 画面からの実際の切り替えと、切り替え後のジョブ・分析の応答。

## 2026-11-24 task-257 サムネで中心にする人物を選ぶ
- 目的: 通常動画のサムネ調整で、場面に複数の人物がいるとき、自動で選ばれた人物以外（例: ゲストが選ばれてらでんに届かない）を中心にできるようにする。左右のバーは自動の顔の周りの微調整用で、±300px（元映像では1割前後）しか動かないため。
- 変更:
  - backend: 保存済み候補の静止画から顔を全員分検出する（`detect_anime_faces`、従来の `detect_anime_face` は最大の顔を返すまま）。人物1は従来の自動の顔、2人目以降は左から順で、自動と同じ「半身が2倍以内の拡大で収まる」条件を通った顔だけ（最大6人）。検出結果はファイルの更新時刻をキーにメモリへ保持し、メタデータには書かない。
  - `GET /api/exports/{id}/thumbnail/candidates/{candidate_id}/people` を追加。プレビュー・保存の依頼に `subjectFaceIndex`（0〜5、0／省略は自動）を追加。保存時に `thumbnail_subject_face_index` を記録し、結果APIは `thumbnailSubjectFaceIndex` で返す。制作記録の値にも `subjectFaceIndex` を残す。
  - 「別場面」「Codexで選び直す」、素材への切り替え、最初のサムネ作成では自動の人物に戻す。場面にいない人物番号はプレビュー409・保存422。顔のアップの可否は選んだ人物で判定する。
  - frontend: 人物候補の下に「中心にする人物」を追加（`frontend/components/ThumbnailPersonPicker.tsx`）。静止画の顔の枠か番号のボタンで選ぶ。人物を変えると左右・上下の位置を0に戻す（大きさは維持）。人物が1人だけの場面では表示しない。
- 検証（ローカル）: 新規テスト（人物一覧・保存・別場面で自動へ戻る・範囲外の拒否・プレビュー・顔の並び順、frontendの表示と依頼内容）。ruff成功、backend全件テスト 2623 passed / 34 skipped、frontend test・lint・typecheck・build成功。
- 検証（実データのコピー）: 稼働storageの候補静止画71枚をコピーして検出し、1人36枚・2人16枚・3人19枚。らでんとゲストが並ぶ場面で、自動はゲスト、人物2でらでんを中心にした半身になることを描画で確認した。
- 未確認: 稼働環境の画面での操作と保存結果。画角の条件を通らない小さな人物（2倍を超える拡大が要る）は選択肢に出ない。

## 2026-11-24 task-257 稼働反映（PR #198）
- 反映前確認: 両キュー（待ち・実行中）0、中継のrequests／processing空、実行中のジョブなし（確認待ちのみ）。DB変更が無いためバックアップは取っていない。
- 実施: PR #198をmerge commit `d53e104` でマージし、`docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build`。中継の再起動なし。
- 検証（稼働環境）: `/health` 200、frontend応答あり、新しい `.../candidates/{candidate_id}/people` がAPIに出ている。らでん＋ゲストの実際の候補で人物2人（どちらも顔のアップ可）を返した（検出のみで保存なし）。workerで新しいコードの読み込みを確認。CIはbackend 3.11／3.12・frontendとも成功。
- 未確認: 画面で人物を選んで保存した結果。

## 2026-11-24 task-258 サムネで押した位置を顔の中心にする
- 目的: task-257の人物選択は、顔検出（正面向きのアニメ顔用）で見つかった人物しか選べず、横顔や目を閉じた顔のらでんを選べなかった（ユーザー報告、2本目の動画の frame_04／05／06／10 で再現）。
- 変更:
  - 「中心にする人物」の静止画を押すと、その位置を顔の中心として使う。顔の大きさは自動の顔と同じ。検出できた人物の枠は従来どおり選べる。人物が1人だけの場面でも欄を出す。
  - 依頼に `subjectPoint`（x・yとも0〜1）を追加し、`subjectFaceIndex` より優先する。保存時に `thumbnail_subject_point`、結果APIで `thumbnailSubjectPoint`、制作記録に `subjectPoint` を残す。
  - 押した位置でも、半身が2倍以内の拡大で収まらなければ使わない（保存422、プレビュー409で「押し直して」と表示）。押した位置では顔のアップを選べない（半身のみ）。別場面・Codexで選び直す・素材への切り替え・最初のサムネ作成では自動に戻す。
- 検証（ローカル）: 追加テスト（押した位置での保存・記録、収まらない位置の拒否、別場面で戻る、プレビュー、frontendの表示・押した位置の計算・依頼内容）。ruff成功、backend全件テスト 2626 passed / 34 skipped、frontend test・lint・typecheck・build成功。
- 検証（実データのコピー）: 2本目の frame_04（横顔）と frame_06（目を閉じた顔）のコピーで、らでんの顔の位置を指定すると、らでん中心の半身になることを描画で確認した。
- 未確認: 稼働環境の画面での操作と保存結果。

## 2026-12-01 task-259 PC再起動後の自動復帰
- 目的: Windowsへのログオン後に5コンテナとホスト側中継を復帰させ、PC再起動後も定時のYouTube同期・自己分析を実行できるようにする。
- 変更: `docker-compose.yml` の5サービスに `restart: unless-stopped` を追加。`backend/tests/test_intelligence_worker.py` で5サービスの設定とGPU上書きに `restart` がないことを検証。`docs/WINDOWS_LAUNCHER.md` に復帰条件、本人アカウントでのログオンタスクの登録・確認・削除手順を追加。
- 検証（ローカル）: Ruff 0.16.10の全指定範囲と、PowerShellコマンド例3件の構文チェックが成功。追加テストは現行の設定で成功し、変更前の設定およびGPU側で再起動ポリシーを上書きした設定を検出した。
- backendテスト: 全件は2626 passed / 34 skipped / 1 failed。指定3ファイルは91 passed / 0 skipped / 1 failed。いずれも既存の `test_background_bridge_survives_parent_job_close` が失敗。単独再実行でlauncherの `detached_process_start_invalid_response` と、子プロセスの `child.pid` が作られないことを確認した。
- 再確認（Claude、担当のサンドボックス外）: 指定3ファイルは92 passed。上の1件の失敗は担当の実行環境内だけで起きた。
- 検証（隔離Compose）: 専用プロジェクト `ac-task259` で、GPU上書きを含む設定の5サービスすべてに `restart: unless-stopped` が出ることを確認。redisだけをポート公開なしで起動し、プロセス終了後に自動で再起動すること（再起動回数1）、`compose stop` の後は止まったままであることを確認。確認後にプロジェクトとボリュームを削除した。稼働コンテナは操作していない。
- 中継のタスク（稼働PC）: `AutoClipper Codex Bridge` をログオン時・本人アカウントで登録。待ちの無い状態で中継を止め、タスクの手動実行で ready に戻ることを確認した（pid 40700→34676）。
- 未確認: Docker Desktopの再起動・PCの再起動を通した5コンテナの復帰、ログオン時の自動実行。稼働環境への反映は未実施。
- 反映時の注意: `up -d` でコンテナの作り直しが入る。反映前に両キュー、実行中ジョブ、中継のrequests／processingを確認する。中継の再起動は不要（launcher・契約の変更なし）。

## 2026-12-03 task-260 字幕確認の一括修正欄と確定欄を小さくする
- 目的: 字幕確認の右列で、字幕一覧に使える縦のスペースを増やす。
- 変更: `frontend/components/SubtitleBulkCorrection.tsx` と `frontend/components/subtitleReview/ReviewSubtitleSegments.tsx` で、語句選択時の一行表示から一括修正フォームを開く。字幕で次の選択や入力をすると通知を消し、有効な取り消しは残す。`frontend/components/subtitleReview/ReviewActions.tsx` で、未保存件数・確定・次のclipを一行にし、状態に応じて説明を表示する。
- テスト変更: `frontend/tests/` の `confirmedCaptionSaveButton.test.ts`、`confirmedSubtitleProtection.test.ts`、`subtitleAnytime.test.ts`、`subtitleBulkAnytime.test.ts`、`subtitleOnlyAuto.test.ts`。
- Claude追補: 字幕を打ち始めたら一括修正の1行表示を消す処理を `ReviewSubtitleSegments.tsx` に1行追加（選択した語句の打ち直しで1行表示が残らないように）。
- ローカル検証: Codex実行環境では `test`・`build` が子プロセス起動の `spawn EPERM` で停止したため、Claudeがworktreeで再実行し、`npm --workspace frontend run test`・`lint`・`typecheck`・`build` すべて成功。
- 画面確認（worktreeの開発サーバー 3260番＋稼働backendの読み取りのみ、非GETは遮断して0件）: 既存の字幕確認中ジョブで、幅1600px／330pxとも、選択なしでは一括修正欄が出ない、語句選択で1行表示のみ、押すと入力欄が開く、選択を打ち直すと1行表示が消える、確定欄は1行（高さ約53px）を確認。
- 未確認: 稼働環境への反映後の見え方、一括修正の反映・取り消しの実操作（保存を伴うため未実施。既存テストで検出）。

## 2026-12-03 task-261 通常clipの字幕確認でプレビュー操作の2行目が切れる問題
- 目的: 幅1280px以上の通常clipの字幕確認で、プレビュー下の「音声オン・音量・速度・全画面」が切れて押せない問題を直す。
- 原因: 動画の幅を「列の高さ − 操作部分114px」から決めていた。プレビュー列が狭いと操作が2行に折り返して約48px高くなり、外枠の `overflow: hidden` で2行目が切れていた。
- 変更: `frontend/app/globals.css` の通常clip用3行。動画枠を `container-type: size` にして、操作部分を置いた後の残りの高さに16:9で収める。操作部分は列の幅いっぱい。ショート画面は変更なし。
- 検証: `npm --workspace frontend run test`・`lint`・`typecheck`・`build` 成功。画面確認（既存の字幕確認中ジョブ、非GETは遮断して0件）: 修正前の稼働画面（3000番）では1280×720／1366×768／1600×900／1920×1080のすべてで「全画面」ボタンが枠外、修正後（worktreeの開発サーバー3261番）はすべて枠内で、動画は16:9のまま。
- 未確認: 稼働環境への反映後の見え方。

## 2026-12-03 task-262 一括修正の取り消しボタンを反映直後だけ出す
- 目的: task-260で「取り消しが有効な間は残す」としたため、次の語句の「まとめて修正」1行のすぐ下に取り消しボタンが並び、誤クリックしやすかった。
- 変更: `frontend/components/SubtitleBulkCorrection.tsx` の表示条件のみ。取り消しボタンは反映後の通知と同じ行に、通知が出ている間だけ出す（次の選択・入力で通知と一緒に消える）。取り消しの可否判定と処理は変更なし。
- 影響: 次の操作に移った後は一括修正を取り消せない。その場合は該当字幕を手で直す（未確定clipの下書きは確定まで保存されない）。
- 検証: `npm --workspace frontend run test`・`lint`・`typecheck`・`build` 成功。開発サーバー（3262番＋稼働backendの読み取りのみ、非GET遮断0件）で、語句を選択→入力欄で反映→通知と取り消しが出る→次の語句を選ぶと取り消しが消えて1行表示だけになる、を確認。表示状態の単体テストは追加していない（既存テストは静的描画のみで状態遷移を扱えないため）。
- 未確認: 稼働環境への反映後の見え方。


## 2026-12-03 task-263 字幕確認画面の取り直しを必要な時だけにする

- 目的: 字幕確認画面の不要な取得と遅い取得の重複を抑え、backend の負荷を下げる。
- 変更: `frontend/lib/subtitleReview/automaticStatus.ts` と `hooks/useReviewDocumentEffects.ts`、`hooks/useSubtitleReviewDocument.ts`。字幕・自動決定・プレビュー・書き出し・再生URLの待機条件に絞り、フック映像更新と文書ポーリングの実行中判定を共有した。
- 変更: `hooks/useReviewConfirmation.ts`。確定応答に待機状態がなく、新たに確定したclipの自動決定が idle の場合に限り、保存直後に1回取得する。queued 等が応答に含まれる場合は既存の状態監視に引き継ぐ。
- 変更: `hooks/useTitleHookSuggestionEffects.ts`。保存済み案の取得をclipごとにまとめ、404後の再取得を止めた。生成状態の定期取得は1件ずつとし、404で停止する。生成の再試行操作と一時的な通信エラーの再試行を維持した。
- 検証: `frontend/tests/automaticReviewStatus.test.ts` と `subtitleReviewActions.test.ts` に待機条件・取得の重複防止・404・確定応答の回帰確認を追加した。`npm --workspace frontend run lint` と `typecheck` は成功。`test` はesbuild起動時に `spawn EPERM` で停止したため、TypeScriptの `transpileModule` を使いNode.jsで全59テストファイルを個別実行し、59件成功・0件失敗。`build` はコンパイル成功後、型検査の子プロセス起動時に `spawn EPERM` で停止した。
- 未確認: ビルド全工程、稼働環境での取得回数とbackend負荷の実測。
- Claude検証: worktreeで `npm --workspace frontend run test`・`lint`・`typecheck`・`build` すべて成功。開発サーバー（3263番＋稼働backendの読み取りのみ、非GET遮断0件）で job_a669… の字幕確認を45秒開き、取得は字幕確認2回・プレビュー動画2回・タイトル・フック案1回で止まることを確認（同時刻の稼働版は字幕確認を1分に約30回取得、backend CPU約92%）。
- 制限: 保存済みのタイトル・フック案が無い（404）と分かったclipは、同じ画面を開いている間は再確認しない。後から別経路で案ができた場合は再読み込みで表示される。


## 2026-12-03 task-264 サムネ文言の検証で不合格なら作り直す

- 目的は、確定字幕の「もっかい」を「２回」に言い換えた案が根拠検証に落ちても、合格する文言で確定後の自動処理を続けること。
- `backend/app/jobs/thumbnail_copy.py` と `backend/app/scoring/thumbnail_copy.py` で、候補ごとの不合格理由を前回応答とともに渡し、初回を含め最大5回生成する。上限では各回で合格した案を集約し、合格案があれば推薦を確定する。数値・引用・ID・主見出し・人物名の検証を維持する。
- `backend/app/jobs/automatic_thumbnail_copy.py` と完成後の生成経路で、状態ファイルの `attempts` に試行番号、不合格案の文言と理由を保存する。生成応答は3案を要求し、公開する候補の状態・呼び出し元・画面は1〜3案に対応する。
- 自動処理の追加待ち時間は既存の `backend/app/jobs/timeouts.py` の式で通常クリップ1本につき1,200秒。最終検査の再生成分も上限に連動する。
- 検証は `backend/tests/test_thumbnail_copy.py`、`backend/tests/test_automatic_thumbnail_copy.py`、`backend/tests/test_final_output_repairs.py`。Ruff 0.16.10 の `ruff check . ../launcher ../scripts` は成功。関連3ファイルの pytest は45件成功。backend 全件は2,662件成功、1件失敗、2件スキップ。Windows launcher の `test_background_bridge_survives_parent_job_close` は子プロセスの `child.pid` が生成されず、単独再実行でも再現した。2件のメディア統合テストは ffprobe が利用できずスキップ。
- 未確認は稼働での再試行（Claude が実施）。完成後の手動生成経路には変更対象外の `queue.py` に360秒の固定上限があり、応答待ちが長い場合は5回まで到達できない。手動経路の待ち時間調整は Claude への引き継ぎ。
- Claude追補: 試行が最大5回になったため、`backend/app/jobs/queue.py` で、完成後の手動サムネ文言生成の上限（固定360秒）を試行回数×Codex応答上限＋60秒に、確定後の自動決定の上限に増えた3回分の待ち時間を加えた。`tests/test_job_queue.py` の期待値を更新し、上限が全試行を覆うテストを追加。
- Claude検証（ローカル worktree）: 関連5ファイル 77件成功。全件は `PYTHONPATH=..` で `test_windows_launcher.py` を除き 2577 passed・34 skipped（launcher のテストは担当環境と同じく子プロセスの都合で除外、CIで確認）。ruff は手元の版が lock と違うためCIで確認。

## 2026-12-03 task-265 メイン文字起こしで直前の文を手がかりにしない

- 語尾の「ー」が後続の字幕に連鎖するのを抑える。依頼時の実動画比較（700秒、turbo、ja、beam 5）では、直前文の参照ありで307区間中22.8%、参照なしで269区間中5.9%に語尾「ー」が出た。参照なしでは「努力」「袋小路」の誤認識が解消し、内容の欠落は観測されなかった。一部に日本語の単語間空白が出た。
- `backend/app/audio/transcribe_faster_whisper.py` のメイン経路で `condition_on_previous_text=False` を指定した。`backend/app/audio/transcript_postprocess.py` では、空白正規化が有効なときに日本語文字に挟まれた空白を除去する。英単語間・英数字と日本語の境界の空白、改行、単語時刻を維持する。
- `backend/tests/test_transcribe_faster_whisper.py`、`backend/tests/test_transcript_gap_repair.py`、`backend/tests/test_transcript_postprocess.py` で、モデルへの引数と空白・単語時刻の扱いを検証した。Ruff 0.16.10 の `ruff check . ../launcher ../scripts` と関連5ファイルの pytest 118件が成功。全件は `PYTHONPATH=..` で `python -m pytest -q -rs --tb=short` を実行し、2,633件成功、1件失敗、34件スキップ。Windows launcher の `test_background_bridge_survives_parent_job_close` は task-264 の記録と同様に `child.pid` が生成されず失敗した。34件は FFmpeg／ffprobe を利用できずスキップした。
- 未確認は、別の動画での語尾「ー」の割合と単語間空白の出方。既存ジョブの字幕は変わらない（新しく文字起こしするジョブのみ）。稼働環境での確認は未実施。

## 2026-12-04 task-266 書き出し準備中の表示が完成後も変わらない問題

- 事象: job_11367d13 で 14:20 に書き出しが完成（review `state=completed`）したのに、字幕確認画面が「書き出し準備中（完成したら表示します）」のまま変わらなかった。
- 原因: task-263 の `reviewNeedsPolling` は、全clip確定・自動決定とプレビュー完了・`awaiting_review` の状態を「待つものなし」と判定する。最後のプレビュー完了から書き出し登録（`render_queued`）までの短い間に取得すると、取り直しが止まる。
- 変更: `frontend/lib/subtitleReview/automaticStatus.ts` で、「書き出し準備中」を表示する条件（`automaticReviewIsConfirmed` かつ停止理由なし）の間は取り直しを続ける。停止理由がある時・完成後・未確定clipがある確認中は従来どおり取り直さない。`frontend/tests/automaticReviewStatus.test.ts` に4件の判定を追加。
- 検証: repoルートから `npm --workspace frontend run test`・`lint`・`typecheck`・`build` 成功（ローカル）。
- 未確認: 稼働環境での表示の切り替わり。全確定後に書き出しが登録されず停止理由も出ない状態が続く場合、その間は1.5秒間隔の取り直しが続く。

## 2026-12-04 task-267 同期の取り残し中でも7日目・30日目の数字を先に取る

- 選択方針の週次判定に必要な初期レポートを、同期の取り残しがある間も取得する。従来の再開経路はチェックポイントだけを処理し、`initial_window` が新たに終了した動画の取得要求を作っていなかった。
- `backend/app/intelligence/collection.py` と `backend/app/intelligence/sync.py` で、期間末が取得可能な最新日以前の `first7`／`first30` を、再生数の有効な保存行とチェックポイントに照合する。未取得の要求を取り残しの動画日別・期間別などより先に処理し、上限で未処理の要求はチェックポイントに残す。取り残しがない通常同期は既存の要求順を維持する。
- `backend/app/intelligence/choice_evaluation.py` で、期間終了後に再生数の行が無い場合（未取得・空の応答とも）は、`NO_ROWS` ではなく `REPORT_NOT_RETURNED` と表示する。期間と評価基準は既存どおり。
- `backend/tests/test_intelligence_report_chunking.py` と `backend/tests/test_choice_evaluation.py` で、取得順、保存済みの除外、上限超過分の再開、通常同期の順序、欠損理由を検証。関連 pytest 61件成功。ロック指定の Ruff 0.16.10 で `ruff check . ../launcher ../scripts --no-cache` 成功。
- backend 全件は `PYTHONPATH=..` で `python -m pytest -q -rs --tb=short` を実行し、2,634件成功、1件失敗、34件スキップ。Windows launcher の `test_background_bridge_survives_parent_job_close` は task-265 の記録と同じく `child.pid` が生成されず失敗。34件は FFmpeg／ffprobe が利用できずスキップ。
- 未確認は、稼働の次回同期で該当動画の first7 が保存されるか、12/07 の週次分析での判定。
- 制限: 空の応答で再生数が無いまま保存された `first7`／`first30` は取得済みに数えないため、取り残しがある同期のたびに再要求される（1回の同期あたり `INITIAL_LIMIT` の範囲内）。2026-12-04 時点の保存行で再生数が無いものは0件。

## 2026-12-14 task-270 サムネ文言の3案と再生成の作り分け

- 目的: サムネ文言生成で3案すべてが人物名始まり・同じ場面説明・公開タイトルと同じ発言の言い回しに寄り、再生成してもほぼ同じ文言が返る問題を解消する。
- 変更ファイル: `backend/app/scoring/thumbnail_copy.py`、`backend/app/jobs/thumbnail_copy.py`、`backend/app/jobs/automatic_thumbnail_copy.py`、`backend/tests/test_thumbnail_copy.py`、`backend/tests/test_automatic_thumbnail_copy.py`、`backend/tests/test_thumbnail_face_fallback.py`、`STATUS.md`。
- 変更内容: プロンプトを `thumbnail_copy_v5` に更新し、中心人物名の主見出し（upper/lower）必須範囲を「3案すべて」から「3案中1案以上」へ変更（`validate_copy_subject` と `generate_validated_copy` の全体検証・上限後集約も合わせて更新）。公開タイトル既出発言の主見出し回避、3案の軸・heading・見せ方の作り分け、既出案 `previousSuggestions` を避ける指示を追加。`queue_copy_generation(force=True)`・`run_thumbnail_copy_generation`・`confirmed_thumbnail_copy(force_regenerate=True / retry_failed=True)` で前回の ready 3案を `previousSuggestions` として入力ハッシュ外で生成 payload へ渡すようにした。
- 検証結果（ローカル）: `backend` で `ruff check . ../launcher ../scripts` 成功（ruff 0.16.10）、`python -m pytest` 2,682件成功。frontend は変更なし。
- 未確認: 稼働での文言の変化の確認。また、プロンプト版を v5 に上げたため、次の再書き出し・最終検査で既存clipのサムネ文言も作り直しになる。

## 2026-12-15 task-272 切り抜き確認の承認でも学習済みの字幕の語を適用

- 目的: 学習済みの語の置換が自動経路（`run_autoclipper_job`）だけにあり、切り抜き確認で止まって承認したジョブの字幕には適用されていなかった。
- 変更ファイル: `backend/app/subtitle_terms.py`、`backend/app/jobs/runner.py`、`backend/app/api/clip_plan.py`、`backend/tests/test_subtitle_terms.py`、`docs/SUBTITLE_TERM_LEARNING.md`、`STATUS.md`。
- 変更内容: 適用処理を `apply_learned_terms` にまとめ、自動経路と `approve_clip_plan` の両方から呼ぶ。手動ワークフローと範囲の再編集（`boundary_reedit`）では適用しない。完成後の再編集は、人が確定した字幕を引き継ぐため変更していない。学習の条件・保存形式・API・DBは変更なし。
- 検証（ローカル）: `ruff check . ../launcher ../scripts`（0.16.10）成功、backend 全件 `python -m pytest` 2,685件成功。承認処理の変更を外すと追加テストが失敗することも確認。frontend は変更なし。
- 未確認: 稼働環境での適用と、字幕の手直しが減るか。既に作成済みの字幕レビューは変わらない。

## 2026-12-21 task-273 週次分析の結果が1〜3日で期限切れになる問題

- 症状: 週次の自己分析の本文と制作ヒントが、作成から1〜3日で期限切れになる。期限後から次の分析までに作ったジョブには制作ヒントが渡らない（12/21のジョブは0件）。
- 原因: 分析結果の期限は入力データの期限の最小値。元配信の日時（`source_timing`、取得から30日）は30日を過ぎてから取り直すため、毎日どこかに取得から29日前後のものが残る。12/21の2チャンネルの期限は、どちらも元配信の日時の最古の取得時刻+30日と一致した。
- 変更ファイル: `backend/app/intelligence/source_timing.py`、`backend/tests/test_retention_trend_analysis.py`、`docs/INTELLIGENCE_YOUTUBE_SYNC.md`、`STATUS.md`。
- 変更内容: 元配信の日時を取得から22日を過ぎたら取り直す。取り直せない間はリンク先が変わらない限り30日まで前の値を使う。30日の保持上限、分析に使う条件、期限の決め方は変更なし。実装は Gemini（llmrouter job 2ffe24b7、review pass）。
- 検証（ローカル）: `ruff check . ../launcher ../scripts`（0.16.10）成功、backend 全件 pytest 成功。取り直しの変更を外すと追加テスト3件が失敗することを確認。frontend は変更なし。
- 未確認: 稼働での期限の延び。反映後の同期で22日超の分を取り直してから、次の週次分析で期限が延びる見込み。12/10に取得した161件は1/1に22日を超え、まとめて取り直しになる（50件ずつ、`videos.list` 1ユニット/要求）。

## 2026-12-27 学習の現状確認と、流入元・表示回数・CTR取得の承認（文書・YouTube側ジョブ）

- 目的: 学習が項目別に効いているかと、再生数低下の分析の有無を確認し、不足している観測値の取得を決める。コード変更なし。
- 確認（稼働DBを読み取り専用で集計）: 選び方の更新はタイトル・フックの型と画角だけ（更新5回、うち1回巻き戻し）。冒頭点・配分・文字スタイルの更新は0回。サムネと書体・サイズは許可リストに無く、学習の経路が無い。12月の分析結果は1〜3日で期限切れになり、制作ヒントはほぼ渡っていなかった。
- 再生数: ホロは28日再生 109,398 → 67,285、ショートの初期7日中央値は9月後半 1,906 → 12月前半 345。そぴあは 37,019 → 1,630 で、11/29以降の投稿が無い。
- 運用: 13:11 JST に2チャンネルの分析を手動で開始し成功。期限はホロ 2027-01-04 03:00 UTC、そぴあ 2027-01-09 03:01 UTC（task-273 の見込みどおり）。本文は低下を記載したが、原因は表示・流入の値が無く仮説どまり。選び方の判定は3件とも `VERSION_RESULT_PENDING`。
- 公式仕様の確認: 流入元は `reports.query` の `insightTrafficSourceType` で既存スコープのまま取得できる。表示回数・CTRは `reports.query` に無く、Reporting API の `channel_reach_basic_a1` にだけある。Shortsのスワイプ率は指標が無い。
- 承認（ユーザー、2026-12-27）: 流入元（チャンネル全体）と表示回数・CTR（一括レポート）の取得。`docs/INTELLIGENCE_YOUTUBE_SYNC.md` に「流入元」「表示回数・CTR」の2節（承認済み・未実装）を追加し、現行・到達仕様§2の該当文を更新した。§3・統合構想は変更なし。
- YouTube側: Google Cloud プロジェクトで YouTube Reporting API を有効化（ユーザー操作）。既存スコープで2チャンネルとも reach レポートが種別一覧に出ることを確認し、04:48 UTC に `channel_reach_basic_a1` のジョブを各1つ作成した（名前 `autoclipper-reach-basic`）。DB・コード・中継は変更なし。
- 未解決: 表示回数・CTRの取り込みは未実装。遡及分は作成から30日で取得できなくなるため、2027-01-26ごろまでに稼働が必要。遡及30日がこのレポートにも当てはまるか、Shortsフィードの表示を含むか、CTRの単位は、最初のレポートで確認する。分析・学習での利用は別に決める。12/28の定時分析の期限は未確認。

## 2026-12-27 task-275 同期に流入元（チャンネル全体）の取得を追加

- 目的: 再生数の低下が Shorts フィードからの流入の減少かどうかを数字で分けられるようにする。保存までで、自己分析・画面・選び方の判定には渡さない。
- 変更: `backend/app/intelligence/youtube_client.py`、`collection.py`、`ingest.py`、`analysis_input.py`。`reports.query` の `insightTrafficSourceType` で、当期28日・前期28日・日次60日の3レポートを通常取得の後・維持率の前に取得し、`video_daily_stats` の `traffic_current`／`traffic_previous`／`traffic_day` に流入元ごとの行で保存する。指標は views・engagedViews・estimatedMinutesWatched。スキーマ・権限・API・画面・中継は変更なし。
- 扱い: 返却の無い流入元は0にしない。失敗は理由を同期履歴に残し、同期全体は失敗にしない（再接続が必要な失敗は従来どおり全体失敗）。予算切れのときは取得せず `pending_reports` にも入れない。流入元の失敗理由は自己分析の入力から除く。形式別は未確認のため付けていない。
- 要求数: 期間の2本は各1要求。日次は200行ごとのページ分割で、流入元の数に応じて数要求になる。承認時の「1同期3要求」は正本を訂正した。
- 文書: `docs/INTELLIGENCE_YOUTUBE_SYNC.md` の流入元の節を実装済みの記述にし、現行・到達仕様§2の該当文を更新。§3・統合構想は変更なし。
- 実装: Gemini（llmrouter job 0c5a6424、修正 d0af1e6d）。Codex の検証（aec96d57）で出た指摘2点（分析入力への混入、日付が不正な応答で同期全体が失敗）を修正した。
- 検証: ローカルのモックで、lock と同じ Ruff 0.16.10 が pass、`backend` の pytest は全件成功（件数はPRに記録）。frontend は変更なし。
- 反映時: launcher・プロンプト・返答の形は変えていないため、中継の再起動は不要。DBスキーマ変更なし。
- 未確認: 実際のYouTube応答での取得（流入元の値の種類、日次の行数と要求数）、稼働環境での同期。CI。

## 2026-12-28 task-276 同期に表示回数・CTR(一括レポート)の取り込みを追加

- 目的: ショートの再生低下の原因を確かめるため、YouTube Reporting API の `channel_reach_basic_a1` から動画別・日別の表示回数とCTRを同期で保存する。保存までで、自己分析・画面・選び方の判定には渡さない。
- 変更ファイル: `backend/app/intelligence/common.py`、`youtube_client.py`、`collection.py`、`ingest.py`、`sync.py`、`analysis_input.py`、`backend/tests/test_intelligence_reach_reports.py`、`test_intelligence.py`、`test_intelligence_report_chunking.py`、`test_intelligence_traffic_sources.py`、`docs/INTELLIGENCE_YOUTUBE_SYNC.md`、`docs/AUTOCLIPPER_CURRENT_AND_TARGET_SPEC_2026-09-25.md`、`STATUS.md`。
- 変更内容: Reporting API 用の要求(ジョブ一覧・作成・レポート一覧・`youtubereporting.googleapis.com` の `https` 限定CSV取得、403の `SERVICE_DISABLED` / `accessNotConfigured` 分類)を追加。流入元の後・維持率の前に `collect_reach_reports` を実行し、既存ジョブ(複数なら最古)を利用、無ければ作成して当回は取り込まない。未取得レポートを `startTime` 古い順に最大10本取得し、同日の `reach_day` (`source="youtube_reporting"`, `definition_version="channel_reach_basic_a1"`) を置き換えて保存する。登録外の動画・別チャンネル行は捨て、保存行が無いレポートは `NO_ROWS` / `NO_TRACKED_VIDEO_ROWS` の目印1行を保存。CTRはCSVの数値のまま保存。`analysis_input.py` の `missing_reports` から `reach_day` / `reach_job` を除外。スキーマ・スコープ・画面・中継は変更なし。
- 検証(作業コピー、モックのみ): lock版 Ruff 0.16.10 通過、backend pytest 2714 passed。Codex 検証の指摘3点(CSVの例外・一覧の不正1件・作成時刻の小数秒)は修正済み。frontend は変更なしで未実行。CI・実APIは未確認。
- 未解決・未確認: テスト実行とCI結果、稼働環境での実取得、遡及30日が reach レポートにも当てはまるか、Shortsフィード表示の扱い、CTRの単位、利用枠の上限。

## 2026-12-29 task-278 初期7日・30日に公開日を含める正本変更(文書のみ)

- 目的: 初期7日・30日と視聴維持率の期間を「公開翌日から」から「公開日を0日目(0〜6日目・0〜29日目)」へ変える方針を正本に固定する。コードは未変更で、現行の動作は「公開翌日から」のまま。
- 変更ファイル: `docs/INTELLIGENCE_SCHEDULING_EVALUATION.md`(「初期期間の定義変更(承認済み・未実装)」を追加)、`docs/INTELLIGENCE_YOUTUBE_SYNC.md`、`docs/INTELLIGENCE_DASHBOARD_TRIALS.md`、`docs/INTELLIGENCE_PRODUCTION_PERFORMANCE.md`、`docs/AUTOCLIPPER_CURRENT_AND_TARGET_SPEC_2026-09-25.md`(§2と§4の各1文に追記)、`STATUS.md`。§3・統合構想は変更なし。
- 決定(2026-12-29 ユーザー承認): 維持率も同時に変更。0日目の時間数の差が6時間を超える比較は注記のみ(暫定値、除外しない)。週次分析は継続し、再取得中と明示して不足分は未判定。旧定義の行は保持し、新しい集計・分析・判定・改善試験への混入を禁止。過去の判定記録は書き換えない。
- 根拠(稼働DBの読み取りだけ、ホロ、日別値がそろう123本): ショートは現行の中央値830.5に対し0〜6日目の合計2,094.5(2.46倍、0日目が60%)。通常は1,886に対し2,205(1.11倍)。順位相関はショート0.984・通常0.995で、動画どうしの順位はほぼ変わらない。
- コードで確認した点: `initial_window` の変更だけでは足りない。`dashboard_reports.py` は公開翌日を独自計算、`production_aggregation.py` は期間が7日間かだけを確認、`analysis_reports.py`・`analysis_input.py` は初期期間・維持率の行を期間で絞らない。`analysis_prompt.py` に「公開翌日から」が3か所ある。
- 再取得の試算(ホロ): 初期7日175・初期30日141・維持率7日171・維持率30日136。上限(初期期間50件・維持率20件・90要求)のままだと初期期間の再取得で同期が打ち切られ、その間は流入元・表示回数・維持率が進まない。量を抑えて約16日、抑えないと約23日。未検証。
- 検証: 文書のみ。差分・リンク先の見出し・§3の不変を確認。アプリのテストは未実行。
- 未解決: 実装(別タスク)、定義版の名称、そぴあの再取得件数、中継再起動の要否、表示回数の遡及取り込み(期限 2027-01-26ごろ)との順序。
