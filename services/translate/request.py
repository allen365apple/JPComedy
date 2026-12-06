# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：TranslationRequest 新增 screen_text_clues_path（畫面字卡 OCR 線索）。
"""Inputs required to run the translation pipeline."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel


class TranslationRequest(BaseModel):
    """Inputs required to run the translation pipeline (pre-pass + chunks)."""

    video_description: str | None
    srt_path: Path
    video_path: Path
    audio_path: Path
    output_path: Path
    pre_pass_path: Path
    pre_pass_cache_dir: Path
    chunks_cache_dir: Path
    source_metadata_context: str | None = None
    parent_pre_pass_context: str | None = None
    official_subtitle_path: Path | None = None
    screen_text_clues_path: Path | None = None
