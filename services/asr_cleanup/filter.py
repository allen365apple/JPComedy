# 最後更新：2026-12-06 20:40（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增 ASR 幻覺過濾函式：依資料表移除／收斂來源字幕並記錄被過濾片段。
"""Apply the cleanup table in ``rules.py`` to a source (Japanese) SRT.

Runs once, right after the ASR→SRT conversion, i.e. before the pre-pass
computes chunk boundaries — so chunking stays deterministic for the rest of
the project. Every removal/rewrite is logged to ``.asr/filtered_segments.json``
(and surfaces in the QA report); the raw ASR JSON is never modified.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from loguru import logger

from services.srt import SrtBlock, parse_srt, serialize_srt

from .rules import (
    DROP_RULES,
    REPEAT_KEEP,
    REPEAT_MIN_RUN,
    WHISPER,
    WHISPER_CONSECUTIVE_DUPLICATES,
)

_SPEAKER_DASH = re.compile(r"^\s*[-‐-―−－]\s*", re.M)


@dataclass
class CleanupResult:
    blocks: list[SrtBlock]
    removed: list[dict] = field(default_factory=list)
    rewritten: list[dict] = field(default_factory=list)


def normalize_for_match(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _SPEAKER_DASH.sub("", text)
    return re.sub(r"\s+", "", text)


def collapse_repeats(text: str) -> str:
    """Collapse runaway 1–4 character repetitions to REPEAT_KEEP copies + …"""
    # Smallest unit first so "ああああ…" collapses as あ, not as ああ.
    for unit_len in sorted(REPEAT_MIN_RUN):
        min_run = REPEAT_MIN_RUN[unit_len]
        pattern = re.compile(rf"((?:(?!\s).){{{unit_len}}})\1{{{min_run - 1},}}")
        text = pattern.sub(lambda m: m.group(1) * REPEAT_KEEP + "…", text)
    return re.sub(r"…{2,}", "…", text)


def matching_drop_rule(text: str, engine: str) -> str | None:
    normalized = normalize_for_match(text)
    if not normalized:
        return "empty"
    for rule in DROP_RULES:
        if engine in rule.engines and rule.pattern.fullmatch(normalized):
            return rule.name
    return None


def clean_source_blocks(blocks: list[SrtBlock], engine: str) -> CleanupResult:
    result = CleanupResult(blocks=[])
    previous_text: str | None = None
    duplicate_run = 0
    for block in blocks:
        rule = matching_drop_rule(block.text, engine)
        if rule is not None:
            result.removed.append({"timecode": block.timecode, "text": block.text, "rule": rule})
            continue
        new_text = "\n".join(collapse_repeats(line) for line in block.text.split("\n"))
        if new_text != block.text:
            result.rewritten.append({
                "timecode": block.timecode, "text": block.text,
                "new_text": new_text, "rule": "runaway_repeat",
            })
        key = normalize_for_match(new_text)
        duplicate_run = duplicate_run + 1 if key == previous_text else 1
        previous_text = key
        if engine == WHISPER and duplicate_run >= WHISPER_CONSECUTIVE_DUPLICATES:
            result.removed.append({"timecode": block.timecode, "text": block.text, "rule": "whisper_repeat_loop"})
            continue
        result.blocks.append(block.model_copy(update={"text": new_text}))
    result.blocks = [
        SrtBlock(index=i, timecode=b.timecode, text=b.text)
        for i, b in enumerate(result.blocks, start=1)
    ]
    return result


def apply_asr_cleanup(srt_path: Path, log_path: Path, engine: str) -> CleanupResult:
    """Clean ``srt_path`` in place and write the removal log."""
    blocks = parse_srt(srt_path.read_text(encoding="utf-8"))
    result = clean_source_blocks(blocks, engine)
    if not result.blocks:
        logger.warning("ASR cleanup would remove every block; keeping the original SRT")
        return CleanupResult(blocks=blocks)
    if result.removed or result.rewritten:
        srt_path.write_text(serialize_srt(result.blocks), encoding="utf-8")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        json.dumps(
            {"engine": engine, "removed": result.removed, "rewritten": result.rewritten},
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )
    logger.info(
        f"ASR cleanup ({engine}): removed {len(result.removed)}, "
        f"rewrote {len(result.rewritten)} of {len(blocks)} blocks"
    )
    return result
