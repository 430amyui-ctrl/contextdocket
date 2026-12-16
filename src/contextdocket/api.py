"""Local, bounded Python integration for CONTEXTDOCKET."""

import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from functools import lru_cache, wraps
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry

from . import core, exports, proof
from . import snapshots as snap
from .constraints import handoff_rules
from .handoff import safe, scrub
from .privacy import Problem, root_path
from .scanner import scan
from .storage import database

PathInput = str | Path


class ContextDocketError(Exception):
    """A public error containing a stable code and no underlying input."""

    def __init__(self, code: str, exit_code: int):
        self.code = code
        self.exit_code = exit_code
        super().__init__(code)


@dataclass(frozen=True)
class HandoffOptions:
    """CLI-equivalent overrides. None uses the workspace default."""

    target: str | None = None
    scope: str | None = None
    task: str | None = None
    profile: str | None = None
    format: str | None = None
    language: str | None = None
    max_chars: int | None = None
    output: str | None = None
    split: bool = False
    external: bool = False


def _public(fn: Callable) -> Callable:
    @wraps(fn)
    def invoke(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Problem as exc:
            code = exc.args[0]
            status = 5 if code in {"unsafe", "storage", "collision", "cleanup"} else 2
            if code == "blocked_export":
                status = 4
            raise ContextDocketError(code, status) from None
        except (TypeError, ValueError):
            raise ContextDocketError("invalid_input", 2) from None
        except Exception:
            raise ContextDocketError("storage", 5) from None

    return invoke


def _output(root: Path, result: dict) -> dict:
    return safe(scrub(result, core.settings(root).scan.exclude))


@_public
def initialize(
    project: PathInput, *, name: str | None = None, language: str | None = None
) -> dict:
    """Initialize or upgrade the selected workspace using the regular backup policy."""
    root = root_path(Path(project))
    return _output(root, core.init(root, name, language))


@_public
def analyze(project: PathInput) -> dict:
    """Inspect metadata in the initialized workspace without persisting a scan."""
    root = root_path(Path(project))
    return _output(root, scan(root, core.settings(root).scan))


@_public
def list_tasks(project: PathInput) -> dict:
    """Read task progress and live effective verification states."""
    root = root_path(Path(project))
    with database(root) as con:
        db = exports.ledger(con, root)
        result = db.listing("created")
        if result["tasks"]:
            view = snap.capture(root)
            metrics = proof.workspace(db, view)
            for row in result["tasks"]:
                row["verification"] = view["tasks"][row["id"]]["verification"]
            result["unverified"] = metrics["verification_counts"]["unverified"]
        return _output(root, result)


@_public
def verify(project: PathInput, *, task: str | None = None) -> dict:
    """Record eligible evidence checks. Project test commands are unavailable here."""
    root = root_path(Path(project))
    with database(root, write=True) as con:
        db = exports.ledger(con, root)
        view = snap.capture(root)
        ids = (
            [task]
            if task is not None
            else [t["id"] for t in db.listing("created")["tasks"]]
        )
        checks = [proof.verify(db, db.show(t), view, None, 30) for t in ids]
        return _output(root, {"checks": checks, "exit_code": proof.exit_status(checks)})


@_public
def check_constraints(project: PathInput, *, task: str | None = None) -> dict:
    """Read active project and task rules and compare current paths to recorded baselines."""
    root = root_path(Path(project))
    result = handoff_rules(root, task)
    stats = result["summary"]
    result["exit_code"] = (
        3
        if stats["changed"]
        else 6
        if any(stats[k] for k in ("unavailable", "unverified")) or not stats["active"]
        else 0
    )
    return _output(root, result)


@_public
def status(project: PathInput) -> dict:
    """Read the workspace and its effective validation, snapshot and handoff summaries."""
    root = root_path(Path(project))
    result = core.status(root)
    with database(root) as con:
        db = exports.ledger(con, root)
        result.update(proof.workspace(db, snap.capture(root)))
        history = exports.history(db)
        result.update(
            handoff_count=history["total"],
            latest_handoff=next(iter(history["records"]), None),
        )
    return _output(root, result)


@_public
def preview_handoff(
    project: PathInput, *, options: HandoffOptions = HandoffOptions()
) -> dict:
    """Return the checked payload and its short-lived approval digest. No writes."""
    return exports.prepare(root_path(Path(project)), asdict(options))


@_public
def export_handoff(
    project: PathInput,
    approval_digest: str,
    *,
    options: HandoffOptions = HandoffOptions(),
) -> dict:
    """Recheck and save the exact reviewed handoff. Requires the matching digest."""
    if not isinstance(approval_digest, str):
        raise Problem("invalid_input")
    return exports.approve(root_path(Path(project)), asdict(options), approval_digest)


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    source = files("contextdocket").joinpath("schemas", "project-state.schema.json")
    schema = json.loads(source.read_text(encoding="utf-8"))
    formats = FormatChecker()

    @formats.checks("date-time", raises=ValueError)
    def date_time(value: object) -> bool:
        if not isinstance(value, str):
            return True
        pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
        return (
            bool(re.fullmatch(pattern, value))
            and datetime.fromisoformat(value.upper().replace("Z", "+00:00")).tzinfo
            is not None
        )

    return Draft202012Validator(schema, registry=Registry(), format_checker=formats)


@_public
def validate_project_state(data: dict | str) -> None:
    """Validate a v1 JSON object or text offline. Never return input or validation details."""
    if isinstance(data, str):
        if len(data) > 8 * 1024 * 1024:
            raise Problem("invalid_project_state")
        data = json.loads(data)
    if not isinstance(data, dict) or "schema_version" not in data:
        raise Problem("invalid_project_state")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise Problem("unsupported_schema_version")
    if next(_validator().iter_errors(data), None) is not None:
        raise Problem("invalid_project_state")
