# Roadmap

**Earlier local milestone 2026-12-16** · Phase 05-E passed locally with CPython 3.15.2 on Windows. Version 0.0.5 integrates reviewed handoffs, current constraints and export screening. The 66 initial feature IDs have local verification. Release and compatibility gates remain open.

### Phase 05-F · 0.0.6 local development

Public data schema v1, local Python SDK, reviewed examples, CI workflows, contribution and release preparation are available in the local checkout. Windows testing is recorded in the development log. Hosted tests, environment checks, filesystem review and release approval remain phase gates.

Phase 06 covers a final regression run, publication and license review, and empty private GitHub repository setup. Phase 07 covers the approved public v0.1.0 release and PyPI distribution. Broader compatibility testing, smaller fixes and usability improvements move to public follow-up releases. Phases 08–10 cover outreach, real adoption, contributions and maintenance, then a possible Codex for OSS application. Eligibility and selection remain unconfirmed.


**Earlier local milestone 2026-12-16** · Phase 05-D passed on Windows with Python 3.15.2. Schema 4 stores advisory rules and inspection summaries. CL-06 and PS-07 await handoff integration in 05-E. No public release.

**Earlier local milestone 2026-12-16** · Phase 05-C passed on Windows with Python 3.15.2. Version 0.0.3 adds proof checks, snapshots and comparisons with schema 3. Phase 05-D followed in 0.0.4. No release.

**Earlier local milestone 2026-12-16** · Phases 05-A and 05-B passed on Windows with Python 3.15.2. Schema 2 stores tasks and reported evidence. Automated verification and comparison followed in 05-C. No public release.

| Version | Scope | Gate |
|---|---|---|
| 0.0.1 | project init/config, scanner, CLI skeleton | real scan and fixtures |
| 0.0.2 | SQLite, task ledger | persistence and state separation |
| 0.0.3 | proof, snapshot/diff | observed/claimed distinction, stale guard |
| 0.0.4 | constraints/privacy | unsafe export prevention and path checks |
| 0.0.5 | handoff, optimizer, adapters, history | reproducible reviewed output |
| 0.1.0 | initial 66 IDs and release gates | tests and owner approval |
| 0.2.0 | deeper code analysis and validation | actual user needs |
| 0.3.0 | session ingestion and expanded adapters | format/privacy review |
| 0.4.0 | user-facing automation and GitHub Actions | safe opt-in |
| 0.5.0 | GUI, 18 views target | same core, usability tests |
| 0.6.0 | multi-project and advanced history | data migration review |
| 0.7.0 | external APIs/MCP | explicit permissions |
| 0.8.0 | plugins/extensions | trust boundary |
| 0.9.0 | stabilization | feedback and regression tests |
| 1.0.0 | stable release | documented compatibility |

Future releases are targets, not commitments or completed features. Early public release can be approved separately if scope transparently reduced. After real release, gather genuine issues and feedback, fix bugs, document reproducible cases, maintain sustainable cadence. Apply for Codex for OSS using truthful repo and contributor data only; approval not guaranteed. No fabricated activity or paid/automated artificial stars.
