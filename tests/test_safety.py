import hashlib
import io
import json
import os
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from contextdocket import cli, core, scanner, shield, storage
from contextdocket.constraints import Locks, handoff_rules
from contextdocket.ledger import Ledger
from contextdocket.privacy import Problem


@pytest.fixture
def root(tmp_path):
    p = tmp_path / "workspace"
    p.mkdir()
    core.init(p, "sample", "en")
    return p


@pytest.fixture
def run(root, monkeypatch, capsys):
    def invoke(*args, code=0, human=False, stdin=None):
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
        monkeypatch.setattr(sys, "stdin", stdin or io.StringIO("YES\n"))
        if code:
            with pytest.raises(SystemExit) as e:
                cli.main()
            assert e.value.code == code
        else:
            cli.main()
        out, err = capsys.readouterr()
        invoke.stderr = err
        return out + err if human else json.loads(out)

    return invoke


class Terminal(io.StringIO):
    def isatty(self):
        return True


def test_lock_ids_and_ownership(root):
    with storage.database(root, True) as con:
        con.execute("INSERT INTO sqlite_sequence(name,seq) VALUES('constraints',997)")

    def insert(i):
        with storage.database(root, True) as con:
            return Locks(Ledger(con, root, [])).add(str(i))["id"]

    with ThreadPoolExecutor(max_workers=6) as workers:
        ids = list(workers.map(insert, range(12)))
    assert set(ids) == {f"LOCK-{n}" for n in range(998, 1010)}
    with storage.database(root, True) as con:
        engine = Locks(Ledger(con, root, []))
        con.execute("INSERT INTO workspace_identity(id) VALUES('foreign')")
        con.execute("UPDATE constraints SET project_id='foreign' WHERE id=998")
        with pytest.raises(Problem, match="missing_lock"):
            engine.show("LOCK-998")
        assert len(engine.rules()) == 11


def test_file_lifecycle(root, run):
    p = root / "로고.svg"
    p.write_bytes(b"alpha")
    lock = run("lock", "add", "Logo", "--path", p.name)
    original = lock["baseline"]
    assert (
        lock["id"] == "LOCK-001"
        and original["sha256"] == hashlib.sha256(b"alpha").hexdigest()
    )
    os.utime(p, (1700000000, 1700000000))
    assert run("lock", "check")["rules"][0]["result"] == "unchanged"
    p.write_bytes(b"bravo")
    for _ in range(2):
        row = run("lock", "check", "--id", lock["id"], code=3)["rules"][0]
        assert row["result"] == "modified" and row["baseline"] == original
    assert run("lock", "rebaseline", lock["id"], code=2)["error"] == "approval_denied"
    assert original["sha256"] in run.stderr and row["current_hash"] in run.stderr
    updated = run("lock", "rebaseline", lock["id"], stdin=Terminal("YES\n"))
    assert (
        updated["result"] == "unchanged" and updated["baseline_history"][1] == original
    )
    assert updated["baseline"]["sha256"] == hashlib.sha256(b"bravo").hexdigest()
    assert (
        run("lock", "update", lock["id"], "--description", "Keep")["baseline"]
        == updated["baseline"]
    )
    run("lock", "remove", lock["id"], code=2)
    assert (
        run("lock", "remove", lock["id"], stdin=Terminal("YES\n"))["result"]
        == "disabled"
    )
    assert p.read_bytes() == b"bravo" and not handoff_rules(root)["rules"]
    assert run("lock", "add", "Next")["id"] == "LOCK-002"


def test_changed_during_review(root, run):
    p = root / "name.txt"
    p.write_text("first")
    lid = run("lock", "add", "Name", "--path", p.name)["id"]
    p.write_text("second")

    def approve(*args):
        p.write_text("third")
        return True

    with storage.database(root, True) as con:
        with pytest.raises(Problem, match="lock_changed"):
            Locks(Ledger(con, root, [])).change(lid, "rebaseline", approve)
    assert len(run("lock", "show", lid)["baseline_history"]) == 1
    p.unlink()
    assert run("lock", "check", code=3)["rules"][0]["result"] == "deleted"


