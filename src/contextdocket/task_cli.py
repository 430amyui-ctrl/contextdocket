import os
from collections.abc import Callable

import typer

from . import exports, proof
from . import snapshots as snap
from .constraints import Locks
from .core import settings
from .ledger import Ledger, task_number
from .privacy import Problem, guard, root_path
from .storage import database


def register(app: typer.Typer, display: Callable) -> None:
    tasks = typer.Typer(help="Manage tasks, criteria and reported evidence.")
    criteria = typer.Typer(help="Manage inert acceptance criteria.")
    evidence = typer.Typer(help="Record user-reported evidence.")
    app.add_typer(tasks, name="task")
    tasks.add_typer(criteria, name="criterion")
    tasks.add_typer(evidence, name="evidence")

    def run(ctx: typer.Context, action: Callable[[Ledger], dict]) -> None:
        opts = ctx.obj
        root = root_path(opts["project"])
        if not os.path.lexists(root / ".contextdocket"):
            raise Problem("init_first")
        guard(root, root / ".contextdocket", True)
        cfg = settings(root)
        opts["lang"] = opts["lang"] or cfg.language
        command = ctx.command_path.split(" task ", 1)[-1]
        write = ctx.info_name not in ("list", "show")
        with database(root, write) as con:
            if con.execute("PRAGMA user_version").fetchone()[0] == 1:
                if command != "list":
                    raise Problem("missing_task")
                result = {"tasks": [], "total": 0, "unverified": 0}
            else:
                version = con.execute("PRAGMA user_version").fetchone()[0]
                db = Ledger(con, root, cfg.scan.exclude)
                result = action(db)
                if version >= 3 and command == "list" and result["tasks"]:
                    view = snap.capture(root)
                    metrics = proof.workspace(db, view)
                    for row in result["tasks"]:
                        row["verification"] = view["tasks"][row["id"]]["verification"]
                    result["unverified"] = metrics["verification_counts"]["unverified"]
                if version >= 3 and command in ("show", "update"):
                    omissions = {}
                    view = snap.capture(root, omissions)
                    if (
                        command == "update"
                        and ctx.params.get("status") == "reported_complete"
                    ):
                        tracked = proof.inputs(db, result, view)
                        con.execute(
                            "INSERT OR REPLACE INTO completion_inputs VALUES(?,?)",
                            (
                                task_number(result["id"]),
                                snap.digest([tracked["files"], tracked["workspace"]]),
                            ),
                        )
                    result = proof.current(db, result, view)
                    if version >= 5:
                        result["handoffs"] = exports.history(db, task=result["id"])[
                            "records"
                        ]
                    if version >= 4:
                        result["rules"] = Locks(db, view, omissions).rules(result["id"])
        display(opts, "task " + command, result)

    @tasks.command("add")
    def add(
        ctx: typer.Context,
        title: str,
        priority: str = "medium",
        instruction: str | None = None,
        instruction_file: str | None = None,
        description: str | None = None,
        description_file: str | None = None,
        requirement: list[str] = typer.Option(None),
        file: list[str] = typer.Option(None),
        files_from: str | None = None,
    ):
        """Register a task. Repeat --requirement and --file as needed."""
        run(
            ctx,
            lambda db: db.add(
                title,
                priority,
                db.text(instruction, instruction_file),
                db.text(description, description_file) or "",
                requirement,
                db.files(file, files_from),
            ),
        )

    @tasks.command("list")
    def listing(ctx: typer.Context, sort: str = "created"):
        """List in created or priority order."""
        run(ctx, lambda db: db.listing(sort))

    @tasks.command("show")
    def show(ctx: typer.Context, task: str):
        """Display a complete task."""
        run(ctx, lambda db: db.show(task))

    @tasks.command("update")
    def update(
        ctx: typer.Context,
        task: str,
        status: str | None = None,
        priority: str | None = None,
        title: str | None = None,
        description: str | None = None,
        description_file: str | None = None,
        requirement: list[str] = typer.Option(None),
        file: list[str] = typer.Option(None),
        files_from: str | None = None,
        clear_files: bool = False,
        clear_requirements: bool = False,
    ):
        """Supplied file and requirement lists replace those on the task."""
        if (clear_files and (file or files_from)) or (
            clear_requirements and requirement
        ):
            raise Problem("usage")
        run(
            ctx,
            lambda db: db.update(
                task,
                status,
                priority,
                title,
                db.text(description, description_file),
                [] if clear_requirements else requirement or None,
                [] if clear_files else db.files(file or None, files_from),
            ),
        )

    @criteria.command("add")
    def criterion_add(
        ctx: typer.Context,
        task: str,
        kind: str = typer.Option(..., "--type"),
        path: str | None = None,
        value: str | None = None,
        description: str | None = None,
        required: bool = typer.Option(True, "--required/--optional"),
        mode: str = "contains",
        ignore_case: bool = False,
    ):
        run(
            ctx,
            lambda db: db.criterion(
                task,
                kind,
                path,
                value,
                description,
                required,
                mode=mode,
                ignore_case=ignore_case,
            ),
        )

    @criteria.command("list")
    def criterion_list(ctx: typer.Context, task: str):
        run(ctx, lambda db: {"criteria": db.show(task)["criteria"]})

    @criteria.command("update")
    def criterion_update(
        ctx: typer.Context,
        task: str,
        criterion_id: int,
        kind: str | None = typer.Option(None, "--type"),
        path: str | None = None,
        value: str | None = None,
        description: str | None = None,
        required: bool | None = typer.Option(None, "--required/--optional"),
        mode: str | None = None,
        ignore_case: bool | None = typer.Option(None, "--ignore-case/--case-sensitive"),
    ):
        run(
            ctx,
            lambda db: db.criterion(
                task,
                kind,
                path,
                value,
                description,
                required,
                criterion_id,
                mode=mode,
                ignore_case=ignore_case,
            ),
        )

    @criteria.command("remove")
    def criterion_remove(ctx: typer.Context, task: str, criterion_id: int):
        run(ctx, lambda db: db.criterion(task, cid=criterion_id, remove=True))

    @evidence.command("add")
    def evidence_add(
        ctx: typer.Context,
        task: str,
        kind: str = typer.Option(..., "--type"),
        path: str | None = None,
        identifier: str | None = None,
        description: str | None = None,
        description_file: str | None = None,
        criterion_id: int | None = None,
    ):
        run(
            ctx,
            lambda db: db.evidence(
                task,
                kind,
                path,
                identifier,
                db.text(description, description_file),
                criterion_id,
            ),
        )

    @evidence.command("list")
    def evidence_list(ctx: typer.Context, task: str):
        run(ctx, lambda db: {"evidence": db.show(task)["evidence"]})
