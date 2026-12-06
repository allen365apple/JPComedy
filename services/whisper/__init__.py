# 最後更新：2026-12-06 20:50（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增選用的本機 mlx-whisper ASR 備援（未安裝時給清楚錯誤訊息）。
"""Optional local Whisper ASR on Apple Silicon (``mlx-whisper``).

Not a project dependency: install it yourself with ``uv pip install
mlx-whisper`` (Apple Silicon macOS only). Quality is usually below
ElevenLabs Scribe — use it as an offline / no-cost fallback.

The raw result is written to the project's ``.asr/asr.json`` with an
``"engine": "mlx-whisper"`` marker so the SRT stage knows to use the manzai
pause segmenter instead of the ElevenLabs builder.
"""

from __future__ import annotations

import json
from pathlib import Path

from loguru import logger

from services.asr_cleanup import TimedWord, segment_words, segments_to_blocks
from services.srt import serialize_srt

ENGINE_MARKER = "mlx-whisper"
INSTALL_HINT = (
    "本機 Whisper 備援需要另外安裝 mlx-whisper（只支援 Apple 晶片 Mac）："
    "在專案資料夾執行 `uv pip install mlx-whisper`，或把 ASR_BACKEND 改回 elevenlabs。"
)


class WhisperUnavailableError(RuntimeError):
    """mlx-whisper is not installed / not usable on this machine."""


def _import_mlx_whisper():
    try:
        import mlx_whisper  # type: ignore[import-not-found]
    except ImportError as e:
        raise WhisperUnavailableError(INSTALL_HINT) from e
    return mlx_whisper


def transcribe_with_mlx_whisper(audio_path: Path, output_path: Path, model: str) -> None:
    """Transcribe Japanese audio with word timestamps; write the marker JSON."""
    mlx_whisper = _import_mlx_whisper()
    logger.info(f"Running local mlx-whisper ASR ({model}); quality may trail ElevenLabs Scribe")
    result = mlx_whisper.transcribe(
        str(audio_path),
        path_or_hf_repo=model,
        language="ja",
        word_timestamps=True,
        # Applause/laughter sections otherwise send Whisper into repeat loops.
        condition_on_previous_text=False,
        compression_ratio_threshold=2.2,
        no_speech_threshold=0.6,
    )
    payload = {
        "engine": ENGINE_MARKER,
        "model": model,
        "segments": [
            {
                "start": seg.get("start"),
                "end": seg.get("end"),
                "text": seg.get("text", ""),
                "words": [
                    {"word": w.get("word", ""), "start": w.get("start"), "end": w.get("end")}
                    for w in seg.get("words") or []
                ],
            }
            for seg in result.get("segments", [])
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")


def is_whisper_payload(payload: object) -> bool:
    return isinstance(payload, dict) and payload.get("engine") == ENGINE_MARKER


def whisper_payload_to_srt(payload: dict) -> str:
    words: list[TimedWord] = []
    for seg in payload.get("segments", []):
        seg_words = seg.get("words") or []
        if seg_words:
            words.extend(
                TimedWord(str(w.get("word", "")), float(w.get("start") or seg["start"]),
                          float(w.get("end") or seg["end"]))
                for w in seg_words
            )
        elif str(seg.get("text", "")).strip():
            words.append(TimedWord(str(seg["text"]), float(seg["start"]), float(seg["end"])))
    return serialize_srt(segments_to_blocks(segment_words(words)))
