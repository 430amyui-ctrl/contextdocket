# CONTEXTDOCKET v0.1.0

CONTEXTDOCKET tracks development evidence, checks acceptance criteria and protected paths, and exports reviewed handoffs for work across AI coding tools.

- Record requirements, task status, verification evidence and snapshot comparisons locally.
- Export approved Markdown and JSON handoffs using Universal, Codex, Claude Code or Cursor guidance.
- Integrate with the Python SDK, public Project State JSON schema and CI examples.
- English and Korean CLI output. MIT License.

The [compatibility workflow](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664342) passed all 10 Windows and Ubuntu jobs for Python 3.11–3.15. The 5 macOS jobs were cancelled before execution because GitHub did not assign hosted runners. macOS remains unverified. The [package check](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664365) passed the build, metadata checks and independent installations.

Once v0.1.0 appears on PyPI, install it with:

~~~sh
python -m pip install contextdocket==0.1.0
contextdocket --version
~~~

See the [quick start](https://github.com/430amyui-ctrl/contextdocket/blob/v0.1.0/docs/QUICK_START.md) and [security limits](https://github.com/430amyui-ctrl/contextdocket/blob/v0.1.0/SECURITY.md) before sharing a handoff. Project data stays local during ordinary CLI use. Review and approve each export.
