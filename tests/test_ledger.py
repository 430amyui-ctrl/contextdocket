import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from contextdocket import cli, core
from contextdocket.ledger import Ledger
from contextdocket.privacy import Problem
from contextdocket.storage import STATES, database


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "sample"
    root.mkdir()
    core.init(root, "demo", "en")
    return root


@pytest.fixture
def call(project, monkeypatch, capsys):
    def invoke(*args, code=0, human=False):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "contextdocket",
                "--project",
                str(project),
                *(() if human else ("--json",)),
                *args,
            ],
        )
        if code:
            with pytest.raises(SystemExit) as error:
                cli.main()
            assert error.value.code == code
        else:
            cli.main()
        out, err = capsys.readouterr()
        assert not err or code
        if human:
            return out + err
        data = json.loads(out)
        assert data["schema_version"] == 1 and data["generator_version"] == "0.1.0"
        return data

    return invoke


def test_long_input_and_relations(project, call):
    text = "사용자의 지시를 보존합니다.\r\n" * 6000
    (project / "요청.txt").write_bytes(text.encode())
    (project / "files.txt").write_text("a.py\nsrc/b.py\n")
    row = call(
        "task",
        "add",
        "기능",
        "--instruction-file",
        "요청.txt",
        "--description-file",
        "요청.txt",
        "--files-from",
        "files.txt",
        "--requirement",
        "하나",
        "--requirement",
        "둘",
    )
    assert row["original_instruction"] == row["description"] == text
    assert row["files"] == ["a.py", "src/b.py"] and row["requirements"] == [
        "하나",
        "둘",
    ]
    assert row["priority"] == "medium" and row["id"] == "TASK-001"
    new = call(
        "task",
        "update",
        row["id"],
        "--title",
        "수정",
        "--description",
        "설명",
        "--file",
        "c.py",
        "--requirement",
        "변경",
    )
    assert new["original_instruction"] == text and new["description"] == "설명"
    assert new["requirements"] == ["변경"] and new["files"] == ["c.py"]
    assert new["updated_at"] >= new["created_at"] and new["revision"] == 2
    cleared = call("task", "update", row["id"], "--clear-files", "--clear-requirements")
    assert cleared["requirements"] == cleared["files"] == []


def test_restart(project):
    def run(*args):
        command = [
            sys.executable,
            "-m",
            "contextdocket",
            "--project",
            str(project),
            "--json",
            "task",
            *args,
        ]
        return json.loads(
            subprocess.run(command, check=True, capture_output=True, timeout=20).stdout
        )

    first = run("add", "first", "--instruction", "original", "--file", "test.py")
    run("update", first["id"], "--status", "cancelled")
    assert run("add", "second")["id"] == "TASK-002"
    saved = run("show", first["id"])
    assert (
        saved["status"] == "cancelled"
        and saved["original_instruction"] == "original"
        and saved["files"] == ["test.py"]
    )


def test_concurrent_ids(project):
    with database(project, True) as con:
        con.execute("INSERT INTO sqlite_sequence(name,seq) VALUES('tasks',997)")

    def register(i):
        with database(project, True) as con:
            return Ledger(con, project, []).add(str(i))["id"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(register, range(24)))
    assert set(ids) == {f"TASK-{i}" for i in range(998, 1022)}
    assert core.status(project)["tasks"]["total"] == 24


def test_migration(project, call):
    # Recreate a populated v1 database using its original projects/scans definitions.
    db = project / ".contextdocket/state.db"
    with closing(sqlite3.connect(db)) as con, con:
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
            "snapshot_files",
            "snapshot_tasks",
            "snapshots",
            "workspace_identity",
            "reviews",
            "evidence",
            "acceptance_criteria",
            "requirements",
            "task_files",
            "tasks",
        ):
            con.execute("DROP TABLE " + table)
        con.execute("PRAGMA user_version=1")
        con.execute(
            "INSERT INTO scans(project_id,created_at,result) VALUES(1,?,?)",
            (
                core.now(),
                json.dumps(dict(files=19, omitted=2, warnings=1, partial=True)),
            ),
        )
        before = [
            con.execute("SELECT * FROM " + table).fetchall()
            for table in ("projects", "scans")
        ]
    assert call("task", "list")["total"] == 0
    assert call("status")["files"] == 19
    with database(project) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (1,)
    call("task", "add", "bad", "--priority", "x", code=2)
    with database(project) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (1,)
        assert not con.execute(
            "SELECT 1 FROM sqlite_master WHERE name='tasks'"
        ).fetchone()
    assert call("task", "add", "valid")["id"] == "TASK-001"
    assert call("init")["tasks"]["total"] == 1
    with database(project) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (5,)
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
        assert [
            con.execute("SELECT * FROM " + table).fetchall()
            for table in ("projects", "scans")
        ] == before


def test_progress_counts_and_sort(call):
    for name in ("medium", "low", "critical", "high"):
        call("task", "add", name, "--priority", name)
    assert [
        x["priority"] for x in call("task", "list", "--sort", "priority")["tasks"]
    ] == ["critical", "high", "medium", "low"]
    assert call("task", "list")["tasks"][0]["priority"] == "medium"
    for state in STATES:
        row = call(
            "task", "update", "TASK-001", "--status", state, "--priority", "critical"
        )
        assert row["status"] == state and row["verification"] == "unverified"
        counts = call("status")["tasks"]
        assert counts["total"] == counts["unverified"] == 4
        assert counts[state] == (4 if state == "pending" else 1)
    for option, bad in (
        ("--status", "verified"),
        ("--priority", "urgent"),
        ("--verification", "verified"),
    ):
        assert "error" in call("task", "update", "TASK-001", option, bad, code=2)
    assert call("task", "show", "TASK-700", code=2)["error"] == "missing_task"


