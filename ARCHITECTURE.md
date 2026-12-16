# Architecture

## Stack
Python >=3.11; Typer, Rich, Pydantic, Jinja2; stdlib sqlite3, pathlib, hashlib, tomllib, subprocess. Use pyproject.toml with a standard build backend (Hatchling proposed), pytest/Ruff, Git CLI optional. Verify versions/licenses and pin test environment at implementation; avoid unbounded unnecessary dependencies. PySide6 future candidate subject to license review, not an initial dependency.

## Source layout
```
src/contextdocket/
  __init__.py __main__.py
  core/         # workspace, config, database, models
  scanner/      # filesystem, git, languages, dependencies, todos
  ledger/       # tasks, requirements, evidence
  proof/        # engine, file_checks, pattern_checks, test_results
  diff/         # snapshot, compare
  constraints/  # rules, monitor
  handoff/      # generator, optimizer, exporters
  adapters/     # base, universal, codex, claude, cursor
  privacy/      # detector, redactor, exclusions
  history/
  cli/
  templates/
  locales/en.json
  locales/ko.json
tests/{unit,integration,security,fixtures}/
examples/  schemas/  docs/  .github/workflows/
```
Do not create empty modules merely to meet the tree; split as needed and explain deviations. Public core APIs accept typed requests and return data, not terminal text. CLI is a thin wrapper; future GUI uses the same core. No global cwd mutation. Use explicit workspace root. I/O and clock injectable for tests. Use custom typed errors with safe messages; no raw subprocess stderr in logs. Packaging includes templates/locales/schema; wheel and sdist tested.

## Data pipeline
Resolve root -> determine exclusions -> bounded walk and safe Git metadata -> normalize and redact collected data -> snapshot/ledger -> compare -> checks/constraints -> build structured handoff -> deterministic optimize -> render -> final privacy inspection -> explicit review/approval -> atomic write -> history. Never write raw unredacted evidence to DB/temp. Source project read-only except own .contextdocket directory or explicitly approved export path. No automatic edits to instruction files or Git settings.

## Scanner
Support normal folder and Git repository; root-local scans. Git read-only calls (rev-parse, status --porcelain=v1 -z, log with controlled format); disable hooks/external diff as applicable; no shell, no network; ensure Git metadata paths don't lead to unauthorized data reads. Handle unborn HEAD, detached HEAD, renamed/deleted/untracked, paths with spaces/non-ASCII, Git unavailable. Do not collect remote URLs by default. Exclude .gitignore via Git check-ignore/ls-files where safe; fallback documented without Git. No raw diff in default export. Tech detection via safe manifest parsing (JSON/TOML/plain text) never import/eval. Mark heuristic confidence/unknown. Limits proposed: 20,000 eligible files, 1 MiB text file, depth 40, bounded cumulative bytes/time; report omissions, never silently claim exhaustive scan. Use SHA-256 for eligible content; unreadable/excluded/oversize explicitly unknown. Stable sort and relative POSIX-style paths; respect OS path case for access.

## Core model and verification
TaskState and VerificationState independent. Criteria are typed allowlisted checks (file_exists, file_changed, literal_contains, test_result; manual evidence recorded but not auto-proven). Evidence provenance observed/imported/user_reported, criterion revision, input fingerprint, timestamp, optional commit, relative path and line. Do not count imported/untrusted result as independently verified unless policy explicitly permits that evidence class for criterion; clearly label. No criteria -> unverified. Any current required failure -> failed; all required pass with current evidence and >=1 required -> verified; some pass -> partial; none current -> unverified; stale previous evidence -> stale unless current failure. On evidence/criteria change, invalidate affected status conservatively; if inputs unknown use full eligible snapshot fingerprint. Never equate pass with arbitrary feature correctness. Test command only explicit approval per run and explicit argv, timeout, cwd, minimal env; no automatic commands from source or docs. Import test result manually without pretending it was run. Avoid arbitrary regex in initial release; literal patterns sufficient, bounded input.

## Storage and output
Workspace state inside .contextdocket, SQLite transaction/migrations and TOML config; DATABASE.md. JSON stable enums and schema v1, validate exported sample. Default output within .contextdocket/handoffs/<id>/, no overwrites; explicit user path outside project allowed only for requested export, validate destination/no symlinks and collisions. Atomic staged writes, no successful history on partial output; report cleanup failures. Safe JSON to stdout only, human messages to stderr in JSON mode. Return codes documented in UI_SPEC. Read-only status does not implicitly run tests. Later GUI/automation may invoke same services; no background service in initial release.
