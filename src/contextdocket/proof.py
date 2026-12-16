"""Evaluate explicit conditions and retain immutable observations."""

import json
import re
from collections import Counter
from collections.abc import Callable

from . import checks
from . import snapshots as snap
from .core import now
from .ledger import Ledger, clean, required_text, sanitized, task_number
from .privacy import Problem
from .storage import VERIFICATION


def inputs(db: Ledger, item: dict, view: dict) -> dict:
    paths = set(item["files"])
    paths.update(c["path"] for c in item["criteria"] if c["path"])
    paths.update(e["path"] for e in item["evidence"] if e["path"])
    files = {p: snap.inspect_path(db.root, view, p) for p in sorted(paths)}
    full = any(c["type"] in ("test_pass", "manual_review") for c in item["criteria"])
    return {
        "criteria": snap.digest(item["criteria"]),
        "requirements": snap.digest(item["requirements"]),
        "files": files,
        "workspace": snap.digest([view["policy"], view["files"]]) if full else None,
    }


def record(
    db: Ledger,
    item: dict,
    cid: int,
    view: dict,
    *,
    xml: str | None = None,
    reviewer: str | None = None,
    result: str | None = None,
    note: str = "",
) -> dict:
    c = next((c for c in item["criteria"] if c["id"] == cid), None)
    if not c:
        raise Problem("missing_criterion")
    if xml is not None:
        if c["type"] != "test_pass":
            raise Problem("bad_criterion")
        path = db.path(xml)
        detail = checks.junit(snap.content(db.root, view, path))
        detail.update(
            path=path,
            sha256=view["files"][path]["sha256"],
            name=c["path"] or c["description"],
        )
    else:
        if (
            c["type"] != "manual_review"
            or result not in ("passed", "failed", "pending")
            or not reviewer
        ):
            raise Problem("bad_criterion")
        detail = {
            "origin": "human",
            "outcome": result,
            "reviewer": required_text(reviewer),
            "note": clean(note),
            "reason": "explicit_review",
        }
    detail.update(
        task=item["id"], criterion_id=cid, revision=c["revision"], created_at=now()
    )
    db.con.execute(
        """INSERT INTO reviews(task_id,criterion_id,revision,origin,created_at,fingerprint,detail)
    VALUES(?,?,?,?,?,?,?)""",
        (
            task_number(item["id"]),
            cid,
            c["revision"],
            detail["origin"],
            detail["created_at"],
            snap.digest(inputs(db, item, view)),
            json.dumps(detail),
        ),
    )
    if not xml:
        db.touch(task_number(item["id"]))
    return detail


def prior(db: Ledger, item: dict, c: dict, fingerprint: str) -> dict:
    row = db.con.execute(
        "SELECT fingerprint,detail FROM reviews WHERE criterion_id=? AND revision=? ORDER BY id DESC LIMIT 1",
        (c["id"], c["revision"]),
    ).fetchone()
    if row:
        data = json.loads(row[1])
        if row[0] != fingerprint:
            data.update(outcome="pending", reason="inputs_changed")
        return data
    user = next(
        (
            e
            for e in reversed(item["evidence"])
            if e["kind"] == "test_result"
            and e["criterion_id"] == c["id"]
            and e["criterion_revision"] == c["revision"]
        ),
        None,
    )
    if user and c["type"] == "test_pass":
        return {
            "origin": "user_reported",
            "outcome": "pending",
            "reason": "external_unverified",
            "evidence_id": user["id"],
            "name": user["identifier"] or c["description"],
            "collected_at": user["created_at"],
            "environment": "unknown",
            "exit_code": None,
            "passed": None,
            "failed": None,
            "skipped": None,
        }
    return {
        "origin": "not_run",
        "outcome": "pending",
        "reason": "review_required" if c["type"] == "manual_review" else "not_run",
    }


