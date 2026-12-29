# YouTube連携・自チャンネル統計の同期（task-205）

task-234の拡張: 毎日同期・週1回の分析、初期30日レポートと制作上の選択の評価を追加。
[定時同期・30日評価](INTELLIGENCE_SCHEDULING_EVALUATION.md)を現行の追加仕様とする。
以下の「含まない」は統合①の当初範囲。

Clip Intelligence統合①。本人のOAuthと公式統計の取得だけを移す。
制作記録との結合、Codex分析、独自指標、制作への反映、分析画面、旧アプリのデータ移行・停止は含まない。
Clip Intelligenceのファイル・DB・認証情報は読み取り/参照だけとし、実行時の依存にはしない。

## 反映後の接続手順

1. ユーザーが `C:\BOT\ClipIntelligence\config\google-client.json` を
   AutoClipperの `storage/secrets/google-client.json` へコピーする。本文は表示・共有しない。
2. `http://localhost:3000/settings`（動画作成画面の「YouTube連携・設定」）を開く。
3. YouTube Studioで確認した自チャンネルのUCから始まる24文字のIDを入力し、「接続する」を押す。
4. Googleの画面で対象チャンネルを選び、YouTubeとAnalyticsの閲覧を許可する。
   指定IDと `channels.list(mine=true)` の返却IDが一致した場合だけ保存する。
5. 設定画面へ戻って「同期する」を押す。接続成功と同期成功は別の状態。
   最終成功日時、今回の結果、Analyticsの最新返却日を確認する。

実際のGoogle認可はユーザーが反映後に行う。競合チャンネルやAPIキーによる取得は扱わない。
認可・取得に金銭の自動支払いや他のAPIへの自動切替はない。

## 認証・秘密情報

- スコープは `youtube.readonly` と `yt-analytics.readonly` の2つだけ。
- `POST /api/intelligence/oauth/start` と `GET /api/intelligence/oauth/callback` を使用する。
- DesktopクライアントのループバックURLは既定
  `http://localhost:8000/api/intelligence/oauth/callback`。
  `YOUTUBE_OAUTH_REDIRECT_URI` でポート/ループバックホストを変えられる。
  外部ホスト、HTTPS、別のパス、query/fragmentは拒否する。
- stateは10分間有効・1回限り。HttpOnly/SameSite=LaxのブラウザcookieとPKCEにも結び付ける。
- 認可開始と同期のPOSTは、設定したフロントエンド以外のOriginを拒否する。
- トークンは `storage/secrets/youtube_tokens/<channel_external_id>.json`。
  一時ファイルを600で作成・書き込み後に置換する。親ディレクトリは700（Linux）。
  WindowsのACLをこの数値だけで保証するものではない。
- state/PKCEの一時情報も同じsecrets配下へ600で保存し、消費時または保守で削除する。
- APIにはトークン/クライアントシークレット/資格情報ファイルの本文を返さない。
  OAuthライブラリの資格情報debugログを抑止し、uvicornのcallbackアクセスログからqueryを除く。
- `invalid_grant` や401は「再接続が必要」にする。生のAPIエラー・例外文は保存/返却しない。
- `storage/secrets/` はGit対象外。バックアップの共有にも秘密情報を含めないこと。

## 取得と保存

参照元の `collect_self` / `native_report` の基本取得を移植し、動画別日次を追加する。
流入元はチャンネル全体の集計だけ取得する(task-275)。表示回数・CTRは一括レポートで動画別・日別に取得する(task-276、保存まで。稼働環境での実取得は未確認)。
内容は下の「流入元(task-275)」「表示回数・CTR(task-276)」に従う。Shortsのスワイプ率は公式APIに指標が無く、収益とともに引き続き取得しない。

