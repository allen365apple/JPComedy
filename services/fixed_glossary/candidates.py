# 最後更新：2026-12-06 17:54（台北時間）
# 誰幫忙的：看笑小柏（Claude Code Opus）
# 修改摘要：新增審校後「本地詞庫候選」產生器（只寫本專案檔案，絕不推到共用詞庫）。
"""Local glossary candidates collected after review (finalize time).

After refine / glossary check have had their say, the episode's agreed
renderings live in ``.pre_pass/pre_pass.json`` (glossary check may correct it
in place) plus any terms the annotation stage flagged. This module diffs them
against the glossary **pinned for this project** (``ACTIVE_GLOSSARY_PATH`` /
``.glossary/snapshot.json``) and writes:

- ``projects/<id>/glossary_candidates.json`` — machine-readable, including a
  ``fixed_glossary_patch`` in the exact ``fixed_glossary.json`` shape so a
  reviewer can paste entries into the glossary UI.
- ``projects/<id>/glossary_candidates.md`` — the human review sheet.

Relationship to the shared glossary (``jpcomedy-glossary``): **candidates
only**. Nothing here edits ``fixed_glossary.json`` or calls the shared
glossary API; promotion is a manual review through the existing glossary UI
/ shared-web workflow. Candidates are evidence-ranked (occurrences in the
Japanese source, presence in the final Chinese, OCR sightings) because
pre-pass ``proper_nouns`` keys can be ASR misspellings rather than the
correct source form.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

from .fixed_glossary import FixedGlossary, _normalize_jp, load_fixed_glossary

CANDIDATE_KINDS = ("talent", "proper_noun", "term")
_KIND_ZH = {"talent": "藝人／組合", "proper_noun": "專有名詞", "term": "用語"}

ABOUT_ZH = (
    "這是本集翻譯審校後自動整理的『本地詞庫候選』，只存在本專案資料夾。"
    "它不會自動寫進 services/fixed_glossary/fixed_glossary.json，也不會推到共用詞庫"
    " jpcomedy-glossary。請人工審核後，再用『開啟漫才詞庫管理』（glossary_ui）"
    "或共用詞庫網頁版的既有流程新增。"
)


@dataclass
class GlossaryCandidate:
    jp: str
    zh: str
    kind: str
    status: str = "new"  # new | conflict
    note: str = ""
    existing_zh: str | None = None
    sources: list[str] = field(default_factory=list)
    ja_occurrences: int = 0
    zh_occurrences: int = 0
    ocr_seen: bool = False


def _existing_aliases(glossary: FixedGlossary) -> dict[str, str]:
    """Normalized jp alias → zh for every enabled glossary entry."""
    mapping: dict[str, str] = {}
    entries = [e for unit in glossary.talents for e in unit.entries()]
    entries.extend(glossary.others)
    for aliases, zh in entries:
        for alias in aliases:
            key = _normalize_jp(alias)
            if key:
                mapping.setdefault(key, zh)
    return mapping


def _raw_from_pre_pass(pre_pass: dict) -> list[tuple[str, str, str, str, str]]:
    """(jp, zh, kind, note, source) tuples from a pre_pass.json payload."""
    out: list[tuple[str, str, str, str, str]] = []
    for character in pre_pass.get("characters") or []:
        if isinstance(character, dict):
            out.append((
                str(character.get("name_jp", "")),
                str(character.get("name_zh", "")),
                "talent",
                str(character.get("role_note", "")),
                "pre_pass.characters",
            ))
    for key, kind in (("proper_nouns", "proper_noun"), ("glossary", "term")):
        mapping = pre_pass.get(key) or {}
        if isinstance(mapping, dict):
            for jp, zh in mapping.items():
                out.append((str(jp), str(zh), kind, "", f"pre_pass.{key}"))
    return out


def build_glossary_candidates(
    pre_pass: dict | None,
    glossary: FixedGlossary,
    *,
    ja_text: str = "",
    zh_text: str = "",
    ocr_texts: list[str] | None = None,
    extra_terms: list[dict] | None = None,
) -> list[GlossaryCandidate]:
    """Diff episode renderings against the pinned glossary.

    ``extra_terms`` are ``{"jp", "zh", "kind", "note"}`` dicts (e.g. from the
    annotation stage). Entries whose normalized jp already exists in the
    glossary with the same zh are dropped; a different zh becomes a
    ``conflict`` candidate so the reviewer sees the disagreement.
    """
    existing = _existing_aliases(glossary)
    norm_ja = _normalize_jp(ja_text)
    norm_ocr = _normalize_jp("\n".join(ocr_texts or []))
    raw = _raw_from_pre_pass(pre_pass or {})
    for term in extra_terms or []:
        raw.append((
            str(term.get("jp", "")),
            str(term.get("zh", "")),
            term.get("kind") if term.get("kind") in CANDIDATE_KINDS else "term",
            str(term.get("note", "")),
            "annotations",
        ))

    by_key: dict[str, GlossaryCandidate] = {}
    for jp, zh, kind, note, source in raw:
        jp, zh = jp.strip(), zh.strip()
        key = _normalize_jp(jp)
        if len(key) < 2 or not zh:
            continue
        known_zh = existing.get(key)
        if known_zh is not None and known_zh == zh:
            continue
        candidate = by_key.get(key)
        if candidate is None:
            candidate = GlossaryCandidate(
                jp=jp,
                zh=zh,
                kind=kind,
                status="conflict" if known_zh is not None else "new",
                note=note,
                existing_zh=known_zh,
                ja_occurrences=norm_ja.count(key),
                zh_occurrences=zh_text.count(zh) if zh_text else 0,
                ocr_seen=bool(norm_ocr) and key in norm_ocr,
            )
            by_key[key] = candidate
        elif not candidate.note and note:
            candidate.note = note
        if source not in candidate.sources:
            candidate.sources.append(source)
        # A person outranks a generic proper noun when both mention a name.
        if kind == "talent":
            candidate.kind = "talent"
    return sorted(
        by_key.values(),
        key=lambda c: (
            c.status != "conflict",
            -(c.ja_occurrences + c.zh_occurrences + (3 if c.ocr_seen else 0)),
            c.jp,
        ),
    )


def _patch(candidates: list[GlossaryCandidate]) -> dict:
    """Render new candidates in fixed_glossary.json shape (paste-ready)."""
    talents, others = [], []
    for c in candidates:
        if c.status != "new":
            continue
        mapping = {"jp": [c.jp], "zh": c.zh, "note": f"候選：{c.note}".rstrip("：")}
        if c.kind == "talent":
            talents.append({"members": [mapping]})
        else:
            others.append(mapping)
    return {"talents": talents, "others": others}


def _glossary_source(project_dir: Path) -> dict:
    snapshot = project_dir / ".glossary" / "snapshot.json"
    try:
        saved = json.loads(snapshot.read_text("utf-8"))
        return {"source": saved.get("source"), "revision": saved.get("revision")}
    except (OSError, ValueError):
        return {"source": "unknown", "revision": None}


def _md_cell(text: str) -> str:
    return str(text).replace("|", "｜").replace("\n", " ")


def render_candidates_markdown(
    candidates: list[GlossaryCandidate], project_id: str, source: dict
) -> str:
    lines = [
        f"# 本地詞庫候選：{project_id}",
        "",
        f"> {ABOUT_ZH}",
        "",
        f"- 比對基準詞庫：{source.get('source')} / {str(source.get('revision') or '')[:12]}",
        f"- 候選數：{len(candidates)}（新詞 {sum(c.status == 'new' for c in candidates)}，"
        f"與詞庫譯法不同 {sum(c.status == 'conflict' for c in candidates)}）",
        "",
    ]
    if not candidates:
        lines.append("本集沒有發現詞庫以外的新詞。")
        return "\n".join(lines) + "\n"
    lines += [
        "| 狀態 | 類別 | 日文 | 本集譯法 | 詞庫現有譯法 | 日文出現 | 中文出現 | OCR | 備註 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for c in candidates:
        lines.append(
            "| " + " | ".join(_md_cell(v) for v in (
                "⚠️ 譯法不同" if c.status == "conflict" else "新詞",
                _KIND_ZH.get(c.kind, c.kind),
                c.jp,
                c.zh,
                c.existing_zh or "",
                c.ja_occurrences,
                c.zh_occurrences,
                "✓" if c.ocr_seen else "",
                c.note,
            )) + " |"
        )
    lines += [
        "",
        "## 怎麼審核",
        "",
        "1. 日文欄若是 ASR 錯字（不是正確寫法），請不要加入詞庫。",
        "2. 確認後雙擊『開啟漫才詞庫管理.command』，在介面中手動新增；"
        "或用共用詞庫網頁版提出建議／保存。",
        "3. `glossary_candidates.json` 的 `fixed_glossary_patch` 已是詞庫 JSON 格式，可複製參考。",
    ]
    return "\n".join(lines) + "\n"


def write_glossary_candidates(
    *,
    project_id: str,
    project_dir: Path,
    pre_pass_path: Path,
    ja_srt_path: Path | None,
    zh_srt_path: Path | None,
    json_path: Path,
    md_path: Path,
    ocr_texts: list[str] | None = None,
    extra_terms: list[dict] | None = None,
    glossary: FixedGlossary | None = None,
) -> list[GlossaryCandidate]:
    """Build candidates and write both files. Only touches json_path/md_path."""

    def read(path: Path | None) -> str:
        if path is None or not path.exists():
            return ""
        return path.read_text(encoding="utf-8-sig")

    pre_pass = None
    if pre_pass_path.exists():
        try:
            pre_pass = json.loads(pre_pass_path.read_text(encoding="utf-8"))
        except ValueError as e:
            logger.warning(f"[glossary-candidates] pre_pass.json unreadable: {e}")
    candidates = build_glossary_candidates(
        pre_pass,
        glossary if glossary is not None else load_fixed_glossary(),
        ja_text=read(ja_srt_path),
        zh_text=read(zh_srt_path),
        ocr_texts=ocr_texts,
        extra_terms=extra_terms,
    )
    source = _glossary_source(project_dir)
    payload = {
        "about": ABOUT_ZH,
        "project_id": project_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "compared_against": source,
        "candidates": [asdict(c) for c in candidates],
        "fixed_glossary_patch": _patch(candidates),
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    md_path.write_text(
        render_candidates_markdown(candidates, project_id, source),
        encoding="utf-8",
    )
    logger.info(
        f"[glossary-candidates] {len(candidates)} local candidates → {md_path.name} "
        "(not pushed to the shared glossary; review via the glossary UI)"
    )
    return candidates
