"""Reviewed exports and integrity checks. No persisted preview payloads."""

import hashlib
import json
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from . import snapshots as snap
from .core import now, settings
from .handoff import checked, collect, destination, preferences, safe, scrub
from .ledger import Ledger
from .privacy import Problem, guard, read, root_path
from .render import PARTS, render
from .storage import database

NAMES = {"HANDOFF.md", "PROJECT_STATE.json", *PARTS}


def ledger(con, root: Path) -> Ledger:
    if con.execute("PRAGMA user_version").fetchone()[0] != 5:
        raise Problem("upgrade")
    return Ledger(con, root, settings(root).scan.exclude)


def hashes(files):
    return {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}


def inspect(files: dict, meta: dict):
    if safe(meta) != meta:
        raise Problem("blocked_export")
    for name, payload in files.items():
        fmt = "json" if name.endswith(".json") else "markdown"
        if (
            name not in NAMES
            or checked(payload, filename=name, metadata=meta, format=fmt) != payload
        ):
            raise Problem("blocked_export")


def build(db: Ledger, options: dict, stamp: str) -> dict:
    task = options.get("task")
    overrides = {
        k: v for k, v in options.items() if k not in ("task", "split", "external")
    }
    if task:
        if overrides.get("scope") not in (None, "task"):
            raise Problem("handoff_options")
        overrides["scope"] = "task"
    external = options.get("external", False)
    opts = preferences(db, overrides, external=external)
    path = destination(db.root, opts["output"], external)
    absolute = Path(opts["output"]).is_absolute()
    if external != absolute:
        raise Problem("unsafe")
    data, state = collect(db, opts, task, stamp, options.get("split", False))
    result = render(data)
    files = result["files"]
    d = result["model"]
    hid = d["handoff_id"]
    folder = path / hid
    if os.path.lexists(folder):
        raise Problem("collision")
    counts = d["current_state"]["verification_counts"]
    meta = dict(
        handoff_id=hid,
        project=d["project"]["name"],
        project_id=d["project"]["id"],
        generated_at=stamp,
        document_schema=d["schema_version"],
        **d["export_settings"],
        snapshot_id=d["current_state"]["snapshot_id"],
        task_ids=[t["id"] for t in d["tasks"]],
        included=len(d["tasks"]),
        failed=counts.get("failed", 0),
        stale=counts.get("stale", 0),
        changed_rules=d["constraints"]["summary"]["changed"],
        excluded=sum(d["privacy"]["omitted"].values()),
        privacy=d["privacy"],
        inspection="passed_known_patterns",
        integrity=hashes(files),
        destination=(
            f"<external>/{path.name}/{hid}"
            if absolute
            else folder.relative_to(db.root).as_posix()
        ),
        external=absolute,
        state={
            "branch": d["repository"]["branch"],
            "commit": d["repository"]["commit"],
            "verification_counts": counts,
            "changes": d["changes"].get("counts"),
        },
    )
    inspect(files, meta)
    token = stamp + "." + snap.digest([meta, state, str(folder)])
    preview = {**meta, "approve_digest": token, "files": files}
    if safe(preview) != preview:
        raise Problem("blocked_export")
    return {"preview": preview, "path": folder, "metadata": meta}


def prepare(root: Path, options: dict) -> dict:
    with database(root) as con:
        return build(ledger(con, root), options, now())["preview"]


def stage(parent: Path, files: dict, meta: dict) -> Path:
    root_path(parent)
    temp = Path(tempfile.mkdtemp(dir=parent, prefix=".review-"))
    try:
        for name, text in files.items():
            guard(parent, temp, True)
            with (temp / name).open("xb") as f:
                f.write(text.encode())
                f.flush()
                os.fsync(f.fileno())
        validate(temp, meta)
        return temp
    except Exception:
        cleanup(temp, files)
        raise


def validate(folder: Path, meta: dict):
    root_path(folder)
    if {p.name for p in folder.iterdir()} != set(meta["integrity"]):
        raise Problem("changed_preview")
    files = {
        name: read(folder, folder / name, 8000000).decode()
        for name in meta["integrity"]
    }
    inspect(files, meta)
    if hashes(files) != meta["integrity"]:
        raise Problem("changed_preview")