|対象|取得範囲・粒度|
|---|---|
|動画一覧|本人のuploads最新200本＋既に追跡している動画のメタデータ再取得。公開動画だけ登録|
|公開統計|最新のviewCount / likeCount / commentCount。内部Analyticsのviewsとは別に保存|
|チャンネル日次|米国太平洋時間の昨日まで60日|
|期間集計|Analyticsの最終返却日まで28日と、その前28日。日次平均を再平均しない|
|動画別日次|同じ60日、既知の自動画でfilter。複数動画はday,video、単一動画はdayに既知IDを添える|
|動画別期間集計|同じ28日、動画ごとの公式集計|
|動画の形式|同じ28日のcreatorContentType。Shorts/通常/ライブを尺から推測しない。返却なしはunknown|
|初期7日・30日|公開翌日から7暦日・30暦日（America/Los_Angeles）、両者合わせて1回で最大50窓。未取得分は次回に継続|
|視聴維持率|公開翌日から7暦日・30暦日（America/Los_Angeles）の固定窓。返却済みで有効な窓は再取得しない|
|元配信日|制作記録の `source.url` を優先し、なければ説明文のYouTube動画リンクから自チャンネル動画を除き、外部動画が1件だけのときに特定する|

初期7日・30日と視聴維持率の期間は、公開日を0日目とする定義(0〜6日目・0〜29日目)への変更を承認済み(未実装)。実装までは上の表の「公開翌日から」が動いている。定義・新旧の区別・再取得の量は[初期期間の定義変更](INTELLIGENCE_SCHEDULING_EVALUATION.md#初期期間の定義変更承認済み未実装)に従う。

維持率は接続済みの本人チャンネルを対象とし、既存の `yt-analytics.readonly` で取得する。
`reports.query` の `dimensions=elapsedVideoTimeRatio`、
`metrics=audienceWatchRatio,relativeRetentionPerformance`、
`filters=video==<ID>` を使う。動画フィルターは単一IDのみで、比率0.01から1.00まで100区間が定義されている。
区間視聴比は再視聴により1を超え得る。相対維持は同程度の尺との比較で0〜1。
[チャンネルレポート](https://developers.google.com/youtube/analytics/channel_reports#audience-retention)、
[Query](https://developers.google.com/youtube/analytics/reference/reports/query)、
[ディメンション](https://developers.google.com/youtube/analytics/dimensions#elapsedVideoTimeRatio)、
[指標](https://developers.google.com/youtube/analytics/metrics#audienceWatchRatio)

APIは全指標の処理済み最終日までしか返さず、通常48〜72時間遅れる。固定窓の末日が既存チャンネル日次の最終返却日以前で、かつ末日の終了から太平洋時間で3暦日が経過してから要求する。維持率の返答には日付次元がないため、個々の返答の末日充足を直接確認することはできない。
空・全NULLや取り直し対象の失敗は、初回を含め3回または窓の末日から14日まで。過去分にも初回要求を1回行う。上限に達したら値をNULLのまま `RETENTION_NOT_RETURNED_FINAL` として保存し、同期対象から外す。認証・割当量の停止は窓の試行回数に含めない。
各窓は `video_daily_stats` の `retention7` / `retention30` 1行に、指標別の比率→値と試行回数を格納する。部分欠損の区間は補間しない。同期履歴にも上限到達の理由・窓を残すため、統計行の期限後も再要求しない。
[データの鮮度と遅れ](https://developers.google.com/youtube/analytics/data_model#data_freshness_and_latency)

説明文は見出し語を必要とせず、配信タイトルの次行にあるURLも対象とする。登録済みの自チャンネル全体の既知動画を除き、残るリンクは `videos.list` の投稿チャンネルIDで確認する。外部の動画IDが複数、リンク先未返却、外部動画なし、日時未返却なら未判定。尺やタイトルから動画を推定しない。
既存の `videos.list` で公開日時と実配信開始日時を取得し、実配信開始を優先して投稿との差を太平洋時間の暦日で保存する。元配信の日時は既存の動画JSON属性内で30日まで保持する。週次分析の結果が次の分析まで切れないよう、取得から22日を過ぎたら取り直し、取り直せない間はリンク先が変わらない限り30日まで前の値を使う。説明文の原文は保存しない。新規に自動で結び付いた制作記録は次の同期で元配信の特定に使う。
[videos.list](https://developers.google.com/youtube/v3/docs/videos/list)、
[動画リソース](https://developers.google.com/youtube/v3/docs/videos#liveStreamingDetails.actualStartTime)

新規の維持率は成熟窓ごとに1要求で、両窓が対象なら最大2要求/動画。元配信は未取得の重複しないIDを50件ずつ取得し、`videos.list` 1要求はData APIの1ユニット。
維持率は通常取得とその繰り越しの処理後、残りの90要求・時間予算の範囲で1同期最大20窓。維持率を `pending_reports` に入れず、毎回保存状態から対象を組み直す。通常取得を繰り越した同期も、日次の最終返却日が進めば新しい動画別日次を先に取得する。
163本の両窓が成熟済みなら326窓で、20窓ずつの最短は17回。通常取得を含む日次同期の模擬では20回（約20日）で完了した。元配信の追加取得、時間予算、APIの返却状況によって所要日数は変わる。

内部の10指標: views、engagedViews、estimatedMinutesWatched、averageViewDuration、
averageViewPercentage、likes、comments、shares、subscribersGained、subscribersLost。
NULLはUNAVAILABLE、空のレポートはNO_ROWS。0へ埋めない。負数のlikes、100%超の平均視聴割合も公式値のまま保持する。
チャンネル/動画、日次/期間、公開/内部の値を混ぜて足し合わせない。

5テーブルをSQLAlchemyのcreate_allで追加する（既存テーブルの列は変更しない）:

- `channels`: 本人チャンネルID、名前、メタデータ更新日、最終成功同期日。
- `channel_connections`: 接続状態、認可確認日、安全なエラーコード。資格情報はDBへ入れない。
- `youtube_videos`: 公開動画ID、タイトル・公開日時・尺・公式形式、最新公開統計と欠損理由。
- `video_daily_stats`: 対象チャンネル/動画、集計種別・期間・dimension、指標、欠損理由、出所・定義版・取得時刻・期限。
- `sync_runs`: queued/running/success/partial/failed、対象期間、最新返却日、件数、打切り、失敗理由。

HTTPはRQへの登録だけを行う。同一チャンネルの二重同期はDBのuniqueなclaimで409。
`YOUTUBE_SYNC_BUDGET_SECONDS` は30〜300秒、既定120秒。APIは最大90要求、各通信のI/Oタイムアウトは最大10秒。
RQはこの上限＋30秒（既定150秒）。通信中はORMのautoflushを止め、取得完了後に一括commitする。
必須部分の失敗では今回の統計を公開せず、前回の成功分を残す。失敗履歴は別途commitする。
workerの強制終了と取り残しは、失敗ハンドラ/保守からsync_runsをfailedにする。

### 流入元(task-275)

2026-12-27承認、task-275で実装。保存までで、自己分析・画面・選び方の判定にはまだ渡していない。稼働環境での実取得は未確認。

|対象|取得範囲・粒度|
|---|---|
|流入元(期間)|期間集計と同じ28日とその前28日。`insightTrafficSourceType` 別、チャンネル全体|
|流入元(日次)|チャンネル日次と同じ60日。`day,insightTrafficSourceType`、チャンネル全体|

- 既存の `reports.query` と `yt-analytics.readonly` で取得する。指標は views・engagedViews・estimatedMinutesWatched の3つだけ。Shortsフィードからの流入は `SHORTS` の値で分かれる。
- 公式の値のまま保存し、返却の無い流入元を0にしない。動画別の流入元は取得しない。
- 1同期3レポート。期間の2本は各1要求、日次は200行ごとのページ分割で流入元の数に応じて数要求になる(流入元12種なら60日で4要求)。通常取得の後、維持率の前に行い、90要求・時間予算に含める。
- 種別は `traffic_current`・`traffic_previous`・`traffic_day`。流入元ごと(日次は日×流入元ごと)に `video_daily_stats` の1行。同じ期間の再取得は置き換える。
- 失敗は任意レポートと同じ扱いで、理由を同期履歴に残し、同期全体を失敗にしない。再接続が必要な失敗は従来どおり全体失敗。予算切れのときは今回の同期では取得せず、`pending_reports` にも入れない(次の同期で取り直す)。
- 形式別(`creatorContentType`)との組み合わせは未確認のため、付けていない。
- [ディメンション](https://developers.google.com/youtube/analytics/dimensions)、[チャンネルレポート](https://developers.google.com/youtube/analytics/channel_reports)

### 表示回数・CTR(task-276)

task-276で実装。稼働環境での実取得は未確認。2026-12-27承認、YouTube側のジョブも同日に作成済み(下記)。保存までで、自己分析・画面・選び方の判定にはまだ渡していない。

- 対象は YouTube Reporting API の一括レポート `channel_reach_basic_a1` だけ。次元は date・channel_id・video_id、指標は `video_thumbnail_impressions` と `video_thumbnail_impressions_ctr`。`reports.query` にはこの指標が無い。流入元・端末別の `channel_reach_combined_a1` は取得しない。
- 権限は既存の2スコープのまま。2026-12-27に2チャンネルとも、レポート種別の一覧に reach レポートが出ることを確認した。Google Cloud プロジェクトで YouTube Reporting API を有効にしておく必要がある(同日に有効化)。
- レポートを受け取るには、チャンネルごとにジョブを1つ作る。同期の中で、ジョブが無いときだけ作る。既にあれば作らない。作成は同期履歴に残す。
- 2026-12-27 04:48 UTC に、2チャンネルへ手動でジョブを作成した(名前 `autoclipper-reach-basic`)。実装はこの既存ジョブを使い、重ねて作らない。
- ジョブ作成後、過去30日分が数日で作られ、以後は1日1本。通常のレポートは作成から60日、遡及分は30日で取得できなくなる。上のジョブの遡及分は2027-01-26ごろまでに取り込む必要がある。
- 同期ごとに、未取得のレポートを古い順に最大10本取り込む。遡及分に期限があるため、通常取得の後・維持率の前に行う。
- 同じ期間のレポートが作り直されたら、作成時刻の新しいほうで置き換える。取り込み済みのレポートIDは再取得しない。
- 保存先は既存の `video_daily_stats`。種別は `reach_day`、出所は `youtube_reporting`。新しいテーブルと列は追加しない。登録済みの自チャンネル動画の行だけ保存し、それ以外は捨てる。CSVの原本は保存しない。保持期限は他の統計と同じ。
- レポートに行が無い動画・日は保存しない。見出しだけのレポートはその日を `NO_ROWS` とし、0にしない。
- CTRは公式値のまま保存する。日次のCTRを平均し直さない。単位(割合か百分率か)は最初のレポートで確認するまで仮定しない。
- 定義は「サムネが1秒以上・50%以上表示された回数」と、そこからのクリック率。Shortsフィードの表示を含むかは公式に記載が無い。届いたレポートで確認するまで、ショートの表示回数を「Shortsフィードの表示機会」と扱わない。
- 一括レポートの要求(ジョブ一覧・レポート一覧・取得)も90要求と時間予算に数える。通常は1同期3要求、遡及中は最大12要求。
- 一括レポートの失敗・打切り・API無効(`SERVICE_DISABLED`)は任意レポートと同じ扱いにする。同期全体を失敗にせず、理由を同期履歴に残す。401・再接続が必要な失敗は従来どおり全体失敗。
- チャンネルの接続を解除しても YouTube 側のジョブは残る。削除の可否は未確認で、削除機能は作らない。
- 取り込み済みの判定は、保存した行の `dimensions.reportId` で行う(新しいテーブル・列を使わない)。
- 保存する行が無いレポートは、その日の目印を1行保存する(`NO_ROWS` / `NO_TRACKED_VIDEO_ROWS`)。
- 同じ種別のジョブが複数あるときは、作成の最も古い1つを使う。
- ジョブを作成した同期では、レポートの取り込みを行わない。
- 取得先は `youtubereporting.googleapis.com` の `https` だけに限る。
- 通常取得が要求数の上限で打ち切られた同期では、流入元と同じく取り込まない。
- 未確認: 遡及30日が reach レポートにも当てはまるか、Shortsの扱い、CTRの単位、利用枠の上限。
- この節は保存までを決める。自己分析への入力・画面表示・選び方の判定に使うかは、それぞれの文書の変更として別に決める。
- [Reporting API の概要](https://developers.google.com/youtube/reporting/v1/reports)、[チャンネルレポート](https://developers.google.com/youtube/reporting/v1/reports/channel_reports)、[認可](https://developers.google.com/youtube/reporting/guides/authorization)、[更新履歴](https://developers.google.com/youtube/reporting/revision_history)

### 動画別日次の分割・一時障害（task-206）

- `day,video`は動画数×日数が200以下になるよう分割し、必ず1応答で終了する。
  60日なら3本ずつで最大180行。85本は29要求、20本は7要求、1本は1要求。
  200行ちょうどの場合も2ページ目へ進まない。指標と対象の60日間は変えない。
- HTTP 500/502/503/504は0.25秒、0.5秒待って最大2回再試行する。
  再試行も90要求と時間の上限に数え、期限を超える待機は行わない。
- 動画別日次・動画別28日・形式・初期7日だけは、5xxが続いても`API_5XX`の欠損として
  `sync_runs.missing_reports`へ対象動画・期間・HTTPステータス・Google理由コードを記録し、
  他のレポートを保存して`partial`とする。既知の指標を一時障害のNULLで上書きしない。
  新規の欠損行はNULLと`API_5XX`で保存し、同じ範囲の取得に成功すると置き換える。
- 本人確認・動画一覧/メタデータ・チャンネル日次/28日/前28日は必須で、失敗すれば全体を`failed`にする。
  401（再接続）、403（権限/利用枠）、429（利用枠）、通信エラーも従来どおり全体失敗。
  400/404/409/410はそれぞれ別コード、その他は`API_HTTP_ERROR`とHTTPステータスを記録する。
  Googleの`errors[].reason`は識別子だけを残し、メッセージ本文・資格情報は保存しない。
- 任意レポートの要求数/時間上限、または初期7日の50本上限で打ち切った場合、
  `truncated=true`/`partial`とし、未実行の要求を`missing_reports`の`pending_reports`へ保存する。
  次の手動同期は、必須部分を更新してから保存した期間・動画の続きだけを先に取得する。
  続きを完了した後の同期から、再び全体の現在期間を更新する。非公開/削除済み動画は続きから外す。
  既存のJSON列を使うためDB列の追加・マイグレーションは不要。
- 85本のモック（全日データあり・形式1種類・初期7日対象85本）では最初が89要求、
  次が43要求で完了。実際の速度・再試行数で上限に達した場合も取得済み分と続きを保存する。
  画面の`NO_ROWS`件数にはAPI障害や打切りを含めず、既存のエラー表示に安全な理由を渡す。

## 利用条件・保持期限

2026-10-15のユーザー決定により、既定は `youtube_derived_allowed=True`、
`youtube_extended_storage=True`、確認日2026-10-15、
参照URLは [YouTubeの追加ポリシー](https://developers.google.com/youtube/terms/derived-metrics-policy)。
composeでも `YOUTUBE_DERIVED_ALLOWED` / `YOUTUBE_EXTENDED_STORAGE` を設定できる。

- 統計は取得日から最大36暦月（3年後の同日、閏日は月末へ）。extended_storageがfalseなら30日。
- タイトル・名前・公開日時・尺・形式は、30日更新できなければ消す。opaque IDと期限内の統計は独立保持する。
- workerの `run_maintenance_tasks` で期限処理する。動画出力を掃除する既存lifecycleはsecretsや統計を削除しない。
- 保持期限内であっても、このタスクでは派生指標を生成しない。

一次資料: [Channel reports](https://developers.google.com/youtube/analytics/channel_reports)、
[Desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app)。
