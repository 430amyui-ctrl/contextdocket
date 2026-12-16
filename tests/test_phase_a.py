import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from contextdocket import cli, core, gitinfo, scanner
from contextdocket.privacy import Problem, root_path


def test_workspace(tmp_path):
    file = tmp_path / ".gitignore"
    file.write_text("keep")
    assert core.init(tmp_path, "작업", "ko")["created"]
    again = core.init(tmp_path, "other", None)
    assert not again["created"] and again["project"] == "작업"
    assert again["language"] == "ko" and file.read_text() == "keep"
    db = tmp_path / ".contextdocket/state.db"
    with sqlite3.connect(db) as con:
        assert con.execute("select count(*) from projects").fetchone() == (1,)
        con.execute("pragma user_version=99")
    with pytest.raises(Problem, match="schema"):
        core.init(tmp_path, None, None)
    assert con.execute("pragma user_version").fetchone() == (99,)
    con.close()


@pytest.mark.parametrize(
    "text",
    [
        "[",
        "bad=true",
        "language='xx'",
        "[scan]\nmax_files=0",
        "[scan]\nexclude=['../outside']",
        "[scan]\nexclude=['C:/path']",
    ],
)
def test_settings(tmp_path, text):
    core.init(tmp_path, None, None)
    (tmp_path / ".contextdocket/config.toml").write_text("schema_version=1\n" + text)
    with pytest.raises(Problem, match="config"):
        core.status(tmp_path)


def test_inventory(tmp_path):
    sub = tmp_path / "한 글"
    sub.mkdir()
    (sub / "main.py").write_text("open('PROBE','w') # TODO\n# FIXME HACK")
    (sub / "package.json").write_text('{"main":"run.js","dependencies":{"react":"1"}}')
    (sub / "run.js").write_text("")
    (sub / "index.ts").write_text("")
    (tmp_path / "pyproject.toml").write_text('[project]\ndependencies=["fastapi>=1"]')
    (tmp_path / "requirements.txt").write_text("Django==1\n-r other")
    result = scanner.scan(tmp_path, core.Limits())
    assert result == scanner.scan(tmp_path, core.Limits())
    assert result["stack"] == ["django", "fastapi", "react"]
    assert result["directories"] == ["한 글"]
    assert result["languages"] == {
        "unknown": 3,
        "Python": 1,
        "JavaScript": 1,
        "TypeScript": 1,
    }
    assert [m["kind"] for m in result["markers"]] == ["TODO", "FIXME", "HACK"]
    assert result["entrypoints"] == ["한 글/index.ts", "한 글/main.py", "한 글/run.js"]
    assert result["git"]["state"] == "not_repository"
    assert len(result["inventory"][0]["sha256"]) == 64
    assert not (tmp_path / "PROBE").exists() and not Path("PROBE").exists()


def test_limits(tmp_path, monkeypatch):
    (tmp_path / "package.json").write_text("broken")
    (tmp_path / "b").write_text("123")
    (tmp_path / "z").mkdir()
    (tmp_path / "z/deep").mkdir()

    def check(**kw):
        return scanner.scan(tmp_path, core.Limits(**kw))["issues"]

    assert check(max_text_bytes=4)["oversize"]
    assert check(max_files=1)["time_or_file_limit"]
    assert check(max_total_bytes=4)["byte_limit"]
    assert check(max_depth=1) == {"invalid_manifest": 1, "depth": 1}
    monkeypatch.setattr(
        scanner, "read", lambda *args: (_ for _ in ()).throw(PermissionError())
    )
    assert check()["unsafe_or_unreadable"] == 2


def test_privacy(tmp_path, monkeypatch, capsys):
    token = "sk-" + "Z" * 20
    for name in [
        ".env",
        ".ENV.local",
        "id_rsa",
        "a.key",
        "b.pem",
        "a.p12",
        "c.pfx",
        "x.log",
        token,
        "private.txt",
    ]:
        (tmp_path / name).write_text(token)
    (tmp_path / "test.py").write_text(
        "# TODO api_key="
        + token
        + "\npassword="
        + token
        + "\n-----BEGIN PRIVATE KEY-----"
    )
    (tmp_path / "blob").write_bytes(b"\x00")
    core.init(tmp_path, "test", None)
    home = tmp_path / ".contextdocket"
    cfg = home / "config.toml"
    cfg.write_text(cfg.read_text().replace("[]", '["private*"]'))
    monkeypatch.setattr(
        sys, "argv", ["contextdocket", "--project", str(tmp_path), "--json", "scan"]
    )
    cli.main()
    out, err = capsys.readouterr()
    assert token not in out + err
    data = json.loads(out)
    assert data["files"] == 1 and data["omitted"] == 12  # includes .contextdocket
    assert {x["kind"] for x in data["findings"]} == {
        "api_key",
        "credential",
        "private_key",
    }
    assert core.status(tmp_path)["files"] == 1
    assert all(token.encode() not in f.read_bytes() for f in home.iterdir())
    with pytest.raises(Problem):
        core.valid_name(token)


