---
name: glossary-ui
description: >-
  The local, beginner-friendly browser interface under glossary_ui/ for editing
  services/fixed_glossary/fixed_glossary.json, including its dependency-free
  HTTP server, validation, backups, archive semantics, matcher preview, static
  frontend, and macOS double-click launcher.
---
<!--
最後更新：2026-12-06 21:20（台北時間）
誰幫忙的：看笑小柏（Claude Code Opus）
修改摘要：說明本地詞庫候選檔與詞庫 UI／共用詞庫的關係。
-->

# Fixed glossary UI

## Shared web edition

`static/storage.js` selects local Python API on localhost and cloud mode on
GitHub Pages. `cloud-config.js` contains only public repo/branch/API URL config.
Cloud auth/write API lives in `glossary_cloud/`: editors enter a shared
password, the Worker issues a short-lived session, and its server-side GitHub
App token writes only the fixed glossary path. Schema validation and SHA
optimistic concurrency remain server-side. See `doc/共享詞庫部署.md` for
activation.
Do not deploy keys, `.env`, project media, or cleanup scripts to Pages.

`glossary_ui/` is a localhost-only browser interface for people who should not
need to edit JSON or Python. It reads and writes the production
`services/fixed_glossary/fixed_glossary.json`, so saved changes are consumed by
pre-pass, glossary check, and finalize exactly like hand-edited entries.

## Launch and architecture

- Double-click the root-level `開啟漫才詞庫管理.command` (the `scripts/`
  directory keeps an equivalent launcher), or run
  `.venv/bin/python -m glossary_ui.server`.
- The server binds to `127.0.0.1:8765`, opens the default browser, and uses only
  Python's standard library. Do not add a web-framework dependency for this
  single-user local surface.
- Static HTML/CSS/JS lives in `glossary_ui/static/`. JSON endpoints are in
  `glossary_ui/server.py`.
- Every save validates and normalizes the complete payload, copies the current
  file to `services/fixed_glossary/backups/`, then modifies the production JSON.
  Backups are never pruned automatically.

## Data and safety invariants

- A talent unit has an optional `group` mapping and at least one `members`
  mapping. An `others` entry is a standalone program, brand, segment, or term.
- Every mapping requires a non-empty `jp` alias list and a non-empty `zh` target.
  Optional `note` metadata is preserved by the UI but ignored by the pipeline.
- The UI never permanently deletes entries. Archive actions set
  `disabled: true`; the production loader skips disabled talent units, members,
  and other terms. Restoring removes that flag on the next normalized save.
- `/api/glossary/match` deliberately calls the production
  `load_fixed_glossary` + `filter_fixed_glossary` path. Keep it that way so the
  preview cannot drift from actual translation behavior.
- The server must remain localhost-only by default and must never expose or
  inspect `.env` or API keys.

## Local candidates (input for human review)

Finalize writes `projects/<id>/glossary_candidates.{json,md}`
(`services/fixed_glossary/candidates.py`). They are suggestions only: the
pipeline never writes them into `fixed_glossary.json` or the shared repo. The
JSON's `fixed_glossary_patch` uses this file's schema (with `note`) so a
reviewer can copy entries into the UI. Do not add an auto-import path that
bypasses review.

## Tests

Run the loader and UI tests after changes:

```bash
.venv/bin/python -m unittest tests.test_fixed_glossary tests.test_glossary_ui
```
