# 最後更新：2026-12-06 17:55（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增畫面字卡 OCR 線索：抽幀、過濾、去重合併、快取，以及給 pre-pass／chunk 的提示格式。
"""Turn on-screen text (telops, nameplates, めくり) into translation clues.

Pipeline (all local, zero API cost, best-effort — never fails a stage):

1. **Sample** one frame every ``interval`` seconds in a single ffmpeg pass
   (720p JPEG into a temp dir; widened so at most ``max_frames`` frames).
2. **Recognize** with the selected engine. Per-frame results are cached in
   ``.ocr/frames.json`` so a crash after OCR never re-runs it.
3. **Filter** low-confidence, tiny (corner logo / clock), too-short and
   symbol/number-only lines.
4. **Merge** the same text across consecutive frames into one timed clue
   (tolerating one missed frame and OCR jitter via a similarity ratio), so a
   nameplate that stays up for a whole act becomes ONE clue with a time span.
   Texts visible in a large share of frames are flagged ``persistent`` (a
   manzai nameplate in a short clip, a programme logo) instead of dropped.
5. **Persist** ``.ocr/ocr_clues.json``. Like every cache here it never
   self-invalidates — delete ``.ocr/`` to re-run.

Consumers: the pre-pass gets a ranked whole-film digest; each chunk gets the
clues overlapping its time range. OCR text is evidence for spelling names and
terms only — the ASR SRT stays the sole block/timecode scaffold, and the
presence of clues does not touch pre-pass/chunk cache keys.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unicodedata
from dataclasses import asdict, dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

from loguru import logger

from .engines import OcrEngine, OcrLine, OcrUnavailableError, select_engine

CLUES_SCHEMA_VERSION = 1
FRAMES_FILE_NAME = "frames.json"

# --- Filtering thresholds (data, not settings: tuned against real telops) ---
MIN_CONFIDENCE = 0.45
MIN_LINE_HEIGHT = 0.028      # fraction of frame height; drops corner logos/clocks
MIN_MEANINGFUL_CHARS = 2
MAX_CLUE_CHARS = 60
SIMILARITY_MERGE_RATIO = 0.8
MAX_MISSED_FRAMES = 1        # a track survives one frame of OCR flicker
PERSISTENT_FRAME_SHARE = 0.35
PERSISTENT_MIN_FRAMES = 10
# Prompt budgets.
PRE_PASS_MAX_CLUES = 160
CHUNK_MAX_CLUES = 40
CHUNK_PADDING_SECONDS = 2.0

_ONLY_SYMBOLS_OR_DIGITS = re.compile(r"^[\d\W_ー〜~・:：/／\-−.,，。、]+$")
_CLOCK_LIKE = re.compile(r"^\d{1,2}[:：]\d{2}([:：]\d{2})?$")
_CJK = r"぀-ヿ㐀-鿿豈-﫿ｦ-ﾟ"
_SPACE_BETWEEN_CJK = re.compile(rf"(?<=[{_CJK}])\s+(?=[{_CJK}])")
_HAS_CJK = re.compile(rf"[{_CJK}]")


@dataclass
class ScreenTextClue:
    """One on-screen text, merged across the frames where it was visible."""

    text: str
    start: float
    end: float
    position: str  # top | middle | bottom
    confidence: float
    hits: int
    persistent: bool = False
    variants: list[str] = field(default_factory=list)


def normalize_text(text: str) -> str:
    """NFKC, collapse whitespace, and drop OCR spaces between CJK characters."""
    text = unicodedata.normalize("NFKC", text).strip()
    text = re.sub(r"\s+", " ", text)
    return _SPACE_BETWEEN_CJK.sub("", text)


def _match_key(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", text).casefold()


def is_meaningful(line: OcrLine) -> bool:
    """Keep only lines that can plausibly help spell a name or term."""
    text = normalize_text(line.text)
    if line.confidence < MIN_CONFIDENCE or line.height < MIN_LINE_HEIGHT:
        return False
    if len(_match_key(text)) < MIN_MEANINGFUL_CHARS:
        return False
    if _ONLY_SYMBOLS_OR_DIGITS.match(text) or _CLOCK_LIKE.match(text):
        return False
    # Short Latin-only strings are usually logos / watermarks ("TV", "LIVE").
    if not _HAS_CJK.search(text) and len(_match_key(text)) < 4:
        return False
    return True


def _position(top: float, height: float) -> str:
    center = top + height / 2
    if center < 0.3:
        return "top"
    if center > 0.68:
        return "bottom"
    return "middle"


@dataclass
class _Track:
    key: str
    texts: dict[str, float]
    first_frame: int
    last_frame: int
    centers: list[float]
    heights: list[float]
    confidence: float
    hits: int

    def best_text(self) -> str:
        return max(self.texts.items(), key=lambda kv: (kv[1], len(kv[0])))[0]


def build_clues(
    frames: list[tuple[float, list[OcrLine]]], interval: float
) -> list[ScreenTextClue]:
    """Filter and merge per-frame OCR lines into timed, deduplicated clues.

    ``frames`` is ``[(timestamp_seconds, lines), ...]`` in time order.
    """
    open_tracks: list[_Track] = []
    closed: list[_Track] = []
    key_frame_counts: dict[str, set[int]] = {}

    for frame_no, (_t, lines) in enumerate(frames):
        seen_in_frame: set[int] = set()
        for line in lines:
            if not is_meaningful(line):
                continue
            text = normalize_text(line.text)[:MAX_CLUE_CHARS]
            key = _match_key(text)
            key_frame_counts.setdefault(key, set()).add(frame_no)
            track = _find_track(open_tracks, key, seen_in_frame)
            if track is None:
                track = _Track(
                    key=key, texts={}, first_frame=frame_no,
                    last_frame=frame_no, centers=[], heights=[],
                    confidence=0.0, hits=0,
                )
                open_tracks.append(track)
            seen_in_frame.add(id(track))
            track.texts[text] = max(track.texts.get(text, 0.0), line.confidence)
            track.last_frame = frame_no
            track.centers.append(line.top + line.height / 2)
            track.heights.append(line.height)
            track.confidence = max(track.confidence, line.confidence)
            track.hits += 1
        still_open = []
        for track in open_tracks:
            if frame_no - track.last_frame > MAX_MISSED_FRAMES:
                closed.append(track)
            else:
                still_open.append(track)
        open_tracks = still_open
    closed.extend(open_tracks)

    total_frames = len(frames)
    clues: list[ScreenTextClue] = []
    for track in closed:
        center = sum(track.centers) / len(track.centers)
        height = sum(track.heights) / len(track.heights)
        share = len(key_frame_counts.get(track.key, ())) / max(1, total_frames)
        best = track.best_text()
        clues.append(
            ScreenTextClue(
                text=best,
                start=round(frames[track.first_frame][0], 3),
                end=round(frames[track.last_frame][0] + interval, 3),
                position=_position(center - height / 2, height),
                confidence=round(track.confidence, 3),
                hits=track.hits,
                persistent=(
                    total_frames >= PERSISTENT_MIN_FRAMES
                    and share >= PERSISTENT_FRAME_SHARE
                ),
                variants=sorted(t for t in track.texts if t != best),
            )
        )
    clues.sort(key=lambda c: (c.start, c.position, c.text))
    return clues


def _find_track(
    tracks: list[_Track], key: str, taken: set[int]
) -> _Track | None:
    for track in tracks:
        if id(track) in taken:
            continue
        if track.key == key:
            return track
    for track in tracks:
        if id(track) in taken:
            continue
        if SequenceMatcher(None, track.key, key).ratio() >= SIMILARITY_MERGE_RATIO:
            return track
    return None


# --- Persistence -----------------------------------------------------------


def load_clues(path: Path | None) -> list[ScreenTextClue]:
    """Read ``ocr_clues.json``; a missing or corrupt file yields []."""
    if path is None or not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return [ScreenTextClue(**item) for item in payload.get("clues", [])]
    except (OSError, ValueError, TypeError) as e:
        logger.warning(f"[ocr] Ignoring unreadable clue file {path}: {e}")
        return []


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(path)


def _sample_frames(
    video_path: Path, out_dir: Path, interval: float
) -> list[tuple[float, Path]]:
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"fps=1/{interval:g},scale=-2:720",
        "-q:v", "3",
        str(out_dir / "f_%05d.jpg"),
    ]
    subprocess.run(command, check=True, capture_output=True, timeout=3600)
    files = sorted(out_dir.glob("f_*.jpg"))
    return [(round(i * interval, 3), path) for i, path in enumerate(files)]


def _effective_interval(
    duration: float, interval: float, max_frames: int
) -> float:
    interval = max(0.5, float(interval))
    if duration > 0 and max_frames > 0 and duration / interval > max_frames:
        interval = duration / max_frames
    return round(interval, 3)


def ensure_screen_text_clues(
    video_path: Path,
    cache_dir: Path,
    *,
    mode: str,
    interval_seconds: float,
    max_frames: int,
    engine: OcrEngine | None = None,
) -> Path | None:
    """Return the path of ``ocr_clues.json``, producing it if needed.

    Returns ``None`` (and logs why) when OCR is off, no engine is available,
    or anything fails. Never raises — screen text is a clue, not a
    requirement.
    """
    clues_path = cache_dir / "ocr_clues.json"
    if clues_path.exists():
        logger.info(f"[ocr] Reusing screen-text clues: {clues_path}")
        return clues_path
    if engine is None:
        engine, reason = select_engine(mode)
        if engine is None:
            logger.info(f"[ocr] Screen-text OCR skipped: {reason}")
            return None
    try:
        return _produce_clues(
            video_path, cache_dir, clues_path, engine,
            interval_seconds, max_frames,
        )
    except OcrUnavailableError as e:
        logger.warning(f"[ocr] Screen-text OCR skipped: {e}")
    except Exception as e:  # best-effort: never fail the translation stage
        logger.warning(f"[ocr] Screen-text OCR failed; continuing without: {e}")
    return None


def _produce_clues(
    video_path: Path,
    cache_dir: Path,
    clues_path: Path,
    engine: OcrEngine,
    interval_seconds: float,
    max_frames: int,
) -> Path | None:
    from services.media import MediaProcessor

    if not video_path.exists():
        raise FileNotFoundError(f"video not found: {video_path}")
    frames_path = cache_dir / FRAMES_FILE_NAME
    frames: list[tuple[float, list[OcrLine]]]
    if frames_path.exists():
        cached = json.loads(frames_path.read_text(encoding="utf-8"))
        interval = float(cached["interval"])
        frames = [
            (float(f["t"]), [OcrLine(**line) for line in f["lines"]])
            for f in cached["frames"]
        ]
        logger.info(f"[ocr] Reusing {len(frames)} cached OCR frames")
    else:
        duration = MediaProcessor.get_media_duration(video_path)
        interval = _effective_interval(duration, interval_seconds, max_frames)
        logger.info(
            f"[ocr] Sampling frames every {interval:g}s with {engine.name} "
            f"(video {duration:.0f}s)"
        )
        with tempfile.TemporaryDirectory(prefix="grill-ocr-") as tmp:
            sampled = _sample_frames(video_path, Path(tmp), interval)
            if not sampled:
                logger.warning("[ocr] ffmpeg produced no frames; skipping OCR")
                return None
            results = engine.recognize([path for _, path in sampled])
        if len(results) != len(sampled):
            raise RuntimeError("OCR engine returned a mismatched frame count")
        frames = [(t, lines) for (t, _), lines in zip(sampled, results)]
        if not any(lines for _, lines in frames):
            # Treat an all-empty run as a failure worth retrying next time
            # rather than caching "no text" forever.
            logger.warning("[ocr] OCR recognized no text in any frame; not caching")
            return None
        _write_json(frames_path, {
            "engine": engine.name,
            "interval": interval,
            "frames": [
                {"t": t, "lines": [asdict(line) for line in lines]}
                for t, lines in frames
            ],
        })

    clues = build_clues(frames, interval)
    _write_json(clues_path, {
        "version": CLUES_SCHEMA_VERSION,
        "engine": engine.name,
        "interval": interval,
        "frame_count": len(frames),
        "clues": [asdict(c) for c in clues],
    })
    logger.success(
        f"[ocr] {len(clues)} screen-text clues from {len(frames)} frames "
        f"({sum(c.persistent for c in clues)} persistent)"
    )
    return clues_path


# --- Prompt formatting -----------------------------------------------------

_POSITION_ZH = {"top": "上方", "middle": "中央", "bottom": "下方"}


def _ts(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _clue_line(clue: ScreenTextClue) -> str:
    return (
        f"- [{_ts(clue.start)}–{_ts(clue.end)} {_POSITION_ZH[clue.position]}] "
        f"{clue.text}"
    )


def format_clues_for_pre_pass(clues: list[ScreenTextClue]) -> str:
    """Whole-film digest: persistent texts, then the most-seen clues by time."""
    if not clues:
        return ""
    persistent: list[str] = []
    for clue in clues:
        if clue.persistent and clue.text not in persistent:
            persistent.append(clue.text)
    timed = [c for c in clues if not c.persistent]
    # Rank by how long the text stayed up, keep the budget, then restore time
    # order so the model reads them alongside the SRT.
    budget = max(0, PRE_PASS_MAX_CLUES - len(persistent))
    chosen = sorted(timed, key=lambda c: (-c.hits, c.start))[:budget]
    chosen.sort(key=lambda c: c.start)
    lines = []
    if persistent:
        lines.append("常駐字樣（大部分畫面都看得到）：" + "、".join(persistent))
    lines.extend(_clue_line(c) for c in chosen)
    omitted = len(timed) - len(chosen)
    if omitted > 0:
        lines.append(f"（另有 {omitted} 則較短暫的字卡未列出）")
    return "\n".join(lines)


def slice_clues(
    clues: list[ScreenTextClue], start_seconds: float, end_seconds: float
) -> list[ScreenTextClue]:
    """Non-persistent clues overlapping a chunk's padded time range."""
    lo = start_seconds - CHUNK_PADDING_SECONDS
    hi = end_seconds + CHUNK_PADDING_SECONDS
    hits = [
        c for c in clues if not c.persistent and c.end > lo and c.start < hi
    ]
    if len(hits) > CHUNK_MAX_CLUES:
        hits = sorted(hits, key=lambda c: (-c.hits, c.start))[:CHUNK_MAX_CLUES]
        hits.sort(key=lambda c: c.start)
    return hits


def format_clues_for_chunk(clues: list[ScreenTextClue]) -> str:
    return "\n".join(_clue_line(c) for c in clues)
