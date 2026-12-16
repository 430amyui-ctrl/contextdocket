"""SQLite schema and transaction boundary for a single project."""

import os
import sqlite3
import tempfile
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from .privacy import Problem, guard

STATES = (
    "pending",
    "in_progress",
    "reported_complete",
    "blocked",
    "reopened",
    "cancelled",
)
PRIORITIES = ("critical", "high", "medium", "low")
VERIFICATION = ("verified", "partial", "failed", "unverified", "stale")
CRITERIA = (
    "file_exists",
    "file_changed",
    "pattern_match",
    "test_pass",
    "manual_review",
)
KINDS = ("file", "git_commit", "test_result", "manual_note")

# Only fixed module constants enter schema definitions.
DDL = (
    f"""CREATE TABLE tasks(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 project_id INTEGER NOT NULL DEFAULT 1 REFERENCES projects(id),
 title TEXT NOT NULL, original_instruction TEXT NOT NULL, description TEXT NOT NULL,
 priority TEXT NOT NULL CHECK(priority IN {PRIORITIES}),
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN {STATES}),
 verification TEXT NOT NULL DEFAULT 'unverified' CHECK(verification IN {VERIFICATION}),
 revision INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
    """CREATE TABLE requirements(id INTEGER PRIMARY KEY,task_id INTEGER NOT NULL REFERENCES tasks(id),
 text TEXT NOT NULL, ordinal INTEGER NOT NULL, UNIQUE(task_id,ordinal))""",
    """CREATE TABLE task_files(task_id INTEGER NOT NULL REFERENCES tasks(id),
 relative_path TEXT NOT NULL,PRIMARY KEY(task_id,relative_path))""",
    f"""CREATE TABLE acceptance_criteria(id INTEGER PRIMARY KEY AUTOINCREMENT,
 task_id INTEGER NOT NULL REFERENCES tasks(id), type TEXT NOT NULL CHECK(type IN {CRITERIA}),
 description TEXT NOT NULL, params_json TEXT NOT NULL, required INTEGER NOT NULL CHECK(required IN (0,1)),
 revision INTEGER NOT NULL DEFAULT 1, ordinal INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1,
 UNIQUE(task_id,ordinal), UNIQUE(task_id,id))""",
    f"""CREATE TABLE evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL REFERENCES tasks(id),
 criterion_id INTEGER, criterion_revision INTEGER, origin TEXT NOT NULL CHECK(origin IN ('observed','imported','user_reported')),
 kind TEXT NOT NULL CHECK(kind IN {KINDS}), relative_path TEXT, identifier TEXT, sanitized_detail TEXT NOT NULL,
 line INTEGER,commit_id TEXT,input_fingerprint TEXT,created_at TEXT NOT NULL,
 FOREIGN KEY(task_id,criterion_id) REFERENCES acceptance_criteria(task_id,id))""",
    "CREATE INDEX evidence_task ON evidence(task_id,id)",
)


def ledger_schema(con: sqlite3.Connection) -> None:
    for sql in DDL:
        con.execute(sql)
    con.execute("PRAGMA user_version=2")


V3 = (
    "CREATE TABLE completion_inputs(task_id INTEGER PRIMARY KEY REFERENCES tasks(id),fingerprint TEXT NOT NULL)",
    "CREATE TABLE workspace_identity(id TEXT PRIMARY KEY)",
    """CREATE TABLE snapshots(id INTEGER PRIMARY KEY AUTOINCREMENT,project_id TEXT NOT NULL REFERENCES workspace_identity(id),
created_at TEXT NOT NULL, name TEXT NOT NULL,description TEXT NOT NULL, metadata TEXT NOT NULL)""",
    """CREATE TABLE snapshot_files(snapshot_id INTEGER REFERENCES snapshots(id),relative_path TEXT, size INTEGER, sha256 TEXT,scan_status TEXT,
PRIMARY KEY(snapshot_id,relative_path))""",
    """CREATE TABLE snapshot_tasks(snapshot_id INTEGER REFERENCES snapshots(id),task_id INTEGER REFERENCES tasks(id),state TEXT NOT NULL,
PRIMARY KEY(snapshot_id,task_id))""",
    """CREATE TABLE validation_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,task_id INTEGER NOT NULL REFERENCES tasks(id),
