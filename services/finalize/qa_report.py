# 最後更新：2026-12-06 19:40（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增 finalize 後的 QA 審校報告 Markdown（字幕數、過長行、時長、譯註、詞庫候選、OCR、ASR 過濾）。
"""Markdown QA review report written next to the finalized subtitles.

Pure, deterministic, offline: it only reads artifacts that already exist and
never changes them. Thresholds follow the Netflix Traditional Chinese (Taiwan)
timed-text guide where one exists (16 characters per line, two lines, 9
characters per second) and are data here, not settings.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from services.srt import SrtBlock, parse_srt

from .notes import MAX_NOTE_CHARS, CulturalNote, timecode_seconds

MAX_LINE_CHARS = 16
MAX_LINES = 2
MIN_DURATION_SECONDS = 0.7
MAX_DURATION_SECONDS = 7.0
MAX_CHARS_PER_SECOND = 9.0
MAX_ROWS = 50


def _visible_len(text: str) -> int:
    return len(text.replace(" ", ""))


def _ts(seconds: float) -> str:
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


def _cell(value: object) -> str:
    return str(value).replace("|", "｜").replace("\n", " / ")


def _table(header: list[str], rows: list[list[object]]) -> list[str]:
    if not rows:
        return ["（無）", ""]
    out = [
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for row in rows[:MAX_ROWS]:
        out.append("| " + " | ".join(_cell(v) for v in row) + " |")
    if len(rows) > MAX_ROWS:
        out.append(f"\n…另有 {len(rows) - MAX_ROWS} 筆未列出")
    out.append("")
    return out


def analyze_blocks(blocks: list[SrtBlock]) -> dict[str, list[list[object]]]:
    long_lines, too_many_lines, short, long, fast, empty = [], [], [], [], [], []
    for block in blocks:
        start, end = timecode_seconds(block.timecode)
        duration = end - start
        lines = [line for line in block.text.splitlines() if line.strip()]
        where = f"#{block.index} {_ts(start)}"
        if not lines:
            empty.append([where])
            continue
        for line in lines:
            if _visible_len(line) > MAX_LINE_CHARS:
                long_lines.append([where, _visible_len(line), line])
        if len(lines) > MAX_LINES:
            too_many_lines.append([where, len(lines), block.text])
        if duration < MIN_DURATION_SECONDS:
            short.append([where, f"{duration:.2f}s", block.text])
        elif duration > MAX_DURATION_SECONDS:
            long.append([where, f"{duration:.2f}s", block.text])
        chars = sum(_visible_len(line) for line in lines)
        if duration > 0 and chars / duration > MAX_CHARS_PER_SECOND:
            fast.append([where, f"{chars / duration:.1f}", block.text])
    return {
        "long_lines": long_lines,
        "too_many_lines": too_many_lines,
        "short": short,
        "long": long,
        "fast": fast,
        "empty": empty,
    }


def _read_json(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"items": data}
    except (OSError, ValueError):
        return {}


def build_qa_report(
    *,
    project_id: str,
    finalized_srt_path: Path,
    layout: str = "mono",
    ja_by_timecode: dict[str, str] | None = None,
    notes: list[CulturalNote] | None = None,
    annotations_path: Path | None = None,
    glossary_candidates_path: Path | None = None,
    ocr_clues_path: Path | None = None,
    asr_filter_log_path: Path | None = None,
) -> str:
    blocks = parse_srt(finalized_srt_path.read_text(encoding="utf-8-sig"))
    findings = analyze_blocks(blocks)
    notes = notes or []
    dropped_notes = _read_json(annotations_path).get("dropped", [])
    candidates = _read_json(glossary_candidates_path).get("candidates", [])
    ocr = _read_json(ocr_clues_path)
    asr_log = _read_json(asr_filter_log_path)

    missing_ja = 0
    if layout == "bilingual":
        mapping = ja_by_timecode or {}
        missing_ja = sum(1 for b in blocks if not mapping.get(b.timecode.strip()))

    out = [
        f"# QA 審校報告：{project_id}",
        "",
        f"- 產生時間（UTC）：{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
        f"- 字幕版面：{'中日雙語' if layout == 'bilingual' else '繁中單語'}",
        f"- 字幕數：{len(blocks)}",
        f"- 過長行（> {MAX_LINE_CHARS} 字）：{len(findings['long_lines'])}",
        f"- 超過 {MAX_LINES} 行：{len(findings['too_many_lines'])}",
        f"- 過短（< {MIN_DURATION_SECONDS}s）：{len(findings['short'])}；"
        f"過長（> {MAX_DURATION_SECONDS}s）：{len(findings['long'])}",
        f"- 閱讀速度過快（> {MAX_CHARS_PER_SECOND:g} 字/秒）：{len(findings['fast'])}",
        f"- 空白字幕：{len(findings['empty'])}",
        f"- 文化譯註：{len(notes)}（略過 {len(dropped_notes)}）",
        f"- 本地詞庫候選：{len(candidates)}",
        f"- 畫面 OCR 線索：{len(ocr.get('clues', []))}",
        f"- ASR 過濾：{len(asr_log.get('removed', []))} 句移除、"
        f"{len(asr_log.get('rewritten', []))} 句修正",
    ]
    if layout == "bilingual":
        out.append(f"- 找不到對應日文原文的字幕：{missing_ja}")
    out.append("")

    out += ["## 過長行", ""]
    out += _table(["位置", "字數", "內容"], findings["long_lines"])
    out += ["## 超過兩行", ""]
    out += _table(["位置", "行數", "內容"], findings["too_many_lines"])
    out += ["## 顯示時間過短", ""]
    out += _table(["位置", "時長", "內容"], findings["short"])
    out += ["## 顯示時間過長", ""]
    out += _table(["位置", "時長", "內容"], findings["long"])
    out += ["## 閱讀速度過快", ""]
    out += _table(["位置", "字/秒", "內容"], findings["fast"])

    out += ["## 文化譯註", ""]
    out += _table(
        ["時間", "原詞", "註解", "字數"],
        [
            [
                f"{_ts(n.start)}–{_ts(n.end)}",
                n.term,
                n.note,
                f"{len(n.note)}{' ⚠️' if len(n.note) > MAX_NOTE_CHARS else ''}",
            ]
            for n in notes
        ],
    )
    if dropped_notes:
        out += ["### 被略過的譯註", ""]
        out += _table(
            ["原詞", "註解", "原因"],
            [[d.get("term", ""), d.get("note", ""), d.get("reason", "")] for d in dropped_notes],
        )

    out += ["## 本地詞庫候選（只在本專案，未推到共用詞庫）", ""]
    out += _table(
        ["狀態", "日文", "本集譯法", "詞庫現有", "日文出現"],
        [
            [
                "譯法不同" if c.get("status") == "conflict" else "新詞",
                c.get("jp", ""),
                c.get("zh", ""),
                c.get("existing_zh") or "",
                c.get("ja_occurrences", 0),
            ]
            for c in candidates
        ],
    )
    if candidates:
        out += ["詳細內容與審核方式見 `glossary_candidates.md`。", ""]

    out += ["## 畫面字卡 OCR 線索摘要", ""]
    if ocr:
        persistent = sorted({c["text"] for c in ocr.get("clues", []) if c.get("persistent")})
        out += [
            f"- 引擎：{ocr.get('engine')}；抽樣間隔：{ocr.get('interval')} 秒；"
            f"影格數：{ocr.get('frame_count')}",
            f"- 常駐字樣：{'、'.join(persistent) or '（無）'}",
            "",
        ]
        out += _table(
            ["時間", "位置", "文字"],
            [
                [f"{_ts(c['start'])}–{_ts(c['end'])}", c.get("position", ""), c.get("text", "")]
                for c in ocr.get("clues", [])
                if not c.get("persistent")
            ],
        )
    else:
        out += ["（本專案沒有 OCR 線索：未啟用、沒有可用引擎，或尚未執行）", ""]

    out += ["## 被過濾的 ASR 片段", ""]
    out += _table(
        ["時間", "原文", "規則", "處理"],
        [
            [r.get("timecode", ""), r.get("text", ""), r.get("rule", ""), "移除"]
            for r in asr_log.get("removed", [])
        ]
        + [
            [r.get("timecode", ""), f"{r.get('text', '')} → {r.get('new_text', '')}", r.get("rule", ""), "修正"]
            for r in asr_log.get("rewritten", [])
        ],
    )
    return "\n".join(out).rstrip() + "\n"
