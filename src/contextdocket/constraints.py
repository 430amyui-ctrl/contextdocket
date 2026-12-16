"""Project-local advisory rules and immutable content baselines."""

import hashlib
import json
import os
import re
from collections.abc import Callable
from pathlib import Path, PureWindowsPath

from . import snapshots as snap
from .core import now
from .ledger import Ledger, clean, required_text, task_number
from .privacy import Problem, excluded, guard, unsafe
from .shield import protect


def relative(value: str) -> str:
    rel = value.replace("\\", "/").rstrip("/")
    if (
        not rel
        or len(rel) > 1024
        or PureWindowsPath(rel).anchor
        or ":" in rel
        or any(
            part in ("", ".", "..")
            or part.endswith((".", " "))
            or re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|COM\d|LPT\d)(?:\..*)?", part)
            for part in rel.split("/")
        )
    ):
        raise Problem("unsafe")
    return rel


def key(path: str) -> str:
    return os.path.normcase(path).replace("\\", "/")


def within(path: str, parent: str) -> bool:
    return key(path) == key(parent) or key(path).startswith(key(parent) + "/")


def safe_location(path: str) -> str:
    return "[REDACTED]" if unsafe(path) else path


def lock_number(lock: str) -> int:
    if (
        not re.fullmatch("LOCK-[0-9]{3,18}", lock)
        or lock != f"LOCK-{int(lock[5:]):03d}"
    ):
        raise Problem("missing_lock")
    return int(lock[5:])


def hashes(files: dict[str, str], kind: str) -> str:
    if kind == "protected_file" and files:
        return next(iter(files.values()))
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