def test_directory_and_tasks(root, run):
    nested = root / "src" / "inner"
    nested.mkdir(parents=True)
    f = nested / "main.py"
    f.write_text("# old")
    gone = nested / "remove.py"
    gone.write_text("x")
    t = run("task", "add", "A")["id"]
    other = run("task", "add", "B")["id"]
    run(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "file_exists",
        "--path",
        "src/inner/main.py",
    )
    run("verify", "--task", t)
    run("snapshot", "create")
    assert run("lock", "add", "No deletions")["result"] == "unverified"
    assert run("lock", "check", code=6)["summary"]["unverified"] == 1
    run("lock", "add", "Preserve", "--directory", "src\\", "--task", t)
    f.write_text("# edited")
    gone.unlink()
    (nested / "new.py").write_text("# new")
    rules = run("lock", "check", code=3)["rules"]
    assert {r["change"] for r in rules[1]["changes"]} == {
        "added",
        "deleted",
        "modified",
    }
    assert run("status")["locks"] == dict(
        total=2, active=2, protected_files=2, changed=1, unverified=1, unavailable=0
    )
    shown = run("task", "show", t)
    assert (
        shown["status"] == "pending"
        and shown["verification"] == "stale"
        and len(shown["rules"]) == 2
    )
    assert len(run("task", "show", other)["rules"]) == 1
    assert run("diff")["current_rules"][1]["changes"] == rules[1]["changes"]
    assert len(handoff_rules(root, other)["rules"]) == 1
    assert json.loads(json.dumps(handoff_rules(root, t)))["rules"][1]["scope"] == "task"
    assert "보호 규칙" in run("--lang", "ko", "lock", "list", human=True)
    assert "CONSTRAINT LOCK" in run("--no-color", "lock", "list", human=True)


def test_incomplete_and_unsafe(root, run, monkeypatch):
    folder = root / "folder"
    folder.mkdir()
    (folder / "a.txt").write_text("text")
    for bad in ("../x", str(folder), "C:\\out", "//server/share", "..\\out"):
        assert run("lock", "add", "bad", "--path", bad, code=5)["error"] == "unsafe"
    assert (
        run("lock", "add", "bad", "--path", "missing", code=2)["error"]
        == "lock_missing"
    )
    run("lock", "add", "good", "--directory", "folder")
    (folder / ".env.example").write_text("password=synthetic")
    assert (
        run("lock", "add", "bad", "--directory", "folder", code=2)["error"]
        == "lock_incomplete"
    )
    assert run("lock", "check", code=6)["rules"][0]["result"] == "unavailable"
    (folder / ".env.example").unlink()
    monkeypatch.setattr(
        scanner, "read", lambda *args: (_ for _ in ()).throw(PermissionError())
    )
    row = run("lock", "check", code=6)["rules"][0]
    assert not row["changes"] and row["unavailable"]
    assert (
        run("lock", "add", "bad", "--path", "folder/a.txt", code=5)["error"]
        == "lock_unreadable"
    )


def test_limits_and_links(root, run, tmp_path):
    folder = root / "a"
    folder.mkdir()
    (folder / "inner").mkdir()
    config = root / ".contextdocket/config.toml"
    config.write_text(
        config.read_text()
        .replace("max_depth = 40", "max_depth = 1")
        .replace("exclude = []", 'exclude = ["skip.txt"]')
    )
    run("lock", "add", "nested", "--directory", "a", code=2)
    for filename in ("skip.txt", ".env.example", "old.bak", "id_rsa"):
        (root / filename).write_text("synthetic")
        assert run("privacy", "scan", "--path", filename, code=4)["scanned"] == 0
    (root / "big").write_bytes(b"X" * 1048577)
    (root / "blob").write_bytes(b"\0")
    (root / "unsupported").write_bytes(b"\xff")
    outside = tmp_path / "out"
    outside.mkdir()
    (outside / "file").write_text("external")
    os.link(outside / "file", root / "hard")
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(outside), str(root / "redirect"))
    else:
        (root / "redirect").symlink_to(outside, target_is_directory=True)
    for name in ("hard", "redirect/file"):
        run("lock", "add", "x", "--path", name, code=5)
        assert run("privacy", "scan", "--path", name, code=4)["scanned"] == 0
    data = run("privacy", "scan", code=4)
    assert {"binary", "oversize", "encoding", "depth", "unreadable"} <= {
        f["reason"] for f in data["omissions"]
    }
    assert data["incomplete"] and data["unavailable"] >= 5


