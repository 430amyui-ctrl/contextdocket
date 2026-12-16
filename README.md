# CONTEXTDOCKET

**Continue with evidence, not assumptions.**

A local-first CLI for AI-assisted development. Check whether reported work meets recorded acceptance criteria, detect edits to protected files, and hand off the evidence as reviewed Markdown and JSON.

[한국어](README.ko.md) · [PyPI](https://pypi.org/project/contextdocket/) · [GitHub Release v0.1.0](https://github.com/430amyui-ctrl/contextdocket/releases/tag/v0.1.0) · [MIT](LICENSE)

[Public roadmap](ROADMAP.md) · [Discussions](https://github.com/430amyui-ctrl/contextdocket/discussions) · [Projects](https://github.com/users/430amyui-ctrl/projects/1)

![Actual CONTEXTDOCKET CLI output from a synthetic demo. A reported completion fails verification, a protected file changes, and both handoff files are saved and checked.](docs/media/cli-demo.gif)

[Read the demo transcript](docs/media/demo-transcript.txt)

## Install and try it

Run these commands in a Python 3.11+ virtual environment. Choose an existing project folder for the next three commands.

```sh
python -m pip install contextdocket
contextdocket --version
contextdocket init
contextdocket scan
contextdocket handoff --target codex --preview
```

Use the [quick start](docs/QUICK_START.md) to register a task, check its acceptance criteria and save both handoff files after review. The demo uses a deliberately missing CSV export file.

## Three ways to use it

| Use case | What the demo shows |
|---|---|
| Check an AI completion report | TASK-001 was reported complete. Its required export.py does not exist, so verification reports failed. |
| Detect a protected change | LOCK-001 flags a change to settings.py against the recorded baseline. |
| Continue in another AI tool | Review and approve the Markdown and JSON files, then share them manually. Adapters support Codex, Claude Code, Cursor and a general-purpose format. |

Core features include a task ledger, local verification, snapshots and diffs, protected paths, and reviewed exports. See the [Python SDK](docs/PYTHON_API.md), [JSON schema](docs/JSON_SCHEMA.md), and [CI example](docs/GITHUB_ACTIONS.md) for integrations.

## Compatibility and feedback

[GitHub Actions](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664342) passed 10 jobs covering Windows and Ubuntu with Python 3.11–3.15. macOS jobs were cancelled before they ran because no hosted runner was assigned. macOS remains unverified.

Use [GitHub Issues](https://github.com/430amyui-ctrl/contextdocket/issues/new/choose) for bugs or suggestions. Include the CLI and Python versions, OS, and a minimal synthetic reproduction. For patches and translations, see [CONTRIBUTING.md](CONTRIBUTING.md). For security issues, read [SECURITY.md](SECURITY.md) and keep vulnerability details and sensitive data out of public issues. GitHub private vulnerability reporting has not been enabled.

## Install from a source checkout

Run these commands from the project root for a new installation. Installation may need network access. Skip this step if the virtual environment is ready.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
```

Set the path of an existing directory in PowerShell. Manually exclude .contextdocket/ from Git. Only this directory is created by init.

```powershell
$tool = ".\.venv\Scripts\contextdocket.exe"
$project = "C:\path\to\project"
& $tool --help
& $tool --project $project doctor
& $tool --project $project --lang en init --name demo
& $tool --project $project scan
& $tool --project $project --json scan
& $tool --project $project status
```

The default is English. Explicit --lang en or --lang ko overrides project settings. The name is saved on first init. Edit language and [scan] in .contextdocket/config.toml directly. For example, set exclude = ["vendor/", "*.local"]. Paths are project-relative. Mandatory exclusions always apply.

Use --verbose for inventory. JSON identifiers remain stable across locales. Exit codes are 0 for command success, 2 for usage/configuration and 5 for operational errors. Review partial, issues and omissions. Git ignore rules may be unavailable when Git is restricted. SQLite is unencrypted and secret detection can miss sensitive data. Review output before sharing. See the [feature status](docs/IMPLEMENTATION_STATUS.md).

## Task ledger

These synthetic examples reuse $tool and $project from above and assume an empty initialized workspace. Substitute the returned task and numeric criterion IDs. The last command deactivates the criterion.

```powershell
& $tool --project $project task add "Autosave" --priority high --instruction "Save on edit" --description "Editor" --requirement "Save" --requirement "Restore" --file src/editor.py
& $tool --project $project task list --sort priority
& $tool --project $project --json task show TASK-001
& $tool --project $project task update TASK-001 --status in_progress --priority critical
& $tool --project $project task criterion add TASK-001 --type file_exists --path src/editor.py
& $tool --project $project task criterion list TASK-001
& $tool --project $project task criterion update TASK-001 1 --optional --description "Review file"
& $tool --project $project task evidence add TASK-001 --type file --path src/editor.py --criterion-id 1
& $tool --project $project task evidence list TASK-001
& $tool --project $project task update TASK-001 --status reported_complete
& $tool --project $project status
& $tool --project $project task criterion remove TASK-001 1
```

- Use --instruction or --instruction-file on task add TITLE. The original defaults to the first title and is immutable. Use task update ID with --title, --priority or --status.
- Both support --description or --description-file, repeated --requirement and --file, or --files-from with one path per line. Updates replace supplied lists. Use --clear-files and --clear-requirements to empty them. Input files are project-relative UTF-8 up to 1 MiB. References can point to planned files.
- task list --sort created is the default. Use priority for critical, high, medium (default), low. Progress values are pending, in_progress, reported_complete, blocked, reopened and cancelled.
- Add or update criteria with --type, --path, --value, --description and --required (default) or --optional. Supply a path for file_exists and file_changed, path and value for pattern_match, and a description or related information for test_pass and manual_review. Registration runs no checks or commands.
- Evidence accepts --type file with --path, git_commit with --identifier (7–64 hexadecimal characters), test_result or manual_note with --description or --description-file. --criterion-id is optional. All entries are user_reported. Reporting completion alone grants no verification.
- Repeating init or performing the first write migrates existing databases to schema 5. Older clients cannot open it. Back up important data first. JSON and TOML remain version 1. Known sensitive lines are replaced by [REDACTED]. Detection is best effort. Do not enter credentials. Shell history and input files may retain them.

## Proof checks and context comparison

The first write or repeated init backs up schema 1, 2, 3 or 4 under .contextdocket/before-vN-random.bak before migrating to schema 5. Back up important data separately. Older clients cannot open upgraded workspaces and may report a generic storage error. Backups are plaintext. To recover, close all clients and use the backup as state.db alongside the existing config.toml in a separate copy. Preserve the original.

Synthetic commands below assume an initialized workspace with an existing task. Substitute real IDs and relative paths. Comparing two saved states requires a second snapshot.

```powershell
& $tool --project $project snapshot create --name "Before" --description "Baseline"
& $tool --project $project snapshot list
& $tool --project $project snapshot show SNAP-001
& $tool --project $project task criterion add TASK-001 --type file_exists --path app.py
& $tool --project $project task criterion add TASK-001 --type file_changed --path app.py --value SNAP-001
& $tool --project $project task criterion add TASK-001 --type pattern_match --path app.py --value "save" --mode contains --ignore-case
& $tool --project $project verify
& $tool --project $project --json verify --task TASK-001
& $tool --project $project verification-history TASK-001
& $tool --project $project diff
& $tool --project $project diff --from SNAP-001
& $tool --project $project diff --from SNAP-001 --to SNAP-002
```

For file_changed use --value with an explicit snapshot ID or 64-digit SHA-256. Missing baselines stay pending. For pattern_match use --mode contains, absent or regex with optional --ignore-case. Restore --case-sensitive on update. Regex limits are 128 characters, 256 KiB input and one second in a separate process. Groups, braces, alternation, backreferences and excessive repetition are restricted. A text match proves no runtime behavior.

Default verification runs no project code. Use the test examples only on trusted projects. --allow-tests displays argv, directory, timeout and output limit for each registered .py target and requires interactive YES every time. Noninteractive execution is refused. Tests can write files and contact networks. There is no sandbox or guaranteed descendant isolation.

```powershell
& $tool --project $project task criterion add TASK-001 --type test_pass --path tests/test_app.py --value test_save
& $tool --project $project verify --task TASK-001 --allow-tests --timeout 30
& $tool --project $project import-junit TASK-001 4 --path report.xml
& $tool --project $project task criterion add TASK-001 --type manual_review --description "Layout"
& $tool --project $project manual-review TASK-001 5 --result passed --reviewer Reviewer --note "Layout checked"
& $tool --project $project verify --task TASK-001
```

- Install pytest separately in the active Python environment. test_pass uses --path for a project .py file. Optional --value selects a function or Class::method. No shell strings. Default 30 seconds, range 1–120, output cap 256 KiB. Only system and temp path variables are inherited. Plugin autoload, caches and project pytest settings are disabled. No raw logs are saved.
- JUnit imports count testcase elements from UTF-8 XML up to 1 MiB as external evidence. Imported or user-reported success never grants a pass. Old pytest passes are not reused by verify. manual-review records an explicit passed, failed or pending human decision without identity authentication.
- verified requires at least one required criterion and all required checks passing. A required failure gives failed, some passes give partial, no confirmed required results give unverified. Relevant file or criterion changes produce stale. Test and human checks also track the eligible inventory and hashes, so unrelated changes may invalidate results. Exclusions and arbitrary dependencies are outside coverage. Historical results describe their original run.
- Snapshots cannot restore source. diff defaults to the latest snapshot against current files. Unreadable, excluded or unhashed comparisons are unavailable. Without Git only hashes and task changes are compared.
- Exit 0 success, 1 required failure, 2 usage/configuration, 5 check or operational error, 6 incomplete or unverified. Optional warnings do not change the required verdict. --json writes one document to stdout. Approval prompts use stderr.

## Constraint Lock and Privacy Shield

Reuse $tool and $project from the local setup. These synthetic examples assume existing targets and a task. Substitute the actual paths and IDs. Run only the commands you need. Rebaseline replaces a baseline and remove disables a rule after confirmation.

```powershell
& $tool --project $project lock add "Keep offline support"
& $tool --project $project lock add "Keep logo" --path assets/logo.svg --description "Brand asset"
& $tool --project $project lock add "Keep settings" --directory src/settings --task TASK-001
& $tool --project $project lock list --all
& $tool --project $project lock show LOCK-002
& $tool --project $project lock check
& $tool --project $project lock check --id LOCK-003
& $tool --project $project lock update LOCK-002 --title "Keep existing logo"
& $tool --project $project lock rebaseline LOCK-002
& $tool --project $project lock remove LOCK-002
& $tool --project $project privacy scan
& $tool --project $project privacy scan --path src/config.py
& $tool --project $project --json privacy scan
```

- lock add TITLE creates a manual instruction. Specify either --path or --directory for an existing project-relative target. Optional --task limits scope. Use --description for details. Update only changes --title or --description. Lists default to active rules.
- SHA-256 comparison never changes permissions or restores files. Registration rejects incomplete inventories, including excluded, sensitive, unreadable and over-limit items. Instructions require human review.
- rebaseline and remove display a preview on stderr and require interactive YES. A changed preview aborts replacement. lock show includes prior hashes and times. check records the latest check only. status and task show inspect live targets. diff includes current_rules for the live workspace even when comparing two historical snapshots.
- privacy scan checks local UTF-8 text. --path respects mandatory and configured exclusions. Excluded directories may count as a single entry. Multiple types on one line count separately. Source files remain unchanged. Only scan summaries are stored. Existing records are screened on output without bulk database or backup cleanup.
- Exit 0 success, 1 required check failed, 2 invalid input, schema or missing consent, 3 protected change, 4 sensitive finding or blocked inspection, 5 unsafe path or operational error, 6 unresolved checks. eligible_only covers inspected content only.
- SQLite and backups are plaintext. Use a compatible client or a separate restored copy on schema mismatch. See [security limitations](SECURITY.md).

## Reviewed handoffs

After installation, run the first two lines below from this checkout with a **new** Demo folder. The synthetic example runs init, scan, task registration, a protected edit, diff and verify. Expect a missing export.py despite a completion report, verified app.py, pending documentation, a masked synthetic assignment and a changed limit. Read both previews before replacing REVIEWED_TOKEN with the full timestamp and digest printed by the script. See [actual Markdown](examples/HANDOFF.md) and [actual JSON](examples/PROJECT_STATE.json). Times, IDs and hashes vary by workspace.

```powershell
$project = ".\Demo"
.\.venv\Scripts\python.exe examples\demo.py $project
$tool = ".\.venv\Scripts\contextdocket.exe"
& $tool --project $project handoff --scope all --approve-digest REVIEWED_TOKEN
& $tool --project $project history
& $tool --project $project history show HANDOFF-001
& $tool --project $project --lang ko handoff --task TASK-001 --preview
& $tool --project $project --json handoff --scope open --target codex --max-chars 12000 --preview
& $tool --project $project handoff --profile detailed --split --preview
& $tool --project $project config
& $tool --project $project config set format both
& $tool --project $project config get format
```

- In an initialized workspace, handoff in an interactive terminal shows the review and requires YES. With redirected streams or --json use --preview, inspect files and approve_digest, then repeat the same options with --approve-digest TOKEN instead of --preview. The token expires in 30 minutes. Review again after any change. Never blindly pipe approval. Transfer documents manually.
- Defaults in config are target universal (codex, claude, cursor), scope open (all, task with --task ID), profile standard (compact, detailed), format both (md, json), language from TOML (en or ko), output .contextdocket/handoffs and max_chars 1000000 (1–1000000 Unicode characters per file). Use config set KEY VALUE. CLI overrides stored SQLite preferences, then built-ins apply. Use --lang before the command. Other overrides are --target, --scope, --profile, --format, --output and --max-chars. --task selects task scope. Open excludes cancelled and verified reported completions.
- Standard omits the full inventory and snapshot index. Compact further reduces prior checks, structure and change detail. With detailed, --split adds six focused Markdown files. The budget applies to the shared model. See privacy.omitted for counts. Required rules and current failures can make a small budget impossible. No token estimates.
- Each save creates HANDOFF-NNN under the selected directory. Choose safe project-relative paths. Custom directories may appear in subsequent scans. For an existing external directory explicitly use --allow-external --output ABSOLUTE_DIRECTORY during review and approval. Supply --output again on history show. No absolute path in history. Review files before sharing. History reports integrity and past state, never replays content.
- For handoff, history and config, 0 means the requested operation succeeded even when the document reports failed checks. 2 covers usage, schema, budget, cancellation or stale approval. 4 blocks unsafe output. 5 covers unsafe paths, collisions, cleanup and I/O. Processing stops at the first failed gate. Codes 1, 3 and 6 remain check outcomes on their respective commands.