def test_criteria_and_evidence(project, call):
    (project / "a.py").write_text("original")
    task = call("task", "add", "review")["id"]
    inert = "echo SHOULD_NOT_RUN > ran"
    for kind in (
        "file_exists",
        "file_changed",
        "pattern_match",
        "manual_review",
        "test_pass",
    ):
        args = ["--path", "a.py"] if kind.startswith("file") else ["--value", inert]
        if kind == "pattern_match":
            args += ["--path", "a.py"]
        call("task", "criterion", "add", task, "--type", kind, *args)
    assert len(call("task", "criterion", "list", task)["criteria"]) == 5
    changed = call(
        "task",
        "criterion",
        "update",
        task,
        "1",
        "--description",
        "inspect",
        "--optional",
    )["criteria"][0]
    assert (
        not changed["required"]
        and changed["description"] == "inspect"
        and changed["revision"] == 2
    )
    call("task", "update", task, "--status", "reported_complete")
    for kind, opt, value in (
        ("file", "--path", "a.py"),
        ("git_commit", "--identifier", "a123456"),
        ("test_result", "--identifier", "suite"),
        ("manual_note", "--description", inert),
    ):
        call(
            "task",
            "evidence",
            "add",
            task,
            "--type",
            kind,
            opt,
            value,
            "--criterion-id",
            "1",
        )
    items = call("task", "evidence", "list", task)["evidence"]
    assert len(items) == 4 and all(
        i["origin"] == "user_reported"
        and i["criterion_revision"] == 2
        and i["created_at"]
        for i in items
    )
    call("task", "criterion", "remove", task, "1")
    assert (
        call("task", "criterion", "remove", task, "1", code=2)["error"]
        == "missing_criterion"
    )
    other = call("task", "add", "other")["id"]
    assert (
        call(
            "task",
            "evidence",
            "add",
            other,
            "--type",
            "file",
            "--path",
            "a.py",
            "--criterion-id",
            "2",
            code=2,
        )["error"]
        == "missing_criterion"
    )
    result = call("task", "show", task)
    assert len(result["criteria"]) == 4 and result["evidence"] == items
    assert (
        result["verification"] == "unverified"
        and result["status"] == "reported_complete"
    )
    assert (
        (project / "a.py").read_text() == "original"
        and not (project / "ran").exists()
        and not Path("ran").exists()
    )


def test_unsafe_paths(project, call):
    outside = project.parent / "outside"
    outside.write_text("external")
    for bad in (
        "../outside",
        "foo\\..\\outside",
        str(outside),
        "C:/temp/test",
        "//server/share",
        ".env",
        ".contextdocket/state.db",
    ):
        assert call("task", "add", "bad", "--file", bad, code=5)["error"] == "unsafe"
    assert call("task", "list")["total"] == 0
    assert call("task", "add", "good")["id"] == "TASK-001"
    call(
        "task",
        "criterion",
        "add",
        "TASK-001",
        "--type",
        "file_exists",
        "--path",
        "../outside",
        code=5,
    )
    call(
        "task",
        "evidence",
        "add",
        "TASK-001",
        "--type",
        "file",
        "--path",
        "../outside",
        code=5,
    )
    call("task", "add", "bad", "--instruction-file", "../outside", code=5)
    assert outside.read_text() == "external"


def test_link_rejection(project):
    external = project.parent / "external"
    external.mkdir()
    outside = external / "file"
    outside.write_text("external")
    os.link(outside, project / "hard")
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(external), str(project / "redirect"))
    else:
        (project / "redirect").symlink_to(external, target_is_directory=True)
    with database(project, True) as con:
        db = Ledger(con, project, [])
        for bad in ("hard", "redirect/file", "redirect/planned"):
            with pytest.raises(Problem, match="unsafe"):
                db.path(bad)


def test_redaction_and_sql(project, call, monkeypatch, capsys):
    fake = "ghp_" + "Q" * 18
    password = "example" + "123456"
    private = "payload" + "987654321"
    (project / "request.txt").write_text(
        f"ok\npassword={password}\n-----BEGIN PRIVATE KEY-----\n{private}\n-----END PRIVATE KEY-----\nend"
    )
    title = "x'); DROP TABLE tasks; --"
    row = call(
        "task",
        "add",
        title,
        "--instruction-file",
        "request.txt",
        "--description",
        fake,
        "--requirement",
        "token=" + password,
    )
    assert row["title"] == title and "[REDACTED]" in row["original_instruction"]
    task = row["id"]
    criterion = call(
        "task",
        "criterion",
        "add",
        task,
        "--type",
        "manual_review",
        "--description",
        fake,
    )
    note = call(
        "task",
        "evidence",
        "add",
        task,
        "--type",
        "manual_note",
        "--description",
        "Bearer " + password,
    )
    shown = call("task", "show", task, human=True)
    error = call("task", "update", task, "--priority", fake, code=2, human=True)
    raw = b"".join(p.read_bytes() for p in (project / ".contextdocket").iterdir())
    for secret in (fake, password, private):
        assert (
            secret not in str([row, criterion, note, shown, error])
            and secret.encode() not in raw
        )


def test_locales_narrow(call, monkeypatch):
    monkeypatch.setenv("COLUMNS", "32")
    monkeypatch.setenv("NO_COLOR", "1")
    call("task", "add", "자동 저장")
    ko = call("--lang", "ko", "task", "list", human=True)
    en = call("--lang", "en", "--no-color", "task", "list", human=True)
    assert "미검증" in ko and "대기" in ko and "Unverified" in en
    assert "TASK-001" in ko and "\x1b" not in ko + en
    assert call("--lang", "ko", "task", "list") == call("--lang", "en", "task", "list")
