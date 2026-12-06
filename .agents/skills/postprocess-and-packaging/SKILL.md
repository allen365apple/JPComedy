---
name: postprocess-and-packaging
description: >-
  Optional agent post-processing and deliverable assembly: `services/postprocess/`
  (refine.py, glossary_check.py, cover.py, date_research.py, _srt_guard.py and
  their prompt .md
  files), `services/finalize/` (SRT → styled ASS + Netflix-TC punctuation), and
  `services/package/` (burn-in, cover copy, noise/remix). Read this before
  changing refine, glossary check, cover generation, finalize punctuation or
  ASS styling, or packaging/burn-in behavior.
---
<!--
最後更新：2026-12-06 17:54（台北時間）
誰幫忙的：看笑小柏（Claude Code Opus）
修改摘要：新增文化譯註階段、finalize 雙語／譯註、黑底版面雙語與 OCR 抬高、打包新附件、詞庫候選與 QA 報告說明。
-->

# Post-processing, finalize & packaging

## Post-processing (`services/postprocess/`)

Optional agent passes, each a thin orchestrator over `run_inference` where the
agent reads/writes files in the project dir and we validate afterward.
`_srt_guard.py` validates **structure only** (block count, indexes, timecodes,
non-empty text) — semantic quality is the agent's responsibility via prompts.
Agent-written SRTs may carry a UTF-8 BOM (Codex does this); every reader of
`video.cht.refined.srt` / `video.cht.glossary_checked.srt` — including
finalize — must read with `utf-8-sig`.

- `refine.py` — polish TC subtitles (`AGENT_POSTPROCESS_MODEL`).
- `glossary_check.py` — full-text terminology/factual consistency check after
  refine. Runs when enabled unless `video.cht.glossary_checked.srt` already
  exists, treats Latin/kana blocks only as priority hints, may use web search
  or on-demand frames, and may correct `.pre_pass/pre_pass.json` after
  preserving the original as `.pre_pass/pre_pass.raw.json` (backup happens
  once; the updated pre-pass must still validate against `PrePassResult`). Its
  prompt ends with a required name-form audit (honorific/name-span/subject
  parity vs `video.ja.srt`) as the final defense against dropped honorifics,
  full-name expansion, and invented subjects (refine also mandates the
  subject check per window). When `video.official.ja.srt` exists (platform CC, see
  **project-architecture**), the conditional `official_subtitle_reference.md`
  block is appended: CC wording outranks ASR as source evidence. If the SRT or
  pre-pass changed, `glossary_check.md` (the report) must exist; packaging
  copies reports only if present.
- `cover.py` — stylize the poster. **Always Codex** (image generation),
  regardless of the backend settings; effort comes from `AGENT_COMMON_MODEL`.
  Runs async from the workflow
  (see **project-architecture** for the ThreadPoolExecutor/join rules).
- `date_research.py` — broadcast-date web research fallback
  (`AGENT_COMMON_MODEL`, called with `web_search=True` and `cwd=None`
  so the agent gets a throwaway temp dir, never the project dir). Unlike the
  others the agent writes no files: it returns schema-validated JSON
  (`DateResearchResult`: status/date/trust tier/sources), Python persists it
  to `.artifacts/date_research.json` (fixed-filename cache — a parseable file
  skips the agent, a corrupt one counts as a miss and is overwritten; delete
  to re-run) and `apply_date_research_result` writes `Project.broadcast_date`
  on the main thread at join time (below-high trust is adopted with a
  warning). Runs async from the workflow like cover.

- `annotate.py` — optional cultural-notes stage (`ANNOTATED`,
  `AGENT_POSTPROCESS_MODEL`, schema `AnnotationResult`). The model returns
  block **indices** + ≤25-char notes + glossary suggestions; Python maps
  indices to timecodes and `services/finalize/notes.schedule_notes` computes
  windows (start = anchor start, 2.5–6 s, no overlap; colliding notes are
  dropped with a reason). Cached in `.annotations/annotations.json`; an
  existing file skips the call. Prompt `annotate.md` (header comment stripped
  at load).

