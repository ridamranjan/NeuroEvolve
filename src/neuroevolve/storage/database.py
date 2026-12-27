"""One local SQLite database per experiment, with transactional restart boundaries."""

import json
import sqlite3
from pathlib import Path
from time import perf_counter

from neuroevolve.research.manifest import VERSION, Manifest, encode
from neuroevolve.research.session import Session
from neuroevolve.storage.checkpoints import pack, restore

SCHEMA = """
CREATE TABLE durations(run TEXT, generation INTEGER, seconds REAL, PRIMARY KEY(run,generation));
CREATE TABLE runs(id TEXT PRIMARY KEY, manifest TEXT NOT NULL, status TEXT, error TEXT);
CREATE TABLE points(run TEXT, tick INTEGER, checksum TEXT, state BLOB, PRIMARY KEY(run,tick));
CREATE TABLE generations(run TEXT, generation INTEGER, summary TEXT, PRIMARY KEY(run,generation));
CREATE TABLE trials(run TEXT, phase TEXT, candidate INTEGER, mode TEXT, seed INTEGER,
                    outcome TEXT, PRIMARY KEY(run,phase,candidate,mode,seed));
"""


def connect(path: Path, manifests: list[Manifest] | None = None) -> sqlite3.Connection:
    create = not path.exists()
    if create and not manifests:
        raise ValueError("Experiment database does not exist")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    try:
        if create:
            db.executescript("BEGIN;" + SCHEMA + f"PRAGMA user_version={VERSION};")
            db.executemany(
                "INSERT INTO runs VALUES(?,?,'pending',NULL)",
                [(m.id, encode(m.record()).decode()) for m in manifests or []],
            )
            db.commit()
        if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
            raise ValueError("Unsupported database version")
        if manifests and {m.id for m in manifests} != {
            r[0] for r in db.execute("SELECT id FROM runs")
        }:
            raise ValueError("Experiment changed. Choose a new database")
        return db
    except Exception:
        db.close()
        raise


def load_manifest(db: sqlite3.Connection, run: str) -> Manifest:
    row = db.execute("SELECT manifest FROM runs WHERE id=?", (run,)).fetchone()
    if row is None:
        raise ValueError("Unknown run")
    m = Manifest.restore(json.loads(row[0]))
    if m.id != run:
        raise ValueError("Manifest ID mismatch")
    return m


def save(
    db: sqlite3.Connection, s: Session, status: str, durations: dict[int, float] | None = None
) -> None:
    blob, checksum = pack(s)
    run = s.manifest.id
    with db:
        db.execute(
            "UPDATE points SET state=NULL WHERE run=? AND tick>0 AND state IS NOT NULL", (run,)
        )
        db.execute("INSERT INTO points VALUES(?,?,?,?)", (run, s.tick, checksum, blob))
        db.executemany(
            "INSERT OR IGNORE INTO generations VALUES(?,?,?)",
            [(run, g["generation"], encode(g).decode()) for g in s.history],
        )
        db.executemany(
            "INSERT OR IGNORE INTO trials VALUES(?,?,?,?,?,?)",
            [
                (
                    run,
                    r["phase"],
                    r["candidate"],
                    r["mode"],
                    r["outcome"]["seed"],
                    encode(r["outcome"]).decode(),
                )
                for r in s.rows
            ],
        )
        db.executemany(
            "INSERT INTO durations VALUES(?,?,?) ON CONFLICT(run,generation) "
            "DO UPDATE SET seconds=seconds+excluded.seconds",
            [(run, i, t) for i, t in (durations or {}).items()],
        )
        db.execute("UPDATE runs SET status=?,error=NULL WHERE id=?", (status, run))


def resume(db: sqlite3.Connection, m: Manifest) -> Session:
    point = db.execute(
        "SELECT tick,state,checksum FROM points WHERE run=? ORDER BY tick DESC LIMIT 1", (m.id,)
    ).fetchone()
    if point is None:
        session = Session(m)
        save(db, session, "running")
        return session
    session = restore(m, point[1], point[2])
    if session.tick != point[0]:
        raise ValueError("Invalid checkpoint tick")
    return session


def batch(db: sqlite3.Connection, stop_after: int | None = None) -> dict:
    if stop_after is not None and stop_after < 1:
        raise ValueError("stop-after must be positive")
    failures = {}
    for (run,) in db.execute(
        "SELECT id FROM runs WHERE status!='complete' ORDER BY rowid"
    ).fetchall():
        try:
            m = load_manifest(db, run)
            s = resume(db, m)
            durations = {}
            start = perf_counter()
            while s.engine is not None:
                generation = len(s.history)
                s.step()
                if len(s.history) != generation:
                    durations[generation] = perf_counter() - start
                    start = perf_counter()
                if stop_after is not None:
                    stop_after -= 1
                if not s.engine or s.tick % m.interval == 0 or stop_after == 0:
                    if s.phase == "train":
                        durations[len(s.history)] = perf_counter() - start
                    save(
                        db,
                        s,
                        "complete" if not s.engine else "paused" if stop_after == 0 else "running",
                        durations,
                    )
                    durations = {}
                    start = perf_counter()
                if stop_after == 0:
                    return failures
        except (
            ValueError,
            TypeError,
            RuntimeError,
            KeyError,
            ArithmeticError,
            sqlite3.Error,
            OSError,
        ) as exc:
            failures[run] = str(exc)
            with db:
                db.execute("UPDATE runs SET status='failed',error=? WHERE id=?", (str(exc), run))
    return failures
