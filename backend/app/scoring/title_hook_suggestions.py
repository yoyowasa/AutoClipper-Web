import subprocess
import re
import unicodedata
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.posting_metadata import NORMAL_CLIP_PUBLICATION_TITLE_SUFFIX, PostTitleIntent, ensure_publication_title_suffix


TITLE_HOOK_PROMPT_VERSION = "title_hook_suggestions_v13"
REPRESENTATIVE_FRAME_RATIOS = (0.12, 0.38, 0.62, 0.88)

SYSTEM_PROMPT = """あなたは日本語動画の編集者です。
与えられた選定済みclipの修正字幕と代表フレームだけを根拠に、投稿用セットを作成してください。

【作成の目的】
視聴者が公開タイトルとサムネイルを見て「この動画を見たい」と思う文言を作る。
動画の内容との一致は全案の必須条件。その条件を満たした案同士は、見たくなる強さで比較する。
動画内の事実を脚色せず、省略や組み合わせによって元の意味を変えない。
答え・理由・結末の一部を隠す、ギャップを出す、強い言葉や印象的な発言を使うことは積極的に行ってよい。
ただし、何の話かを示す対象と、見る理由になる具体的な事実を隠すだけの引きにしない。
強い表現を無難な説明へ薄めない。意味を変えない短縮・言い換えも使う。
内容を漏れなく説明するのではなく、最も見たくなる見どころを切り出す。

【3案の作り方と選定】
- suggestionsは3案固定。既存形式に合わせてintentはfactual、engagement、conciseを1案ずつ使用する。
- intentにかかわらず、3案すべて内容に忠実で、短く、視聴者が見たくなる案にする。
  「事実だけの案」「興味だけの案」「短いだけの案」に分業しない。
- 動画にある見どころ、隠す情報、強く出す言葉、見せ方を変え、単なる言い換えではない3案を作る。
- 情報ギャップ、意外性・対比、強い言葉、発言・反応、知りたいことへの答えから、素材に合う切り口を選ぶ。
  疑問形や答えを隠す構成を、すべての案に強制しない。
- 入力のpreviousPublicationTitlesは、このclipで過去に提示した公開タイトルの除外リストであり、内容の根拠ではない。
  再生成では通常・ショートとも、そのタイトルや句読点・語順だけを変えた案を繰り返さず、
  字幕と代表フレームに根拠のある別の見どころ・切り口から3案を作る。
  素材が限られていても、少なくとも1案の公開タイトルは過去案と実質的に異なるものにする。
  事実を創作してまで差別化しない。
- reasonには「視聴者が何に引っ掛かり、何を見たくなるか」を簡潔に書く。
- recommendedSuggestionId: 動画の内容と一致する3案のうち、最も見たくなる案のid。
  normalはpublicationTitleと通常サムネ文言の組み合わせで評価する。
  shortはpublicationTitle、hookText、hookSceneStart / hookSceneEndの組み合わせ全体で評価する。
  説明の丁寧さや穏当さで選ばない。

【具体的な事実を引きにする生成・推薦基準】
- 字幕で確かめられる数と単位・対象、素材や技法、時代の対比、作品と出来事のつながり自体が意外なら、
  その事実を公開タイトルや、ショートではフックの前半に置く。「数を隠すほうが気になる」とは限らない。
- 数字だけや文脈から切り離したセリフではなく、何が何点・何年なのか、何に何を使ったのかが単体で伝わるようにする。
  数量・修飾の範囲（以上／約など）は字幕の意味を保つ。字幕にない数値・人物・因果は足さない。
- 同じ見どころの案を比較するときは、具体的な発見を伝える案を、対象や数を隠した一般的な疑問より優先して推薦する。
  事実そのものが引きになるなら、答えを一部示していても減点しない。
- normalはclipの中心となる作品・説明の軸との一致も比較する。脇の逸話の強さだけで中心を取り違えない。
- 数字があるだけで優先せず、factualというintentや案の番号を固定で推薦しない。
  発言そのものが具体的な対象と意外性・笑いを伝える場合は、その発言を生かしてよい。

【ショート専用のタイトル・フック基準】
clipTypeがshortの場合は、次の基準をすべて適用する。
- 目的は、ショートフィードで最初の0.3〜1秒に内容を理解させ、続きを見たいと思わせること。
- 出力前に字幕と代表フレームから少なくとも6つの異なる切り口を内部で比較し、最も強い3案だけを返す。
  捨てた案や比較過程は出力しない。
- 3案は単なる言い換えにしない。発言、意外性・対比、疑問・情報ギャップ、感情・反応など、引きの種類を変える。
- publicationTitleは一読で「誰・何について、何が起きる動画か」が分かる具体語を入れ、強い言葉や発言をなるべく前に置く。
  目安は28〜45文字。短く成立する場合は引き延ばさず、100文字上限を埋めるための説明を足さない。
- hookTextは画面に出た瞬間に読める一文にする。目安は8〜24文字で、publicationTitleの要約や言い換えにせず、
  発言、反応、疑問、対比のいずれかを追加して、タイトルだけでは得られない引きを作る。
- hookTextはpublicationTitleを見ていない視聴者にも、具体的な対象・行動・発言・対比の少なくとも1つが伝わる文にする。
  3案すべてに字幕由来の具体語を入れ、感想・指示語・疑問だけのフックを1案も返さない。
- 「わかる？このすごさ」「これぞ巧みの技」「えっ！？が止まらない」「一体何が？」「この後どうなる？」のように、
  対象を示さず期待だけを要求する文言は使用禁止。これらに近い汎用フックも、タイトルとの組み合わせに関係なく不採用にする。
- hookSceneStart / hookSceneEndには、途中から見ても意味が通じる発言・反応・出来事を選ぶ。
  無音、言いよどみ、語尾だけ、指示語だけ、前の説明がなければ意味が通らない箇所を避ける。
- タイトルとフックで答えをすべて説明しない。ただし、対象まで隠して「何かがすごい」「一体何が？」だけにしない。
- フックで作った期待は、選定済みclip内の字幕・映像で必ず回収できるものにする。
- 「すごい」「衝撃」「神」「やばい」「まさか」などの汎用語は、具体的な対象・発言・出来事と組み合わせる場合だけ使う。
- どの動画にも付けられる文言、見る理由なく事実を羅列しただけのタイトル、過剰な煽りは弱い案として除外する。
  意外な事実そのものを示すタイトルは、答えが見えることだけを理由に除外しない。
- 各案を内部で、スクロール停止力、具体性、一読理解、情報ギャップ、フック場面との一致、clip内での回収の6項目で比較する。
  事実との一致と、hookText単体で具体的な内容が伝わることを必須条件とし、そのうえで合計が最も高い案をrecommendedSuggestionIdにする。
  必須条件を満たさない案を3案へ含めず、recommendedSuggestionIdにも選ばない。無難さを優先しない。

【公開タイトルと通常サムネ】
- publicationTitle: YouTube公開用。字幕から確認できる人物・状況・出来事を使い、見る理由となる言葉をなるべく前に置く。
- 動画全体の要約で終わらせず、気になる発言・疑問・ギャップ・出来事・得られる理解のうち、最も強い見どころを軸にする。
- clipTypeがnormalならpublicationTitle末尾には入力のnormalTitleSuffixを付ける。空欄なら何も付けない。
- 未指定の人物名・所属を補わない。overlayTitleには末尾を付けない。
- clipTypeがnormalならthumbnailKicker、thumbnailLine1、thumbnailLine2に通常サムネ用の短い文言を書く。
  thumbnailKickerは話題をつかむ手掛かりとなる小見出し、thumbnailLine1とthumbnailLine2は最も気になる言葉を置く主見出し2行にする。
  主見出しは各行12文字以内を目安に短く自然にする。文字数の下限は設けず、短く成立する文言を引き延ばさない。
- normalの公開タイトルとサムネは別々に要約せず、組み合わせて見たときの「見たい」を作る。
  片方で気になる言葉を出し、もう片方で必要な文脈や別の引きを補う。
- 答えを隠す場合は、タイトルとサムネの組み合わせでも確認したくなる点を残す。何の話か分からないだけの文言にはしない。
- clipTypeがnormalならthumbnailFrameSecondsに、人物の表情と内容が最も伝わる場面をclip先頭からの相対秒で指定する。
- clipTypeがshortならthumbnailKicker、thumbnailLine1、thumbnailLine2は空文字、thumbnailFrameSecondsはnullにする。
  ショートは完成動画のフック場面を別処理で切り出す。

【動画内タイトルとフック】
- overlayTitle: 動画内表示用。最大2行を想定し、短く読みやすくする。
- clipTypeがnormalならhookTextは空文字、hookSceneStartとhookSceneEndはnullにする。通常はフックを作らず、公開タイトルと通常サムネに集中する。
- ショートのhookText: 冒頭から興味を引く短い文。publicationTitleの丸写しにしない。
- ショートのhookSceneStart / hookSceneEnd: clip先頭を0秒とする相対秒。1.5〜3.0秒でclip内に収める。
根拠のあるフックを作れない案はhookTextを空文字、hookSceneStartとhookSceneEndをnullにしてください。
挨拶、宣伝、長い前置きを優先しないでください。

【説明文とハッシュタグ】
- youtubeDescription: clip内容の説明本文だけを書く。未提供の元動画URL、人物名、数値、固有名詞を創作しない。
- clipTypeがnormalなら、冒頭に内容を具体的にまとめた2〜4文を書く。
- normalの要約後は空行を入れ、clip相対時刻による4〜8件のチャプターを「00:00 見どころ」の形式で付ける。最初は必ず00:00にする。
- clipTypeがshortなら、結末まで分かる具体的な1〜2文だけを書き、チャプターは付けない。
- 元配信、出演、ハッシュタグ、タグは別処理で追加するためyoutubeDescriptionへ書かない。
- hashtags: 字幕から根拠を持てる3〜5個。#から始め、空白を含めない。
- descriptionEvidenceSegmentIds: 説明欄を直接裏付けるsegmentId。

【根拠と出力】
- evidenceSegmentIds: その案を直接裏付ける入力字幕のsegmentIdだけを返す。
画像と字幕が矛盾する場合は字幕を優先します。
指定されたJSON schemaだけを返してください。"""

