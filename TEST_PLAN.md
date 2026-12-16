# Test plan and release gates

All tests must be reproducible; no actual execution has been performed in this design package. Use pytest, Ruff, isolated temp fixtures, synthetic secrets, Git local fixtures, no external network by default. Windows/macOS/Linux CI matrix and Python 3.11+ supported versions chosen at implementation. Build wheel/sdist and test install in clean env; `python -m build`, `python -m pytest`, `python -m ruff check .`, `python -m ruff format --check .` once deps installed. Record exact versions and results. CI for this repository is initial release infrastructure, distinct from later user-facing AU-01 integration.

| Test group | Cases / expected |
|---|---|
| T01 init/config (WS,PR) | fresh and repeat init; existing database preserved; invalid TOML and unsupported schema error; no source or .gitignore changed; CLI overrides config; ko/en parity |
| T02 scanner (RS) | Python/JS/TS manifests, unknown stack, non-Git, Git missing/unborn/detached, staged/untracked/deleted/rename, paths with spaces and Korean, deterministic sorting; limits and permissions flagged; no code run |
| T03 tasks (TL) | add/read/update, unique concurrent IDs, criteria and files, status independent of verification, original instruction, priority, evidence origin, reopening and cancellation, restart persistence |
| T04 verification (PC) | missing/existing, literal pass/fail, change/no change/missing baseline, test import vs observed, denied test not run, timeout, required condition fail, no criteria unverified, partial, stale after relevant inputs change, no false success on errors |
| T05 snapshot/diff (CD,HI) | baseline creation/read, A/M/D, task-state changes, excluded/unreadable entries unknown, deterministic hashes and ordering, no raw source persistence |
| T06 constraints (CL) | protected file/dir added/deleted/modified, unchanged clean, path traversal rejection, approved rule in handoff, no auto block/edit source, no silent baseline reset |
| T07 privacy (PS) | fake key in metadata/task/branch/TODO, .env/private key excluded, symlink/junction/outside root rejected, oversized input, malformed file, no secret in DB/log/console/export/errors, final output recheck, no leak via JSON escaping, cancellation no file |
| T08 export (HE,CO,AA,HI) | all/open/task selection; 4 targets; md/json/both; deterministic section order; metadata-only default; source instructions labeled; max-char handling valid JSON and mandatory warnings; final digest, collision and partial failure; history only on success |
| T09 CLI | help/version, 14 output types, narrow output, no-color, quiet/verbose, stable exit codes, JSON parseable and stdout clean, actionable errors, EN/KO locales |
| T10 packaging/CI | clean install wheel/sdist, included locales/templates/schema, example run from install, all target OS matrix, dependency/license audit, README matches actual commands |

## End-to-end acceptance scenario (synthetic)
Create temp Git repo with sample settings.py and tests. init/scan; register task with file_exists and literal criteria plus authorized test; create snapshot; modify protected file and create new file; mark reported_complete; diff detects changes; verify failed test gives failed not verified; privacy scanner masks synthetic credential; handoff open scope includes failed task, rule and evidence; preview shows exact bytes, approval then Markdown/JSON files created; restart and history persists. Change relevant source and show stale prior success; denied command not executed. Run ordinary non-Git folder scenario. Test raw secret absence in all persisted bytes (including SQLite journal/WAL) with synthetic fixtures. Verify no user source modifications.

## Gate checklist
Each initial feature ID has real implementation and test mapping; critical security preview/staleness guards implemented (not full later features). All required tests pass; skipped tests explicitly explained and approved, no unsupported compatibility claims. Reproducible install and example; privacy tests pass; documentation accurate; package artifact and license reviewed; public files scanned for secrets; owner reviews release. If blocked, report NOT READY; do not publish. No coverage percentage claim unless measured; prioritize meaningful assertions over count. Manual checks must be labeled manual and actual.
