"""Metadata-only workspace views, persisted baselines and comparisons."""

import hashlib
import json
import re
from pathlib import Path

from .core import now, settings
from .ledger import Ledger, clean, task_number
from .privacy import DENY, Problem, excluded, guard, read
from .scanner import scan


def digest(data) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def capture(
    root: Path, omissions: dict | None = None, *, report: dict | None = None
) -> dict:
    limits = settings(root).scan
    unknown = {}
    scan_data = scan(root, limits, unknown=unknown, omissions=omissions)
    if report is not None:
        report.update(scan_data)
    files = {
        p: {"size": None, "sha256": None, "state": reason}
        for p, reason in unknown.items()
    }
    for item in scan_data["inventory"]:
        files[item["path"]] = {
            "size": item["bytes"],
            "sha256": item["sha256"],
            "state": "ok" if item["sha256"] else "restricted",
        }
    git = scan_data["git"]
    policy = limits.model_dump()
    policy["deny"] = DENY
    issues = scan_data["issues"]
    return {
        "id": "current",
        "created_at": now(),
        "files": files,
        "policy": policy,
        "issues": issues,
        "incomplete": bool(
            set(issues)
            & {
                "walk_limit",
                "depth",
                "directory_unknown",
                "time_or_file_limit",
                "byte_limit",
                "time_limit",
                "git_unavailable",
            }
        ),
        "git": {k: git.get(k) for k in ("state", "branch", "commit")},
        "comparison": "hash_only"
        if git["state"] not in ("ok", "detached", "unborn")
        else "hash_and_git_metadata",
    }


def unavailable(view: dict, path: str) -> bool:
    if excluded(path, view["policy"]["exclude"]):
        return True
    parts = path.split("/")
    return any("/".join(parts[:i]) in view["files"] for i in range(1, len(parts)))


def inspect_path(root: Path, view: dict, path: str) -> dict:
    if unavailable(view, path):
        return {"state": "excluded", "exists": None, "kind": "unknown"}
    meta = view["files"].get(path)
    if meta:
        state = meta["state"]
        known = state in ("ok", "oversize", "encoding", "restricted", "binary")
        return {
            **meta,
            "exists": True if known else None,
            "kind": "file" if known else "unknown",
        }
    current = root
    try:
        for part in path.split("/"):
            current = current / part
            guard(root, current, True)
        return {"state": "directory", "exists": True, "kind": "directory"}
    except FileNotFoundError:
        return {"state": "missing", "exists": False, "kind": "missing"}
    except (OSError, Problem):
        return {"state": "unreadable", "exists": None, "kind": "unknown"}


def content(root: Path, view: dict, path: str) -> bytes:
    meta = inspect_path(root, view, path)
    if not meta.get("sha256"):
        raise Problem("unavailable")
    data = read(root, root / path, view["policy"]["max_text_bytes"])
    if hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise Problem("unavailable")
    return data


def identity(db: Ledger) -> str:
    return db.con.execute("SELECT id FROM workspace_identity").fetchone()[0]


def headers(db: Ledger) -> list[dict]:
    rows = db.con.execute(
        "SELECT id,created_at,name,description FROM snapshots WHERE project_id=? ORDER BY id DESC",
        (identity(db),),
    )
    return [{**dict(row), "id": f"SNAP-{row['id']:03d}"} for row in rows]


def load(db: Ledger, key: str | None) -> dict:
    if key is None:
        newest = headers(db)
        if not newest:
            raise Problem("no_snapshot")
        key = newest[0]["id"]
    if not re.fullmatch("SNAP-[0-9]{3,18}", key) or key != f"SNAP-{int(key[5:]):03d}":
        raise Problem("no_snapshot")
    n = int(key[5:])
    row = db.con.execute(
        "SELECT * FROM snapshots WHERE id=? AND project_id=?", (n, identity(db))
    ).fetchone()
    if not row:
        raise Problem("no_snapshot")
    data = json.loads(row["metadata"])
    data.update(
        id=key,
        name=row["name"],
        description=row["description"],
        project_id=row["project_id"],
        created_at=row["created_at"],
    )
    data["files"] = {
        p: dict(size=size, sha256=h, state=s)
        for p, size, h, s in db.con.execute(
            "SELECT relative_path,size,sha256,scan_status FROM snapshot_files WHERE snapshot_id=? ORDER BY relative_path",
            (n,),
        )
    }
    data["tasks"] = {
        f"TASK-{i:03d}": json.loads(s)
        for i, s in db.con.execute(
            "SELECT task_id,state FROM snapshot_tasks WHERE snapshot_id=? ORDER BY task_id",
            (n,),
        )
    }
    return data


def save(db: Ledger, view: dict, name: str, description: str) -> dict:
    metadata = {
        k: v for k, v in view.items() if k not in ("files", "tasks", "id", "created_at")
    }
    n = db.con.execute(
        "INSERT INTO snapshots(project_id,created_at,name,description,metadata) VALUES(?,?,?,?,?)",
        (
            identity(db),
            view["created_at"],
            clean(name, 256),
            clean(description, 4096),
            json.dumps(metadata),
        ),
    ).lastrowid
    db.con.executemany(
        "INSERT INTO snapshot_files VALUES(?,?,?,?,?)",
        ((n, p, f["size"], f["sha256"], f["state"]) for p, f in view["files"].items()),
    )
    db.con.executemany(
        "INSERT INTO snapshot_tasks VALUES(?,?,?)",
        ((n, task_number(t), json.dumps(s)) for t, s in view["tasks"].items()),
    )
    return {
        "id": f"SNAP-{n:03d}",
        "name": clean(name),
        "created_at": view["created_at"],
        "file_count": len(view["files"]),
        "task_count": len(view["tasks"]),
        "issues": view["issues"],
    }


def compare(before: dict, after: dict) -> dict:
    groups = {
        k: [] for k in ("added", "modified", "deleted", "unchanged", "unavailable")
    }
    for path in sorted(before["files"].keys() | after["files"].keys()):
        left = before["files"].get(path)
        right = after["files"].get(path)
        if left and right and left["sha256"] and right["sha256"]:
            key = "unchanged" if left["sha256"] == right["sha256"] else "modified"
        elif (left is None or right is None) and (left or right)["sha256"]:
            missing = before if left is None else after
            if (
                missing["incomplete"]
                or unavailable(missing, path)
                or before["policy"]["deny"] != after["policy"]["deny"]
            ):
                key = "unavailable"
            else:
                key = "added" if left is None else "deleted"
        else:
            key = "unavailable"
        if key == "unavailable":

            def reason(view, item):
                if item:
                    return item["state"]
                return (
                    "excluded"
                    if unavailable(view, path)
                    else "incomplete"
                    if view["incomplete"]
                    else "missing"
                )

            groups[key].append(
                {
                    "path": path,
                    "before": reason(before, left),
                    "after": reason(after, right),
                }
            )
        else:
            groups[key].append(path)
    changes = []
    for task in sorted(before["tasks"].keys() | after["tasks"].keys()):
        old = before["tasks"].get(task, {})
        new = after["tasks"].get(task, {})
        delta = {
            k: {"before": old.get(k), "after": new.get(k)}
            for k in sorted(old.keys() | new.keys())
            if old.get(k) != new.get(k)
        }
        if delta:
            changes.append({"id": task, "changes": delta})
    return {
        "from": before["id"],
        "to": after["id"],
        "comparison": after["comparison"],
        "counts": {k: len(v) for k, v in groups.items()},
        **groups,
        "task_changes": changes,
    }
