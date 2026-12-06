# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增漫才停頓防破梗切句：在「間」與吐槽詞處切開，字幕不早於自己第一個字出現。
"""Pause-aware ("間") segmentation of word-timestamped ASR into SRT blocks.

Used by the optional Whisper backend. (The ElevenLabs path keeps its own
maintainer-tuned builder in ``services/elevenlabs/srt_builder.py``, which
already splits on silences > 0.7 s and only merges speaker turns separated
by ≤ 0.05 s.)
"""

from __future__ import annotations

from dataclasses import dataclass

from services.srt import SrtBlock, format_timecode

from .rules import MANZAI_RULES, ManzaiSegmentRules


@dataclass
class TimedWord:
    text: str
    start: float
    end: float


@dataclass
class Segment:
    text: str
    start: float
    end: float


def _starts_with_cue(text: str, rules: ManzaiSegmentRules) -> bool:
    stripped = text.lstrip("、。 　")
    return any(stripped.startswith(cue) for cue in rules.tsukkomi_cues)


def segment_words(
    words: list[TimedWord], rules: ManzaiSegmentRules = MANZAI_RULES
) -> list[Segment]:
    """Group words into display segments; see ``ManzaiSegmentRules``."""
    words = [w for w in words if w.text.strip()]
    segments: list[Segment] = []
    buffer: list[TimedWord] = []

    def flush() -> None:
        if buffer:
            text = "".join(w.text for w in buffer).strip()
            if text:
                segments.append(Segment(text, buffer[0].start, buffer[-1].end))
            buffer.clear()

    for index, word in enumerate(words):
        if buffer:
            text = "".join(w.text for w in buffer)
            gap = word.start - buffer[-1].end
            # Look ahead so a multi-token cue (な/んで/やねん) is detected.
            upcoming = "".join(w.text for w in words[index:index + 4])
            if (
                gap >= rules.pause_split_seconds
                or (gap >= rules.cue_split_gap_seconds and _starts_with_cue(upcoming, rules))
                or len(text) >= rules.max_chars
                or word.end - buffer[0].start >= rules.max_duration_seconds
                or (
                    text.rstrip().endswith(tuple(rules.sentence_end))
                    and len(text) >= rules.min_chars_before_punct_split
                )
            ):
                flush()
        buffer.append(word)
    flush()

    for i, segment in enumerate(segments):
        desired = max(segment.end + rules.tail_pad_seconds, segment.start + rules.min_display_seconds)
        if i + 1 < len(segments):
            limit = max(segment.end, segments[i + 1].start - rules.gap_before_next_seconds)
            desired = min(desired, limit)
        segment.end = round(desired, 3)
        segment.start = round(segment.start, 3)
    return segments


def segments_to_blocks(segments: list[Segment]) -> list[SrtBlock]:
    return [
        SrtBlock(
            index=i,
            timecode=f"{format_timecode(s.start)} --> {format_timecode(s.end)}",
            text=s.text,
        )
        for i, s in enumerate(segments, start=1)
    ]
