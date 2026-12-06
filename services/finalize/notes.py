# 最後更新：2026-12-06 18:55（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增文化哏譯註資料模型、顯示時段排程、讀寫與 SRT 呈現（ASS 上方譯註共用）。
"""Cultural notes (譯註): data model, display scheduling, persistence.

A note is anchored to a subtitle block by its **timecode** (indices are
reindexed between stages; timecodes are the immutable spine). Display windows
are computed deterministically here — never by the model — so that notes:

- start with their anchor line (never before it: no spoiling the joke),
- stay up at least ``MIN_NOTE_SECONDS`` (readable) and at most
  ``MAX_NOTE_SECONDS``,
- never overlap each other (a note that would collide with the previous one's
  minimum display time is dropped and reported).

Pure module (no settings / model imports) so finalize, burn-in and the
annotation stage can all share it.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from loguru import logger

from services.srt import SrtBlock, format_timecode

MAX_NOTE_CHARS = 25          # prompt target; longer notes are flagged in QA
HARD_NOTE_CHARS = 40         # beyond this the note is truncated with …
MIN_NOTE_SECONDS = 2.5
MAX_NOTE_SECONDS = 6.0
NOTE_GAP_SECONDS = 0.1
MIN_KEPT_SECONDS = 1.5

_TIMECODE = re.compile(
    r"^\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*"
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*$"
)


@dataclass
class CulturalNote:
    timecode: str          # anchor block timecode (source spine)
    note: str
    term: str = ""
    end_timecode: str = ""  # optional last block the note covers
    start: float = 0.0
    end: float = 0.0

    @property
    def display_text(self) -> str:
        return f"註：{self.note}"


def timecode_seconds(timecode: str) -> tuple[float, float]:
    match = _TIMECODE.match(timecode)
    if not match:
        raise ValueError(f"Invalid SRT timecode: {timecode!r}")
    sh, sm, ss, sms, eh, em, es, ems = (int(g) for g in match.groups())
    return (
        sh * 3600 + sm * 60 + ss + sms / 1000,
        eh * 3600 + em * 60 + es + ems / 1000,
    )


def clean_note_text(text: str) -> str:
    text = re.sub(r"\s+", " ", str(text)).strip()
    text = re.sub(r"^[【\[(（]?\s*註[:：]\s*", "", text)
    text = text.rstrip("】])）").strip()
    if len(text) > HARD_NOTE_CHARS:
        text = text[: HARD_NOTE_CHARS - 1] + "…"
    return text


def schedule_notes(
    notes: list[CulturalNote], blocks: list[SrtBlock]
) -> tuple[list[CulturalNote], list[tuple[CulturalNote, str]]]:
    """Attach display windows; return (kept, [(dropped, reason), ...])."""
    spans = {b.timecode.strip(): timecode_seconds(b.timecode) for b in blocks}
    dropped: list[tuple[CulturalNote, str]] = []
    timed: list[CulturalNote] = []
    seen_terms: set[str] = set()
    for note in notes:
        anchor = spans.get(note.timecode.strip())
        text = clean_note_text(note.note)
        if anchor is None:
            dropped.append((note, "找不到對應字幕時間碼"))
            continue
        if not text:
            dropped.append((note, "註解為空"))
            continue
        term_key = note.term.strip().casefold()
        if term_key and term_key in seen_terms:
            dropped.append((note, "同一個哏已註解過"))
            continue
        cover_end = anchor[1]
        if note.end_timecode and note.end_timecode.strip() in spans:
            cover_end = max(cover_end, spans[note.end_timecode.strip()][1])
        start = anchor[0]
        end = min(max(cover_end, start + MIN_NOTE_SECONDS), start + MAX_NOTE_SECONDS)
        timed.append(
            CulturalNote(
                timecode=note.timecode.strip(), note=text, term=note.term.strip(),
                end_timecode=note.end_timecode.strip(),
                start=round(start, 3), end=round(end, 3),
            )
        )
        if term_key:
            seen_terms.add(term_key)

    timed.sort(key=lambda n: n.start)
    kept: list[CulturalNote] = []
    for note in timed:
        if kept and note.start < kept[-1].end + NOTE_GAP_SECONDS:
            previous = kept[-1]
            trimmed_end = note.start - NOTE_GAP_SECONDS
            if trimmed_end - previous.start >= MIN_KEPT_SECONDS:
                previous.end = round(trimmed_end, 3)
            else:
                dropped.append((note, "與前一則譯註時間太近"))
                continue
        kept.append(note)
    return kept, dropped


def save_notes(
    path: Path,
    kept: list[CulturalNote],
    dropped: list[tuple[CulturalNote, str]],
    glossary_terms: list[dict] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "notes": [asdict(n) for n in kept],
        "dropped": [{**asdict(n), "reason": r} for n, r in dropped],
        "glossary_terms": glossary_terms or [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")


def _read(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError) as e:
        logger.warning(f"[notes] Ignoring unreadable notes file {path}: {e}")
        return {}


def load_notes(path: Path | None) -> list[CulturalNote]:
    """Read scheduled notes; missing/corrupt files yield []."""
    notes = []
    for item in _read(path).get("notes", []):
        try:
            notes.append(CulturalNote(**item))
        except TypeError:
            continue
    return notes


def load_note_payload(path: Path | None) -> dict:
    return _read(path)


def notes_to_srt_blocks(notes: list[CulturalNote]) -> list[SrtBlock]:
    return [
        SrtBlock(
            index=i,
            timecode=f"{format_timecode(n.start)} --> {format_timecode(n.end)}",
            text=n.display_text,
        )
        for i, n in enumerate(notes, start=1)
    ]


def inline_notes_into_blocks(
    blocks: list[SrtBlock], notes: list[CulturalNote]
) -> list[SrtBlock]:
    """Append （註：…） as an extra line to each note's anchor block."""
    by_timecode = {n.timecode: n for n in notes}
    out = []
    for block in blocks:
        note = by_timecode.get(block.timecode.strip())
        if note is None:
            out.append(block)
        else:
            out.append(
                block.model_copy(update={"text": f"{block.text}\n（註：{note.note}）"})
            )
    return out