def cleanup(folder: Path, files: dict):
    try:
        root_path(folder)
        for name in files:
            p = folder / name
            if os.path.lexists(p):
                guard(folder, p)
                p.unlink()
        folder.rmdir()
    except Exception:
        raise Problem("cleanup") from None


def approve(root: Path, options: dict, token: str) -> dict:
    stamp, _, digest = token.rpartition(".")
    if not re.fullmatch("[a-f0-9]{64}", digest) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\d(?:\.\d{6})?\+00:00", stamp
    ):
        raise Problem("changed_preview")
    try:
        age = (datetime.now(UTC) - datetime.fromisoformat(stamp)).total_seconds()
        if not 0 <= age <= 1800:
            raise Problem("changed_preview")
    except (TypeError, ValueError):
        raise Problem("changed_preview") from None
    pending = None
    try:
        with database(root, True) as con:
            db = ledger(con, root)
            plan = build(db, options, stamp)
            if token != plan["preview"]["approve_digest"]:
                raise Problem("changed_preview")
            folder = plan["path"]
            parent = folder.parent
            meta = plan["metadata"]
            files = plan["preview"]["files"]
            missing = []
            while not os.path.lexists(parent):
                missing.append(parent)
                parent = parent.parent
            for path in reversed(missing):
                root_path(path.parent)
                path.mkdir(mode=0o700)
            pending = stage(folder.parent, files, meta)
            if os.path.lexists(folder):
                raise Problem("collision")
            validate(pending, meta)
            if os.path.lexists(folder):
                raise Problem("collision")
            pending.rename(folder)
            pending = folder
            validate(folder, meta)
            record = {**meta, "saved": True}
            snapshot = meta["snapshot_id"]
            n = int(meta["handoff_id"][8:])
            con.execute(
                "INSERT INTO handoffs VALUES(?,?,?,?,?)",
                (
                    n,
                    meta["project_id"],
                    stamp,
                    int(snapshot[5:]) if snapshot else None,
                    checked(record),
                ),
            )
            con.executemany(
                "INSERT INTO handoff_files VALUES(?,?,?)",
                [(n, k, h) for k, h in meta["integrity"].items()],
            )
        return record
    except Exception:
        if pending is not None:
            cleanup(pending, files)
        raise


def history(
    db: Ledger,
    key: str | None = None,
    task: str | None = None,
    output: str | None = None,
) -> dict:
    records = []
    for n, raw in db.con.execute(
        "SELECT id,summary FROM handoffs WHERE project_id=? ORDER BY id DESC",
        (snap.identity(db),),
    ):
        hid = f"HANDOFF-{n:03d}"
        if key and key != hid:
            continue
        meta = json.loads(raw)
        if task and task not in meta["task_ids"]:
            continue
        item = {
            k: meta[k]
            for k in ("generated_at", "target", "scope", "profile", "format", "saved")
        }
        item.update(handoff_id=hid, historical=True)
        if key:
            if meta["external"] and (not output or not Path(output).is_absolute()):
                raise Problem("external_history")
            parent = (
                output
                if meta["external"]
                else Path(meta["destination"]).parent.as_posix()
            )
            folder = destination(db.root, parent, meta["external"]) / hid
            item = {**meta, **item, "file_status": {}}
            for name, h in db.con.execute(
                "SELECT filename,sha256 FROM handoff_files WHERE handoff_id=?", (n,)
            ):
                if name not in NAMES:
                    raise Problem("blocked_export")
                try:
                    root_path(folder)
                    rawfile = read(folder, folder / name, 8000000)
                    status = (
                        "intact"
                        if hashlib.sha256(rawfile).hexdigest() == h
                        else "modified"
                    )
                    fmt = "json" if name.endswith(".json") else "markdown"
                    if (
                        checked(rawfile.decode(), filename=name, format=fmt)
                        != rawfile.decode()
                    ):
                        status += "_blocked"
                except FileNotFoundError:
                    status = "missing"
                except (ValueError, OSError, Problem):
                    status = "unsafe_or_modified"
                item["file_status"][name] = status
        records.append(item)
    if key and not records:
        raise Problem("missing_handoff")
    return safe(
        scrub(
            records[0] if key else {"total": len(records), "records": records},
            db.excludes,
        )
    )
