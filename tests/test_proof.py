import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing

import pytest

from contextdocket import checks, cli, core, proof, scanner, storage
from contextdocket import snapshots as snap
from contextdocket.ledger import Ledger
from contextdocket.privacy import Problem


@pytest.fixture
def root(tmp_path):
    path = tmp_path / "project"
    path.mkdir()
    core.init(path, "sample", "en")
    return path


@pytest.fixture
def invoke(root, monkeypatch, capsys):
    def run(*args, code=0, human=False):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "contextdocket",
                "--project",
                str(root),
                *(() if human else ("--json",)),
                *args,
            ],
        )
        if code:
            with pytest.raises(SystemExit) as exc:
                cli.main()
            assert exc.value.code == code
        else:
            cli.main()
        out, err = capsys.readouterr()
        return out + err if human else json.loads(out)

    return run


def test_files_and_decisions(root, monkeypatch):
    file = root / "a.py"
    file.write_text("one\nHello42\n")
    with storage.database(root, True) as con:
        db = Ledger(con, root, [])
        t = db.add("demo")["id"]

        def run():
            return proof.verify(db, db.show(t), snap.capture(root))

        assert run()["verification"] == "unverified"
        db.criterion(t, "file_exists", "a.py")
        db.criterion(t, "pattern_match", "a.py", "hELLo", ignore_case=True)
        db.criterion(t, "pattern_match", "a.py", "never", mode="absent")
        db.criterion(t, "pattern_match", "a.py", r"Hello\d+", mode="regex")
        db.criterion(t, "file_exists", "none", required=False)
        result = run()
        assert result["verification"] == "verified" and result["optional_warnings"] == [
            5
        ]
        assert [r["line"] for r in result["results"][1:4]] == [2, None, 2]
        db.criterion(t, "manual_review", description="inspect")
        assert run()["verification"] == "partial"
        db.criterion(t, "file_exists", "gone")
        assert run()["verification"] == "failed"
        (root / "gone").mkdir()
        assert run()["results"][-1]["reason"] == "directory"
        monkeypatch.setattr(
            scanner, "read", lambda *a: (_ for _ in ()).throw(PermissionError())
        )
        unknown = run()["results"][0]
        assert unknown["outcome"] == "error" and unknown["target"]["exists"] is None


def test_baselines(root, invoke):
    p = root / "a"
    p.write_bytes(b"abc")
    invoke("snapshot", "create")
    t = invoke("task", "add", "baseline")["id"]
    add = ["task", "criterion", "add", t, "--type", "file_changed", "--path", "a"]
    invoke(*add)
    assert (
        invoke("verify", code=6)["checks"][0]["results"][0]["reason"]
        == "baseline_required"
    )
    invoke("task", "criterion", "update", t, "1", "--value", "SNAP-001")
    invoke(*add, "--value", hashlib.sha256(b"abc").hexdigest())
    os.utime(p, (1700000000, 1700000000))
    assert invoke("verify", code=1)["checks"][0]["counts"]["failed"] == 2
    p.write_bytes(b"xyz")
    assert invoke("verify")["checks"][0]["verification"] == "verified"
    p.unlink()
    assert invoke("task", "show", t)["verification"] == "stale"
    assert invoke("verify", code=1)["checks"][0]["results"][0]["reason"] == "missing"


def test_staleness_and_reports(root, invoke):
    p = root / "code.py"
    p.write_text("ok")
    t = invoke("task", "add", "example", "--file", "code.py")["id"]
    invoke("task", "update", t, "--status", "reported_complete")
    assert set(invoke("status")["mismatches"][t]) == {
        "reported_unverified",
        "no_criteria",
        "no_support",
    }
    invoke(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "pattern_match",
        "--path",
        "code.py",
        "--value",
        "ok",
    )
    first = invoke("verify", "--task", t)["checks"][0]
    assert first["status"] == "reported_complete" and not first["warnings"]
    p.write_text("changed")
    assert invoke("status")["verification_counts"]["stale"] == 1
    assert "changed_since_report" in invoke("task", "show", t)["warnings"]
    assert "reported_failed" in invoke("verify", code=1)["checks"][0]["warnings"]
    invoke("task", "criterion", "update", t, "1", "--value", "changed")
    assert invoke("task", "show", t)["verification"] == "stale"
    invoke("verify")
    invoke("task", "criterion", "update", t, "1", "--mode", "absent")
    assert invoke("task", "list")["tasks"][0]["verification"] == "stale"
    assert (
        invoke("verification-history", t)["runs"][-1]["results"][0]["criterion"][
            "value"
        ]
        == "ok"
    )
    assert "구현 근거 검증" in invoke("--lang", "ko", "verify", human=True, code=1)
    assert "PROOF CHECK" in invoke("--no-color", "verify", human=True, code=1)


