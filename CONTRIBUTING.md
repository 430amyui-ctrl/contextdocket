# Contributing

After the official repository opens, clone its verified URL and create a focused branch with git switch -c contribution/topic. In the checkout, create a Python 3.11+ virtual environment and run python -m pip install '.[dev]'. See the quick start for activation-free shell commands.

Run python -m pytest -q, python -m ruff check . and python -m ruff format --check . Use synthetic regression fixtures. Keep code and public APIs typed where practical. Keep criteria, evidence and reported status distinct. Use the feature proposal and bug templates to provide reproducible context. In a pull request, show actual results and disclose compatibility or security effects. If you use AI assistance, you are responsible for reviewing every change and verifying the reported results.

For translation, change English and Korean keys together and preserve machine identifiers and commands. Keep one topic per change. Contributors retain rights in their original work and should submit only material they may contribute under the project's confirmed license. Disclose third-party material and license obligations. See [LICENSE](LICENSE) for the MIT notice. [Governance](GOVERNANCE.md) · [Security](SECURITY.md)