def evaluate(
    db: Ledger,
    item: dict,
    c: dict,
    view: dict,
    fingerprint: str,
    approve: Callable | None,
    timeout: int,
) -> dict:
    path = c["path"]
    method = c["type"]
    out = {
        "criterion": c,
        "checked_at": now(),
        "origin": "observed",
        "outcome": "pending",
        "reason": "unavailable",
        "redacted": "[REDACTED" in str(c),
    }
    if path:
        meta = snap.inspect_path(db.root, view, path)
        out.update(
            target=meta, redacted=out["redacted"] or meta["state"] == "restricted"
        )
    if method in ("test_pass", "manual_review"):
        if (
            method == "test_pass"
            and approve
            and path
            and path.endswith(".py")
            and meta.get("sha256")
        ):
            if c["value"] and not re.fullmatch(
                r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)?", c["value"]
            ):
                return {**out, "origin": "not_run", "reason": "invalid_selector"}

            def confirm(*args):
                if not approve(*args):
                    return False
                snap.content(db.root, view, path)
                return True

            data = checks.pytest_run(
                db.root, path, confirm, timeout, selector=c["value"]
            )
        else:
            data = prior(db, item, c, fingerprint)
        out.update(
            origin=data["origin"],
            outcome=data["outcome"],
            reason=data["reason"],
            observation=data,
        )
        return out
    if meta["exists"] is None:
        out.update(outcome="error", reason=meta["state"])
    elif meta["kind"] != "file":
        out.update(outcome="failed", reason=meta["state"])
    elif method == "file_exists":
        out.update(outcome="passed", reason="regular_file")
    elif not meta["sha256"]:
        out.update(
            outcome="error",
            reason=meta["state"],
            redacted=meta["state"] == "restricted",
        )
    elif method == "file_changed":
        base = c["value"] or ""
        if base.startswith("SNAP-"):
            out["snapshot"] = base
            try:
                base = snap.load(db, base)["files"].get(path, {}).get("sha256") or ""
            except Problem:
                base = ""
        if not re.fullmatch("[a-fA-F0-9]{64}", base):
            out.update(reason="baseline_required")
        else:
            changed = base.lower() != meta["sha256"]
            out.update(
                outcome="passed" if changed else "failed",
                reason="changed" if changed else "unchanged",
                baseline=base.lower(),
            )
    elif method == "pattern_match":
        text = snap.content(db.root, view, path).decode("utf-8-sig")
        outcome, line = checks.match(text, c["value"], c["mode"], c["ignore_case"])
        out.update(
            outcome=outcome,
            line=line,
            reason="pattern_limit_or_invalid" if outcome == "error" else "text_only",
        )
    else:
        out.update(outcome="error", reason="bad_criterion")
    return out


def aggregate(results: list[dict]) -> str:
    outcomes = [r["outcome"] for r in results if r["criterion"]["required"]]
    if "failed" in outcomes:
        return "failed"
    if "passed" not in outcomes:
        return "unverified"
    return "verified" if all(x == "passed" for x in outcomes) else "partial"


def warnings(item: dict, latest: dict | None, changed: bool = False) -> list[str]:
    issues = []
    if item["status"] == "reported_complete":
        if item["verification"] != "verified":
            issues.append("reported_" + item["verification"])
        if not item["criteria"]:
            issues.append("no_criteria")
        if not item["evidence"] and not any(
            r["outcome"] == "passed" and r["origin"] in ("observed", "human")
            for r in (latest or {}).get("results", [])
        ):
            issues.append("no_support")
        if changed:
            issues.append("changed_since_report")
    return issues