def test_human_and_import(root, invoke):
    t = invoke("task", "add", "check")["id"]
    invoke(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "manual_review",
        "--description",
        "review",
    )
    invoke(
        "task",
        "evidence",
        "add",
        t,
        "--type",
        "manual_note",
        "--description",
        "pass",
        "--criterion-id",
        "1",
    )
    assert invoke("verify", code=6)["checks"][0]["verification"] == "unverified"
    invoke(
        "manual-review",
        t,
        "1",
        "--result",
        "passed",
        "--reviewer",
        "Reviewer",
        "--note",
        "checked",
    )
    assert invoke("verify")["checks"][0]["results"][0]["origin"] == "human"
    invoke(
        "task", "criterion", "add", t, "--type", "test_pass", "--description", "tests"
    )
    invoke(
        "task",
        "evidence",
        "add",
        t,
        "--type",
        "test_result",
        "--criterion-id",
        "2",
        "--description",
        "passed",
    )
    assert (
        invoke("verify", code=6)["checks"][0]["results"][1]["origin"] == "user_reported"
    )
    xml = root / "test.xml"
    xml.write_text(
        '<testsuite><testcase name="one"/><testcase><skipped/></testcase></testsuite>'
    )
    imported = invoke("import-junit", t, "2", "--path", "test.xml")
    assert (
        imported["passed"] == imported["skipped"] == 1
        and imported["outcome"] == "pending"
    )
    result = invoke("verify", code=6)["checks"][0]
    assert (
        result["results"][1]["origin"] == "imported"
        and result["verification"] == "unverified"
    )
    xml.write_text(
        '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///invalid">]><testsuite>&x;</testsuite>'
    )
    assert (
        invoke("import-junit", t, "2", "--path", "test.xml", code=2)["error"]
        == "bad_xml"
    )


def test_limits_and_inert_text(root, invoke):
    assert checks.match("a" * 80000, "(a+)+$", "regex", False)[0] == "error"
    assert checks.match("a" * 300000, "abc", "regex", False)[0] == "error"
    assert checks.match("abc", "[", "regex", False)[0] == "error"
    assert checks.match("abc", "a" * 129, "regex", False)[0] == "error"
    (root / "big.py").write_bytes(b"a" * 1048577)
    t = invoke("task", "add", "limit")["id"]
    invoke(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "pattern_match",
        "--path",
        "big.py",
        "--value",
        "a",
    )
    assert invoke("verify", code=5)["checks"][0]["results"][0]["reason"] == "oversize"
    assert (
        invoke(
            "task",
            "criterion",
            "add",
            t,
            "--type",
            "file_exists",
            "--path",
            "../outside",
            code=5,
        )["error"]
        == "unsafe"
    )


def test_actual_pytest(root, monkeypatch, capsys):
    script = root / "test_a.py"
    secret = "ghp_" + "Q" * 23
    script.write_text("def test_a():\n print('ghp'+'_'+'Q'*23)\n assert True\n")
    with storage.database(root, True) as con:
        db = Ledger(con, root, [])
        t = db.add("testing")["id"]
        db.criterion(t, "test_pass", "test_a.py")

        def execute(approve=None):
            return proof.verify(db, db.show(t), snap.capture(root), approve)

        assert execute()["verification"] == "unverified"
        assert (
            execute(lambda *args: False)["results"][0]["reason"] == "approval_required"
        )
        seen = []

        def approve(argv, cwd, timeout, limit):
            assert cwd == root and argv[-1] == "./test_a.py" and "-m" in argv
            seen.append(argv)
            return True

        passed = execute(approve)
        assert passed["verification"] == "verified" and len(seen) == 1
        assert passed["results"][0]["observation"]["passed"] == 1
        assert secret not in json.dumps(proof.history(db, t))
        script.write_text("def test_a(): assert False")
        assert (
            proof.current(db, db.show(t), snap.capture(root))["verification"] == "stale"
        )
        assert execute(approve)["verification"] == "failed"
        script.write_text("import pytest\ndef test_a(): pytest.skip()")
        assert execute(approve)["results"][0]["outcome"] == "skipped"
        script.write_text("# empty")
        assert execute(approve)["verification"] == "unverified"
        script.write_text("import time\ntime.sleep(5)")
        assert (
            checks.pytest_run(root, "test_a.py", approve, timeout=1)["reason"]
            == "timeout"
        )
        script.write_text("print('X'*100000)")
        assert (
            checks.pytest_run(root, "test_a.py", approve, cap=512)["reason"]
            == "output_limit"
        )
    assert secret.encode() not in (root / ".contextdocket/state.db").read_bytes()
    assert secret not in str(capsys.readouterr())