class Locks:
    def __init__(
        self, db: Ledger, view: dict | None = None, omissions: dict | None = None
    ):
        self.db = db
        self.con = db.con
        self.project = snap.identity(db)
        self.view = view
        self.omissions = omissions if omissions is not None else {}

    def measure(self, rel: str, kind: str) -> tuple[dict, dict, str]:
        rel = relative(rel)
        directory = kind == "protected_directory"
        if excluded(rel, self.db.excludes):
            return {}, {safe_location(rel): "excluded"}, "excluded"
        current = self.db.root
        try:
            parts = rel.split("/")
            for idx, part in enumerate(parts):
                current = current / part
                guard(self.db.root, current, idx < len(parts) - 1 or directory)
        except FileNotFoundError:
            return {}, {}, "missing"
        except (Problem, OSError):
            return {}, {safe_location(rel): "unsafe_or_unreadable"}, "unreadable"
        if self.view is None:
            self.view = snap.capture(self.db.root, self.omissions)
        files = {}
        issues = {}
        for p, reason in self.omissions.items():
            if within(p, rel) or within(rel, p):
                issues[safe_location(p)] = reason
        if self.view["incomplete"]:
            issues[rel] = "incomplete"
        for p, meta in self.view["files"].items():
            if not within(p, rel):
                continue
            if meta["state"] != "ok" or not meta["sha256"]:
                issues[safe_location(p)] = meta["state"]
            elif key(p) in files:
                issues[safe_location(p)] = "ambiguous_path"
            else:
                files[key(p)] = meta["sha256"]
        if not directory and not files and not issues:
            issues[rel] = "unreadable"
        if issues:
            reason = next(iter(issues.values()))
            if directory:
                reason = "incomplete"
            return files, issues, reason
        return files, issues, "ok"

    def store_baseline(self, n: int, kind: str, files: dict, stamp: str) -> None:
        baseline = self.con.execute(
            "INSERT INTO constraint_baselines(constraint_id,created_at,sha256) VALUES(?,?,?)",
            (n, stamp, hashes(files, kind)),
        ).lastrowid
        self.con.executemany(
            "INSERT INTO protected_files VALUES(?,?,?)",
            ((baseline, p, h) for p, h in sorted(files.items())),
        )

    def add(
        self,
        title: str,
        description: str = "",
        path: str | None = None,
        directory: str | None = None,
        task: str | None = None,
    ) -> dict:
        if path is not None and directory is not None:
            raise Problem("usage")
        if task is not None:
            self.db.get(task)
        kind = (
            "protected_directory"
            if directory is not None
            else "protected_file"
            if path is not None
            else "instruction"
        )
        rel = None
        if kind != "instruction":
            rel = relative(directory if directory is not None else path)
            files, issues, state = self.measure(rel, kind)
            if state != "ok":
                raise Problem("lock_" + state)
        stamp = now()
        n = self.con.execute(
            """INSERT INTO constraints(project_id,title,description,kind,relative_path,task_id,created_at,updated_at,checked_at,result)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                self.project,
                required_text(title),
                clean(description),
                kind,
                rel,
                task_number(task) if task else None,
                stamp,
                stamp,
                stamp,
                "unchanged" if rel else "unverified",
            ),
        ).lastrowid
        if rel:
            self.store_baseline(n, kind, files, stamp)
        return self.show(f"LOCK-{n:03d}")

    def get(self, lock: str) -> dict:
        row = self.con.execute(
            "SELECT * FROM constraints WHERE id=? AND project_id=?",
            (lock_number(lock), self.project),
        ).fetchone()
        if row is None:
            raise Problem("missing_lock")
        item = dict(row)
        item.update(
            id=lock,
            scope="task" if item["task_id"] else "project",
            active=bool(item["active"]),
        )
        if item["task_id"]:
            item["task_id"] = f"TASK-{item['task_id']:03d}"
        return item

    def show(self, lock: str, *, persist: bool = False, details: bool = True) -> dict:
        item = self.get(lock)
        n = lock_number(lock)
        history = [
            dict(row)
            for row in self.con.execute(
                "SELECT id,created_at,sha256 FROM constraint_baselines WHERE constraint_id=? ORDER BY id DESC",
                (n,),
            )
        ]
        item["baseline"] = history[0] if history else None
        if details:
            item["baseline_history"] = history
        changes = []
        issues = {}
        result = "unverified" if item["active"] else "disabled"
        if item["relative_path"] and item["active"]:
            if not history:
                raise Problem("storage")
            baseline = {
                p: h
                for p, h in self.con.execute(
                    "SELECT relative_path,sha256 FROM protected_files WHERE baseline_id=?",
                    (history[0]["id"],),
                )
            }
            if hashes(baseline, item["kind"]) != history[0]["sha256"]:
                raise Problem("storage")
            files, issues, state = self.measure(item["relative_path"], item["kind"])
            item["current_hash"] = (
                hashes(files, item["kind"]) if state == "ok" else None
            )
            item["protected_count"] = len(baseline)
            for path in sorted(set(baseline) | set(files)):
                old = baseline.get(path)
                new = files.get(path)
                if old == new:
                    continue
                if not new and excluded(path, self.db.excludes):
                    issues[path] = "excluded"
                    continue
                if not new and issues:
                    issues.setdefault(path, "not_confirmed")
                    continue
                changes.append(
                    {
                        "path": path,
                        "change": "added"
                        if not old
                        else "deleted"
                        if not new
                        else "modified",
                        "before": old,
                        "after": new,
                    }
                )
            if state == "missing":
                result = "deleted"
            elif changes:
                result = changes[0]["change"] if len(changes) == 1 else "modified"
            else:
                result = "unavailable" if issues else "unchanged"
        if persist and item["active"]:
            item["checked_at"] = now()
            self.con.execute(
                "UPDATE constraints SET checked_at=?,result=? WHERE id=?",
                (item["checked_at"], result, n),
            )
        item.update(
            previous_result_stale=bool(
                item["checked_at"] and item["result"] != result and not persist
            ),
            result=result,
            changes=changes,
            unavailable=issues,
        )
        return protect(item)

    def rules(
        self,
        task: str | None = None,
        *,
        include_disabled: bool = False,
        persist: bool = False,
    ) -> list[dict]:
        if task:
            self.db.get(task)
        rows = self.con.execute(
            """SELECT id FROM constraints WHERE project_id=? AND (active=1 OR ?)
          AND (? IS NULL OR task_id IS NULL OR task_id=?) ORDER BY id""",
            (self.project, include_disabled, task, task_number(task) if task else None),
        )
        return [
            self.show(f"LOCK-{r[0]:03d}", persist=persist, details=False) for r in rows
        ]

    def update(self, lock: str, title: str | None, description: str | None) -> dict:
        item = self.get(lock)
        if not item["active"] or (title is None and description is None):
            raise Problem("usage")
        self.con.execute(
            "UPDATE constraints SET title=?,description=?,updated_at=? WHERE id=?",
            (
                required_text(title) if title is not None else item["title"],
                clean(description) if description is not None else item["description"],
                now(),
                lock_number(lock),
            ),
        )
        return self.show(lock)

    def change(self, lock: str, action: str, approve: Callable) -> dict:
        preview = self.show(lock)
        n = lock_number(lock)
        if not preview["active"] or action not in ("remove", "rebaseline"):
            raise Problem("usage")
        if action == "rebaseline" and (
            not preview.get("current_hash") or preview["unavailable"]
        ):
            raise Problem("lock_incomplete")
        if not approve(action, preview):
            raise Problem("approval_denied")
        stamp = now()
        if action == "remove":
            self.con.execute(
                "UPDATE constraints SET active=0,result='disabled',updated_at=? WHERE id=?",
                (stamp, n),
            )
        else:
            self.view = None
            self.omissions = {}
            files, issues, state = self.measure(
                preview["relative_path"], preview["kind"]
            )
            if (
                state != "ok"
                or issues
                or hashes(files, preview["kind"]) != preview["current_hash"]
            ):
                raise Problem("lock_changed")
            self.store_baseline(n, preview["kind"], files, stamp)
            self.con.execute(
                "UPDATE constraints SET updated_at=? WHERE id=?", (stamp, n)
            )
        return self.show(lock, persist=True)


def summary(rules: list[dict]) -> dict:
    active = [r for r in rules if r["active"]]
    return {
        "total": len(rules),
        "active": len(active),
        "protected_files": sum(r.get("protected_count", 0) for r in active),
        "changed": sum(r["result"] in ("added", "modified", "deleted") for r in active),
        "unverified": sum(r["result"] == "unverified" for r in active),
        "unavailable": sum(bool(r["unavailable"]) for r in active),
    }


def handoff_rules(root: Path, task: str | None = None) -> dict:
    """CL-06 data service only. No rendering or file output."""
    from .core import settings
    from .privacy import root_path
    from .storage import database

    root = root_path(root)
    with database(root) as con:
        if con.execute("PRAGMA user_version").fetchone()[0] < 4:
            raise Problem("upgrade")
        db = Ledger(con, root, settings(root).scan.exclude)
        rules = Locks(db).rules(task)
        return {
            "schema_version": 1,
            "rules": rules,
            "summary": summary(rules),
            "limitations": [
                "metadata_only",
                "manual_instructions",
                "eligible_files_only",
            ],
        }