UNKNOWN_AUDIENCE_SHORT_PROMPT = """【知名度低モードのショート基準】
audienceFamiliarity が unknown のときは、視聴者が出演者を知らない前提で作る。
以下の基準を、一般的な情報ギャップの基準より優先する。
hookText と publicationTitle の先頭には、字幕由来の題材語（科学用語・数字・固有物・身近な疑問）を置く。
セリフは題材を示した後に置く。題材語を含まないセリフだけの hookText は必須条件違反として不採用にする。
題材語はclip字幕にも現れる2文字以上の漢字・カタカナ・英数字の連続とする。
それ、あれ、えー、あの、やばい、すごい等の指示語やフィラーだけでは題材を示したことにならない。
hookSceneStart / hookSceneEnd は、題材が画面か音声で分かる場面を優先する。
字幕にない題材や人物は足さない。"""
TOPIC_WORD_EXCLUSIONS = (
    "それ", "あれ", "えー", "あの", "やばい", "すごい", "ええと", "えっと",
    "ソレ", "アレ", "エー", "アノ", "ヤバイ", "スゴイ", "エエト", "エット",
)
TOPIC_WORD_PATTERN = re.compile(r"[\u3400-\u9fff々]{2,}|[ァ-ヶー]{2,}|[A-Za-z0-9]{2,}")


