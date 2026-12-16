import hashlib
import json
import os
import re
import stat
import time
import tomllib
from collections import Counter
from pathlib import Path

from . import gitinfo
from .core import Limits
from .privacy import Problem, excluded, guard, read, unsafe
from .shield import inspect_line

LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".rs": "Rust",
    ".go": "Go",
    ".java": "Java",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
    ".html": "HTML",
    ".css": "CSS",
    ".rb": "Ruby",
    ".php": "PHP",
    ".kt": "Kotlin",
    ".swift": "Swift",
    ".vue": "Vue",
    ".sh": "Shell",
}
STACK = {
    "fastapi",
    "django",
    "flask",
    "pydantic",
    "typer",
    "react",
    "vue",
    "next",
    "express",
    "svelte",
    "@angular/core",
    "typescript",
    "vite",
    "rich",
    "pytest",
}
MANIFEST = {"pyproject.toml", "package.json", "requirements.txt"}
ENTRY = {
    "__main__.py",
    "main.py",
    "app.py",
    "index.js",
    "index.ts",
    "main.ts",
    "main.go",
    "main.rs",
    "server.js",
}
MARK = re.compile(r"\b(TODO|FIXME|HACK)\b")


def manifest(name: str, text: str) -> tuple[set[str], set[str]]:
    entries = set()
    if name == "package.json":
        data = json.loads(text)
        deps = list(data.get("dependencies", {}).keys()) + list(
            data.get("devDependencies", {}).keys()
        )
        if "main" in data:
            entries.add(data["main"])
    elif name == "pyproject.toml":
        data = tomllib.loads(text)
        project = data.get("project", {})
        deps = project.get("dependencies", [])
        if not isinstance(deps, list):
            raise ValueError
        deps = deps + list(
            data.get("tool", {}).get("poetry", {}).get("dependencies", {}).keys()
        )
        for target in project.get("scripts", {}).values():
            module = target.split(":")[0].replace(".", "/") + ".py"
            entries.update((module, "src/" + module))
    else:
        deps = text.splitlines()
    names = set()
    for dep in deps:
        m = re.match(r"^\s*((?:@[\w.-]+/)?[\w.-]+)(?=\s|$|[<>=!~;\[])", dep)
        if m and not unsafe(m[1]) and len(m[1]) < 80:
            names.add(m[1].lower())
        if len(names) > 500:
            raise ValueError
    return names, entries


