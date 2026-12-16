import sys
from collections.abc import Callable

import typer

from .core import settings
from .exports import approve, history, ledger, prepare
from .handoff import preferences, safe
from .privacy import Problem, root_path
from .storage import database


def register(app: typer.Typer, display: Callable):
    hist = typer.Typer(invoke_without_command=True)
    config = typer.Typer(invoke_without_command=True)
    app.add_typer(hist, name="history")
    app.add_typer(config, name="config")

    def context(ctx):
        root = root_path(ctx.obj["project"])
        ctx.obj["lang"] = ctx.obj["lang"] or settings(root).language
        return root

    @app.command()
    def handoff(
        ctx: typer.Context,
        target: str | None = None,
        scope: str | None = None,
        task: str | None = None,
        profile: str | None = None,
        format: str | None = None,
        max_chars: int | None = None,
        preview: bool = False,
        output: str | None = None,
        split: bool = False,
        allow_external: bool = False,
        approve_digest: str | None = None,
    ):
        """Review before saving. Use --split with detailed, --allow-external with an absolute directory."""
        options = dict(
            target=target,
            scope=scope,
            task=task,
            profile=profile,
            format=format,
            max_chars=max_chars,
            output=output,
            split=split,
            external=allow_external,
            language=ctx.obj["lang"],
        )
        root = context(ctx)
        if preview and approve_digest is not None:
            raise Problem("usage")
        if approve_digest is None:
            result = prepare(root, options)
            ctx.obj["lang"] = result["language"]
            if (
                ctx.obj["json"]
                or ctx.obj["quiet"]
                or not sys.stdin.isatty()
                or not sys.stdout.isatty()
            ):
                if not preview:
                    raise Problem("approval_required")
                if ctx.obj["quiet"] and not ctx.obj["json"]:
                    raise Problem("usage")
                if ctx.obj["json"]:
                    display(ctx.obj, "handoff", result)
                    return
            display(
                ctx.obj, "handoff", {k: v for k, v in result.items() if k != "files"}
            )
            print("--approve-digest " + result["approve_digest"])
            for name, body in result["files"].items():
                print(name + "\n" + body)
            if preview:
                return
            if (
                input(
                    "저장하려면 YES 입력 > "
                    if result["language"] == "ko"
                    else "Type YES to save > "
                )
                != "YES"
            ):
                raise Problem("approval_denied")
            approve_digest = result["approve_digest"]
        saved = approve(root, options, approve_digest)
        ctx.obj["lang"] = saved["language"]
        display(ctx.obj, "handoff", saved)

    def query(ctx, key=None, output=None):
        root = context(ctx)
        with database(root) as con:
            result = history(ledger(con, root), key, output=output)
        display(ctx.obj, "history", result)

    @hist.callback()
    def listing(ctx: typer.Context):
        if not ctx.invoked_subcommand:
            query(ctx)

    @hist.command()
    def show(ctx: typer.Context, handoff_id: str, output: str | None = None):
        query(ctx, handoff_id, output)

    def configure(ctx, key=None, value=None):
        root = context(ctx)
        with database(root, value is not None) as con:
            result = preferences(
                ledger(con, root),
                {} if value is None else {key: value},
                persist=value is not None,
            )
            if key and key not in result:
                raise Problem("handoff_options")
        display(ctx.obj, "preferences", safe({key: result[key]} if key else result))

    @config.callback()
    def defaults(ctx: typer.Context):
        if not ctx.invoked_subcommand:
            configure(ctx)

    @config.command()
    def get(ctx: typer.Context, key: str):
        configure(ctx, key)

    @config.command()
    def set(ctx: typer.Context, key: str, value: str):
        configure(ctx, key, value)
