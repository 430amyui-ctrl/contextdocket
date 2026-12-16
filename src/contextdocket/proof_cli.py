import json
import sys
from collections.abc import Callable

import typer

from . import proof
from . import snapshots as snap
from .constraints import Locks
from .core import settings
from .ledger import Ledger
from .privacy import Problem, root_path
from .storage import database


def consent(argv, root, timeout, cap, lang):
    notice = (
        "신뢰하는 프로젝트에서만 실행하세요. 프로젝트 코드가 파일을 수정하거나 외부와 통신할 수 있습니다. 격리되지 않습니다."
        if lang == "ko"
        else "Trusted projects only. Tests run project code and may write files or contact networks. No sandbox."
    )
    print(
        notice,
        json.dumps(
            dict(argv=argv, cwd=str(root), timeout_seconds=timeout, output_bytes=cap),
            ensure_ascii=False,
        ),
        sep="\n",
        file=sys.stderr,
    )
    if not sys.stdin.isatty():
        return False
    print(
        "YES = " + ("이번 한 번 실행" if lang == "ko" else "approve this run"),
        file=sys.stderr,
        flush=True,
    )
    return sys.stdin.readline().strip() == "YES"


def register(app: typer.Typer, display: Callable) -> None:
    snapshots = typer.Typer(help="Create and inspect local baselines.")
    app.add_typer(snapshots, name="snapshot")

    def run(ctx, command, write, action):
        opts = ctx.obj
        root = root_path(opts["project"])
        with database(root, write) as con:
            cfg = settings(root)
            opts["lang"] = opts["lang"] or cfg.language
            if con.execute("PRAGMA user_version").fetchone()[0] < 3:
                raise Problem("upgrade")
            data = action(Ledger(con, root, cfg.scan.exclude))
        display(opts, command, data)
        return data

    @app.command()
    def verify(
        ctx: typer.Context,
        task: str | None = None,
        allow_tests: bool = False,
        timeout: int = typer.Option(30, min=1, max=120),
    ):
        """Check one task or all. --allow-tests requests interactive approval per registered pytest file."""

        def check(db):
            view = snap.capture(db.root)
            ids = [task] if task else [t["id"] for t in db.listing("created")["tasks"]]

            def ask(*args):
                return consent(*args, ctx.obj["lang"])

            return {
                "checks": [
                    proof.verify(
                        db,
                        db.show(t),
                        snap.capture(db.root) if allow_tests else view,
                        ask if allow_tests else None,
                        timeout,
                    )
                    for t in ids
                ]
            }

        checks = run(ctx, "verify", True, check)["checks"]
        if code := proof.exit_status(checks):
            raise SystemExit(code)

    @app.command("verification-history")
    def history(ctx: typer.Context, task: str):
        """List historical runs and submitted reports, newest first."""
        run(ctx, "verification-history", False, lambda db: proof.history(db, task))

    @app.command("manual-review")
    def review(
        ctx: typer.Context,
        task: str,
        criterion_id: int,
        result: str = typer.Option(...),
        reviewer: str = typer.Option(...),
        note: str = "",
    ):
        """Record a human decision (passed, failed or pending). Run verify afterwards."""
        run(
            ctx,
            "manual-review",
            True,
            lambda db: proof.record(
                db,
                db.show(task),
                criterion_id,
                snap.capture(db.root),
                reviewer=reviewer,
                result=result,
                note=note,
            ),
        )

    @app.command("import-junit")
    def report(
        ctx: typer.Context, task: str, criterion_id: int, path: str = typer.Option(...)
    ):
        """Import bounded external XML counts without granting verification."""
        run(
            ctx,
            "import-junit",
            True,
            lambda db: proof.record(
                db, db.show(task), criterion_id, snap.capture(db.root), xml=path
            ),
        )

    def live(db):
        view = snap.capture(db.root)
        proof.workspace(db, view)
        return view

    @snapshots.command()
    def create(ctx: typer.Context, name: str = "", description: str = ""):
        """Save metadata and hashes, without source text."""
        run(
            ctx,
            "snapshot create",
            True,
            lambda db: snap.save(db, live(db), name, description),
        )

    @snapshots.command("list")
    def listing(ctx: typer.Context):
        run(ctx, "snapshot list", False, lambda db: {"snapshots": snap.headers(db)})

    @snapshots.command()
    def show(ctx: typer.Context, snapshot_id: str):
        run(ctx, "snapshot show", False, lambda db: snap.load(db, snapshot_id))

    @app.command()
    def diff(
        ctx: typer.Context,
        base: str | None = typer.Option(None, "--from"),
        to: str | None = None,
    ):
        """Compare latest or --from SNAP-ID to live files or --to SNAP-ID."""

        def comparison(db):
            before = snap.load(db, base)
            omissions = {}
            current = snap.capture(db.root, omissions)
            if to:
                after = snap.load(db, to)
            else:
                proof.workspace(db, current)
                after = current
            result = snap.compare(before, after)
            if db.con.execute("PRAGMA user_version").fetchone()[0] >= 4:
                result["current_rules"] = Locks(db, current, omissions).rules()
            return result

        run(ctx, "diff", False, comparison)
