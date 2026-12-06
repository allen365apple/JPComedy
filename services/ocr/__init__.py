# 最後更新：2026-12-06 17:55（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增畫面字卡 OCR 套件的公開介面。
"""On-screen telop / nameplate OCR used as translation clues."""

from .clues import (
    ScreenTextClue,
    build_clues,
    ensure_screen_text_clues,
    format_clues_for_chunk,
    format_clues_for_pre_pass,
    load_clues,
    slice_clues,
)
from .engines import OcrLine, OcrUnavailableError, select_engine

__all__ = [
    "OcrLine",
    "OcrUnavailableError",
    "ScreenTextClue",
    "build_clues",
    "ensure_screen_text_clues",
    "format_clues_for_chunk",
    "format_clues_for_pre_pass",
    "load_clues",
    "select_engine",
    "slice_clues",
]
