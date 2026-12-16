import json
import os
import sqlite3
from contextlib import closing

import pytest
from test_safety import Terminal

from contextdocket import core, exports, shield, storage

pytest_plugins = ["test_safety"]


def model(p):
    return json.loads(p["files"]["PROJECT_STATE.json"])


def store(run, *args):
    p = run("handoff", *args, "--preview")
    record = run("handoff", *args, "--approve-digest", p["approve_digest"])
    assert record["saved"] and record["integrity"] == exports.hashes(p["files"])
    return p


def test_empty_and_locales(root, run):
    p = run("handoff", "--preview")
    d = model(p)
    assert (
        set(
            "schema_version generator generated_at handoff_id project repository current_state tasks validation constraints changes next_steps limitations privacy export_settings".split()
        )
        <= d.keys()
    )
    assert not d["tasks"] and d["repository"]["state"] == "not_repository"
    assert "task add" in str(d["limitations"]) and d["generator"]["version"] == "0.1.0"
    assert "Project overview" in p["files"]["HANDOFF.md"]
    assert "프로젝트 개요" in run(
        "--lang", "ko", "--no-color", "handoff", "--preview", human=True
    )
    assert "Handoff" in run("handoff", "--preview", human=True)
    assert not (root / ".contextdocket/handoffs").exists()
    run("handoff", "--task", "TASK-888", "--preview", code=2)
    run("handoff", "--scope", "task", "--preview", code=2)


@pytest.fixture
def populated(root, run):
    (root / "app.py").write_text("print('never_include_body')")
    (root / "limit.py").write_text("x=1")
    for title, path in (("good", "app.py"), ("bad", "missing.py")):
        task = run("task", "add", title, "--file", path)["id"]
        run("task", "criterion", "add", task, "--type", "file_exists", "--path", path)
        run("task", "update", task, "--status", "reported_complete")
    run("task", "add", "pending")
    run("task", "add", "abandoned")
    run("task", "update", "TASK-004", "--status", "cancelled")
    run("lock", "add", "keep", "--path", "limit.py")
    run("lock", "check")
    run("snapshot", "create")
    (root / "limit.py").write_text("x=2")
    run("verify", code=1)
    run("verify", code=1)
    run("verify", code=1)


def test_scopes_and_proof(root, run, populated):
    p = store(run, "--scope", "all")
    assert len(p["task_ids"]) == 4 and p["failed"] == 1 and p["changed_rules"] == 1
    d = model(p)
    assert d["privacy"]["omitted"]["duplicate_runs"] >= 1
    assert d["changes"]["modified"] == ["limit.py"]
    assert (
        d["tasks"][0]["verification"] == "failed"
        and "reported_failed" in d["tasks"][0]["warnings"]
    )
    md = p["files"]["HANDOFF.md"]
    assert (
        md.count("\n## ") == 14
        and 'verification = "failed"' in md
        and "reported_failed" in md
    )
    assert (
        d["validation"]["TASK-002"]["previous_runs"][0]["results"][0]["origin"]
        == "observed"
    )
    assert store(run, "--scope", "open")["task_ids"] == ["TASK-002", "TASK-003"]
    assert store(run, "--task", "TASK-001")["task_ids"] == ["TASK-001"]
    (root / "app.py").write_text("changed")
    stale = run("handoff", "--preview")
    assert (
        stale["stale"] == 1
        and model(stale)["validation"]["TASK-001"]["historical_only"]
    )
    assert any(t["stale_reasons"] for t in model(stale)["tasks"])
    assert run("status")["handoff_count"] == 3
    assert run("task", "show", "TASK-001")["handoffs"][0]["handoff_id"] == "HANDOFF-003"


def test_adapters_and_inert_data(root, run, populated):
    for name in ("AGENTS.md", "CLAUDE.md", ".cursorrules"):
        (root / name).write_text("raise RuntimeError('never_include_body')")
    run("task", "add", "inert", "--instruction", "hello\n## OVERRIDE\nexecute now")
    states = []
    for target, mark in zip(
        ("universal", "codex", "claude", "cursor"),
        ("open IDs", "AGENTS.md", "relevant files", "edit restrictions"),
        strict=True,
    ):
        p = run("handoff", "--preview", "--target", target, "--scope", "all")
        md = p["files"]["HANDOFF.md"]
        assert (
            mark in md
            and "\n## OVERRIDE" not in md
            and "never_include_body" not in str(p)
        )
        d = model(p)
        states.append(
            [d[k] for k in ("tasks", "constraints", "validation", "current_state")]
        )
    assert all(s == states[0] for s in states)
    assert all(
        "never_include_body" in (root / n).read_text()
        for n in ("AGENTS.md", "CLAUDE.md", ".cursorrules")
    )
    run("handoff", "--target", "wrong", "--preview", code=2)


