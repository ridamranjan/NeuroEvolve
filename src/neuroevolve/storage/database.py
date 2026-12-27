"""One local SQLite database per experiment, with transactional restart boundaries."""

import sqlite3
from pathlib import Path
from time import perf_counter

from neuroevolve.research.manifest import Manifest, encode
from neuroevolve.research.provenance import execution
from neuroevolve.research.session import Session
from neuroevolve.research.validation import decode
from neuroevolve.storage.checkpoints import pack, restore
from neuroevolve.storage.migrations import SCHEMA, SCHEMA_VERSION, inspect, migrate


def connect(
    path: Path, manifests: list[Manifest] | None = None, *, readonly: bool = False
) -> sqlite3.Connection:
    create = not path.exists()
    if create and (readonly or not manifests):
        raise ValueError("Experiment database does not exist")
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    mode = "ro" if readonly else "rwc" if create else "rw"
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode, uri=True)
    try:
        if readonly:
            db.execute("BEGIN")
        if create:
            db.executescript("BEGIN;" + SCHEMA + f"PRAGMA user_version={SCHEMA_VERSION};")
            db.executemany(
                "INSERT INTO runs VALUES(?,?,'pending',NULL)",
                [(m.id, encode(m.record()).decode()) for m in manifests],
            )
            record_execution(db, "origin")
            db.commit()
        version = inspect(db)
        runs = db.execute("SELECT id,status FROM runs").fetchall()
        if not runs or any(
            status not in ("pending", "running", "paused", "failed", "complete")
            for _, status in runs
        ):
            raise ValueError("Invalid run inventory")
        stored = [load_manifest(db, run, execute=not readonly) for run, _ in runs]
        for table in ("trials", "generations", "points"):
            if db.execute(
                f"SELECT 1 FROM {table} WHERE run IS NULL OR run NOT IN (SELECT id FROM runs)"
            ).fetchone():
                raise ValueError(f"Orphan records in {table}")
        if manifests:
            requested = {m.id for m in manifests}
            ids = {m.id for m in stored}
            if requested != ids and {m.legacy().id for m in manifests} != ids:
                raise ValueError("Experiment changed. Choose a new database")
        if version == 1 and not readonly:
            migrate(db, path)
        return db
    except Exception:
        db.close()
        raise


def record_execution(db: sqlite3.Connection, action: str) -> None:
    db.execute(
        "INSERT INTO executions(action,evidence) VALUES(?,?)",
        (action, encode(execution()).decode()),
    )


def load_manifest(db: sqlite3.Connection, run: str, *, execute: bool = True) -> Manifest:
    row = db.execute("SELECT manifest FROM runs WHERE id=?", (run,)).fetchone()
    if row is None:
        raise ValueError("Unknown run")
    m = Manifest.restore(decode(row[0]), execute=execute)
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
    if db.execute("SELECT 1 FROM runs WHERE status!='complete'").fetchone():
        with db:
            record_execution(db, "batch")
    for (run,) in db.execute(
        "SELECT id FROM runs WHERE status!='complete' ORDER BY rowid"
    ).fetchall():
        try:
            m = load_manifest(db, run)
            s = resume(db, m)
            if s.phase == "train" and (s.index or s.engine.ticks):
                # Never count a resumed suffix as a complete generation.
                with db:
                    db.execute(
                        "INSERT OR IGNORE INTO durations VALUES(?,?,NULL)", (run, len(s.history))
                    )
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
