# CONTEXTDOCKET

**Continue with evidence, not assumptions.**

CONTEXTDOCKET is an MIT-licensed, local-first CLI for AI development handoffs. Record tasks and acceptance criteria, distinguish reported completion from checked results, detect protected file changes, and review a handoff before exporting Markdown and JSON.

## Install from PyPI

```sh
python -m pip install contextdocket
contextdocket --version
```

Python 3.11 or later is required. Windows and Ubuntu passed CI on Python 3.11–3.15. macOS has yet to be verified.

## Start from a project folder

```sh
contextdocket init
contextdocket scan
contextdocket handoff --target codex --preview
```

The CLI includes guidance for Codex, Claude Code, Cursor and a generic handoff. You choose what to share after reviewing the export. The Python SDK and versioned JSON schema support local integrations.

[GitHub and live CLI demo](https://github.com/430amyui-ctrl/contextdocket) · [Releases](https://github.com/430amyui-ctrl/contextdocket/releases) · [Quick start](https://github.com/430amyui-ctrl/contextdocket/blob/main/docs/QUICK_START.md) · [한국어](https://github.com/430amyui-ctrl/contextdocket/blob/main/README.ko.md) · [Issues](https://github.com/430amyui-ctrl/contextdocket/issues) · [Security](https://github.com/430amyui-ctrl/contextdocket/blob/main/SECURITY.md)