def test_denied_noninteractive(root, invoke, monkeypatch):
    import io

    monkeypatch.setattr(sys, "stdin", io.StringIO("YES\n"))
    p = root / "test_no.py"
    p.write_text("open('executed','w')")
    t = invoke("task", "add", "test")["id"]
    invoke(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "test_pass",
        "--path",
        p.name,
        "--value",
        "echo unsafe",
    )
    result = invoke("verify", "--allow-tests", "--task", t, code=6)
    assert result["checks"][0]["results"][0]["reason"] == "invalid_selector"
    invoke("task", "criterion", "update", t, "1", "--value", "test_safe")
    result = invoke("verify", "--allow-tests", "--task", t, code=6)
    assert result["checks"][0]["results"][0]["reason"] == "approval_required"
    assert not (root / "executed").exists()


def test_diff_and_exclusions(root, invoke):
    assert invoke("diff", code=2)["error"] == "no_snapshot"
    for name in ["move", "delete", "same", "hide", "large"]:
        (root / name).write_text("old")
    fake = "sk-" + "Z" * 16
    (root / ".env").write_text(fake)
    (root / "sensitive").write_text("password=" + fake)
    t = invoke("task", "add", "A")["id"]
    invoke("task", "criterion", "add", t, "--type", "file_exists", "--path", "move")
    invoke("verify")
    first = invoke("snapshot", "create", "--name", "First")
    assert first["id"] == "SNAP-001"
    (root / "move").write_text("new")
    (root / "added").write_text("a")
    (root / "delete").unlink()
    (root / "large").write_bytes(b"x" * 1048577)
    cfg = root / ".contextdocket/config.toml"
    cfg.write_text(cfg.read_text().replace("[]", '["hide"]'))
    invoke(
        "task",
        "update",
        t,
        "--title",
        "B",
        "--priority",
        "critical",
        "--status",
        "cancelled",
    )
    invoke("task", "add", "New")
    delta = invoke("diff")
    assert (
        delta["added"] == ["added"]
        and delta["deleted"] == ["delete"]
        and delta["modified"] == ["move"]
    )
    assert "same" in delta["unchanged"] and delta["comparison"] == "hash_only"
    assert {"large", "hide", "sensitive"} == {r["path"] for r in delta["unavailable"]}
    changes = delta["task_changes"][0]["changes"]
    assert changes["verification"] == {"before": "verified", "after": "stale"}
    assert (
        changes["status"]["after"] == "cancelled" and changes["title"]["after"] == "B"
    )
    assert len(delta["task_changes"]) == 2
    invoke("task", "criterion", "remove", t, "1")
    assert invoke("snapshot", "create")["id"] == "SNAP-002"
    assert invoke("snapshot", "list")["snapshots"][0]["id"] == "SNAP-002"
    assert invoke("snapshot", "show", "SNAP-001")["tasks"][t]["title"] == "A"
    assert (
        "criteria"
        in invoke("diff", "--from", "SNAP-001", "--to", "SNAP-002")["task_changes"][0][
            "changes"
        ]
    )
    assert not invoke("diff")["modified"]
    assert fake.encode() not in (root / ".contextdocket/state.db").read_bytes()