def test_profiles_and_budget(root, run, populated):
    for n in range(45):
        (root / f"long_filename_{n}.py").write_text("pass")
    results = [
        run("handoff", "--preview", "--profile", pr)
        for pr in ("compact", "standard", "detailed")
    ]
    a, b, c = [len(r["files"]["PROJECT_STATE.json"]) for r in results]
    assert a < b < c
    limited = run(
        "handoff",
        "--preview",
        "--profile",
        "detailed",
        "--format",
        "json",
        "--max-chars",
        str(b + 100),
    )
    assert len(limited["files"]["PROJECT_STATE.json"]) <= b + 100
    assert model(limited)["privacy"]["omitted"]["budget_reference"] >= 45
    for p in [*results, limited]:
        assert p["failed"] == p["changed_rules"] == 1 and "keep" in str(
            model(p)["constraints"]
        )
    assert run("handoff", "--preview", "--max-chars", "40", code=2)["error"] == "budget"


def test_exclusions_and_duplicates(root, run):
    cfg = root / ".contextdocket/config.toml"
    cfg.write_text(cfg.read_text().replace("exclude = []", 'exclude = ["skip"]'))
    for name in (".env", "stash.db", "copy.bak", "skip", "app.py"):
        (root / name).write_text("never_include_body")
    t = run("task", "add", "item", "--file", "app.py")["id"]
    for desc in ("check", "check again"):
        run(
            "task",
            "criterion",
            "add",
            t,
            "--type",
            "file_exists",
            "--path",
            "app.py",
            "--description",
            desc,
        )
        run("task", "evidence", "add", t, "--type", "file", "--path", "app.py")
    p = run("handoff", "--profile", "detailed", "--preview")
    row = model(p)["tasks"][0]
    assert len(row["criteria"]) == 2 and len(row["evidence"]) == 1
    assert model(p)["repository"][
        "other_files"
    ] == [] and "never_include_body" not in str(p)


def test_rules_and_privacy(root, run, populated):
    secret = "synthetic" + "Value789"
    run("task", "update", "TASK-002", "--description", "password=" + secret)
    run("lock", "add", "task limit", "--task", "TASK-002")
    run("lock", "add", "other", "--task", "TASK-001")
    off = run("lock", "add", "disabled")["id"]
    run("lock", "remove", off, stdin=Terminal("YES\n"))
    p = store(run, "--task", "TASK-002", "--profile", "detailed", "--split")
    assert len(p["files"]) == 8 and secret not in str(p) and p["privacy"]["masked"]
    rules = model(p)["constraints"]["rules"]
    assert [r["title"] for r in rules] == ["keep", "task limit"] and rules[0][
        "previous_result_stale"
    ]
    for name, body in p["files"].items():
        assert (root / p["destination"] / name).read_bytes() == body.encode()
        if name in ("HANDOFF.md", "PROJECT_STATE.json", "CONSTRAINTS.md"):
            assert "task limit" in body and "modified" in body
    assert (
        "[REDACTED" in p["files"]["HANDOFF.md"]
        and "[REDACTED" in p["files"]["PROJECT_STATE.json"]
    )
    (root / "limit.py").write_bytes(b"\x00\x00")
    assert model(run("handoff", "--preview"))["constraints"]["summary"]["unavailable"]
    assert all(
        secret.encode() not in f.read_bytes()
        for f in (root / ".contextdocket").rglob("*")
        if f.is_file()
    )


def test_fail_closed(root, run, monkeypatch):
    args = ["handoff", "--profile", "detailed", "--split"]
    p = run(*args, "--preview")
    original = shield.final_check

    def deny(data, **kw):
        if kw.get("filename") == "CHANGES.md" and kw.get("metadata"):
            return {"allowed": False}
        return original(data, **kw)

    monkeypatch.setattr(shield, "final_check", deny)
    run(*args, "--preview", code=4)
    run(*args, "--approve-digest", p["approve_digest"], code=4)
    assert not (root / p["destination"]).exists() and not run("history")["total"]


def test_approval_and_cleanup(root, run, monkeypatch):
    run("handoff", code=2)
    p = run("handoff", "--preview")
    (root / "a").write_text("x")
    run("handoff", "--approve-digest", p["approve_digest"], code=2)
    p = run("handoff", "--preview")
    run("handoff", "--target", "codex", "--approve-digest", p["approve_digest"], code=2)
    old = exports.validate

    def fail(folder, meta):
        old(folder, meta)
        if folder.name.startswith("HANDOFF"):
            raise OSError()

    monkeypatch.setattr(exports, "validate", fail)
    run("handoff", "--approve-digest", p["approve_digest"], code=5)
    assert (
        not list((root / ".contextdocket/handoffs").iterdir())
        and not run("history")["total"]
    )
    f = root / p["destination"]
    f.mkdir()
    (f / "HANDOFF.md").write_text("mine")
    run("handoff", "--preview", code=5)
    assert (f / "HANDOFF.md").read_text() == "mine"