def verify(
    db: Ledger,
    item: dict,
    view: dict,
    approve: Callable | None = None,
    timeout: int = 30,
) -> dict:
    n = task_number(item["id"])
    tracked = inputs(db, item, view)
    results = []
    for c in item["criteria"]:
        try:
            result = evaluate(db, item, c, view, snap.digest(tracked), approve, timeout)
        except (OSError, Problem, UnicodeError):
            result = {
                "criterion": c,
                "checked_at": now(),
                "origin": "observed",
                "outcome": "error",
                "reason": "unavailable",
                "redacted": True,
            }
        results.append(result)
    verification = aggregate(results)
    if approve and any(
        r.get("observation", {}).get("exit_code") is not None for r in results
    ):
        if tracked != inputs(db, item, snap.capture(db.root)):
            verification = "stale"
    item["verification"] = verification
    counts = Counter(r["outcome"] for r in results)
    data = {
        "task": item["id"],
        "title": item["title"],
        "status": item["status"],
        "verification": verification,
        "checked_at": now(),
        "counts": {
            k: counts[k] for k in ("passed", "failed", "pending", "error", "skipped")
        },
        "optional_warnings": [
            r["criterion"]["id"]
            for r in results
            if not r["criterion"]["required"] and r["outcome"] != "passed"
        ],
        "warnings": warnings(item, {"results": results}),
    }
    run = db.con.execute(
        "INSERT INTO validation_runs(task_id,created_at,verification,inputs,summary) VALUES(?,?,?,?,?)",
        (n, data["checked_at"], verification, json.dumps(tracked), json.dumps(data)),
    ).lastrowid
    db.con.executemany(
        "INSERT INTO validation_results VALUES(?,?,?,?,?)",
        (
            (
                run,
                r["criterion"]["id"],
                r["criterion"]["revision"],
                r["outcome"],
                json.dumps(r),
            )
            for r in results
        ),
    )
    db.con.execute("UPDATE tasks SET verification=? WHERE id=?", (verification, n))
    return {**data, "run_id": run, "results": results}


def history(db: Ledger, task: str, latest: bool = False) -> dict:
    n = task_number(task)
    db.get(task)
    runs = []
    for row in db.con.execute(
        "SELECT id,summary FROM validation_runs WHERE task_id=? ORDER BY id DESC LIMIT ?",
        (n, 1 if latest else -1),
    ):
        results = [
            json.loads(x[0])
            for x in db.con.execute(
                "SELECT detail FROM validation_results WHERE run_id=? ORDER BY criterion_id",
                (row[0],),
            )
        ]
        runs.append({**json.loads(row[1]), "run_id": row[0], "results": results})
    return sanitized(
        {
            "runs": runs,
            "reviews": [
                json.loads(row[0])
                for row in db.con.execute(
                    "SELECT detail FROM reviews WHERE task_id=? ORDER BY id DESC", (n,)
                )
            ],
        }
    )


def current(db: Ledger, item: dict, view: dict) -> dict:
    n = task_number(item["id"])
    runs = history(db, item["id"], True)["runs"]
    latest = runs[0] if runs else None
    reasons = []
    tracked = inputs(db, item, view)
    if latest:
        old = json.loads(
            db.con.execute(
                "SELECT inputs FROM validation_runs WHERE id=?", (latest["run_id"],)
            ).fetchone()[0]
        )
        reasons = [k for k in tracked if old.get(k) != tracked[k]]
        if item["verification"] == "stale" and not reasons:
            reasons.append("record_changed")
        if reasons:
            item["verification"] = "stale"
    elif item["verification"] != "unverified":
        item["verification"] = "unverified"
    report = db.con.execute(
        "SELECT fingerprint FROM completion_inputs WHERE task_id=?", (n,)
    ).fetchone()
    changed = bool(
        report and report[0] != snap.digest([tracked["files"], tracked["workspace"]])
    )
    item.update(
        latest_validation=latest,
        stale_reasons=reasons,
        warnings=warnings(item, latest, changed),
    )
    return item


def workspace(db: Ledger, view: dict) -> dict:
    states = {}
    mismatches = {}
    totals = dict.fromkeys(VERIFICATION, 0)
    for row in db.listing("created")["tasks"]:
        task = row["id"]
        item = current(db, db.show(task), view)
        states[task] = {
            k: item[k] for k in ("status", "title", "priority", "verification")
        }
        states[task]["criteria"] = [[c["id"], c["revision"]] for c in item["criteria"]]
        totals[item["verification"]] += 1
        if item["warnings"]:
            mismatches[task] = item["warnings"]
    view["tasks"] = states
    return {
        "verification_counts": totals,
        "mismatches": mismatches,
        "mismatch_count": len(mismatches),
        "latest_snapshot": next(iter(snap.headers(db)), None),
    }


def exit_status(checks: list[dict]) -> int:
    if any(c["counts"]["error"] for c in checks):
        return 5
    if any(c["verification"] == "failed" for c in checks):
        return 1
    if not checks or any(c["verification"] != "verified" for c in checks):
        return 6
    return 0
