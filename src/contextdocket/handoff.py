"""Build one inert, provenance-aware model from a live workspace."""

import json
import os
import re
from collections import Counter
from pathlib import Path

from . import __version__, constraints, proof, shield
from . import snapshots as snap
from .core import settings, valid_name
from .ledger import Ledger
from .privacy import Problem, excluded, root_path, unsafe

DEFAULT = ".contextdocket/handoffs"
CHOICES = {
    "target": ("universal", "codex", "claude", "cursor"),
    "profile": ("standard", "compact", "detailed"),
    "format": ("both", "md", "json"),
    "scope": ("open", "all", "task"),
    "language": ("en", "ko"),
}
DEFAULTS = {
    **{k: v[0] for k, v in CHOICES.items()},
    "output": DEFAULT,
    "max_chars": 1000000,
}


def checked(data, **kwargs):
    result = shield.final_check(data, **kwargs)
    if not result["allowed"]:
        raise Problem("blocked_export")
    return result["payload"]


def safe(data):
    return json.loads(checked(data))


def destination(root: Path, value: str, external: bool = False) -> Path:
    p = Path(value)
    if (
        not value.strip()
        or ".." in p.parts
        or unsafe(value)
        or value.startswith(("//", "\\\\"))
        or (p.anchor and not p.is_absolute())
    ):
        raise Problem("unsafe")
    if any(
        x.endswith((" ", "."))
        or ":" in x
        or re.fullmatch(r"(?i)(con|nul|prn|aux|com\d|lpt\d)(\..*)?", x)
        for x in p.parts[bool(p.anchor) :]
    ):
        raise Problem("unsafe")
    if p.is_absolute():
        if not external or p.is_relative_to(root):
            raise Problem("unsafe")
        return root_path(p)
    if p.as_posix() != DEFAULT and (not p.parts or excluded(p.as_posix(), [])):
        raise Problem("unsafe")
    path = root / p
    parent = path
    while not os.path.lexists(parent):
        parent = parent.parent
    root_path(parent)
    return path


def preferences(db: Ledger, overrides: dict, *, persist=False, external=False) -> dict:
    cfg = settings(db.root)
    stored = json.loads(
        db.con.execute(
            "SELECT preferences FROM workspace_identity WHERE id=?",
            (snap.identity(db),),
        ).fetchone()[0]
    )
    supplied = {k: v for k, v in overrides.items() if v is not None}
    opts = {**DEFAULTS, "language": cfg.language, **stored, **supplied}
    if opts.keys() != DEFAULTS.keys() or any(
        opts[k] not in choices for k, choices in CHOICES.items()
    ):
        raise Problem("handoff_options")
    n = opts["max_chars"]
    if not re.fullmatch("[0-9]{1,7}", str(n)) or not 1 <= int(n) <= 1000000:
        raise Problem("handoff_options")
    opts["max_chars"] = int(n)
    destination(
        db.root, opts["output"], external and "output" in supplied and not persist
    )
    if persist:
        stored.update({k: opts[k] for k in supplied})
        db.con.execute(
            "UPDATE workspace_identity SET preferences=? WHERE id=?",
            (checked(stored), snap.identity(db)),
        )
    return opts


def private_text(value: str) -> str:
    value = re.sub(
        shield.ASSIGN.pattern + shield.MASK.pattern,
        "[REDACTED]",
        shield.mask_text(value),
    )
    value = re.sub(
        r"(?i)(?:[a-z]:[\\/]|\\\\|(?<!\w)/|~/)[^\r\n]*|[\w.+-]+@[\w.-]+\.\w+",
        "[REDACTED]",
        value,
    )
    for key in ("USERNAME", "USER"):
        name = os.environ.get(key)
        if name:
            value = re.sub(
                r"(?i)(?<!\w)" + re.escape(name) + r"(?!\w)", "[REDACTED]", value
            )
    return "".join(c if c.isprintable() or c in "\n\t" else " " for c in value)


