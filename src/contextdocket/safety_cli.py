import json
import sys
from collections import Counter
from collections.abc import Callable

import typer

from .constraints import Locks, relative, safe_location, summary
from .core import now, settings
from .ledger import Ledger
from .privacy import Problem, excluded, root_path
from .scanner import scan
from .shield import protect
from .storage import database


def inspect_privacy(db: Ledger, path: str | None = None) -> dict:
    stamp = now()
    omitted = {}
    unknown = {}
    only = relative(path) if path is not None else None
    cfg = settings(db.root).scan
    if only and excluded(only, db.excludes):
        omitted[only] = "excluded"
        data = {"inventory": [], "findings": [], "issues": {}}
    else:
        data = scan(db.root, cfg, unknown=unknown, omissions=omitted, only=only)
    for rel in omitted:
        unknown.pop(rel, None)
    if only and not (data["inventory"] or unknown or omitted):
        unknown[only] = "missing_or_unreadable"
    findings = [{**f, "checked_at": stamp} for f in data["findings"]]
    danger = any(f["masked"] for f in findings)
    issues = data["issues"]
    incomplete = bool(
        unknown
        or set(issues)
        & {
            "walk_limit",
            "depth",
            "directory_unknown",
            "time_or_file_limit",
            "byte_limit",
            "time_limit",
            "git_unavailable",
            "finding_limit",
        }
    )
    status = (
        "blocked" if danger or incomplete or (only and omitted) else "eligible_only"
    )
    result = {
        "checked_at": stamp,
        "targets": len(data["inventory"]) + len(unknown) + len(omitted),
        "scanned": len(data["inventory"]),
        "excluded": len(omitted),
        "unavailable": len(unknown),
        "counts": dict(Counter(f["category"] for f in findings if f["masked"])),
        "suspected": sum(f["status"] == "suspected" for f in findings),
        "placeholders": sum(f["status"] == "placeholder" for f in findings),
        "export_status": status,
        "incomplete": incomplete,
        "issues": issues,
    }
    db.con.execute(
        "INSERT INTO privacy_scans(created_at,summary) VALUES(?,?)",
        (stamp, json.dumps(result)),
    )
    return {
        **result,
        "findings": findings,
        "omissions": [
            {"path": safe_location(k), "reason": v}
            for group in (omitted, unknown)
            for k, v in group.items()
        ],
    }


def latest(db: Ledger) -> dict | None:
    row = db.con.execute(
        "SELECT summary FROM privacy_scans ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return protect(json.loads(row[0])) if row else None


def register(app: typer.Typer, display: Callable) -> None:
    lock = typer.Typer(
        help="Record rules and inspect protected paths. No filesystem locks."
    )
    privacy = typer.Typer(help="Inspect eligible text locally without changing source.")
    app.add_typer(lock, name="lock")
    app.add_typer(privacy, name="privacy")

    def run(ctx, name, action, write=True):
        opts = ctx.obj
        root = root_path(opts["project"])
        with database(root, write) as con:
            if con.execute("PRAGMA user_version").fetchone()[0] < 4:
                raise Problem("upgrade")
            cfg = settings(root)
            opts["lang"] = opts["lang"] or cfg.language
            result = action(Locks(Ledger(con, root, cfg.scan.exclude)))
        display(opts, name, result)
        return result

    @lock.command()
    def add(
        ctx: typer.Context,
        title: str,
        path: str | None = None,
        directory: str | None = None,
        description: str = "",
        task: str | None = None,
    ):
        """Register an instruction, existing --path or complete --directory."""
        run(
            ctx,
            "lock add",
            lambda engine: engine.add(title, description, path, directory, task),
        )

    @lock.command("list")
    def listing(ctx: typer.Context, all_rules: bool = typer.Option(False, "--all")):
        """List current rules. --all includes disabled entries."""
        run(
            ctx,
            "lock list",
            lambda engine: {"rules": engine.rules(include_disabled=all_rules)},
            False,
        )

    @lock.command()
    def show(ctx: typer.Context, lock_id: str):
        """Show a rule and its baseline history."""
        run(ctx, "lock show", lambda engine: engine.show(lock_id), False)

    @lock.command()
    def check(ctx: typer.Context, lock_id: str | None = typer.Option(None, "--id")):
        """Check one or all active rules without replacing baselines."""

        def perform(engine):
            rules = (
                [engine.show(lock_id, persist=True)]
                if lock_id
                else engine.rules(persist=True)
            )
            return {
                "rules": rules,
                "summary": summary(rules),
                "baseline_updated": False,
            }

        stats = run(ctx, "lock check", perform)["summary"]
        if stats["changed"]:
            raise SystemExit(3)
        if stats["unavailable"] or stats["unverified"]:
            raise SystemExit(6)

    @lock.command()
    def update(
        ctx: typer.Context,
        lock_id: str,
        title: str | None = None,
        description: str | None = None,
    ):
        """Edit title or description only."""
        run(
            ctx,
            "lock update",
            lambda engine: engine.update(lock_id, title, description),
        )

    def change(ctx, lock_id, action):
        def approve(operation, preview):
            print(
                json.dumps(
                    {"action": operation, "preview": preview}, ensure_ascii=False
                ),
                file=sys.stderr,
            )
            if not sys.stdin.isatty():
                return False
            print(
                "YES = "
                + ("변경 승인" if ctx.obj["lang"] == "ko" else "approve change"),
                file=sys.stderr,
                flush=True,
            )
            return sys.stdin.readline().strip() == "YES"

        run(
            ctx,
            "lock " + action,
            lambda engine: engine.change(lock_id, action, approve),
        )

    @lock.command()
    def rebaseline(ctx: typer.Context, lock_id: str):
        """Show changes and require interactive YES before replacing a baseline."""
        change(ctx, lock_id, "rebaseline")

    @lock.command()
    def remove(ctx: typer.Context, lock_id: str):
        """Disable a rule after interactive YES. Files are never removed."""
        change(ctx, lock_id, "remove")

    @privacy.command("scan")
    def check_privacy(ctx: typer.Context, path: str | None = None):
        """Scan the workspace or a project-relative --path, respecting exclusions."""
        result = run(
            ctx, "privacy scan", lambda engine: inspect_privacy(engine.db, path)
        )
        if result["export_status"] == "blocked":
            raise SystemExit(4)
