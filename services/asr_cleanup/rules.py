# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增可維護的 ASR 幻覺／錯字過濾資料表與漫才停頓切句參數表。
"""Maintained data tables for source-SRT cleanup and manzai segmentation.

Edit THIS file to add a rule; the functions in ``filter.py`` / ``manzai.py``
stay generic. Every rule names the ASR engines it applies to — Whisper's
silence/music hallucinations (e.g. 「ご視聴ありがとうございました」) are real
speech when ElevenLabs Scribe hears them at the end of a YouTube video, so
those rules are Whisper-only. Rules match the WHOLE block text after
normalization (NFKC, whitespace and speaker dashes removed); a block is never
dropped for merely containing a phrase.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

WHISPER = "whisper"
ELEVENLABS = "elevenlabs"
ALL_ENGINES = frozenset({WHISPER, ELEVENLABS})


@dataclass(frozen=True)
class DropRule:
    """Drop a block whose whole normalized text matches ``pattern``."""

    name: str
    pattern: re.Pattern[str]
    engines: frozenset[str]
    description: str


DROP_RULES: tuple[DropRule, ...] = (
    DropRule(
        "whisper_outro_thanks",
        re.compile(r"(ご視聴|ご清聴)(いただき|頂き)?(まして)?(本当に|誠に)?ありがとうございました[。.!！]*"),
        frozenset({WHISPER}),
        "Whisper 在片尾靜音／音樂常幻聽出的『感謝收看』",
    ),
    DropRule(
        "whisper_subscribe",
        re.compile(r"(チャンネル登録|高評価)(と|や|、)?(チャンネル登録|高評価|コメント)?(を)?(よろしく)?お願いします[。.!！]*"),
        frozenset({WHISPER}),
        "Whisper 訓練資料中 YouTuber 片尾的訂閱請求",
    ),
    DropRule(
        "whisper_subtitle_credit",
        re.compile(r"(字幕|翻訳|文字起こし)(は|:|：)?.{0,20}(が)?(担当|作成|制作|提供)(しました|しています)?[。.]*"),
        frozenset({WHISPER}),
        "Whisper 幻覺出的字幕製作者署名",
    ),
    DropRule(
        "symbol_only",
        re.compile(r"[♪♫♬〜～~・…\.。、,，!！?？\-ー()（）\[\]［］【】]+"),
        ALL_ENGINES,
        "只有音符／符號、沒有任何文字",
    ),
    DropRule(
        "bracketed_sound_only",
        re.compile(r"[(（\[［【]?(拍手|笑い|笑|歓声|音楽|BGM|SE|効果音|無音)[)）\]］】]?"),
        ALL_ENGINES,
        "只有 (拍手)(笑) 之類的聲音描述",
    ),
)

# Runaway repetition (Whisper decoding loops, ElevenLabs on long screams):
# a 1–4 character unit repeated at least this many times in a row is collapsed
# to KEEP copies followed by "…". Short natural repeats (ははは) are untouched.
REPEAT_MIN_RUN = {1: 8, 2: 5, 3: 4, 4: 4}
REPEAT_KEEP = 3
# The same block text repeated in this many consecutive blocks is a Whisper
# loop: keep the first occurrence only.
WHISPER_CONSECUTIVE_DUPLICATES = 3


@dataclass(frozen=True)
class ManzaiSegmentRules:
    """Pause-aware segmentation for word-timestamped ASR (Whisper path).

    Manzai timing lives in the 間 (pause): the tsukkomi must not appear on
    screen while the boke is still being delivered. So a block always starts
    at its own first word (never earlier), splits at any pause of at least
    ``pause_split_seconds``, and a tsukkomi cue after even a short gap starts
    a new block. Hold-time padding never reaches into the next block.
    """

    pause_split_seconds: float = 0.38
    cue_split_gap_seconds: float = 0.15
    max_chars: int = 22
    max_duration_seconds: float = 4.5
    min_chars_before_punct_split: int = 5
    tail_pad_seconds: float = 0.16
    min_display_seconds: float = 0.65
    gap_before_next_seconds: float = 0.04
    sentence_end: str = "。！？!?"
    tsukkomi_cues: tuple[str, ...] = (
        "なんでやねん", "なんでだよ", "なんでやん", "ちゃうやろ", "ちゃうちゃう",
        "違うだろ", "違うやろ", "いやいや", "おいおい", "アホか", "やめろ",
        "もうええわ", "いいかげんにしろ", "どういうことやねん",
    )


MANZAI_RULES = ManzaiSegmentRules()