def test_provider_matrix():
    fake = "X" * 20 + "123"
    for service, prefix in {
        "openai": "sk-proj-",
        "anthropic": "sk-ant-",
        "google": "AIza",
        "github": "ghp_",
        "gitlab": "glpat-",
        "aws": "AKIA",
        "slack": "xoxb-",
        "stripe": "sk_test_",
        "bearer": "Bearer ",
        "jwt": "eyJaaa.bbbb.",
    }.items():
        raw = prefix + fake
        masked, hits = shield.inspect_line("note " + raw + " end")
        assert fake not in masked and "note " in masked
        assert service in {h.rule for h in hits}
    for line in ("api_key=sk-proj-" + fake, "Authorization: Bearer " + fake):
        assert len(shield.inspect_line(line)[1]) == 1
    assert not shield.risky("Update the password reset instructions")
    assert not shield.risky("const token_count = 2")
    assert shield.inspect_line("API_KEY=YOUR_API_KEY")[1][0].status == "placeholder"


def test_formats_and_context():
    secret = "UniqueDummy" + "654321"
    for field in (
        "password",
        "passwd",
        "pwd",
        "secret",
        "client_secret",
        "private_key",
        "access_token",
        "refresh_token",
        "auth_token",
        "authorization",
        "database_url",
        "credential",
        "AWS_SECRET_ACCESS_KEY",
        "api_key",
    ):
        for pattern in ('{k} = "{s}"', "{k}: {s}", "const {k} = '{s}';", "{k}={s}"):
            raw = pattern.format(k=field, s=secret)
            assert secret not in shield.mask_text(raw)
    text = f'설정 유지\npassword="{secret}"; token="{secret}"\nhttps://user:{secret}@example.invalid/db\nAuthorization: Bearer {secret}\n~~~\napi_key={secret}\n~~~\n마지막'
    safe = shield.mask_text(text)
    assert "설정 유지" in safe and "마지막" in safe and secret not in safe
    assert all(
        f"[REDACTED:{kind}]" in safe
        for kind in ("PASSWORD", "TOKEN", "CONNECTION_STRING", "API_KEY")
    )
    assert secret not in shield.mask_text(
        "password: |\n  word\n  " + secret + "\nnext: public"
    )
    assert secret not in shield.mask_text(
        "-----BEGIN PRIVATE KEY-----\r\n" + secret + "\r\n-----END PRIVATE KEY-----"
    )
    assert secret not in shield.mask_text("https%3A%2F%2Fuser%3A" + secret + "%40host")
    assert secret not in shield.mask_text("pass\\u0077ord=" + secret)


def test_final_output(monkeypatch):
    value = "Sensitive" + "789"
    nested = {
        "title": "한글",
        "data": [{"password": value, "access_token": value}],
        "count": 2,
    }
    for raw in [nested, json.dumps(nested)]:
        result = shield.final_check(
            raw, filename="output.json", metadata={"secret": value}
        )
        assert result["allowed"] and result["masked"] and value not in str(result)
        assert json.loads(result["payload"])["title"] == "한글"
    for fmt in ("markdown", "text"):
        result = shield.final_check("## Sample\npassword=" + value, format=fmt)
        assert result["allowed"] and value not in result["payload"]
    assert not shield.final_check(nested, filename="ghp_" + value)["allowed"]
    assert not shield.final_check("{broken")["allowed"]
    assert not shield.final_check(object())["allowed"]
    monkeypatch.setattr(shield, "serialize", lambda _: json.dumps({"password": value}))
    assert "payload" not in shield.final_check({"label": "safe"})
    monkeypatch.setattr(shield, "serialize", lambda _: 1 / 0)
    assert not shield.final_check(nested)["allowed"]