def scrub(obj, excludes):
    if isinstance(obj, str):
        if "/" in obj and not any(c.isspace() for c in obj) and excluded(obj, excludes):
            return "[REDACTED]"
        return private_text(obj)
    if isinstance(obj, list):
        return [scrub(x, excludes) for x in obj]
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            name = private_text(k) if "/" in k or "." in k else k
            if name in result:
                raise Problem("blocked_export")
            if k == "reviewer" or (
                k in ("path", "relative_path", "from")
                and isinstance(v, str)
                and excluded(v, excludes)
            ):
                result[name] = "[REDACTED]"
            else:
                result[name] = scrub(v, excludes)
        return result
    return obj


def unique(items: list, ignore=()) -> list:
    seen = set()
    result = []
    for item in items:
        key = snap.digest({k: v for k, v in item.items() if k not in ignore})
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def group_runs(runs: list) -> list:
    grouped = {}
    for run in runs:
        signature = snap.digest(
            {
                **{
                    k: v
                    for k, v in run.items()
                    if k not in ("run_id", "checked_at", "results")
                },
                "results": [
                    {k: v for k, v in result.items() if k != "checked_at"}
                    for result in run["results"]
                ],
            }
        )
        if signature in grouped:
            grouped[signature].setdefault("also_observed", []).append(
                {k: run[k] for k in ("run_id", "checked_at")}
            )
        else:
            grouped[signature] = run
    return list(grouped.values())


def opened(t: dict) -> bool:
    return t["status"] != "cancelled" and (
        t["status"] != "reported_complete" or t["verification"] != "verified"
    )


