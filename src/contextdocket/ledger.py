"""Transactional task operations. No evaluation of criteria or imported text."""

import json
import re
import sqlite3
from pathlib import Path, PureWindowsPath

from .core import now
from .privacy import Problem, excluded, guard, read
from .shield import mask_text, protect
from .storage import CRITERIA, KINDS, PRIORITIES, STATES


def clean(text: str, limit: int = 1048576) -> str:
    if len(text) > limit or any(
        not c.isprintable() and c not in "\n\r\t" for c in text
    ):
        raise Problem("text_error")
    return mask_text(text)


def sanitized(data):
    safe = protect(data)
    if isinstance(safe, dict) and data != safe:
        safe["privacy_warning"] = "legacy_or_sensitive_data_masked"
    return safe


def required_text(value: str) -> str:
    if not value.strip():
        raise Problem("text_error")
    return clean(value, 4096)


def task_number(value: str) -> int:
    if not re.fullmatch(r"TASK-[0-9]{3,18}", value):
        raise Problem("missing_task")
    n = int(value[5:])
    if not n or value != f"TASK-{n:03d}":
        raise Problem("missing_task")
    return n


def choice(value: str, options: tuple[str, ...], key: str) -> str:
    if value not in options:
        raise Problem(key)
    return value


class Ledger:
    def __init__(self, con: sqlite3.Connection, root: Path, excludes: list[str]):
        self.con = con
        con.row_factory = sqlite3.Row
        self.root = root
        self.excludes = excludes

    def path(self, value: str) -> str:
        rel = value.replace("\\", "/")
        if (
            len(rel) > 1024
            or "[REDACTED" in rel
            or PureWindowsPath(rel).anchor
            or excluded(rel, self.excludes)
            or clean(rel) != rel
            or any(
                re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|COM\d|LPT\d)(?:\..*)?", part)
                for part in rel.split("/")
            )
        ):
            raise Problem("unsafe")
        current = self.root
        parts = rel.split("/")
        for i, part in enumerate(parts):
            current = current / part
            try:
                guard(self.root, current, i < len(parts) - 1)
            except FileNotFoundError:
                break  # references to planned files are allowed
        return rel

    def text(self, value: str | None, source: str | None) -> str | None:
        if source is None:
            return None if value is None else clean(value)
        if value is not None:
            raise Problem("usage")
        try:
            return clean(
                read(self.root, self.root / self.path(source), 1048576).decode(
                    "utf-8-sig"
                )
            )
        except (UnicodeError, OSError):
            raise Problem("text_error") from None

    def files(self, paths: list[str] | None, source: str | None) -> list[str] | None:
        if source is not None:
            if paths:
                raise Problem("usage")
            paths = [p for p in self.text(None, source).splitlines() if p.strip()]
        if paths is None:
            return None
        if len(paths) > 20000:
            raise Problem("text_error")
        return list(dict.fromkeys(self.path(p) for p in paths))

    def relations(
        self, n: int, requirements: list[str] | None, files: list[str] | None
    ) -> None:
        if requirements is not None:
            self.con.execute("DELETE FROM requirements WHERE task_id=?", (n,))
            self.con.executemany(
                "INSERT INTO requirements(task_id,text,ordinal) VALUES(?,?,?)",
                ((n, required_text(t), i) for i, t in enumerate(requirements)),
            )
        if files is not None:
            self.con.execute("DELETE FROM task_files WHERE task_id=?", (n,))
            self.con.executemany(
                "INSERT INTO task_files VALUES(?,?)", ((n, self.path(p)) for p in files)
            )

    def add(
        self,
        title: str,
        priority: str = "medium",
        instruction: str | None = None,
        description: str = "",
        requirements: list[str] | None = None,
        files: list[str] | None = None,
    ) -> dict:
        title = required_text(title)
        stamp = now()
        n = self.con.execute(
            """INSERT INTO tasks(title,priority,original_instruction,description,created_at,updated_at)
            VALUES(?,?,?,?,?,?)""",
            (
                title,
                choice(priority, PRIORITIES, "bad_priority"),
                clean(instruction) if instruction is not None else title,
                clean(description),
                stamp,
                stamp,
            ),
        ).lastrowid
        self.relations(n, requirements, files)
        return self.show(f"TASK-{n:03d}")

    def get(self, task: str) -> sqlite3.Row:
        row = self.con.execute(
            "SELECT * FROM tasks WHERE id=?", (task_number(task),)
        ).fetchone()
        if not row:
            raise Problem("missing_task")
        return row

    def listing(self, sort: str) -> dict:
        choice(sort, ("created", "priority"), "usage")
        order = (
            "id"
            if sort == "created"
            else "CASE priority WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,id"
        )
        rows = self.con.execute(
            "SELECT id,title,priority,status,verification FROM tasks ORDER BY " + order
        )
        items = [{**dict(r), "id": f"TASK-{r['id']:03d}"} for r in rows]
        return sanitized(
            {
                "tasks": items,
                "total": len(items),
                "unverified": sum(t["verification"] == "unverified" for t in items),
            }
        )

    def criteria(self, n: int) -> list[dict]:
        rows = self.con.execute(
            "SELECT id,type,description,required,revision,params_json FROM acceptance_criteria WHERE task_id=? AND active=1 ORDER BY ordinal",
            (n,),
        )
        result = []
        for row in rows:
            item = dict(row)
            params = json.loads(item.pop("params_json"))
            item.update(
                required=bool(row["required"]),
                path=params.get("path"),
                value=params.get("value"),
                mode=params.get("mode", "contains"),
                ignore_case=params.get("ignore_case", False),
            )
            result.append(item)
        return result

    def show(self, task: str) -> dict:
        item = dict(self.get(task))
        n = item["id"]
        item["id"] = task
        item.pop("project_id")
        item["requirements"] = [
            r[0]
            for r in self.con.execute(
                "SELECT text FROM requirements WHERE task_id=? ORDER BY ordinal", (n,)
            )
        ]
        item["files"] = [
            r[0]
            for r in self.con.execute(
                "SELECT relative_path FROM task_files WHERE task_id=? ORDER BY relative_path",
                (n,),
            )
        ]
        item["criteria"] = self.criteria(n)
        item["evidence"] = [
            dict(r)
            for r in self.con.execute(
                """SELECT id,kind,origin,criterion_id,criterion_revision,relative_path AS path,identifier,sanitized_detail AS description,created_at
            FROM evidence WHERE task_id=? ORDER BY id""",
                (n,),
            )
        ]
        return sanitized(item)

    def touch(self, n: int, invalidate: bool = True) -> None:
        self.con.execute(
            """UPDATE tasks SET revision=revision+1,updated_at=?,
            verification=CASE WHEN ?=0 OR verification='unverified' THEN verification ELSE 'stale' END WHERE id=?""",
            (now(), invalidate, n),
        )

    def update(
        self,
        task: str,
        status: str | None = None,
        priority: str | None = None,
        title: str | None = None,
        description: str | None = None,
        requirements: list[str] | None = None,
        files: list[str] | None = None,
    ) -> dict:
        row = self.get(task)
        if all(
            x is None
            for x in (status, priority, title, description, requirements, files)
        ):
            raise Problem("usage")
        self.con.execute(
            """UPDATE tasks SET status=?,priority=?,title=?,description=? WHERE id=?""",
            (
                row["status"]
                if status is None
                else choice(status, STATES, "bad_status"),
                row["priority"]
                if priority is None
                else choice(priority, PRIORITIES, "bad_priority"),
                row["title"] if title is None else required_text(title),
                row["description"] if description is None else clean(description),
                row["id"],
            ),
        )
        self.relations(row["id"], requirements, files)
        self.touch(row["id"], files is not None or requirements is not None)
        return self.show(task)

    def criterion(
        self,
        task: str,
        kind: str | None = None,
        path: str | None = None,
        value: str | None = None,
        description: str | None = None,
        required: bool | None = None,
        cid: int | None = None,
        remove: bool = False,
        mode: str | None = None,
        ignore_case: bool | None = None,
    ) -> dict:
        n = self.get(task)["id"]
        old = {}
        if cid is not None:
            old = next((r for r in self.criteria(n) if r["id"] == cid), None)
            if old is None:
                raise Problem("missing_criterion")
            if not remove and all(
                x is None
                for x in (kind, path, value, description, required, mode, ignore_case)
            ):
                raise Problem("usage")
        if remove:
            if cid is None:
                raise Problem("usage")
            self.con.execute(
                "UPDATE acceptance_criteria SET active=0,revision=revision+1 WHERE task_id=? AND id=?",
                (n, cid),
            )
        else:
            kind = choice(
                kind if kind is not None else old.get("type"), CRITERIA, "bad_criterion"
            )
            path = old.get("path") if path is None else path
            value = old.get("value") if value is None else value
            if kind in ("file_exists", "file_changed", "pattern_match") and not path:
                raise Problem("bad_criterion")
            if path:
                path = self.path(path)
            if value is not None:
                value = required_text(value)
            if kind == "pattern_match" and not value:
                raise Problem("bad_criterion")
            description = (
                old.get("description")
                if description is None
                else required_text(description)
            )
            if not (path or value or description):
                raise Problem("bad_criterion")
            required = old.get("required", True) if required is None else required
            mode = choice(
                mode if mode is not None else old.get("mode", "contains"),
                ("contains", "absent", "regex"),
                "bad_criterion",
            )
            ignore_case = (
                old.get("ignore_case", False) if ignore_case is None else ignore_case
            )
            fields = (
                kind,
                description or kind,
                json.dumps(
                    {
                        "path": path,
                        "value": value,
                        "mode": mode,
                        "ignore_case": ignore_case,
                    }
                ),
                required,
            )
            if cid is None:
                cid = self.con.execute(
                    """INSERT INTO acceptance_criteria(type,description,params_json,required,task_id,ordinal)
                 SELECT ?,?,?,?,?,COALESCE(MAX(ordinal),0)+1 FROM acceptance_criteria WHERE task_id=?""",
                    (*fields, n, n),
                ).lastrowid
            else:
                self.con.execute(
                    """UPDATE acceptance_criteria SET type=?,description=?,params_json=?,required=?,revision=revision+1 WHERE id=? AND task_id=?""",
                    (*fields, cid, n),
                )
        self.touch(n)
        return sanitized({"criterion_id": cid, "criteria": self.criteria(n)})

    def evidence(
        self,
        task: str,
        kind: str,
        path: str | None = None,
        identifier: str | None = None,
        description: str | None = None,
        cid: int | None = None,
    ) -> dict:
        n = self.get(task)["id"]
        choice(kind, KINDS, "bad_evidence")
        revision = None
        if cid is not None:
            row = next((r for r in self.criteria(n) if r["id"] == cid), None)
            if not row:
                raise Problem("missing_criterion")
            revision = row["revision"]
        if path is not None:
            path = self.path(path)
        if identifier is not None:
            identifier = required_text(identifier)
        if (
            kind == "file"
            and not path
            or kind == "git_commit"
            and not re.fullmatch("[0-9a-fA-F]{7,64}", identifier or "")
        ):
            raise Problem("bad_evidence")
        if not (path or identifier or (description or "").strip()):
            raise Problem("bad_evidence")
        self.con.execute(
            """INSERT INTO evidence(task_id,criterion_id,criterion_revision,kind,origin,relative_path,identifier,sanitized_detail,commit_id,created_at)
            VALUES(?,?,?,?,'user_reported',?,?,?,?,?)""",
            (
                n,
                cid,
                revision,
                kind,
                path,
                identifier,
                clean(description or kind),
                identifier if kind == "git_commit" else None,
                now(),
            ),
        )
        self.touch(n, False)
        return {"evidence": self.show(task)["evidence"]}
