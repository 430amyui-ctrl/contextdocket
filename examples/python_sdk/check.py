"""Inspect a workspace using the installed API. The synthetic run uses fresh local data."""

import argparse
import json
import tempfile
from pathlib import Path

from contextdocket import api


def summarize(project: Path, *, synthetic: bool = False) -> int:
    info = api.analyze(project)
    tasks = api.list_tasks(project)
    checks = api.verify(project)
    rules = api.check_constraints(project)
    preview = api.preview_handoff(project, options=api.HandoffOptions(format="both"))
    api.validate_project_state(preview["files"]["PROJECT_STATE.json"])
    print(
        json.dumps(
            {
                "files": info["files"],
                "tasks": tasks["total"],
                "validation": checks["exit_code"],
                "constraints": rules["exit_code"],
                "reviewed_formats": sorted(preview["files"]),
            }
        )
    )
    return (
        0
        if synthetic and checks["exit_code"] == 6 and tasks["total"] == 0
        else checks["exit_code"]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--project", type=Path)
    source.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    if not args.synthetic:
        return summarize(args.project)
    with tempfile.TemporaryDirectory(prefix="contextdocket-sdk-") as name:
        project = Path(name).resolve()
        (project / "app.py").write_text("def total(xs): return sum(xs)\n")
        api.initialize(project, name="SDK example")
        return summarize(project, synthetic=True)


if __name__ == "__main__":
    raise SystemExit(main())
