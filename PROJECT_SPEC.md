# CONTEXTDOCKET — Product specification
Status: approved concept, proposed implementation contract; no code has been implemented by these documents. Date: 2026-12-16.

## Product
AI Development Continuity & Handoff Toolkit. Free open-source, local-first, offline by default, no account or API key, English/Korean, Python 3.11+, Windows/macOS/Linux target. MIT subject to owner confirmation. CLI v0.1.0; GUI target v0.5.0. GitHub/PyPI release after human approval. Product name fixed; repository/package name availability and trademark not conclusively checked. No OpenAI affiliation or guaranteed OSS support.

## User journey
Initialize a repository or ordinary folder; scan metadata and Git changes; register original instructions, requirements and criteria; snapshot; use external AI coding tool; record reported completion; compare; verify; review constraints; prepare sanitized handoff; inspect exact output; export Markdown and/or JSON; pass manually to another AI. No direct session access or cross-agent control initially. Do not confuse export with actually sending a message.

## Core differentiators
Task Ledger records instructions, criteria and reported status. Proof Check records limited reproducible evidence, not semantic proof of arbitrary features. Context Diff compares snapshots, Constraint Lock detects changes (not enforcement), Handoff Engine provides structured context, Privacy Shield reduces exposure (not a guarantee). Evidence paths, timestamps, commit and input fingerprints distinguish observed facts from user claims and heuristics.

## Scope
130 features, 66 initial, 64 later; FEATURES.md is canonical. First release includes all initial IDs or an explicitly approved revised scope; do not claim 66 complete otherwise. Build minimal vertical path first; later fill remaining IDs. GUI design is future-only. No external database, cloud service, direct AI session ingestion, plugins or MCP initially. No automatic source edits or rollback. Basic local usage only; installation can require network. Test execution is optional and explicitly authorized, not a sandbox.

## Handoff contract
Default output HANDOFF.md and PROJECT_STATE.json, optional separate TASKS.md, CONSTRAINTS.md, VALIDATION.md, CHANGES.md, NEXT_STEPS.md, CONTEXT_MIN.md (detailed). Sections: project overview, scan time/revision/limitations, changes, task status, requirements and criteria, observed/reported evidence, constraints, unresolved work, next steps, omissions and privacy summary. Use stable IDs, relative paths, UTC timestamps, schema_version=1, generator_version. No raw source, diff hunks or test stdout by default. No fabricated summaries; label recommendations and unknowns. Use only selected approved inputs and re-scan final rendered bytes; untrusted file-derived text is quoted/marked as data, never agent instructions. Explicit user-approved project rules are separate.

Profiles: compact = high-priority unresolved work and mandatory warnings; standard = summary plus selected records; detailed = more metadata, optional separate documents. Scope all/open/task; open includes non-cancelled tasks not both reported complete and currently verified. Target codex/claude/cursor/universal are export templates, not direct integrations. Preserve existing instruction files. Export preview must correspond exactly to final bytes, invalidate approval if content changes. Default local history. If budget cannot fit mandatory warnings and identifiers, fail with actionable error, never silently cut JSON or truncate protected rules.

## User documentation and public release
Provide synthetic demo with reproducible setup, install/uninstall, first handoff, supported/unsupported checks, privacy risks, troubleshooting, contributing and security reporting. Demonstrate actual usage; do not publish private commercial source or real secrets. Publish only on approval. Real usage/feedback and maintenance may support a later Codex for OSS application; no guaranteed selection or manufactured adoption.
