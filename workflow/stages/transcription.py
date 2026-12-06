# 最後更新：2026-12-06 20:55（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：ASR 可選本機 mlx-whisper 備援；轉 SRT 後套用 ASR 幻覺／重複字過濾表。
"""ASR and source-SRT workflow stages."""

import json

from loguru import logger

from project import Project
from settings import settings
from services.elevenlabs import ElevenLabsASR, convert_file


def run_asr(project: Project) -> None:
    if settings.asr_backend == "mlx-whisper":
        from services.whisper import transcribe_with_mlx_whisper

        transcribe_with_mlx_whisper(
            project.audio_path, project.asr_path, settings.whisper_model
        )
        return
    asr = ElevenLabsASR()
    transcription_result = asr.transcribe_to_file(
        project.audio_path, project.asr_path
    )
    if transcription_result.total_cost > 0:
        project.add_cost("elevenlabs", transcription_result.total_cost)
    logger.info(
        f"Stage ASR cost: ${transcription_result.total_cost:.4f} "
        f"for {transcription_result.audio_duration_secs:.2f}s"
    )


def _read_whisper_payload(project: Project) -> dict | None:
    from services.whisper import is_whisper_payload

    try:
        payload = json.loads(project.asr_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if is_whisper_payload(payload) else None


def convert_asr_to_srt(project: Project) -> None:
    whisper_payload = _read_whisper_payload(project)
    if whisper_payload is not None:
        from services.whisper import whisper_payload_to_srt

        project.srt_path.write_text(
            whisper_payload_to_srt(whisper_payload), encoding="utf-8"
        )
        engine = "whisper"
    else:
        convert_file(project.asr_path, project.srt_path)
        engine = "elevenlabs"
    if settings.enable_asr_hallucination_filter:
        from services.asr_cleanup import apply_asr_cleanup

        apply_asr_cleanup(project.srt_path, project.asr_filter_log_path, engine)