def test_snapshot_project_and_rollback(root):
    with pytest.raises(Problem):
        with storage.database(root, True) as con:
            db = Ledger(con, root, [])
            view = snap.capture(root)
            view["tasks"] = {"bad": {}}
            snap.save(db, view, "bad", "")
    with storage.database(root, True) as con:
        db = Ledger(con, root, [])
        assert snap.headers(db) == []
        view["tasks"] = {}
        snap.save(db, view, "ok", "")
        con.execute("INSERT INTO workspace_identity(id) VALUES('foreign')")
        con.execute("UPDATE snapshots SET project_id='foreign'")
        with pytest.raises(Problem, match="no_snapshot"):
            snap.load(db, "SNAP-001")


def test_v2_backup_and_rollback(root, monkeypatch):
    dbpath = root / ".contextdocket/state.db"
    cfg = (root / ".contextdocket/config.toml").read_bytes()
    tables = (
        "projects",
        "tasks",
        "requirements",
        "task_files",
        "acceptance_criteria",
        "evidence",
        "scans",
    )
    with storage.database(root, True) as con:
        db = Ledger(con, root, [])
        t = db.add("test", requirements=["A"], files=["a"])["id"]
        db.criterion(t, "file_exists", "a")
        db.evidence(t, "manual_note", description="user", cid=1)
        con.execute(
            "INSERT INTO scans(project_id,created_at,result) VALUES(1,?,?)",
            (core.now(), '{"files":1,"omitted":0,"warnings":0,"partial":false}'),
        )
        for table in (
            "handoff_files",
            "handoffs",
            "privacy_scans",
            "protected_files",
            "constraint_baselines",
            "constraints",
            "completion_inputs",
            "validation_results",
            "validation_runs",
            "snapshot_tasks",
            "snapshot_files",
            "snapshots",
            "workspace_identity",
            "reviews",
        ):
            con.execute("DROP TABLE " + table)
        con.execute("PRAGMA user_version=2")

    def data(path):
        with closing(sqlite3.connect(path)) as con:
            return [
                con.execute("PRAGMA user_version").fetchone()[0],
                *[con.execute("SELECT * FROM " + t).fetchall() for t in tables],
            ]

    old = data(dbpath)
    with monkeypatch.context() as m:
        m.setattr(storage, "V3", storage.V3 + ("invalid sql",))
        with pytest.raises(sqlite3.Error):
            core.init(root, None, None)
    assert data(dbpath) == old
    core.init(root, None, None)
    core.init(root, None, None)
    assert data(dbpath) == [5, *old[1:]]
    backups = list(dbpath.parent.glob("before-v2-*.bak"))
    assert backups and all(data(path) == old for path in backups)
    assert cfg == (root / ".contextdocket/config.toml").read_bytes()


def test_explicit_consent_and_target(root, invoke, monkeypatch):
    import io

    class Terminal(io.StringIO):
        def isatty(self):
            return True

    p = root / "test_select.py"
    p.write_text("def test_good(): assert True\ndef test_bad(): assert False")
    t = invoke("task", "add", "target")["id"]
    invoke(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "test_pass",
        "--path",
        p.name,
        "--value",
        "test_good",
    )
    monkeypatch.setattr(sys, "stdin", Terminal("YES\n"))
    data = invoke("verify", "--task", t, "--allow-tests", human=True)
    assert (
        "argv" in data
        and "test_select.py::test_good" in data
        and "Trusted projects" in data
    )
    assert invoke("task", "show", t)["verification"] == "verified"
    invoke("task", "criterion", "update", t, "1", "--value", "test_absent")
    monkeypatch.setattr(sys, "stdin", Terminal("YES\n"))
    result = invoke("verify", "--task", t, "--allow-tests", code=6)
    assert result["checks"][0]["verification"] == "unverified"


def test_boundaries_and_unavailable(root, invoke, tmp_path):
    import os

    f = root / "safe.py"
    f.write_text("before")
    t = invoke("task", "add", "links")["id"]
    invoke("task", "criterion", "add", t, "--type", "file_exists", "--path", f.name)
    invoke("snapshot", "create")
    f.unlink()
    outside = tmp_path / "outside"
    outside.write_text("external")
    os.link(outside, f)
    assert (
        invoke("verify", code=5)["checks"][0]["results"][0]["target"]["exists"] is None
    )
    delta = invoke("diff")
    assert not delta["deleted"] and delta["unavailable"][0]["path"] == "safe.py"
    assert outside.read_text() == "external"
