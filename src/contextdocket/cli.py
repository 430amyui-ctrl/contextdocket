import json
import os
import platform
import sqlite3
import sys
from pathlib import Path

import typer
from rich.console import Console

from . import (
    __version__,
    core,
    exports,
    gitinfo,
    handoff_cli,
    proof,
    proof_cli,
    safety_cli,
    shield,
)
from . import snapshots as snap
from .constraints import Locks, summary
from .ledger import Ledger
from .privacy import Problem, root_path
from .scanner import scan
from .shield import protect
from .storage import database
from .task_cli import register

app = typer.Typer(
    add_completion=False, pretty_exceptions_enable=False, rich_markup_mode=None
)


@app.callback(invoke_without_command=True)
def options(
    ctx: typer.Context,
    project: Path = Path("."),
    lang: str | None = None,
    json: bool = False,
    quiet: bool = False,
    verbose: bool = False,
    no_color: bool = False,
    version: bool = False,
):
    if (quiet and verbose) or lang not in (None, "en", "ko"):
        raise Problem("usage")
    ctx.obj = dict(
        project=project,
        lang=lang,
        json=json,
        quiet=quiet,
        verbose=verbose,
        no_color=no_color,
    )
    if version or ctx.invoked_subcommand is None:
        display(ctx.obj, "version" if version else "help", {"version": __version__})
        raise typer.Exit()


def messages(lang: str | None) -> dict:
    key = "ko" if lang == "ko" else "en"
    return json.loads(
        (Path(__file__).parent / "locales" / f"{key}.json").read_text(encoding="utf8")
    )


def display(opts: dict, command: str, data: dict) -> None:
    safe = protect(data)
    if safe != data:
        safe["privacy_warning"] = "legacy_or_sensitive_data_masked"
    data = safe
    if opts["json"]:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "generator_version": __version__,
                    "command": command,
                    **data,
                },
                sort_keys=True,
            )
        )
    elif not opts["quiet"]:
        msg = messages(opts["lang"])
        if command == "status":
            msg["status"] = msg["workspace_status"]
        console = Console(
            no_color=opts["no_color"] or "NO_COLOR" in os.environ,
            emoji=False,
            markup=False,
            highlight=False,
        )
        console.print("CONTEXTDOCKET " + __version__, msg.get(command, ""))

        def show_field(key, value, indent=""):
            label = msg.get(
                "related_files"
                if key == "files"
                else "partial_state"
                if key == "partial"
                else key,
                key,
            )
            if isinstance(value, (dict, list)):
                console.print(indent + label)
                if not value:
                    console.print(indent + "  —")
                for child, entry in (
                    value.items() if isinstance(value, dict) else enumerate(value, 1)
                ):
                    show_field(str(child), entry, indent + "  ")
            elif value is not None:
                rendered = (
                    msg.get(str(value), str(value))
                    if key
                    in (
                        "priority",
                        "status",
                        "verification",
                        "origin",
                        "type",
                        "kind",
                        "required",
                        "outcome",
                        "result",
                        "change",
                        "export_status",
                        "scope",
                        "active",
                        "masked",
                        "baseline_updated",
                        "reason",
                        "exists",
                        "redacted",
                        "ignore_case",
                        "comparison",
                        "state",
                    )
                    else str(value)
                )
                if (
                    key.isdigit()
                    and isinstance(value, str)
                    and value.startswith(("reported_", "changed_since", "no_"))
                ):
                    rendered = msg.get(value, value)
                if key == "export_status" and value == "blocked":
                    rendered = msg["blocked_export"]
                if key == "verification" and value == "partial":
                    rendered = msg["partial_state"]
                console.print(indent + label + "  " + rendered, overflow="fold")

        for k, v in data.items():
            if command not in (
                "help",
                "version",
                "init",
                "doctor",
                "scan",
                "status",
            ) or k in (
                "tasks",
                "verification_counts",
                "mismatches",
                "latest_snapshot",
                "locks",
                "latest_privacy",
                "latest_handoff",
                "handoff_count",
            ):
                show_field(k, v)
                continue
            if k == "version" or (
                not opts["verbose"]
                and k in ("inventory", "directories", "omissions", "confidence")
            ):
                continue
            console.print(
                msg.get(k, k),
                json.dumps(v, ensure_ascii=False)
                if isinstance(v, (dict, list))
                else str(v),
            )


register(app, display)
proof_cli.register(app, display)
safety_cli.register(app, display)
handoff_cli.register(app, display)