`__init__.py` uses lazy `__getattr__` imports so importing the package doesn't
drag in every backend.

## Finalize (`services/finalize/`)

SRT → styled ASS + cleaned SRT. Two jobs, not one:

- **Netflix-TC punctuation rules** (strip terminal commas/periods, collapse
  ellipses, convert mid-line `。`→`，`, etc.). The ASS style header lives here.
- **Mixed-script name spacing**: pulls Latin-containing names from
  `pre_pass.json` (proper nouns + characters) **and** from the fixed glossary
  (`_curated_name_units`, longest-first to avoid substring collisions) and
  applies deterministic spacing. So `services/fixed_glossary/` is a runtime
  input here, not just prompt content.

Optional layers keep mono output byte-identical when unused:
`layout="bilingual"` appends `\N{\rJA}<ja>` to every event (Japanese from
`video.ja.srt` joined by **timecode**, `JA` style = `ja_font_scale` × 64) and
can write `video.cht-ja.srt`; `notes` add layer-1 `Note` events top-centre
(Alignment 8). SRT notes follow `ANNOTATION_SRT_MODE` (`separate` →
`video.notes.srt`, `inline` → extra line in the finalized SRT, `skip`).
Japanese text and notes go through `escape_ass_text`. After finalize,
`qa_report.py` writes `qa_report.md` (Netflix TC thresholds as constants).

Input precedence (`workflow/stages/postprocess.final_input_srt`, shared by
annotate/finalize/restyle): glossary-checked SRT → refined SRT → translated
SRT — first that exists wins.

## Packaging (`services/package/`)

Post-loop deliverable assembly (not a pipeline stage): burn ASS into the video
(`core.py`), copy cover and analysis artifacts (`pre_pass.json`, optional
`refine.md`/`glossary_check.md` — silently skipped when absent), plus a
`noise`/`remix` packaging path (`noise.py`, `remix.py`). Burn-in itself lives
in `services/media.py` (duration-validated; see **project-architecture**).
`copy_auxiliary_artifacts` also copies `qa_report.md`,
`glossary_candidates.md`, `video.notes.srt`, and `video.cht-ja.srt` when
present.

## Podcast layout output

Portable defaults live in `preferences.json`, with untracked
`preferences.local.json` overrides via `services/preferences.py`.
`python -m services.subtitle_burnin PROJECT [--ranges JSON] [--preview SECOND]`
uses the 117px regular opaque-black profile at 1920x1080 ASS coordinates.
It raises subtitles on any temporal overlap (not just the event midpoint),
wraps long lines, and creates new `.burnin/<uuid>/` outputs. This CLI consumes
external/manual caption ranges; `--ocr-ranges` adds lower-third clue spans
from `.ocr/ocr_clues.json` (opt-in). `--bilingual/--mono` (default
`SUBTITLE_LAYOUT`) adds the opaque-box `JA` line; because libass lays out with
the style active at the end of an event, bilingual events pin an explicit
event MarginV (Above/Bottom) — keep that when editing. Cultural notes are
included when `.annotations/annotations.json` exists (`--no-notes` to omit)
and use a top `Note` style that never moves with Above/Bottom. FFmpeg runs
with a safe ASS basename and validates video duration before reporting success.

`services/podcast_video.py` provides a post-finalize renderer for audio-first
programs. It builds `video.podcast.ass` with large centered subtitles confined
to the right two-thirds, renders a 1920×1080 black canvas with the source cover
fit into the left 640-pixel panel, and maps the original audio into
`video.podcast.mp4`. `render_podcast_project` then creates a `成品/<title>/`
package with the burned-in MP4 plus matching ASS/SRT and cover. Existing
artifacts are reused or rejected when they differ; this path never replaces or
deletes an existing output.