created_at TEXT,verification TEXT,inputs TEXT,summary TEXT)""",
    """CREATE TABLE validation_results(run_id INTEGER REFERENCES validation_runs(id),criterion_id INTEGER REFERENCES acceptance_criteria(id),
criterion_revision INTEGER, outcome TEXT,detail TEXT,PRIMARY KEY(run_id,criterion_id))""",
    """CREATE TABLE reviews(id INTEGER PRIMARY KEY,task_id INTEGER,criterion_id INTEGER,revision INTEGER,origin TEXT,created_at TEXT,
fingerprint TEXT,detail TEXT,FOREIGN KEY(task_id,criterion_id) REFERENCES acceptance_criteria(task_id,id))""",
    "CREATE INDEX validation_task ON validation_runs(task_id,id)",
    "CREATE INDEX review_target ON reviews(criterion_id,revision,id)",
)


V4 = (
    """CREATE TABLE constraints(id INTEGER PRIMARY KEY AUTOINCREMENT,
 project_id TEXT NOT NULL REFERENCES workspace_identity(id), title TEXT NOT NULL, description TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('instruction','protected_file','protected_directory')),
 relative_path TEXT,task_id INTEGER REFERENCES tasks(id),created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 checked_at TEXT,result TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)))""",
    """CREATE TABLE constraint_baselines(id INTEGER PRIMARY KEY AUTOINCREMENT,
 constraint_id INTEGER NOT NULL REFERENCES constraints(id),created_at TEXT NOT NULL,sha256 TEXT NOT NULL)""",
    "CREATE INDEX baseline_owner ON constraint_baselines(constraint_id,id)",
    """CREATE TABLE protected_files(baseline_id INTEGER NOT NULL REFERENCES constraint_baselines(id),
 relative_path TEXT NOT NULL,sha256 TEXT NOT NULL,PRIMARY KEY(baseline_id,relative_path))""",
    "CREATE TABLE privacy_scans(id INTEGER PRIMARY KEY,created_at TEXT NOT NULL,summary TEXT NOT NULL)",
)


V5 = (
    """ALTER TABLE workspace_identity ADD COLUMN preferences TEXT NOT NULL DEFAULT '{}'""",
    """CREATE TABLE handoffs(id INTEGER PRIMARY KEY AUTOINCREMENT,
 project_id TEXT NOT NULL REFERENCES workspace_identity(id),generated_at TEXT NOT NULL,
 snapshot_id INTEGER REFERENCES snapshots(id),summary TEXT NOT NULL)""",
    """CREATE TABLE handoff_files(handoff_id INTEGER REFERENCES handoffs(id),filename TEXT NOT NULL,
 sha256 TEXT NOT NULL,PRIMARY KEY(handoff_id,filename))""",
)


def migrate(con: sqlite3.Connection, version: int = 1) -> None:
    if version == 1:
        ledger_schema(con)
    if version < 3:
        for sql in V3:
            con.execute(sql)
        con.execute("INSERT INTO workspace_identity VALUES(?)", (uuid.uuid4().hex,))
    if version < 4:
        for sql in V4:
            con.execute(sql)
    for sql in V5:
        con.execute(sql)
    if con.execute("PRAGMA foreign_key_check").fetchone():
        raise Problem("storage")
    con.execute("PRAGMA user_version=5")


def backup(root: Path, db: Path, version: int) -> None:
    # A separate reader observes the last committed state under BEGIN IMMEDIATE.
    fd, name = tempfile.mkstemp(
        dir=db.parent, prefix=f"before-v{version}-", suffix=".bak"
    )
    os.close(fd)
    path = Path(name)
    guard(root, path)
    guard(root, db)
    with (
        closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as source,
        closing(sqlite3.connect(path)) as target,
    ):
        source.backup(target)
        target.execute("PRAGMA trusted_schema=OFF")
        if target.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise Problem("storage")


@contextmanager
def database(root: Path, write: bool = False) -> Iterator[sqlite3.Connection]:
    home = root / ".contextdocket"
    if not os.path.lexists(home):
        raise Problem("init_first")
    guard(root, home, True)
    for entry in home.iterdir():
        if entry.name == "state.db-journal" or (
            entry.name.startswith("before-v") and entry.name.endswith(".bak")
        ):
            try:
                guard(root, entry)
            except FileNotFoundError:
                pass  # transaction completed during listing
        elif entry.name == "handoffs":
            guard(root, entry, True)
        elif entry.name not in ("state.db", "config.toml"):
            raise Problem("storage")
    db = home / "state.db"
    guard(root, db)
    mode = "rw" if write else "ro"
    with (
        closing(
            sqlite3.connect(db.as_uri() + "?mode=" + mode, uri=True, timeout=10)
        ) as con,
        con,
    ):
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        version = con.execute("PRAGMA user_version").fetchone()[0]
        if version not in (1, 2, 3, 4, 5):
            raise Problem("schema")
        if con.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view') OR upper(sql) LIKE 'CREATE VIRTUAL%'"
        ).fetchone():
            raise Problem("storage")
        if version < 5 and write:
            backup(root, db, version)
            migrate(con, version)
        yield con


def counts(con: sqlite3.Connection) -> dict[str, int]:
    result = dict.fromkeys(("total", *STATES, "unverified"), 0)
    if con.execute("PRAGMA user_version").fetchone()[0] >= 2:
        for status, n, u in con.execute(
            "SELECT status,count(*),sum(verification='unverified') FROM tasks GROUP BY status"
        ):
            if status not in STATES:
                raise Problem("storage")
            result[status] = n
            result["total"] += n
            result["unverified"] += u
    return result
