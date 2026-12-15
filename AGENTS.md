# AGENTS.md
<!--
最後更新：2026-12-15 18:43（台北時間）
誰幫忙的：ChatGPT Codex（GPT-6；Codex 桌面版）
修改摘要：加入 Meta Muse 每週維護交接入口及避免重複付費的責任說明。
-->

This file is the first-glance handoff for any agent working in this repository.
It is intentionally short — the detailed architecture lives in the domain
skills under `.agents/skills/`. Pick the skill that owns the files you are
touching:

| Touching…                                                                 | Read first |
|---------------------------------------------------------------------------|------------|
| `workflow/`, `project.py`, `settings.py`, `main.py`, or `services/` srt / media / ytdlp / elevenlabs / fixed_glossary / progress | **project-architecture** |
| `services/inference/` (backends, schema repair, frame tools)              | **inference-layer** |
| `services/translate/` (pre-pass, chunking, chunk workers, caches, prompts) | **translate-pipeline** |
| `services/postprocess/`, `services/finalize/`, `services/package/`        | **postprocess-and-packaging** |
| `glossary_ui/`, `開啟漫才詞庫管理.command`、`scripts/` 下的同名啟動檔     | **glossary-ui** |

For a change that spans modules (new stage, new setting, new platform), start
with **project-architecture** — it holds the orchestration contract and the
repo-wide invariants.

## What this project is

### Weekly website maintenance ownership

The user assigned the Weekly Manzai monitoring, eligible article updates and
glossary sync to **Meta Muse** on 2026-12-15. The previous Codex automation
is paused; Muse's scheduler activation is still unverified. Before running
this recurring work, read [the handoff status](web/content/WEEKLY_MAINTENANCE_HANDOFF.md)
and check the latest monitoring state and existing runs. Do not restart the
old scheduler or duplicate paid scraping without the user's instruction.
This transfer does not include the separate daily LINE-resource task.

### Website artist updates must include the live glossary

For work under `web/`, read `web/content/ARTIST_ENRICHMENT_WORKFLOW.md` and the coverage/backlog records. Every artist-page update must also verify the group name, member names, confirmed aliases and related programme terms in the **live shared glossary**, not only the local files or website snapshot. Preserve remote manual edits; a failed live-glossary sync is unfinished work. Follow the workflow for syncing local glossary copies, publication checks and recording remaining gaps.

**Owarai GrillMaster** — a single-user CLI that downloads a Japanese
variety-show video (by ID or URL) and produces Traditional Chinese subtitles
(SRT + styled ASS), optionally burning them into the video. No server, queue, or
database: all state lives in `projects/<id>/project.json`, and the pipeline is a
linear, idempotent, **resumable** stage machine — re-running an ID resumes where
it left off.

Pipeline at a glance:
`download → combine → extract audio → ASR (ElevenLabs) → pre-pass analysis →
concurrent chunk translation → (refine) → (glossary check) → finalize (ASS+SRT)
→ (archive) → (package)`. Stages in parentheses are optional.

Entry point: `main.py` (Typer CLI) → `workflow.submit_project`. Run with
`grill <SOURCE> [HINT]` (via `scripts/grill.bat` on PATH) or
`python main.py <SOURCE> [HINT]`.

## Destructive actions

- Deletion is allowed only when the user explicitly requests it and the exact
  targets are listed for review first.
- Any cleanup helper must use an explicit allowlist of absolute paths, require
  a typed confirmation, and must not use broad globs or workspace-wide
  deletion.

## Environment & tooling

- **Python 3.13+**, managed with **`uv`** + a local **`.venv`**. Install deps
  with `uv sync` (or `pip install -e .`).
- **FFmpeg** must be installed and on `PATH` (media combine/extract/burn-in).
- Config via a `.env` file (see `README.md` for the full key list). Model
  backends are selectable per stage (`gemini-api` / `gemini-cli` / `gemini-agy`
  / `claude` / `codex`); only `gemini-api` is metered.

### Model selection (keep model ids current)

Model ids, agy display names, prices, docs links, verification date and the
fallback order live in **`services/inference/model_catalog.py`** — the one
place every backend reads. `.env` `AGENT_*_MODEL` always overrides it, and an
explicitly configured model is never swapped (only repo defaults fall back,
e.g. `gemini-4-neon` → `gemini-4-hydrogen`).

Before installing/running for a user, or recommending a model change:

1. Check each provider's **official** model list first — at least
   https://ai.google.dev/gemini-api/docs/models (+ `/latest-model`),
   https://developers.openai.com/api/docs/models, and Anthropic's Claude
   models page (https://docs.anthropic.com/en/docs/about-claude/models).
   Do not invent ids or `-latest` aliases the official page does not list.
2. To see what the user's account can actually use, only run **local** CLIs
   (`agy models`, `codex`/`gemini` help). Never call a paid/cloud model API
   just to list or test models.
3. Recommend the newest model that fits each stage with good cost/performance,
   and state price/plan limits (e.g. Neon is not on the Gemini free tier;
   Antigravity Free/Plus may lack it).
4. Change `.env` or the catalog **only after the user agrees**; never bump
   code defaults on your own to chase a new release. When the catalog is
   updated, refresh `VERIFIED_ON`, prices, and the tests in
   `tests/test_model_catalog.py`.

### Running tests

```bash
uv run --with pytest python -m pytest                       # full suite
uv run --with pytest python -m pytest tests/test_srt.py     # single file
uv run --with pytest python -m pytest -k chunk_validation   # by keyword
```

Use `python -m pytest` (not bare `pytest`) so the repo root is on `sys.path`.
pytest is **not** a project dependency — `uv run --with pytest` pulls it in
ephemerally. Tests are offline (network/model calls mocked) and fast; there is
no CI, so run them yourself before considering a change done.

## Keep the docs current (important)

After any change, **update the skill that owns the touched area** so the next
agent inherits an accurate map — a stale skill is worse than no skill. Update
it whenever you:

- add/rename/remove a pipeline stage, service module, or model backend;
- change a cross-cutting invariant (resumability, stage↔field sync, chunk-
  boundary determinism, cover-always-Codex, caches-never-self-invalidate);
- add or rename a setting or an `.env` key.

Keep skill updates proportional. Document facts the next agent must know to
avoid breaking architecture or operating the wrong subsystem: ownership
boundaries, persisted artifact locations, backend/tool contracts, and invariants
that affect future changes. Do **not** promote one-off debugging notes,
implementation minutiae, or local workaround history into top-level guidance;
fold small local details into the relevant existing paragraph, or leave them out
when the code/tests are the clearer source of truth.

If you add a large, self-contained subsystem, factor it into its own skill
under `.agents/skills/` (and add a row to the table above) instead of bloating
an existing one. AGENTS.md itself stays thin — detail belongs in skills.
