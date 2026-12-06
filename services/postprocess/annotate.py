# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增文化哏譯註階段：模型挑出台灣觀眾不一定懂的哏、寫短註，程式決定顯示時段並快取。
"""Agent-written cultural notes (譯註) for Taiwanese viewers.

One schema-validated call over the whole episode (``agent_postprocess_model``)
returns ``{index, term, note, end_index}`` items anchored to the final Chinese
SRT. Python — not the model — maps indices to timecodes and computes display
windows (``services.finalize.notes.schedule_notes``), then persists
``.annotations/annotations.json``. Like every stage artifact it never
self-invalidates: an existing file skips the call (delete ``.annotations/`` to
re-run). The model's glossary suggestions are stored alongside and surface as
local glossary candidates after finalize.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from loguru import logger
from pydantic import BaseModel, Field

from settings import settings
from services.finalize.notes import CulturalNote, save_notes, schedule_notes
from services.inference import Backend, is_agent_backend, run_inference
from services.srt import SrtBlock, parse_srt

_PROMPT = re.sub(
    r"\A\s*<!--.*?-->\s*",
    "",
    (Path(__file__).parent / "prompts" / "annotate.md").read_text(encoding="utf-8"),
    flags=re.S,
)


class AnnotationItem(BaseModel):
    index: int = Field(description="Block index from the table where the reference is spoken")
    term: str = Field(description="Japanese word/name being explained")
    note: str = Field(description="Traditional Chinese note, 25 characters or fewer")
    end_index: int | None = Field(default=None, description="Optional last block the note should cover")


class GlossaryTermSuggestion(BaseModel):
    jp: str
    zh: str
    kind: str = Field(description="talent | proper_noun | term")
    note: str = ""


class AnnotationResult(BaseModel):
    annotations: list[AnnotationItem]
    glossary_terms: list[GlossaryTermSuggestion] = Field(default_factory=list)


def _compact(text: str) -> str:
    return " / ".join(line.strip() for line in text.splitlines() if line.strip())


def build_annotation_message(
    zh_blocks: list[SrtBlock],
    ja_by_timecode: dict[str, str],
    pre_pass: dict | None,
    screen_text_digest: str = "",
) -> str:
    briefing = {
        "summary": (pre_pass or {}).get("summary", ""),
        "characters": [
            {"name_jp": c.get("name_jp"), "name_zh": c.get("name_zh")}
            for c in (pre_pass or {}).get("characters", [])
            if isinstance(c, dict)
        ],
    }
    rows = [
        f"{b.index} | {_compact(ja_by_timecode.get(b.timecode.strip(), ''))} | {_compact(b.text)}"
        for b in zh_blocks
    ]
    parts = [
        "【Pre-pass 簡報】",
        json.dumps(briefing, ensure_ascii=False, indent=2),
    ]
    if screen_text_digest:
        parts += ["", "【畫面字卡 OCR 線索（可能有錯字）】", screen_text_digest]
    parts += ["", "【字幕表：index | 日文原文 | 繁中字幕】", *rows]
    return "\n".join(parts)


def notes_from_result(
    result: AnnotationResult, zh_blocks: list[SrtBlock]
) -> list[CulturalNote]:
    by_index = {b.index: b for b in zh_blocks}
    notes = []
    for item in result.annotations:
        anchor = by_index.get(item.index)
        end_block = by_index.get(item.end_index) if item.end_index else None
        notes.append(
            CulturalNote(
                timecode=anchor.timecode.strip() if anchor else f"<missing index {item.index}>",
                note=item.note,
                term=item.term,
                end_timecode=end_block.timecode.strip() if end_block else "",
            )
        )
    return notes


def annotate_subtitles(
    *,
    zh_srt_path: Path,
    ja_by_timecode: dict[str, str],
    pre_pass_path: Path,
    output_path: Path,
    screen_text_digest: str = "",
) -> float:
    """Run the annotation agent once and persist scheduled notes. Returns cost."""
    if output_path.exists():
        logger.info(f"Annotations already exist, skipping agent call: {output_path}")
        return 0.0
    zh_blocks = parse_srt(zh_srt_path.read_text(encoding="utf-8-sig"))
    pre_pass = None
    if pre_pass_path.exists():
        try:
            pre_pass = json.loads(pre_pass_path.read_text(encoding="utf-8"))
        except ValueError:
            pre_pass = None
    spec = settings.agent_postprocess_model
    backend = Backend(spec.backend)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info(f"Invoking {backend.value} for cultural annotations ({len(zh_blocks)} blocks)")
    io_result = run_inference(
        backend=backend,
        system_prompt=_PROMPT,
        prompt=build_annotation_message(
            zh_blocks, ja_by_timecode, pre_pass, screen_text_digest
        ),
        schema=AnnotationResult,
        cwd=output_path.parent,
        model=spec.model,
        reasoning_effort=spec.reasoning_effort,
        web_search=is_agent_backend(backend),
    )
    result = AnnotationResult.model_validate_json(io_result.text)
    kept, dropped = schedule_notes(notes_from_result(result, zh_blocks), zh_blocks)
    save_notes(
        output_path,
        kept,
        dropped,
        glossary_terms=[t.model_dump() for t in result.glossary_terms],
    )
    logger.success(
        f"Cultural annotations: {len(kept)} kept, {len(dropped)} dropped "
        f"(${io_result.cost:.4f})"
    )
    return io_result.cost
