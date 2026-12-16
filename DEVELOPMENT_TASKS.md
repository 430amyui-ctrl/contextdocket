# Development execution guide (human-gated)

## Before coding
Read all specifications and AGENTS.md. Inspect directory and git status, check Python/Git versions, create a short plan with risks. If empty project, scaffold src layout; if existing unrelated code, stop and report. No public repo creation/push/publish. Use a local venv; do not change system Python. Review dependencies and name availability before external release. Create docs/IMPLEMENTATION_STATUS.md (130 IDs, all planned until demonstrated), docs/DEV_LOG.md, actual changelog. SECURITY.md applies from first file scan, not only phase D. Stop after requested phase.

### PHASE 05-A / 0.0.1 — foundation and scanner
Implement packaging, core config/root safety and database migration bootstrap, CLI init/scan/status/doctor/help/version, WS-01..04, RS-01..08, PR-01/03, foundational PS-01/04/05 and bounded safe sanitized scans; no raw text persistence, protect secret outputs from first phase (PS-02/03/06 foundations). Basic locales/JSON/no-color. Repository and normal folder fixtures. Tests T01,T02,T07 relevant subset,T09. Output working CLI and actual report. Do not start ledger implementation yet. If no Git, graceful fallback. Document partial IDs.

### PHASE 05-B / 0.0.2 — ledger
Implement TL-01..08, schema migrations and persistent status/criteria/evidence, task CLI, user content sanitization, unit/integration tests T03 and privacy regression. Do not set verified directly. Keep reported status separate. Existing init/scan tests remain passing.

### PHASE 05-C / 0.0.3 — proof and diff
PC-01..07, CD-01..04, HI-02; snapshot/diff/verify CLI; typed checks, result origin, authorization, fingerprint and minimum stale guard. Manual/test import clearly labeled. T04,T05, security tests for denied commands. No arbitrary source execution. Unknown paths never treated as deleted.

### PHASE 05-D / 0.0.4 — rules and privacy
CL-01..06, PS-01..07 complete; lock/privacy commands; protected directories and baseline changes, sanitized content persistence, path and final-payload safety primitives. T06,T07. Preserve current rules, explicit remove approval, no source edit. Integration of final export scan validated in E.

### PHASE 05-E / 0.0.5 — handoff and adapters
HE-01..06, CO-01..04, AA-01..04, HI-01..03, PR-01..05 complete; handoff/history/config CLI, templates and locales, JSON schema, exact preview approval guard, deterministic output, mandatory warnings, history transaction. T08,T09 and end-to-end T07. All initial IDs reviewed, unimplemented disclosed. No direct AI service integration.

### PHASE 06 — integration and verification
Complete outstanding initial IDs; all T01..T10; build artifacts and fresh installation; OS CI matrix; test synthetic demo; privacy review; dependency licenses; docs and changelog update. Provide actual evidence, skipped or unavailable checks. No claims beyond results. Owner review before version bump to public candidate.

### PHASE 07 — release preparation only
Check repo/package name and license owner; prepare real README, contribution guide, security reporting contact, CI, issue templates, wheel/sdist, release notes, synthetic examples. Verify clean diff and no private data. Do not push or publish until explicitly approved; after approval use legitimate user account and scoped credentials; never request passwords or put tokens in repo. Give manual commands for any unavailable action.

## Report format after each phase
- Version and gate: PASS / BLOCKED / PARTIAL; feature IDs completed, partial, planned; tests mapped to each ID.
- Changed files and reason; runnable commands; exact test/lint outputs summarized with exit codes/counts; skipped and environment details.
- Security review, unresolved defects and limits; no invented results or placeholder success.
- Next phase prerequisites; stop and await user instruction.

## Initial task to Codex
Only PHASE 05-A. Read all documents, report conflicts, implement safe foundation and scanner with actual tests. Do not implement GUI, future features, or publish. If task too broad, complete a coherent tested subset and report remaining IDs, not fake completion.