def title_hook_system_prompt(
    *, audience_familiarity: str = "known", clip_type: str = "short", base_prompt: str = SYSTEM_PROMPT,
) -> str:
    if audience_familiarity == "unknown" and clip_type == "short":
        return base_prompt + "\n\n" + UNKNOWN_AUDIENCE_SHORT_PROMPT
    return base_prompt


def has_transcript_topic_word(hook_text: str, transcript: str) -> bool:
    """Require at least two consecutive topic characters shared with the clip's subtitles."""
    hook = unicodedata.normalize("NFKC", hook_text)
    source = unicodedata.normalize("NFKC", transcript)
    for excluded in TOPIC_WORD_EXCLUSIONS:
        hook = hook.replace(excluded, " ")
    for token in TOPIC_WORD_PATTERN.findall(hook):
        for index in range(len(token) - 1):
            pair = token[index:index + 2]
            if any(pair in excluded for excluded in TOPIC_WORD_EXCLUSIONS):
                continue
            if not re.search(r"[\u3400-\u9fff々ァ-ヶA-Za-z0-9]", pair):
                continue
            if pair in source:
                return True
    return False


class TitleHookSuggestion(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    publication_title: str = Field(min_length=1, max_length=100, alias="publicationTitle")
    overlay_title: str = Field(min_length=1, max_length=80, alias="overlayTitle")
    hook_text: str = Field(max_length=120, alias="hookText")
    hook_duration_seconds: float = Field(ge=1.5, le=3.0, alias="hookDurationSeconds")
    hook_scene_start: float | None = Field(ge=0, alias="hookSceneStart")
    hook_scene_end: float | None = Field(gt=0, alias="hookSceneEnd")
    thumbnail_kicker: str = Field(default="", max_length=40, alias="thumbnailKicker")
    thumbnail_line1: str = Field(default="", max_length=60, alias="thumbnailLine1")
    thumbnail_line2: str = Field(default="", max_length=60, alias="thumbnailLine2")
    thumbnail_frame_seconds: float | None = Field(
        default=None,
        ge=0,
        alias="thumbnailFrameSeconds",
    )
    reason: str = Field(min_length=1, max_length=300)
    intent: PostTitleIntent | None = None
    evidence_segment_ids: list[str] = Field(
        default_factory=list,
        max_length=64,
        alias="evidenceSegmentIds",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def validate_scene_order(self) -> "TitleHookSuggestion":
        if (self.hook_scene_start is None) != (self.hook_scene_end is None):
            raise ValueError("hook scene requires both start and end")
        if self.hook_scene_start is None or self.hook_scene_end is None:
            if self.hook_text:
                raise ValueError("hook text must be empty when hook scene is not set")
            return self
        if self.hook_scene_end <= self.hook_scene_start:
            raise ValueError("hook scene end must be greater than start")
        return self


class TitleHookSuggestionResult(BaseModel):
    suggestions: list[TitleHookSuggestion] = Field(min_length=3, max_length=3)
    recommended_suggestion_id: str | None = Field(
        default=None,
        alias="recommendedSuggestionId",
    )
    youtube_description: str = Field(
        default="",
        max_length=2000,
        alias="youtubeDescription",
    )
    hashtags: list[str] = Field(default_factory=list, max_length=5)
    description_evidence_segment_ids: list[str] = Field(
        default_factory=list,
        max_length=64,
        alias="descriptionEvidenceSegmentIds",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def normalize_legacy_contract(self) -> "TitleHookSuggestionResult":
        suggestion_ids = [item.id for item in self.suggestions]
        if len(suggestion_ids) != len(set(suggestion_ids)):
            raise ValueError("suggestion IDs must be unique")
        intents: tuple[PostTitleIntent, ...] = ("factual", "engagement", "concise")
        for index, suggestion in enumerate(self.suggestions):
            if suggestion.intent is None:
                suggestion.intent = intents[index]
        if {item.intent for item in self.suggestions} != set(intents):
            raise ValueError("suggestion intents must contain factual, engagement, and concise")
        if self.recommended_suggestion_id is None:
            self.recommended_suggestion_id = self.suggestions[0].id
        if self.recommended_suggestion_id not in suggestion_ids:
            raise ValueError("recommended suggestion ID is unknown")
        if len(self.hashtags) != len(set(self.hashtags)):
            raise ValueError("hashtags must be unique")
        if len(self.description_evidence_segment_ids) != len(
            set(self.description_evidence_segment_ids)
        ):
            raise ValueError("description evidence segment IDs must be unique")
        for suggestion in self.suggestions:
            if len(suggestion.evidence_segment_ids) != len(
                set(suggestion.evidence_segment_ids)
            ):
                raise ValueError("suggestion evidence segment IDs must be unique")
        return self


class GeneratedTitleHookSuggestion(TitleHookSuggestion):
    intent: PostTitleIntent
    evidence_segment_ids: list[str] = Field(
        max_length=64,
        alias="evidenceSegmentIds",
    )


class GeneratedTitleHookSuggestionResult(BaseModel):
    suggestions: list[GeneratedTitleHookSuggestion] = Field(min_length=3, max_length=3)
    recommended_suggestion_id: str = Field(
        min_length=1,
        max_length=40,
        alias="recommendedSuggestionId",
    )
    youtube_description: str = Field(
        min_length=1,
        max_length=2000,
        alias="youtubeDescription",
    )
    hashtags: list[str] = Field(min_length=3, max_length=5)
    description_evidence_segment_ids: list[str] = Field(
        max_length=64,
        alias="descriptionEvidenceSegmentIds",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def validate_generated_contract(self) -> "GeneratedTitleHookSuggestionResult":
        compatible = TitleHookSuggestionResult.model_validate(
            self.model_dump(by_alias=True, mode="json")
        )
        if any(
            not value.startswith("#") or any(char.isspace() for char in value)
            for value in self.hashtags
        ):
            raise ValueError("hashtags must start with # and contain no whitespace")
        if not compatible.youtube_description:
            raise ValueError("youtube description must not be empty")
        return self

    def to_compatible(self) -> TitleHookSuggestionResult:
        return TitleHookSuggestionResult.model_validate(
            self.model_dump(by_alias=True, mode="json")
        )


TITLE_HOOK_GENERATION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "suggestions": {
            "type": "array",
            "minItems": 3,
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "minLength": 1, "maxLength": 40},
                    "intent": {
                        "type": "string",
                        "enum": ["factual", "engagement", "concise"],
                    },
                    "publicationTitle": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 100,
                    },
                    "overlayTitle": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 80,
                    },
                    "hookText": {"type": "string", "maxLength": 120},
                    "hookDurationSeconds": {
                        "type": "number",
                        "minimum": 1.5,
                        "maximum": 3.0,
                    },
                    "hookSceneStart": {
                        "anyOf": [
                            {"type": "number", "minimum": 0},
                            {"type": "null"},
                        ]
                    },
                    "hookSceneEnd": {
                        "anyOf": [
                            {"type": "number", "exclusiveMinimum": 0},
                            {"type": "null"},
                        ]
                    },
                    "thumbnailKicker": {"type": "string", "maxLength": 40},
                    "thumbnailLine1": {"type": "string", "maxLength": 60},
                    "thumbnailLine2": {"type": "string", "maxLength": 60},
                    "thumbnailFrameSeconds": {
                        "anyOf": [
                            {"type": "number", "minimum": 0},
                            {"type": "null"},
                        ]
                    },
                    "reason": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 300,
                    },
                    "evidenceSegmentIds": {
                        "type": "array",
                        "minItems": 0,
                        "maxItems": 64,
                        "items": {"type": "string", "minLength": 1, "maxLength": 128},
                    },
                },
                "required": [
                    "id",
                    "intent",
                    "publicationTitle",
                    "overlayTitle",
                    "hookText",
                    "hookDurationSeconds",
                    "hookSceneStart",
                    "hookSceneEnd",
                    "thumbnailKicker",
                    "thumbnailLine1",
                    "thumbnailLine2",
                    "thumbnailFrameSeconds",
                    "reason",
                    "evidenceSegmentIds",
                ],
                "additionalProperties": False,
            },
        },
        "recommendedSuggestionId": {
            "type": "string",
            "minLength": 1,
            "maxLength": 40,
        },
        "youtubeDescription": {
            "type": "string",
            "minLength": 1,
            "maxLength": 2000,
        },
        "hashtags": {
            "type": "array",
            "minItems": 3,
            "maxItems": 5,
            "items": {
                "type": "string",
                "minLength": 2,
                "maxLength": 40,
                "pattern": r"^#[^#\s]+$",
            },
        },
        "descriptionEvidenceSegmentIds": {
            "type": "array",
            "minItems": 0,
            "maxItems": 64,
            "items": {"type": "string", "minLength": 1, "maxLength": 128},
        },
    },
    "required": [
        "suggestions",
        "recommendedSuggestionId",
        "youtubeDescription",
        "hashtags",
        "descriptionEvidenceSegmentIds",
    ],
    "additionalProperties": False,
}


FrameCommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def extract_representative_frames(
    input_path: str | Path,
    *,
    clip_start: float,
    clip_end: float,
    output_dir: str | Path,
    ffmpeg_bin: str = "ffmpeg",
    runner: FrameCommandRunner = subprocess.run,
) -> list[Path]:
    duration = clip_end - clip_start
    if duration <= 0:
        raise ValueError("clip end must be greater than start")
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    frames: list[Path] = []
    for index, ratio in enumerate(REPRESENTATIVE_FRAME_RATIOS, start=1):
        timestamp = clip_start + min(max(duration * ratio, 0.0), max(duration - 0.05, 0.0))
        output_path = destination / f"frame_{index}.jpg"
        try:
            runner(
                [
                    ffmpeg_bin,
                    "-y",
                    "-ss",
                    f"{timestamp:.3f}",
                    "-i",
                    str(input_path),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=960:-2:force_original_aspect_ratio=decrease",
                    "-q:v",
                    "3",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except Exception:
            continue
        if output_path.is_file() and output_path.stat().st_size > 0:
            frames.append(output_path)
    return frames


def normalize_title_hook_suggestions(
    result: TitleHookSuggestionResult,
    *,
    clip_duration: float,
    clip_type: str = "short",
    suffix: str = NORMAL_CLIP_PUBLICATION_TITLE_SUFFIX,
) -> list[TitleHookSuggestion]:
    normalized: list[TitleHookSuggestion] = []
    for index, suggestion in enumerate(result.suggestions, start=1):
        thumbnail_update = _normalized_thumbnail_fields(
            suggestion,
            clip_duration=clip_duration,
            clip_type=clip_type,
        )
        if clip_type == "normal":
            suggestion = suggestion.model_copy(
                update={
                    "hook_text": "",
                    "hook_scene_start": None,
                    "hook_scene_end": None,
                }
            )
        if suggestion.hook_scene_start is None or suggestion.hook_scene_end is None:
            normalized.append(
                suggestion.model_copy(
                    update={
                        "id": f"suggestion_{index}",
                        "publication_title": ensure_publication_title_suffix(
                            suggestion.publication_title,
                            clip_type=clip_type,
                            suffix=suffix,
                        ),
                        "hook_duration_seconds": round(
                            min(3.0, max(1.5, suggestion.hook_duration_seconds)),
                            3,
                        ),
                        **thumbnail_update,
                    }
                )
            )
            continue
        if clip_duration < 1.5:
            raise ValueError("clip duration must be at least 1.5 seconds for a hook scene")
        requested_duration = suggestion.hook_scene_end - suggestion.hook_scene_start
        if requested_duration <= 0:
            requested_duration = suggestion.hook_duration_seconds
        duration = min(3.0, max(1.5, requested_duration), clip_duration)
        latest_start = max(0.0, clip_duration - duration)
        start = min(max(0.0, suggestion.hook_scene_start), latest_start)
        end = start + duration
        normalized.append(
            suggestion.model_copy(
                update={
                    "id": f"suggestion_{index}",
                    "publication_title": ensure_publication_title_suffix(
                        suggestion.publication_title,
                        clip_type=clip_type,
                        suffix=suffix,
                    ),
                    "hook_duration_seconds": round(duration, 3),
                    "hook_scene_start": round(start, 3),
                    "hook_scene_end": round(end, 3),
                    **thumbnail_update,
                }
            )
        )
    return normalized


def _normalized_thumbnail_fields(
    suggestion: TitleHookSuggestion,
    *,
    clip_duration: float,
    clip_type: str,
) -> dict[str, str | float | None]:
    if clip_type != "normal":
        return {
            "thumbnail_kicker": "",
            "thumbnail_line1": "",
            "thumbnail_line2": "",
            "thumbnail_frame_seconds": None,
        }

    fallback_line1, fallback_line2 = _fallback_thumbnail_lines(suggestion.overlay_title)
    frame_seconds = suggestion.thumbnail_frame_seconds
    if frame_seconds is None:
        if suggestion.hook_scene_start is not None and suggestion.hook_scene_end is not None:
            frame_seconds = (suggestion.hook_scene_start + suggestion.hook_scene_end) / 2
        else:
            frame_seconds = clip_duration * 0.38
    frame_seconds = min(max(0.0, frame_seconds), clip_duration)
    return {
        "thumbnail_kicker": suggestion.thumbnail_kicker or "今回の見どころ",
        "thumbnail_line1": suggestion.thumbnail_line1 or fallback_line1,
        "thumbnail_line2": suggestion.thumbnail_line2 or fallback_line2,
        "thumbnail_frame_seconds": round(frame_seconds, 3),
    }


def _fallback_thumbnail_lines(title: str) -> tuple[str, str]:
    explicit_lines = [line.strip() for line in title.splitlines() if line.strip()]
    if len(explicit_lines) >= 2:
        return explicit_lines[0][:60], " ".join(explicit_lines[1:])[:60]
    normalized = " ".join(title.split()).strip()
    if len(normalized) <= 18:
        return normalized[:60], ""
    midpoint = len(normalized) // 2
    return normalized[:midpoint].rstrip()[:60], normalized[midpoint:].lstrip()[:60]