def collect(
    db: Ledger, opts: dict, task: str | None, stamp: str, split: bool
) -> tuple[dict, str]:
    if (
        (opts["scope"] == "task") != bool(task)
        or split
        and opts["profile"] != "detailed"
    ):
        raise Problem("handoff_options")
    report = {}
    view = snap.capture(db.root, report=report)
    metrics = proof.workspace(db, view)
    baseline = metrics["latest_snapshot"]
    delta = snap.compare(snap.load(db, baseline["id"]), view) if baseline else {}
    delta.pop("unchanged", None)
    rules = constraints.handoff_rules(db.root, task)
    selected = [
        key
        for key, t in view["tasks"].items()
        if (key == task if task else opts["scope"] == "all" or opened(t))
    ]
    selected.sort(
        key=lambda key: (
            {"failed": 0, "stale": 1}.get(
                view["tasks"][key]["verification"],
                2 if opened(view["tasks"][key]) else 3,
            ),
            int(key[5:]),
        )
    )
    tasks = []
    checks = {}
    omitted = Counter()
    if "task_changes" in delta:
        delta["task_changes"] = [
            change for change in delta["task_changes"] if change["id"] in selected
        ]
    # Group exact repeats only. Preserve IDs, individual baselines and provenance.
    by_rule = {}
    for rule in rules["rules"]:
        rule.pop("project_id", None)
        signature = snap.digest(
            {
                k: v
                for k, v in rule.items()
                if k not in ("id", "created_at", "updated_at", "checked_at")
            }
        )
        if signature in by_rule:
            by_rule[signature].setdefault("also_registered", []).append(
                {k: rule[k] for k in ("id", "created_at", "updated_at", "checked_at")}
            )
            omitted["duplicate_rules"] += 1
        else:
            by_rule[signature] = rule
    rules["rules"] = list(by_rule.values())
    for key in selected:
        item = proof.current(db, db.show(key), view)
        latest = item.pop("latest_validation")
        prior = proof.history(db, key)
        if latest:
            prior["runs"] = prior["runs"][1:]
            for result in latest["results"]:
                c = result.pop("criterion")
                result.update(criterion_id=c["id"], revision=c["revision"])
            for field in ("title", "task", "status", "warnings"):
                latest.pop(field, None)
        evidence = item["evidence"]
        item["evidence"] = unique(evidence, ("id", "created_at"))
        omitted["duplicate_evidence"] += len(evidence) - len(item["evidence"])
        item["files"] = list(
            dict.fromkeys(p for p in item["files"] if not excluded(p, db.excludes))
        )
        item["origin"] = "user_reported"
        previous = group_runs(prior["runs"])
        omitted["duplicate_runs"] += len(prior["runs"]) - len(previous)
        checks[key] = {
            "latest_record": latest,
            "historical_only": bool(item["stale_reasons"]),
            "previous_runs": previous,
            "reviews": prior["reviews"],
        }
        tasks.append(item)
    changes = {**delta, "git": report["git"].get("changes", [])}
    paths = {p for t in tasks for p in t["files"]}
    files = [f["path"] for f in report["inventory"] if f["path"] not in paths]
    project = {
        "name": valid_name(db.con.execute("SELECT name FROM projects").fetchone()[0]),
        "id": snap.identity(db),
    }
    hid = db.con.execute("SELECT coalesce(max(id),0)+1 FROM handoffs").fetchone()[0]
    limitations = [
        "known_patterns_only",
        "eligible_metadata_only",
        "untrusted_project_data",
        "reported_completion_requires_verification",
    ]
    if view["git"]["state"] == "not_repository":
        limitations.append(
            "No Git metadata · hash comparison only"
            if opts["language"] == "en"
            else "Git 정보 없음 · 해시만 비교"
        )
    if not view["tasks"]:
        limitations.append(
            "No tasks · contextdocket task add TITLE"
            if opts["language"] == "en"
            else "등록된 작업 없음 · contextdocket task add TITLE"
        )
    elif not tasks:
        limitations.append(
            "No open tasks · contextdocket handoff --scope all"
            if opts["language"] == "en"
            else "미완료 작업 없음 · contextdocket handoff --scope all"
        )
    if not baseline:
        limitations.append(
            "No baseline · contextdocket snapshot create"
            if opts["language"] == "en"
            else "기준 기록 없음 · contextdocket snapshot create"
        )
    if any(not v["latest_record"] for v in checks.values()):
        limitations.append(
            "Missing checks · contextdocket verify"
            if opts["language"] == "en"
            else "검증 기록 없음 · contextdocket verify"
        )
    omitted["scope"] = len(view["tasks"]) - len(tasks)
    omitted["scanner"] = report["omitted"]
    data = dict(
        schema_version=1,
        generator={"name": "CONTEXTDOCKET", "version": __version__},
        generated_at=stamp,
        handoff_id=f"HANDOFF-{hid:03d}",
        project=project,
        repository={
            **view["git"],
            **{
                k: report[k]
                for k in (
                    "languages",
                    "stack",
                    "dependencies",
                    "entrypoints",
                    "directories",
                )
            },
            "other_files": files,
        },
        current_state={
            "included": len(tasks),
            "verification_counts": dict(Counter(t["verification"] for t in tasks)),
            "snapshot_id": baseline["id"] if baseline else None,
            "issues": view["issues"],
            "previous_states": snap.headers(db),
        },
        tasks=tasks,
        validation=checks,
        constraints=rules,
        changes=changes,
        next_steps=[t["id"] for t in tasks if opened(t)],
        limitations=limitations,
        privacy={
            "policy": "known_patterns_only",
            "masked_findings": sum(f["masked"] for f in report["findings"]),
            "exclusions": report["omissions"],
            "omitted": dict(omitted),
            "source_content": "excluded",
        },
        export_settings={k: v for k, v in opts.items() if k != "output"}
        | {"split": split},
    )
    fingerprint = snap.digest(
        [view["files"], view["policy"], data, report["git"], view["tasks"]]
    )
    model = safe(scrub(data, db.excludes))
    model["privacy"]["masked"] = bool(
        model["privacy"]["masked_findings"] or "[REDACTED" in str(model)
    )
    return model, fingerprint
