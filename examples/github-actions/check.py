"""Run metadata-only checks and emit a sanitized summary, never a workspace artifact."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

BASELINE = "LIMIT = 10\n"
PRECEDENCE = (5, 4, 2, 3, 1, 6, 0)


def invoke(root: Path, *args: str) -> tuple[int, dict]:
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
        timeout=120,
        check=False,
    )
    try:
        data = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        return 5, {}
    return (result.returncode, data) if isinstance(data, dict) else (5, {})


def fixture(root: Path) -> None:
    # This literal is the reviewed reference. Never derive it from the candidate.
    (root / "settings.py").write_text(BASELINE, encoding="utf-8")
    (root / "app.py").write_text("def total(xs): return sum(xs)\n", encoding="utf-8")
    for args in (
        ("init", "--name", "Synthetic CI"),
        ("task", "add", "Keep totals"),
        (
            "task",
            "criterion",
            "add",
            "TASK-001",
            "--type",
            "file_exists",
            "--path",
            "app.py",
        ),
        ("lock", "add", "Keep limit", "--path", "settings.py"),
    ):
        if invoke(root, *args)[0]:
            raise RuntimeError("synthetic setup failed")


def check(root: Path) -> tuple[int, dict]:
    summary = {}
    for command in (("scan",), ("verify",), ("lock", "check"), ("privacy", "scan")):
        code, result = invoke(root, *command)
        if (
            command == ("lock", "check")
            and code == 0
            and not result.get("summary", {}).get("active")
        ):
            code = 6
        if command == ("scan",) and code == 0 and result.get("partial"):
            code = 6
        summary["_".join(command)] = code if code in PRECEDENCE else 5
    return next(code for code in PRECEDENCE if code in summary.values()), summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--project", type=Path)
    source.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    try:
        if args.synthetic:
            with tempfile.TemporaryDirectory(prefix="contextdocket-ci-") as name:
                root = Path(name).resolve()
                fixture(root)
                code, summary = check(root)
        else:
            code, summary = check(args.project)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        code, summary = 5, {}
    print(json.dumps({"exit_code": code, "checks": summary}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
