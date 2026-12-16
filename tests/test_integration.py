import copy
import importlib.util
import json
import re
import sqlite3
from contextlib import closing
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

from contextdocket import api, checks, shield

BASE = Path(__file__).resolve().parents[1]


def test_public_schema():
    schema = BASE / "schemas/project-state.schema.json"
    installed = files("contextdocket").joinpath("schemas", schema.name)
    assert json.loads(schema.read_bytes()) == json.loads(installed.read_bytes())
    api.validate_project_state(
        (BASE / "examples/PROJECT_STATE.json").read_text(encoding="utf8")
    )
    validator = api._validator()
    validator.check_schema(validator.schema)


def test_schema_actual_and_bad(tmp_path):
    project = tmp_path / "한글 개발"
    project.mkdir()
    api.initialize(project)
    outputs = []
    for language in ("en", "ko"):
        p = api.preview_handoff(project, options=api.HandoffOptions(language=language))
        d = json.loads(p["files"]["PROJECT_STATE.json"])
        api.validate_project_state(d)
        outputs.append(d)
    assert outputs[0]["tasks"] == outputs[1]["tasks"]
    for key, value, code in [
        ("schema_version", 99, "unsupported_schema_version"),
        ("generated_at", "2026-02-30T10:00:00Z", "invalid_project_state"),
        ("generated_at", "2026-01-01T10:00:00", "invalid_project_state"),
        ("tasks", [{"verification": "fantasy"}], "invalid_project_state"),
    ]:
        value_map = {**outputs[0], key: value}
        with pytest.raises(api.ContextDocketError, match=code):
            api.validate_project_state(value_map)
    outputs[0].pop("current_state")
    with pytest.raises(api.ContextDocketError, match="invalid_project_state"):
        api.validate_project_state(outputs[0])


def test_api_proof_and_constraints(root, run, monkeypatch):
    (root / "app.py").write_text("def test_placeholder(): raise Exception()\n")
    run("task", "add", "Example", "--file", "app.py")
    run(
        "task",
        "criterion",
        "add",
        "TASK-001",
        "--type",
        "file_exists",
        "--path",
        "missing.py",
    )
    assert api.verify(root)["exit_code"] == 1
    assert api.list_tasks(root)["tasks"] == run("task", "list")["tasks"]
    run("task", "add", "Test gate")
    run(
        "task",
        "criterion",
        "add",
        "TASK-002",
        "--type",
        "test_pass",
        "--path",
        "app.py",
    )
    monkeypatch.setattr(checks, "pytest_run", lambda *args: pytest.fail("ran code"))
    assert api.verify(root, task="TASK-002")["exit_code"] == 6
    run("lock", "add", "Preserve app", "--path", "app.py")
    (root / "app.py").write_text("pass")
    assert api.check_constraints(root)["exit_code"] == 3
    assert (
        run("lock", "check", code=3)["summary"]
        == api.check_constraints(root)["summary"]
    )
    assert api.analyze(root)["files"] == run("scan")["files"]
    assert (
        api.status(root)["verification_counts"] == run("status")["verification_counts"]
    )
    with closing(sqlite3.connect(root / ".contextdocket/state.db")) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (5,)


def test_api_export_and_privacy(root, run, monkeypatch):
    value = "synthetic" + "Value456"
    task = run("task", "add", "Masked", "--description", "password=" + value)
    options = api.HandoffOptions(target="codex", language="ko")
    preview = api.preview_handoff(root, options=options)
    data = json.loads(preview["files"]["PROJECT_STATE.json"])
    invalid = copy.deepcopy(data)
    invalid["tasks"][0]["verification"] = "incorrect"
    with pytest.raises(api.ContextDocketError, match="invalid_project_state"):
        api.validate_project_state(invalid)
    api.validate_project_state(data)
    assert value not in repr(preview) and "[REDACTED]" in repr(preview)
    assert task["id"] == data["tasks"][0]["id"]
    assert not (root / ".contextdocket/handoffs").exists()
    with pytest.raises(api.ContextDocketError, match="unsafe"):
        api.preview_handoff(root, options=api.HandoffOptions(output="../outside"))
    with pytest.raises(api.ContextDocketError, match="changed_preview"):
        api.export_handoff(root, preview["approve_digest"])
    with pytest.raises(api.ContextDocketError, match="changed_preview"):
        api.export_handoff(root, "yes", options=options)
    original = shield.final_check
    with monkeypatch.context() as patcher:
        patcher.setattr(
            shield,
            "final_check",
            lambda data, **kw: (
                {"allowed": False} if kw.get("filename") else original(data, **kw)
            ),
        )
        with pytest.raises(api.ContextDocketError, match="blocked_export"):
            api.export_handoff(root, preview["approve_digest"], options=options)
    record = api.export_handoff(root, preview["approve_digest"], options=options)
    for name, body in preview["files"].items():
        assert (root / record["destination"] / name).read_bytes() == body.encode()


def test_ci_structure():
    for name in (
        ".github/workflows/ci.yml",
        ".github/workflows/package-check.yml",
        "examples/github-actions/reusable.yml",
    ):
        text = (BASE / name).read_text(encoding="utf8")
        data = yaml.safe_load(text)
        assert data["permissions"] == {"contents": "read"}
        assert all(job["timeout-minutes"] <= 15 for job in data["jobs"].values())
        assert all(
            re.fullmatch(r"[\w/-]+@[0-9a-f]{40}", action)
            for action in re.findall(r"uses: (\S+)", text)
        )
        assert not any(
            word in text
            for word in (
                "pull_request_target",
                "id-token",
                "secrets.",
                "upload-artifact",
                "--allow-tests",
            )
        )
    matrix = yaml.safe_load((BASE / ".github/workflows/ci.yml").read_text())["jobs"][
        "checks"
    ]["strategy"]["matrix"]
    assert len(matrix["os"]) == 3 and matrix["python"] == [
        f"3.{i}" for i in range(11, 16)
    ]
    release = yaml.safe_load((BASE / "docs/templates/release.yml").read_text())
    assert release["permissions"] == {}
    assert release["jobs"]["publish"]["permissions"] == {"id-token": "write"}
    assert release["jobs"]["build"]["permissions"] == {"contents": "read"}


def test_ci_exit_codes(tmp_path):
    path = BASE / "examples/github-actions/check.py"
    spec = importlib.util.spec_from_file_location("ci_example", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.fixture(tmp_path)
    assert module.check(tmp_path)[0] == 0
    (tmp_path / "app.py").unlink()
    assert module.check(tmp_path)[0] == 1
    (tmp_path / "settings.py").write_text("LIMIT = 11\n")
    assert module.check(tmp_path)[0] == 3
    (tmp_path / "sample.txt").write_text("password=" + "synthetic" + "Value456")
    assert module.check(tmp_path)[0] == 4
    empty = tmp_path / "empty"
    empty.mkdir()
    api.initialize(empty)
    assert module.check(empty)[0] == 6