def execute(ctx: typer.Context, name: str | None = None) -> None:
    opts = ctx.obj
    cmd = ctx.info_name
    root = root_path(opts["project"])
    if cmd == "doctor":
        data = {
            "python": platform.python_version(),
            "git": bool(gitinfo.executable()),
            "sqlite": sqlite3.sqlite_version,
            "writable": os.access(root, os.W_OK),
            "initialized": os.path.lexists(root / ".contextdocket"),
        }
        if data["initialized"]:
            data.update(core.status(root))
    elif cmd == "init":
        data = core.init(root, name, opts["lang"])
    else:
        data = core.status(root)
        cfg = core.settings(root)
        opts["lang"] = opts["lang"] or cfg.language
        if cmd == "scan":
            result = scan(root, cfg.scan)
            core.state(
                root,
                {k: result[k] for k in ("files", "omitted", "warnings", "partial")},
            )
            data = {"project": data["project"], **result}
        else:
            data["git"] = gitinfo.inspect(root, cfg.scan.exclude)[0]
            with database(root) as con:
                if con.execute("PRAGMA user_version").fetchone()[0] >= 3:
                    db = Ledger(con, root, cfg.scan.exclude)
                    omissions = {}
                    view = snap.capture(root, omissions)
                    data.update(proof.workspace(db, view))
                    if con.execute("PRAGMA user_version").fetchone()[0] >= 4:
                        data["locks"] = summary(
                            Locks(db, view, omissions).rules(include_disabled=True)
                        )
                        if con.execute("PRAGMA user_version").fetchone()[0] >= 5:
                            h = exports.history(db)
                            data.update(
                                handoff_count=h["total"],
                                latest_handoff=next(iter(h["records"]), None),
                            )
                        data["latest_privacy"] = safety_cli.latest(db)
                    data["tasks"]["unverified"] = data["verification_counts"][
                        "unverified"
                    ]
    opts["lang"] = opts["lang"] or data.get("language")
    display(opts, cmd, data)


@app.command()
def init(ctx: typer.Context, name: str | None = None):
    """Initialize a local workspace."""
    execute(ctx, name)


@app.command("scan")
def scan_command(ctx: typer.Context):
    """Inspect metadata and source markers."""
    execute(ctx)


@app.command()
def status(ctx: typer.Context):
    """Show the latest counts and current Git state."""
    execute(ctx)


@app.command()
def doctor(ctx: typer.Context):
    """Inspect local tools and storage."""
    execute(ctx)


def main() -> None:
    args = sys.argv[1:]
    korean = "--lang=ko" in args or any(
        x == "--lang" and y == "ko" for x, y in zip(args, args[1:])
    )
    try:
        if "--help" in args and ("--json" in args or (korean and "task" not in args)):
            display(
                dict(
                    lang="ko" if korean else "en",
                    json="--json" in args,
                    quiet=False,
                    no_color=True,
                    verbose=False,
                ),
                "help",
                {
                    "commands": [
                        "init [--name NAME]",
                        "handoff [--preview] [--approve-digest TOKEN]",
                        "history [show ID]",
                        "config [get/set]",
                        "scan",
                        "status",
                        "doctor",
                        "task add/list/show/update",
                        "task criterion add/list/update/remove",
                        "task evidence add/list",
                        "verify [--task ID] [--allow-tests] [--timeout N]",
                        "snapshot create/list/show",
                        "lock add/list/show/check/update/rebaseline/remove",
                        "privacy scan [--path PATH]",
                        "diff [--from SNAP-ID] [--to SNAP-ID]",
                        "verification-history TASK",
                        "manual-review TASK CID --result RESULT --reviewer NAME",
                        "import-junit TASK CID --path FILE",
                    ],
                    "options": "--project PATH --lang en|ko --json --quiet --verbose --no-color --version",
                },
            )
            return
        app(standalone_mode=False)
    except Exception as exc:
        key = (
            exc.args[0]
            if isinstance(exc, Problem)
            else (
                "usage"
                if type(exc).__module__.startswith(("click", "typer"))
                else "storage"
            )
        )
        lang = "ko" if korean else "en"
        code = 5 if key in ("storage", "unsafe", "lock_unreadable") else 2
        if key in ("cleanup", "collision"):
            code = 5
        if key == "blocked_export":
            code = 4
        if "--json" in args:
            print(
                json.dumps(
                    {
                        "schema_version": 1,
                        "generator_version": __version__,
                        "error": key,
                        "exit_code": code,
                    }
                )
            )
        message = messages(lang).get(key, messages(lang)["storage"])
        if any(cmd in args for cmd in ("handoff", "history", "config")):
            inspection = shield.final_check(message, format="text")
            message = inspection.get("payload", messages(lang)["blocked_export"])
        print(message, file=sys.stderr)
        raise SystemExit(code) from None
