"""Validate the two historical layouts before a backed-up, transactional upgrade."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from uuid import uuid4

SCHEMA_VERSION = 2
TIMINGS = (
    "CREATE TABLE durations(run TEXT,generation INTEGER,seconds REAL,PRIMARY KEY(run,generation));"
)
SCIENTIFIC = """
CREATE TABLE runs(id TEXT PRIMARY KEY, manifest TEXT NOT NULL, status TEXT, error TEXT);
CREATE TABLE points(run TEXT, tick INTEGER, checksum TEXT, state BLOB, PRIMARY KEY(run,tick));
CREATE TABLE generations(run TEXT, generation INTEGER, summary TEXT, PRIMARY KEY(run,generation));
CREATE TABLE trials(run TEXT, phase TEXT, candidate INTEGER, mode TEXT, seed INTEGER,
                    outcome TEXT, PRIMARY KEY(run,phase,candidate,mode,seed));
"""
EVIDENCE = "CREATE TABLE executions(id INTEGER PRIMARY KEY, action TEXT, evidence TEXT);"
SCHEMA = SCIENTIFIC + TIMINGS + EVIDENCE


def layout(db: sqlite3.Connection) -> dict:
    objects = db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")
    return {
        (kind, name): db.execute("SELECT * FROM pragma_table_info(?)", (name,)).fetchall()
        for kind, name in objects
    }


def inspect(db: sqlite3.Connection) -> int:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in (1, SCHEMA_VERSION):
        raise ValueError(f"Unsupported database version {version}")
    actual = layout(db)
    with closing(sqlite3.connect(":memory:")) as expected:
        expected.executescript(SCHEMA)
        required = layout(expected)
    if version == 1:
        required.pop(("table", "executions"))
        if ("table", "durations") not in actual:
            required.pop(("table", "durations"))
    if required != actual:
        raise ValueError("Malformed experiment schema: unexpected tables, columns or keys")
    return version


def backup(db: sqlite3.Connection, path: Path) -> Path:
    dest = path.with_name(f"{path.name}.{uuid4().hex}.v1.bak")
    with closing(sqlite3.connect(dest)) as target:
        db.backup(target)
    with closing(sqlite3.connect(dest.resolve().as_uri() + "?mode=ro", uri=True)) as check:
        if inspect(check) != 1 or check.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Failed backup integrity check")
    print(f"Verified backup: {dest}", file=sys.stderr)
    return dest


def upgrade(db: sqlite3.Connection) -> None:
    if ("table", "durations") not in layout(db):
        db.execute(TIMINGS)
    db.execute(EVIDENCE)


def migrate(db: sqlite3.Connection, path: Path) -> None:
    try:
        revision = db.execute("PRAGMA data_version").fetchone()
        backup(db, path)
        with db:
            db.execute("BEGIN IMMEDIATE")
            if inspect(db) != 1 or revision != db.execute("PRAGMA data_version").fetchone():
                raise ValueError("Database changed during backup")
            upgrade(db)
            with closing(sqlite3.connect(":memory:")) as expected:
                expected.executescript(SCHEMA)
                if layout(expected) != layout(db):
                    raise ValueError("Migration schema check failed")
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
    except (OSError, sqlite3.Error, ValueError) as exc:
        raise ValueError(f"Migration failed: {exc}") from exc
