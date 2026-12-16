import json
import os
import sqlite3
import tempfile
import tomllib
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .privacy import Problem, guard, read, unsafe
from .storage import counts, database, migrate


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Limits(Strict):
    max_files: int = Field(default=20000, ge=1, le=20000)
    max_text_bytes: int = Field(default=1048576, ge=1, le=1048576)
    max_depth: int = Field(default=40, ge=1, le=40)
    max_total_bytes: int = Field(default=67108864, ge=1, le=67108864)
    exclude: list[str] = Field(default_factory=list, max_length=100)


class Settings(Strict):
    schema_version: Literal[1]
    language: Literal["en", "ko"] = "en"
    scan: Limits = Field(default_factory=Limits)


def settings(root: Path) -> Settings:
    try:
        raw = tomllib.loads(
            read(root, root / ".contextdocket/config.toml", 65536).decode("utf-8-sig")
        )
        cfg = Settings.model_validate(raw)
        if type(raw["schema_version"]) is not int or any(
            not p
            or len(p) > 200
            or unsafe(p)
            or p.startswith("/")
            or "\\" in p
            or ":" in p
            or ".." in p.split("/")
            for p in cfg.scan.exclude
        ):
            raise Problem("config")
        return cfg
    except (ValueError, ValidationError, RecursionError):
        raise Problem("config") from None


def valid_name(name: str) -> str:
    if (
        not name.strip()
        or len(name) > 100
        or unsafe(name)
        or any(c in name for c in "/\\:=")
    ):
        raise Problem("name")
    return name


def now() -> str:
    return datetime.now(UTC).isoformat()


def init(root: Path, name: str | None, lang: str | None) -> dict:
    if lang not in (None, "ko", "en"):
        raise Problem("config")
    home = root / ".contextdocket"
    if os.path.lexists(home):
        guard(root, home, True)
        language = settings(root).language
        return {
            **state(root, upgrade=True),
            "language": language,
            "created": False,
        }
    name = valid_name(name if name is not None else root.name)
    home.mkdir(mode=0o700)
    guard(root, home, True)
    with tempfile.NamedTemporaryFile(dir=home, delete=False) as tmp:
        tmp.write(
            f'schema_version = 1\nlanguage = "{lang or "en"}"\n[scan]\nmax_files = 20000\nmax_depth = 40\nmax_text_bytes = 1048576\nmax_total_bytes = 67108864\nexclude = []\n'.encode()
        )
    Path(tmp.name).rename(home / "config.toml")
    db = home / "state.db"
    guard(root, home, True)
    os.close(os.open(db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    guard(root, db)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "CREATE TABLE projects(id INTEGER PRIMARY KEY CHECK(id=1),name TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)"
        )
        con.execute(
            "CREATE TABLE scans(id INTEGER PRIMARY KEY,project_id INTEGER NOT NULL REFERENCES projects(id),created_at TEXT NOT NULL,result TEXT NOT NULL)"
        )
        stamp = now()
        con.execute("INSERT INTO projects VALUES(1,?,?,?)", (name, stamp, stamp))
        migrate(con)
    return {**status(root), "created": True}


def state(root: Path, summary: dict | None = None, *, upgrade: bool = False) -> dict:
    with database(root, write=upgrade or summary is not None) as con:
        row = con.execute("SELECT name,created_at FROM projects WHERE id=1").fetchone()
        if not row:
            raise Problem("storage")
        project = valid_name(row[0])
        created = datetime.fromisoformat(row[1]).isoformat()
        if summary is not None:
            con.execute(
                "INSERT INTO scans(project_id,created_at,result) VALUES(1,?,?)",
                (now(), json.dumps(summary)),
            )
        last = con.execute(
            "SELECT created_at,result FROM scans ORDER BY id DESC LIMIT 1"
        ).fetchone()
        result = {"project": project, "created_at": created, "tasks": counts(con)}
        if last:
            data = json.loads(last[1])
            result["last_scan"] = datetime.fromisoformat(last[0]).isoformat()
            for k in ("files", "omitted", "warnings"):
                result[k] = int(data[k])
            result["partial"] = bool(data["partial"])
        return result


def status(root: Path) -> dict:
    result = state(root)
    return {**result, "language": settings(root).language}
