# Python SDK

Import contextdocket.api after local installation. Pass a path to an existing directory. SDK errors raise ContextDocketError with code and exit_code. Error messages omit caught input and OS details. Data is returned in Python dictionaries. The schema validator returns None on success. Exit codes 1, 3 and 6 are reported in successful check responses. Operational failures raise an exception and can carry exit code 2, 4 or 5.

| Function | Result and side effects |
|---|---|
| initialize(project, name=None, language=None) | Workspace summary. Creates management files or runs a backup-protected migration on explicit initialization. |
| analyze(project) | Bounded scan with exclusions and metadata only. Read-only. |
| list_tasks(project) | Task list with effective verification states. Read-only. |
| verify(project, task=None) | Checks and exit_code. Records verification in SQLite. Does not execute registered project tests. |
| check_constraints(project, task=None) | Active rules, summary and exit_code. Read-only. Does not change baselines. |
| status(project) | Workspace, validation, snapshots and handoff summary. Read-only. |
| preview_handoff(project, options=HandoffOptions()) | Exact sanitized files and approve_digest. Read-only. |
| export_handoff(project, approval_digest, options=HandoffOptions()) | Saves reviewed files, then records the export. Requires matching options, bytes and state. |
| validate_project_state(data) | Accepts an object or UTF-8 JSON text decoded as str. Local validation with no I/O on the input. |

HandoffOptions supports target, scope, task, profile, format, language, max_chars, output, split and external. Defaults follow the CLI. External output needs an explicit existing directory, external=True and verified approval. The signature expires in 30 minutes. Inspect the preview files before approving. Link checks, scan bounds, masking and final inspection apply throughout. See [security limits](../SECURITY.md).

~~~python
from contextdocket import api

project = "Demo"
print(api.analyze(project)["files"])
print(api.verify(project)["exit_code"])
draft = api.preview_handoff(project, options=api.HandoffOptions(format="both"))
api.validate_project_state(draft["files"]["PROJECT_STATE.json"])
~~~

Run the [installed SDK example](../examples/python_sdk/check.py) with --synthetic for an isolated smoke check or --project Demo for an existing project. On existing workspaces its process exit status follows verification.
