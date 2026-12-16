"""Synthetic CLI walkthrough. Only creates a new directory."""

import json
import subprocess
import sys
from pathlib import Path


def create(root: Path):
    root.mkdir()

    def run(*args, code=0):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-m",
                "contextdocket",
                "--project",
                str(root),
                "--json",
                *args,
            ],
            capture_output=True,
        )
        if result.returncode != code:
            raise RuntimeError((args[0], result.returncode, result.stderr))
        return json.loads(result.stdout)

    (root / "app.py").write_text("def total(values):\n    return sum(values)\n")
    (root / "settings.py").write_text("LIMIT = 10\n")
    run("init")
    run("scan")
    run(
        "task",
        "add",
        "Add CSV export",
        "--instruction",
        "Create export.py",
        "--requirement",
        "Export totals",
        "--file",
        "export.py",
    )
    run("task", "add", "Implement totals", "--file", "app.py")
    run(
        "task",
        "add",
        "Document CLI usage",
        "--description",
        "api_key=" + "synthetic" + "Sample987",
    )
    for key, path in (("TASK-001", "export.py"), ("TASK-002", "app.py")):
        run("task", "criterion", "add", key, "--type", "file_exists", "--path", path)
        run("task", "update", key, "--status", "reported_complete")
    run(
        "task",
        "evidence",
        "add",
        "TASK-002",
        "--type",
        "file",
        "--path",
        "app.py",
        "--criterion-id",
        "2",
    )
    run("lock", "add", "Preserve limit", "--path", "settings.py")
    run("snapshot", "create", "--name", "Before edit")
    (root / "settings.py").write_text("LIMIT = 20\n")
    run("diff")
    run("lock", "check", code=3)
    run("verify", code=1)
    preview = run("handoff", "--scope", "all", "--preview")
    print(preview["files"]["HANDOFF.md"])
    print(preview["files"]["PROJECT_STATE.json"])
    print(
        "Review both files, then use handoff --scope all --approve-digest",
        preview["approve_digest"],
    )


if __name__ == "__main__":
    create(Path(sys.argv[1]))
