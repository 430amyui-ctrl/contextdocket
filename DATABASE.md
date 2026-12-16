# Storage and database contract

```
project/.contextdocket/
  config.toml
  state.db
  snapshots/
  validations/
  handoffs/
  logs/
  backups/     # reserved for future backup feature
```
Default .contextdocket ignored by scanner; advise user to exclude entire directory from Git; no automatic .gitignore changes. State is local and not encrypted by default; restrict permissions where supported, document OS limitations. No source file contents or raw secrets in management files. Sanitize user-entered instructions and captured metadata before persistence. Use project-relative paths; avoid exporting absolute home paths. Canonical records in SQLite; optional sanitized JSON reports in subdirectories, not competing sources of truth.

## Tables (initial contract; implement migrations, constraints, indexes)
| Table | Fields (minimum) |
|---|---|
| projects | id PK, name, created_at, updated_at |
| tasks | id PK (TASK-0001), project_id FK, title, original_instruction, priority, status, revision, created_at, updated_at |
| requirements | id PK, task_id FK, text, ordinal |
| acceptance_criteria | id PK, task_id FK, type, params_json, required, revision, ordinal |
| task_files | task_id FK, relative_path, composite PK |
| evidence | id PK, task_id FK, criterion_id nullable FK, origin, kind, sanitized_detail, relative_path, line, commit_id, input_fingerprint, created_at |
| validation_runs | id PK, project_id FK, started_at, ended_at, snapshot_id nullable, status |
| validation_results | id PK, run_id FK, criterion_id FK, criterion_revision, outcome, evidence_id nullable FK, message, input_fingerprint |
| constraints | id PK, project_id FK, text, active, created_at, revision |
| protected_files | constraint_id FK, relative_path, kind, baseline_hash, baseline_status; composite PK |
| snapshots | id PK, project_id FK, created_at, commit_id, coverage_json, fingerprint, task_state_json |
| snapshot_files | snapshot_id FK, relative_path, kind, size, sha256 nullable, scan_status; composite PK |
| handoffs | id PK, project_id FK, created_at, target, scope, profile, format, relative_output_path, hashes_json, schema_version, status |
| events | id PK, project_id FK, entity_type, entity_id, event_type, sanitized_detail, created_at |
| preferences | optional future global settings; initial config.toml authoritative, no duplicate mutable values |

FK constraints ON, transactions, parameterized SQL, UNIQUE constraints where appropriate; use schema_version via PRAGMA user_version, migration tests and fail gracefully for newer unsupported schema. UTC ISO 8601 times; monotonic task IDs allocated in transaction; no reuse. Keep historical criterion revisions/results; no destructive migration without user approval. Verification derived from current criteria and evidence, not editable status. Avoid storing arbitrary raw logs. Record partial/failed scans separately. Database errors never silently initialize over existing data.

## Enums
Task status pending / in_progress / reported_complete / blocked / reopened / cancelled. Priority low / medium / high. Verification verified / partial / failed / unverified / stale. Criterion outcome pass / fail / pending / error / stale. Error is not pass. Origin observed / imported / user_reported. Cancelled excluded from open scope. `verified` means specified checks passed, not full behavior guarantee.

## TOML example (proposed)
```toml
schema_version = 1
language = "en"
[project]
name = "example-app"
[scan]
max_files = 20000
max_text_bytes = 1048576
max_depth = 40
exclude = ["vendor/"]
[handoff]
target = "universal"
format = "both"
profile = "standard"
max_chars = 20000
[privacy]
include_source = false
```
CLI explicit option > project config > defaults. Unknown/invalid keys produce actionable error; denylist cannot be disabled by project content. No credentials in config. Atomic config write. Config and all stored strings pass privacy rules.