def test_private_writes_and_output(root, run):
    value = "glpat-" + "U" * 19
    p = root / "config.py"
    text = f'password="{value}"\napi_key="YOUR_API_KEY"\n'
    p.write_text(text)
    (root / (value + ".txt")).write_text("never reveal")
    result = run("privacy", "scan", code=4)
    assert value not in str(result) and result["counts"]["PASSWORD"] == 1
    assert result["placeholders"] == 1 and result["export_status"] == "blocked"
    assert run("status")["latest_privacy"]["scanned"] == 1
    assert p.read_text() == text
    assert run("privacy", "scan", "--path", "config.py", code=4)["targets"] == 1
    assert value not in run("--lang", "ko", "privacy", "scan", human=True, code=4)
    run("privacy", "scan", "--path", "../" + value, code=5)
    assert value not in run.stderr
    t = run("task", "add", value, "--instruction-file", "config.py")["id"]
    run("task", "evidence", "add", t, "--type", "manual_note", "--description", value)
    run(
        "task", "criterion", "add", t, "--type", "manual_review", "--description", value
    )
    run(
        "manual-review",
        t,
        "1",
        "--reviewer",
        "Tester",
        "--result",
        "passed",
        "--note",
        value,
    )
    run("verify")
    run("snapshot", "create", "--name", value)
    run("lock", "add", "x'); DROP TABLE tasks; --", "--description", value)
    assert value not in str(handoff_rules(root))
    assert all(
        value.encode() not in p.read_bytes()
        for p in (root / ".contextdocket").iterdir()
    )
    with storage.database(root, True) as con:
        con.execute("UPDATE tasks SET title=? WHERE id=1", (value,))
    shown = run("task", "show", t)
    assert value not in str(shown) and shown["privacy_warning"]
    with storage.database(root) as con:
        assert con.execute("SELECT title FROM tasks WHERE id=1").fetchone()[0] == value


def test_v3_migration(root, run, monkeypatch):
    t = run("task", "add", "demo")["id"]
    run(
        "task",
        "criterion",
        "add",
        t,
        "--type",
        "manual_review",
        "--description",
        "look",
    )
    run("task", "evidence", "add", t, "--type", "manual_note", "--description", "info")
    run("verify", code=6)
    (root / "a").write_text("sample")
    run("snapshot", "create")
    home = root / ".contextdocket"
    db = home / "state.db"
    cfg = (home / "config.toml").read_bytes()
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("ALTER TABLE workspace_identity DROP COLUMN preferences")
        for table in (
            "handoff_files",
            "handoffs",
            "protected_files",
            "constraint_baselines",
            "constraints",
            "privacy_scans",
        ):
            con.execute("DROP TABLE " + table)
        con.execute("PRAGMA user_version=3")

    def existing(path):
        with closing(sqlite3.connect(path)) as con:
            return [
                con.execute("SELECT * FROM " + t).fetchall()
                for t in (
                    "tasks",
                    "evidence",
                    "validation_runs",
                    "validation_results",
                    "snapshots",
                    "snapshot_files",
                    "snapshot_tasks",
                    "acceptance_criteria",
                )
            ]

    old = existing(db)
    with monkeypatch.context() as m:
        m.setattr(storage, "V4", storage.V4 + ("invalid sql",))
        with pytest.raises(sqlite3.Error):
            core.init(root, None, None)
    assert existing(db) == old
    with storage.database(root) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (3,)
    for _ in range(2):
        core.init(root, None, None)
    assert existing(db) == old and (home / "config.toml").read_bytes() == cfg
    backups = list(home.glob("before-v3-*.bak"))
    assert backups and all(existing(p) == old for p in backups)
    with storage.database(root) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (5,)
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