def test_links(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.write_text("TODO")
    os.link(outside, root / "link")
    assert scanner.scan(root, core.Limits())["files"] == 0
    with pytest.raises(Problem):
        root_path(root / "..")
    link = root / ".contextdocket"
    target = tmp_path / "target"
    target.mkdir()
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)
    with pytest.raises(Problem):
        core.init(root, None, None)
    assert not list(target.iterdir())


def git(folder, *args):
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=" + os.devnull,
            *args,
        ],
        cwd=folder,
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
        timeout=10,
    ).stdout


def test_git(tmp_path, monkeypatch):
    git(tmp_path, "init", "-b", "main")
    assert gitinfo.inspect(tmp_path, [])[0]["state"] == "unborn"
    for name in ["old name", "gone", "edit"]:
        (tmp_path / name).write_text(name)
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "synthetic")
    git(tmp_path, "mv", "old name", "새 파일")
    (tmp_path / "gone").unlink()
    (tmp_path / "edit").write_text("modified")
    (tmp_path / "new").write_text("a")
    git(tmp_path, "add", "new")
    (tmp_path / ".gitignore").write_text("ignored\n")
    (tmp_path / "ignored").write_text("TODO")
    (tmp_path / ".env").write_text("sensitive")
    result = scanner.scan(tmp_path, core.Limits())
    info = result["git"]
    assert info["branch"] == "main" and len(info["commit"]) == 40
    changes = {r["path"]: r["xy"] for r in info["changes"]}
    assert changes == {
        "새 파일": "R ",
        "gone": " D",
        "edit": " M",
        "new": "A ",
        ".gitignore": "??",
    }
    assert not result["markers"]
    git(tmp_path, "checkout", "--detach")
    assert gitinfo.inspect(tmp_path, [])[0]["state"] == "detached"
    token = "ghp_" + "a" * 20
    git(tmp_path, "checkout", "-b", token)
    assert token not in str(gitinfo.inspect(tmp_path, []))
    git(tmp_path, "config", "core.fsmonitor", "./untrusted")
    assert gitinfo.inspect(tmp_path, [])[0]["state"] == "restricted"
    monkeypatch.setattr(gitinfo, "executable", lambda: None)
    assert scanner.scan(tmp_path, core.Limits())["issues"]["git_unavailable"]


def test_commands(tmp_path, monkeypatch, capsys):
    def run(*args, code=0):
        monkeypatch.setattr(
            sys, "argv", ["contextdocket", "--project", str(tmp_path), *args]
        )
        if code:
            with pytest.raises(SystemExit) as error:
                cli.main()
            assert error.value.code == code
        else:
            cli.main()
        return capsys.readouterr().out

    assert "0.1.0" in run("--version")
    assert "init" in run("--help")
    assert "분석" in run("--lang", "ko", "--help")
    assert json.loads(run("--json", "doctor"))["initialized"] is False
    assert json.loads(run("--json", "status", code=2))["error"] == "init_first"
    assert "초기화" in run("--lang", "ko", "init", "--name", "demo")
    assert "프로젝트" in run("status")
    assert "Project" in run("--lang", "en", "--no-color", "status")
    assert run("--quiet", "scan") == ""
    assert (
        json.loads(run("--json", "--quiet", "--verbose", "status", code=2))["error"]
        == "usage"
    )
    assert json.loads(run("--json", "invalid", code=2))["exit_code"] == 2
    assert cli.messages("ko").keys() == cli.messages("en").keys()


def test_corrupt_storage(tmp_path):
    core.init(tmp_path, "safe", None)
    db = tmp_path / ".contextdocket/state.db"
    db.write_bytes(b"x" * 4096)
    with pytest.raises(sqlite3.DatabaseError):
        core.init(tmp_path, None, None)
    assert db.read_bytes() == b"x" * 4096


def test_sanitized_error(tmp_path, monkeypatch, capsys):
    fake = "ghp_" + "C" * 20
    monkeypatch.setattr(
        sys,
        "argv",
        ["contextdocket", "--project", str(tmp_path), "--json", "init", "--name", fake],
    )
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    out, err = capsys.readouterr()
    assert fake not in out + err and not (tmp_path / ".contextdocket").exists()
    assert json.loads(out)["error"] == "name"


def test_deadline_and_unknown(tmp_path):
    (tmp_path / "file").write_text("nothing")
    plain = scanner.scan(tmp_path, core.Limits())
    assert plain["confidence"] == "unknown"
    ticks = iter([0, 21])
    limited = scanner.scan(tmp_path, core.Limits(), lambda: next(ticks))
    assert limited["partial"] and limited["issues"]["walk_limit"]


def test_git_linked_executable(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(gitinfo, "executable", lambda: str(tmp_path / "git.exe"))
    monkeypatch.setattr(gitinfo, "run", lambda *args: pytest.fail("unsafe invocation"))
    assert gitinfo.inspect(tmp_path, [])[0]["state"] == "restricted"
