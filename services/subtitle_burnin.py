# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：黑底大字版面支援中日雙語（日文約 50% 置於下方）、上方文化譯註，以及用 OCR 下方字卡自動決定 Above 時段。
"""Render opaque-background Traditional Chinese subtitles into a video."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from services.preferences import load_preferences
from services.srt import parse_srt

_SRT_TIMECODE = re.compile(
    r"^\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*"
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*$"
)


@dataclass(frozen=True)
class SubtitleEvent:
    """One timed subtitle event used by the frame renderer."""

    start: float
    end: float
    text: str
    timecode: str = ""


BLACK_BOX_ASS_HEADER = """[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans CJK TC,60,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,3,10,0,8,120,120,135,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _timecode_seconds(timecode: str) -> tuple[float, float]:
    """Convert one SRT timecode line to start/end seconds."""
    match = _SRT_TIMECODE.match(timecode)
    if not match:
        raise ValueError(f"Invalid SRT timecode: {timecode!r}")
    sh, sm, ss, sms, eh, em, es, ems = match.groups()
    start = int(sh) * 3600 + int(sm) * 60 + int(ss) + int(sms) / 1000
    end = int(eh) * 3600 + int(em) * 60 + int(es) + int(ems) / 1000
    if end <= start:
        raise ValueError(f"Subtitle has non-positive duration: {timecode!r}")
    return start, end


def _load_events(subtitle_file: Path) -> list[SubtitleEvent]:
    """Read finalized SRT blocks as validated timed events."""
    blocks = parse_srt(subtitle_file.read_text(encoding="utf-8-sig"))
    if not blocks:
        raise ValueError(f"No subtitles found in {subtitle_file}")
    return [
        SubtitleEvent(
            *_timecode_seconds(block.timecode),
            block.text.strip(),
            block.timecode.strip(),
        )
        for block in blocks
        if block.text.strip()
    ]


def _ass_time(seconds: float) -> str:
    """Format seconds as ASS time with centisecond precision."""
    centiseconds = max(0, round(seconds * 100))
    hours, centiseconds = divmod(centiseconds, 360000)
    minutes, centiseconds = divmod(centiseconds, 6000)
    secs, centiseconds = divmod(centiseconds, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def _escape_ass_text(text: str) -> str:
    """Escape subtitle text before inserting it into an ASS dialogue."""
    return (
        text.replace("\\", "＼")
        .replace("{", "｛")
        .replace("}", "｝")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\N")
    )


def write_black_box_ass(subtitle_file: Path, ass_file: Path) -> Path:
    """Create a top-positioned opaque-black ASS subtitle file."""
    blocks = parse_srt(subtitle_file.read_text(encoding="utf-8-sig"))
    if not blocks:
        raise ValueError(f"No subtitles found in {subtitle_file}")
    dialogues: list[str] = []
    for block in blocks:
        start, end = _timecode_seconds(block.timecode)
        text = _escape_ass_text(block.text.strip())
        if not text:
            continue
        dialogues.append(
            f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Default,,0,0,0,,{text}"
        )
    content = BLACK_BOX_ASS_HEADER + "\n".join(dialogues) + "\n"
    if ass_file.exists():
        if ass_file.read_text(encoding="utf-8") == content:
            return ass_file
        raise FileExistsError(f"Refusing to replace existing ASS: {ass_file}")
    ass_file.parent.mkdir(parents=True, exist_ok=True)
    ass_file.write_text(content, encoding="utf-8")
    return ass_file


def write_dynamic_black_box_ass(
    subtitle_file: Path,
    ass_file: Path,
    above_ranges: Sequence[tuple[float, float]],
    *,
    font_size: int | None = None,
    above_margin_v: int | None = None,
    bottom_margin_v: int | None = None,
    ja_by_timecode: dict[str, str] | None = None,
    notes: Sequence[object] | None = None,
) -> Path:
    """Create a larger ASS subtitle track with per-event vertical placement.

    Events that overlap ``above_ranges`` are placed just above
    the programme's large lower-third captions. All other events remain at the
    normal bottom position. Both styles use an opaque black box and regular
    Traditional Chinese font weight.

    ``ja_by_timecode`` (bilingual) appends the Japanese source line inside the
    same event with ``{\\rJA}`` — a much smaller opaque-box line directly
    under the Chinese, so Bottom/Above placement still governs the pair.
    ``notes`` (``CulturalNote``) render top-centre in the ``Note`` style on
    layer 1; they never move with the Bottom/Above avoidance.
    """
    events = _load_events(subtitle_file)
    preferences = load_preferences("subtitle")
    font_size = font_size if font_size is not None else preferences["font_size"]
    above_margin_v = (
        above_margin_v if above_margin_v is not None else preferences["above_margin_v"]
    )
    bottom_margin_v = (
        bottom_margin_v
        if bottom_margin_v is not None
        else preferences["bottom_margin_v"]
    )
    font_name = preferences["font_name"]
    ja_size = max(20, round(font_size * float(preferences.get("ja_font_scale", 0.5))))
    note_size = max(24, round(font_size * float(preferences.get("note_font_scale", 0.45))))
    note_margin_v = int(preferences.get("note_margin_v", 24))
    if any(c in font_name for c in ",\r\n"):
        raise ValueError("Invalid ASS font name")
    if font_size < 1:
        raise ValueError("font_size must be positive")
    normalized_ranges = tuple(
        (float(start), float(end))
        for start, end in above_ranges
        if float(end) > float(start)
    )
    extra = []
    if ja_by_timecode is not None:
        extra.append(
            f"Style: JA,{font_name},{ja_size},&H00FFFFFF,&H000000FF,&H00000000,"
            f"&H00000000,0,0,0,0,100,100,0,0,3,{max(3, round(10 * ja_size / font_size))},"
            f"0,2,90,90,{bottom_margin_v},1"
        )
    if notes:
        extra.append(
            f"Style: Note,{font_name},{note_size},&H00A0F0FF,&H000000FF,&H00000000,"
            f"&H00000000,0,0,0,0,100,100,0,0,3,6,0,8,90,90,{note_margin_v},1"
        )
    extra_styles = "".join(line + "\n" for line in extra)
    header = f"""[Script Info]
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Bottom,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,3,10,0,2,90,90,{bottom_margin_v},1
Style: Above,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,3,10,0,2,90,90,{above_margin_v},1
{extra_styles}
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dialogues: list[str] = []
    for event in events:
        style = "Bottom"
        if any(
            start < event.end and end > event.start for start, end in normalized_ranges
        ):
            style = "Above"
        text = _escape_ass_text(event.text)
        ja_text = (ja_by_timecode or {}).get(event.timecode)
        margin_v = 0
        if ja_text:
            text += "\\N{\\rJA}" + _escape_ass_text(ja_text)
            # libass lays out with the margins of the style active at the end
            # of the event (JA after the reset); pin the event-level MarginV
            # so Above/Bottom placement still applies to the pair.
            margin_v = above_margin_v if style == "Above" else bottom_margin_v
        dialogues.append(
            f"Dialogue: 0,{_ass_time(event.start)},{_ass_time(event.end)},"
            f"{style},,0,0,{margin_v},,{text}"
        )
    for note in notes or []:
        dialogues.append(
            f"Dialogue: 1,{_ass_time(note.start)},{_ass_time(note.end)},"
            f"Note,,0,0,0,,{_escape_ass_text(note.display_text)}"
        )
    content = header + "\n".join(dialogues) + "\n"
    if ass_file.exists():
        if ass_file.read_text(encoding="utf-8") == content:
            return ass_file
        raise FileExistsError(f"Refusing to replace existing ASS: {ass_file}")
    ass_file.parent.mkdir(parents=True, exist_ok=True)
    ass_file.write_text(content, encoding="utf-8")
    return ass_file


def _font_path() -> Path:
    """Find a Traditional Chinese font available on this Mac."""
    candidates = (
        Path.home() / "Library/Fonts/NotoSansCJKtc-Medium.otf",
        Path("/System/Library/Fonts/STHeiti Medium.ttc"),
        Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("No Traditional Chinese subtitle font found")


def _probe_video(video_file: Path) -> tuple[int, int, str]:
    """Return video width, height, and frame rate from FFprobe."""
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,avg_frame_rate",
        "-of",
        "json",
        str(video_file),
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    streams = json.loads(result.stdout).get("streams", [])
    if not streams:
        raise ValueError(f"No video stream found in {video_file}")
    stream = streams[0]
    width = int(stream["width"])
    height = int(stream["height"])
    frame_rate = stream.get("avg_frame_rate") or "30/1"
    if frame_rate == "0/0":
        frame_rate = "30/1"
    return width, height, frame_rate


def _wrap_text(draw: object, text: str, font: object, max_width: int) -> str:
    """Wrap CJK text to a measured maximum width."""
    lines: list[str] = []
    for paragraph in text.replace("\r", "").split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for character in paragraph:
            candidate = current + character
            if current and draw.textlength(candidate, font=font) > max_width:
                lines.append(current)
                current = character
            else:
                current = candidate
        lines.append(current)
    return "\n".join(lines)


def _subtitle_layout(
    draw: object,
    text: str,
    font: object,
    width: int,
    height: int,
) -> tuple[str, int, int, int, int]:
    """Measure one subtitle once so it can be reused for every video frame."""
    max_width = width - 120
    wrapped = _wrap_text(draw, text, font, max_width)
    bbox = draw.multiline_textbbox(
        (0, 0),
        wrapped,
        font=font,
        spacing=6,
        align="center",
        stroke_width=1,
    )
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    box_width = min(width - 36, text_width + 56)
    box_height = text_height + 30
    center_x = width // 2
    center_y = max(108, int(height * 0.18))
    return wrapped, box_width, box_height, center_x, center_y


def _subtitle_frame(
    frame: object,
    text: str,
    font: object,
    layouts: dict[str, tuple[str, int, int, int, int]],
) -> object:
    """Draw a solid-black subtitle box directly onto one RGB frame."""
    from PIL import ImageDraw

    image = frame.copy()
    draw = ImageDraw.Draw(image)
    if text not in layouts:
        layouts[text] = _subtitle_layout(
            draw,
            text,
            font,
            image.width,
            image.height,
        )
    wrapped, box_width, box_height, center_x, center_y = layouts[text]
    left = center_x - box_width // 2
    top = center_y - box_height // 2
    right = left + box_width
    bottom = top + box_height
    draw.rectangle((left, top, right, bottom), fill=(0, 0, 0, 255))
    draw.multiline_text(
        (center_x, center_y),
        wrapped,
        font=font,
        fill=(255, 255, 255),
        stroke_width=0,
        spacing=6,
        align="center",
        anchor="mm",
    )
    return image


def burn_in_subtitles_with_black_box(
    video_file: Path,
    subtitle_file: Path,
    output_file: Path,
) -> Path:
    """Stream-render opaque black-box subtitles without replacing source media."""
    from PIL import ImageFont

    if output_file.exists():
        raise FileExistsError(f"Refusing to replace existing video: {output_file}")
    events = _load_events(subtitle_file)
    width, height, frame_rate = _probe_video(video_file)
    font_size = max(32, round(width * 44 / 1280))
    font = ImageFont.truetype(str(_font_path()), font_size)
    frame_bytes = width * height * 3

    decoder_command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-i",
        str(video_file),
        "-map",
        "0:v:0",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    encoder_command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-framerate",
        frame_rate,
        "-i",
        "pipe:0",
        "-i",
        str(video_file),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0?",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-shortest",
        "-movflags",
        "+faststart",
        "-y",
        str(output_file),
    ]

    output_file.parent.mkdir(parents=True, exist_ok=True)
    decoder = subprocess.Popen(
        decoder_command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    encoder = subprocess.Popen(
        encoder_command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    event_index = 0
    frame_index = 0
    layouts: dict[str, tuple[str, int, int, int, int]] = {}
    logger.info(
        f"Burning black-box subtitles into {video_file.name} -> {output_file.name}"
    )

    try:
        assert decoder.stdout is not None
        assert encoder.stdin is not None
        while True:
            raw = decoder.stdout.read(frame_bytes)
            if not raw:
                break
            if len(raw) != frame_bytes:
                raise RuntimeError("FFmpeg returned a partial raw video frame")
            from PIL import Image

            frame = Image.frombuffer("RGB", (width, height), raw, "raw", "RGB")
            timestamp = frame_index / _frame_rate_value(frame_rate)
            while event_index < len(events) and events[event_index].end <= timestamp:
                event_index += 1
            active_text = None
            if (
                event_index < len(events)
                and events[event_index].start <= timestamp < events[event_index].end
            ):
                active_text = events[event_index].text
            if active_text is None:
                encoder.stdin.write(raw)
            else:
                frame = _subtitle_frame(frame, active_text, font, layouts)
                encoder.stdin.write(frame.tobytes())
            frame_index += 1
            if frame_index % 900 == 0:
                logger.info(f"Rendered subtitle frames: {frame_index}")
        encoder.stdin.close()
        decoder_return = decoder.wait()
        encoder_return = encoder.wait()
        if decoder_return != 0 or encoder_return != 0:
            decoder_error = decoder.stderr.read().decode(errors="replace")
            encoder_error = encoder.stderr.read().decode(errors="replace")
            raise subprocess.CalledProcessError(
                encoder_return or decoder_return,
                encoder_command,
                stderr=(decoder_error + "\n" + encoder_error).strip(),
            )
    except Exception:
        if encoder.stdin is not None:
            encoder.stdin.close()
        decoder.kill()
        encoder.kill()
        decoder.wait()
        encoder.wait()
        raise

    logger.success(
        f"Embedded subtitle video ready: {output_file} ({frame_index} frames)"
    )
    return output_file


def _frame_rate_value(frame_rate: str) -> float:
    """Convert an FFprobe rational frame rate to a positive float."""
    numerator, denominator = frame_rate.split("/", 1)
    value = float(numerator) / float(denominator)
    return value if value > 0 else 30.0


def ocr_bottom_caption_ranges(clues_file: Path) -> list[tuple[float, float]]:
    """Lower-third telop spans detected by screen-text OCR (Above ranges)."""
    from services.ocr import load_clues

    return [
        (clue.start, clue.end)
        for clue in load_clues(clues_file)
        if clue.position == "bottom" and not clue.persistent
    ]


def render_project(
    project_dir: Path,
    ranges_file: Path | None = None,
    preview_second: float | None = None,
    *,
    bilingual: bool | None = None,
    with_notes: bool = True,
    ocr_ranges: bool = False,
) -> Path:
    """Render the saved profile through libass, using optional caption ranges.

    ``bilingual`` defaults to ``SUBTITLE_LAYOUT``; cultural notes are included
    when ``.annotations/annotations.json`` exists (disable with
    ``with_notes=False``); ``ocr_ranges`` adds lower-third telop spans from
    ``.ocr/ocr_clues.json`` to the Above ranges.
    """
    from uuid import uuid4

    from project import (
        ANNOTATIONS_CACHE_DIR_NAME,
        ANNOTATIONS_FILE_NAME,
        OCR_CACHE_DIR_NAME,
        OCR_CLUES_FILE_NAME,
        SRT_FILE_NAME,
    )
    from services.finalize.finalize import load_japanese_by_timecode
    from services.finalize.notes import load_notes
    from services.media import MediaProcessor
    from settings import settings

    project_dir = project_dir.expanduser().resolve()
    video = project_dir / "video.mp4"
    srt = project_dir / "video.cht.finalized.srt"
    ranges = json.loads(ranges_file.read_text("utf-8")) if ranges_file else []
    if isinstance(ranges, dict):
        ranges = ranges["ranges"]
    ranges = [
        (item["start"], item["end"]) if isinstance(item, dict) else tuple(item[:2])
        for item in ranges
    ]
    if ocr_ranges:
        ranges += ocr_bottom_caption_ranges(
            project_dir / OCR_CACHE_DIR_NAME / OCR_CLUES_FILE_NAME
        )
    if bilingual is None:
        bilingual = settings.subtitle_layout == "bilingual"
    ja_by_timecode = (
        load_japanese_by_timecode(project_dir / SRT_FILE_NAME) if bilingual else None
    )
    notes = (
        load_notes(project_dir / ANNOTATIONS_CACHE_DIR_NAME / ANNOTATIONS_FILE_NAME)
        if with_notes
        else []
    )
    # A safe basename avoids FFmpeg interpreting '=', ':', or quotes in paths.
    run_dir = project_dir / ".burnin" / uuid4().hex
    run_dir.mkdir(parents=True)
    ass = write_dynamic_black_box_ass(
        srt,
        run_dir / "subtitles.ass",
        ranges,
        ja_by_timecode=ja_by_timecode,
        notes=notes,
    )
    output = run_dir / (
        "preview.png" if preview_second is not None else "video.cht.blackbox.mp4"
    )
    command = [
        "ffmpeg",
        "-nostdin",
        "-n",
        "-v",
        "error",
        "-i",
        str(video),
        "-vf",
        "subtitles=filename=subtitles.ass",
    ]
    if preview_second is not None:
        command += ["-ss", str(preview_second), "-frames:v", "1"]
    else:
        command += [
            "-map",
            "0:v:0",
            "-map",
            "0:a:0?",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
        ]
    subprocess.run(command + [str(output)], cwd=ass.parent, check=True)
    if (
        preview_second is None
        and abs(
            MediaProcessor.get_media_duration(video)
            - MediaProcessor.get_media_duration(output)
        )
        > 2
    ):
        raise ValueError("輸出影片長度不符，請檢查；來源影片已保留")
    return output


def main() -> None:
    """Expose profile-based burn-in and screenshot previews as a local CLI."""
    import argparse

    parser = argparse.ArgumentParser(description="套用黑底大字字幕；原始影片保持不變")
    parser.add_argument("project_dir", type=Path)
    parser.add_argument(
        "--ranges", type=Path, help="日文字卡時段 JSON：[[開始秒, 結束秒], ...]"
    )
    parser.add_argument("--preview", type=float, help="只產生指定秒數的截圖")
    layout = parser.add_mutually_exclusive_group()
    layout.add_argument("--bilingual", dest="bilingual", action="store_true", default=None, help="中日雙語（日文小字在中文下方）")
    layout.add_argument("--mono", dest="bilingual", action="store_false", help="只有繁中")
    parser.add_argument("--no-notes", action="store_true", help="不要畫面上方的文化譯註")
    parser.add_argument("--ocr-ranges", action="store_true", help="用畫面 OCR 偵測到的下方字卡自動抬高字幕")
    args = parser.parse_args()
    print(
        render_project(
            args.project_dir,
            args.ranges,
            args.preview,
            bilingual=args.bilingual,
            with_notes=not args.no_notes,
            ocr_ranges=args.ocr_ranges,
        )
    )


if __name__ == "__main__":
    main()