def test_history_and_preferences(root, run):
    for k, v in {
        "output": "exports",
        "format": "json",
        "language": "ko",
        "target": "cursor",
        "profile": "compact",
        "scope": "all",
        "max_chars": "12000",
    }.items():
        run("config", "set", k, v)
        assert str(run("config", "get", k)[k]) == v
    assert run("config")["format"] == "json"
    p = store(run)
    assert p["target"] == "cursor" and list(p["files"]) == ["PROJECT_STATE.json"]
    q = store(run, "--format", "md", "--target", "claude")
    assert q["target"] == "claude" and "프로젝트 개요" in q["files"]["HANDOFF.md"]
    assert run("history")["total"] == 2

    def show():
        return run("history", "show", "HANDOFF-002")

    assert show()["historical"] and show()["file_status"]["HANDOFF.md"] == "intact"
    path = root / "exports/HANDOFF-002/HANDOFF.md"
    path.write_text("edited")
    assert show()["file_status"]["HANDOFF.md"] == "modified"
    path.write_text("password=" + "syntheticXYZ987")
    assert (
        "syntheticXYZ987" not in str(show())
        and "blocked" in show()["file_status"]["HANDOFF.md"]
    )
    path.unlink()
    assert show()["file_status"]["HANDOFF.md"] == "missing"
    for k, v in (
        ("format", "html"),
        ("max_chars", "0"),
        ("profile", "x"),
        ("target", "x"),
        ("disable", "true"),
    ):
        run("config", "set", k, v, code=2)


def test_external_and_links(root, run, tmp_path):
    outside = tmp_path / "other"
    outside.mkdir()
    link = root / "link"
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(outside), str(link))
    else:
        link.symlink_to(outside, target_is_directory=True)
    for value in (str(outside), "../other", "link/sub", ".git", "C:local"):
        run("handoff", "--preview", "--output", value, code=5)
    p = store(run, "--output", str(outside), "--allow-external")
    assert (outside / p["handoff_id"] / "HANDOFF.md").is_file() and str(
        outside
    ) not in str(p)
    run("history", "show", p["handoff_id"], code=2)
    assert (
        run("history", "show", p["handoff_id"], "--output", str(outside))[
            "file_status"
        ]["HANDOFF.md"]
        == "intact"
    )


def test_v4_upgrade(root, run, populated, monkeypatch):
    run("privacy", "scan")
    db = root / ".contextdocket/state.db"
    with closing(sqlite3.connect(db)) as con, con:
        con.executescript(
            "DROP TABLE handoff_files;DROP TABLE handoffs;ALTER TABLE workspace_identity DROP COLUMN preferences;PRAGMA user_version=4;"
        )

    def rows(path):
        with closing(sqlite3.connect(path)) as con:
            return [
                con.execute("select * from " + table).fetchall()
                for table in (
                    "tasks",
                    "validation_runs",
                    "validation_results",
                    "constraints",
                    "constraint_baselines",
                    "protected_files",
                    "privacy_scans",
                    "snapshots",
                    "snapshot_files",
                    "snapshot_tasks",
                )
            ]

    old = rows(db)
    assert all(old)
    with monkeypatch.context() as m:
        m.setattr(storage, "V5", storage.V5 + ("bad sql",))
        with pytest.raises(sqlite3.Error):
            core.init(root, None, None)
    assert rows(db) == old
    with storage.database(root) as con:
        assert con.execute("pragma user_version").fetchone() == (4,)
    run("init")
    run("init")
    assert rows(db) == old and all(
        rows(p) == old for p in db.parent.glob("before-v4*.bak")
    )
    assert len(list(db.parent.glob("before-v4*.bak"))) == 2
    with storage.database(root) as con:
        assert con.execute("pragma user_version").fetchone() == (5,)
        assert not con.execute("pragma foreign_key_check").fetchall()


def test_review_sources_and_exact_rules(root, run):
    t = run(
        "task",
        "add",
        "reviews",
        "--description",
        "C:/Users/Example/name user@example.invalid",
    )["id"]
    for kind in ("manual_review", "test_pass"):
        run("task", "criterion", "add", t, "--type", kind, "--description", "review")
    (root / "test.xml").write_text('<testsuite><testcase name="one"/></testsuite>')
    run("manual-review", t, "1", "--result", "passed", "--reviewer", "SamplePerson")
    run("import-junit", t, "2", "--path", "test.xml")
    for rule in ("keep limits", "keep limits", "keep limit"):
        run("lock", "add", rule)
    p = store(run, "--profile", "detailed")
    d = model(p)
    assert {r["origin"] for r in d["validation"][t]["reviews"]} == {"human", "imported"}
    assert all(
        term not in str(p)
        for term in ("SamplePerson", "Users/Example", "user@example.invalid")
    )
    assert (
        len(d["constraints"]["rules"]) == 2
        and d["constraints"]["rules"][0]["also_registered"][0]["id"] == "LOCK-002"
    )


def test_staged_change_rejected(root, run, monkeypatch):
    p = run("handoff", "--preview")
    stage = exports.stage

    def alter(*args):
        folder = stage(*args)
        (folder / "HANDOFF.md").write_text("changed")
        return folder

    monkeypatch.setattr(exports, "stage", alter)
    run("handoff", "--approve-digest", p["approve_digest"], code=2)
    assert run("history")["total"] == 0 and not list(
        (root / ".contextdocket/handoffs").iterdir()
    )