def scan(
    root: Path,
    limits: Limits,
    clock=time.monotonic,
    *,
    unknown: dict | None = None,
    omissions: dict | None = None,
    only: str | None = None,
) -> dict:
    git, ignored = gitinfo.inspect(root, limits.exclude)
    if only:
        only = os.path.normcase(only).replace("\\", "/")
    if unknown is None:
        unknown = {}
    warnings = Counter()
    if git["state"] in ("restricted", "unavailable"):
        warnings["git_unavailable"] += 1
    omitted = Counter()
    files = []
    folders = []
    deps = {}
    targets = set()
    markers = []
    findings = []
    total = visited = 0
    deadline = clock() + 20
    pending = [root]
    stop = False
    while pending and not stop:
        folder = pending.pop()
        try:
            guard(root, folder, True)
            with os.scandir(folder) as it:
                paths = []
                for item in it:
                    visited += 1
                    if visited > 60000 or clock() > deadline:
                        warnings["walk_limit"] += 1
                        stop = True
                        break
                    paths.append(Path(item.path))
        except (OSError, Problem):
            warnings["directory_unknown"] += 1
            continue
        for path in sorted(paths):
            rel = path.relative_to(root).as_posix()
            if clock() > deadline or len(files) >= limits.max_files:
                warnings["time_or_file_limit"] += 1
                stop = True
                break
            comparable = os.path.normcase(rel).replace("\\", "/")
            if only and not (
                only == comparable
                or only.startswith(comparable + "/")
                or comparable.startswith(only + "/")
            ):
                continue
            if rel in ignored or excluded(rel, limits.exclude):
                if omissions is not None:
                    omissions[rel] = "ignored" if rel in ignored else "excluded"
                if rel in ignored and not excluded(rel, limits.exclude):
                    unknown[rel] = "ignored"
                omitted["excluded"] += 1
                continue
            try:
                if stat.S_ISDIR(path.lstat().st_mode):
                    guard(root, path, True)
                    if len(path.relative_to(root).parts) > limits.max_depth:
                        unknown[rel] = "depth"
                        warnings["depth"] += 1
                        continue
                    folders.append(rel)
                    pending.append(path)
                    continue
                guard(root, path)
                size = path.stat().st_size
                if size > limits.max_text_bytes:
                    raise Problem("oversize")
                if total + size > limits.max_total_bytes:
                    warnings["byte_limit"] += 1
                    stop = True
                    break
                data = read(
                    root,
                    path,
                    min(limits.max_text_bytes, limits.max_total_bytes - total),
                )
                total += len(data)
                if b"\x00" in data:
                    unknown[rel] = "binary"
                    omitted["binary"] += 1
                    continue
                text = data.decode("utf-8-sig")
            except UnicodeError:
                unknown[rel] = "encoding"
                omitted["binary_or_encoding"] += 1
                continue
            except (OSError, Problem) as exc:
                unknown[rel] = "oversize" if exc.args == ("oversize",) else "unreadable"
                warnings[
                    "oversize" if exc.args == ("oversize",) else "unsafe_or_unreadable"
                ] += 1
                continue
            files.append(
                {
                    "path": rel,
                    "language": LANG.get(path.suffix.lower(), "unknown"),
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
            if path.name in ENTRY:
                targets.add(rel)
            sensitive = False
            for number, line in enumerate(text.splitlines(), 1):
                if number % 1024 == 0 and clock() > deadline:
                    stop = True
                    warnings["time_limit"] += 1
                    files[-1]["sha256"] = None
                    break
                for hit in inspect_line(line)[1]:
                    danger = hit.status != "placeholder"
                    sensitive |= danger
                    kind = {"API_KEY": "api_key", "PRIVATE_KEY": "private_key"}.get(
                        hit.kind, "credential"
                    )
                    if len(findings) < 1000:
                        findings.append(
                            {
                                "kind": kind,
                                "path": rel,
                                "line": number,
                                "rule": hit.rule,
                                "category": hit.kind,
                                "status": hit.status,
                                "masked": danger,
                                "risk": {
                                    "detected": "high",
                                    "suspected": "medium",
                                    "placeholder": "low",
                                }[hit.status],
                            }
                        )
                    else:
                        warnings["finding_limit"] += 1
                if len(markers) < 2000:
                    for match in MARK.finditer(line):
                        if len(markers) >= 2000:
                            warnings["marker_limit"] += 1
                            break
                        markers.append({"kind": match[0], "path": rel, "line": number})
                elif MARK.search(line):
                    warnings["marker_limit"] += 1
            if stop:
                break
            if sensitive:
                files[-1]["sha256"] = None
            if path.name in MANIFEST:
                if sensitive:
                    warnings["sensitive_manifest"] += 1
                    continue
                try:
                    names, entries = manifest(path.name, text)
                    deps[rel] = sorted(names)
                    targets.update(
                        (path.parent.relative_to(root) / x).as_posix()
                        for x in entries
                        if isinstance(x, str)
                    )
                except (ValueError, TypeError, AttributeError, RecursionError):
                    warnings["invalid_manifest"] += 1
    files.sort(key=lambda f: f["path"])
    stack = sorted({n for names in deps.values() for n in names if n in STACK})
    summary = {
        "files": len(files),
        "omitted": sum(omitted.values()) + git.get("omitted", 0),
        "warnings": sum(warnings.values()),
        "partial": bool(warnings),
    }
    return {
        **summary,
        "git": git,
        "inventory": files,
        "directories": sorted(folders),
        "languages": dict(Counter(f["language"] for f in files)),
        "stack": stack,
        "confidence": "heuristic" if stack else "unknown",
        "dependencies": deps,
        "entrypoints": sorted(targets.intersection(f["path"] for f in files)),
        "markers": markers,
        "findings": findings,
        "omissions": dict(omitted),
        "issues": dict(warnings),
    }
