# Interface specification

## CLI v0.1.0
English default; Korean via --lang ko. Rich human output, plain fallback for non-TTY, --no-color and NO_COLOR, narrow terminal vertical rows. Status words independent of colors. Errors contain cause and suggested remedy without secrets. JSON mode emits exactly one JSON document to stdout, no banners/progress; diagnostics stderr. Global options before subcommand: --project PATH, --lang en|ko, --json, --quiet, --verbose, --no-color; --help and --version. Quiet and verbose mutually exclusive. Root command contextdocket; no cdk alias until verified.

| Command | Behavior |
|---|---|
| init [--name NAME] | initialize local state idempotently |
| scan | metadata scan; no project code executed |
| status | project/branch/scan coverage/tasks/verification/warnings |
| task add TITLE --instruction-file PATH --priority high | create task; instruction from explicit approved file or prompt, sanitized |
| task list | show task ID, title, priority, progress and verification separately |
| task show ID | show instructions, criteria, files and evidence |
| task update ID --status reported_complete | update reported status; no automatic verification |
| task criterion add ID --type file_exists --path PATH | register typed condition; support literal_contains, file_changed, test_result |
| task evidence ID | record explicit evidence origin and criterion reference |
| verify [--task ID] | evaluate read-only checks; no test execution by default |
| verify --task ID --run-tests | display exact approved argv, cwd and timeout; ask approval per run; fail noninteractive unless separately explicit authorization design reviewed |
| snapshot create | snapshot metadata and task state |
| snapshot list / show ID | list or inspect snapshots |
| diff [--base ID] | compare selected/latest baseline against current state |
| lock add --path PATH --reason TEXT | record protected file/directory baseline |
| lock list / check / remove ID | view, check or deactivate with explicit confirmation |
| privacy scan | show sanitized type/path/line, never match value |
| handoff | build approved export, default standard/universal/both, open scope |
| history [--id ID] | inspect previous export metadata or sanitized document |
| config get/set KEY [VALUE] | validated configuration; reject secret values |
| doctor | Python/Git/storage diagnosis; no network |

Handoff options: --target codex|claude|cursor|universal; --scope all|open|task (task requires --task ID); --profile compact|standard|detailed; --format md|json|both; --preview; --output PATH; --max-chars N. Preview prints final sanitized payload or offers exact read-only view, never exports. Interactive export must display review and require confirmation; noninteractive initial export requires explicit approval of a matching preview digest (e.g. --approve-digest HASH), not an implicit yes. Include all required warnings and mandatory provenance. No raw source in default; optional explicit approved selected excerpts may be deferred, no full source in initial version. No clipboard in CLI initial. Exit codes proposed: 0 success, 1 validation failure, 2 usage/config error, 3 protected path change, 4 unsafe export blocked, 5 operational failure, 6 incomplete/unknown verification. When multiple conditions exist use documented precedence 5 > 4 > 3 > 1 > 6; command-specific codes, not silent success. Help and JSON contract documented. Explicit consent cancellation yields clear non-success, no files.

## 14 CLI output types
01 help; 02 init; 03 scan; 04 status; 05 task list; 06 task detail; 07 verify; 08 snapshots; 09 diff; 10 lock; 11 privacy; 12 handoff; 13 history; 14 config/doctor. No fabricated counts. Show unknown and omitted entries. Example (synthetic only):
```
CONTEXTDOCKET v0.1.0
Workspace: example-app   Branch: main
TASK-0002  Settings persistence  reported_complete / failed
  PASS  File exists: src/settings.py
  FAIL  Required test (observed exit 1)
Next: contextdocket task show TASK-0002
```

## GUI future (target v0.5.0, no initial GUI implementation)
One workbench, same local services/DB. Graphite dark: #15171B background, #20232A panel, #2D323B borders, #9DB5CB accent, #E8EBEF text. Porcelain light: #FAFAFB panel, #F1F2F4 background, #DADDE3 borders, #57718C accent, #292F38 text. Same structure for both, system mode supported. Semantic status green/amber/red + text/icons. 4–6px radius, minimal shadows, thin consistent icons, OS UI font and monospace for code; 13–14px body, 11–12px secondary, 18–22px headings. 1280x800 reference, 900x600 target, no clipping. Top 36px, activity rail 44px, left navigator default 208px, right inspector default 300px collapsible, status 24px. Resizable sidebars, right hidden with no selection. No duplicate navigation; rail selects section, navigator lists records/subviews. No giant dashboard cards.

18 views: GUI-01 startup/open/recent; 02 overview (status, problem tasks, changes); 03 scanner tree and stack; 04 ledger list/filter; 05 task detail (original request, conditions, evidence, history); 06 task editor; 07 verification results; 08 evidence details; 09 snapshots; 10 diff (A/M/D, Git hunks where available, hash-only otherwise); 11 constraints; 12 privacy; 13 handoff settings (target, scope, profile, sections, format); 14 editable Markdown preview with provenance; 15 export/copy; 16 history; 17 preferences; 18 diagnostics. All actions connect to real services; no simulated buttons. Editing generated preview does not change observed evidence; rescan final text and reconfirm. Source inclusion explicit opt-in only with review; never mandatory.

Keyboard: Ctrl+P search, Ctrl+Shift+P palette, Ctrl+O open, Ctrl+Shift+O scan, Ctrl+N task, Ctrl+Shift+V verify, Ctrl+Shift+D diff, Ctrl+Shift+H handoff, Ctrl+S save, Ctrl+B left sidebar, Ctrl+Alt+B right, Ctrl+, settings, F1 help, Esc dismiss. macOS platform equivalents and collision review. Context menus: project open/scan/settings; file open/copy/path/protect; task edit/status/verify/handoff; evidence view/recheck; constraint edit/rebaseline/remove; snapshot view/compare/delete; handoff view/copy/export/delete. Confirm destructive management operations, never delete source. Settings: general, appearance, project, tasks, verification, handoff, security, history, shortcuts, about. No keyboard traps, keyboard navigation and text-based status. GUI not part of v0.1.0 gate.
