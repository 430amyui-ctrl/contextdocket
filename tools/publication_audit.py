"""Scan an explicit publication file list. Print sanitized counts and reasons only."""

import argparse
import re
from collections import Counter
from pathlib import Path

from contextdocket.privacy import guard, read, root_path
from contextdocket.shield import inspect_line

PRIVATE = re.compile(
    r"(?i)(?:[A-Z]:[/\\]Users[/\\][^/\\\s]+|/home/[^/\s]+|/Users/[^/\s]+|scenelier)"
)
FORBIDDEN = {
    ".venv",
    ".contextdocket",
    ".git",
    "dist",
    "build",
    "__pycache__",
    "dev_log.md",
}
SUFFIXES = {".bak", ".db", ".log", ".pem", ".key", ".sqlite", ".pyc"}


def audit(root: Path, names: list[str]) -> tuple[int, dict[str, dict]]:
    counts = {}
    visited = set()
    for name in names:
        path = Path(name)
        if (
            path.anchor
            or ".." in path.parts
            or path in visited
            or {p.casefold() for p in path.parts} & FORBIDDEN
            or path.suffix.casefold() in SUFFIXES
            or path.name.lower().startswith(".env")
        ):
            raise ValueError("Invalid publication list")
        visited.add(path)
        guard(root, root / path)
        content = read(root, root / path, 4 * 1024 * 1024).decode("utf-8")
        findings = Counter()
        for line in content.splitlines():
            if PRIVATE.search(line):
                findings["private_path_or_name"] += 1
            _, hits = inspect_line(line)
            findings.update(f"{h.kind}:{h.status}" for h in hits)
        if findings:
            counts[name] = dict(findings)
    return len(visited), counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="docs/PUBLIC_FILES.txt")
    args = parser.parse_args()
    root = root_path(Path("."))
    manifest = Path(args.manifest)
    if manifest.anchor or ".." in manifest.parts:
        raise SystemExit("Invalid manifest path")
    names = read(root, root / manifest, 65536).decode("utf-8").splitlines()
    scanned, findings = audit(root, [name for name in names if name])
    print(f"Public list scanned: {scanned}")
    for name, counts in findings.items():
        print(name, counts)
    print(f"Files needing review: {len(findings)}")
