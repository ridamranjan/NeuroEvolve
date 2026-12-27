import sqlite3
from contextlib import closing
from pathlib import Path
from shutil import copyfile

import pytest

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.research.manifest import Manifest, encode
from neuroevolve.research.session import Session
from neuroevolve.storage import migrations
from neuroevolve.storage.checkpoints import pack
from neuroevolve.storage.database import batch, connect
from neuroevolve.storage.replay import replay

# Frozen Phase 9 schema, deliberately independent of production schema construction.
LEGACY = """
PRAGMA user_version=1;
CREATE TABLE runs(id TEXT PRIMARY KEY,manifest TEXT NOT NULL,status TEXT,error TEXT);
CREATE TABLE points(run TEXT,tick INTEGER,checksum TEXT,state BLOB,PRIMARY KEY(run,tick));
CREATE TABLE generations(run TEXT,generation INTEGER,summary TEXT,PRIMARY KEY(run,generation));
CREATE TABLE trials(run TEXT,phase TEXT,candidate INTEGER,mode TEXT,seed INTEGER,
                    outcome TEXT,PRIMARY KEY(run,phase,candidate,mode,seed));
"""


def fixture(path: Path, timing: bool = False) -> Manifest:
    cfg = SimulationConfig(
        controller=ControllerConfig(mode="neural", bias=False),
        initial_population=1,
        evolution=EvolutionConfig(
            population=4, generations=3, ticks=5, traits=(), train_seeds=(1,), test_seeds=(2,)
        ),
    )
    m = Manifest(cfg, (3,), 11).legacy()
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(LEGACY)
        db.execute(
            "INSERT INTO runs VALUES(?,?,'paused',NULL)", (m.id, encode(m.record()).decode())
        )
        s = Session(m)
        for tick in (0, 11, 19):
            while s.tick < tick:
                s.step()
            blob, key = pack(s)
            db.execute("INSERT INTO points VALUES(?,?,?,?)", (m.id, tick, key, blob))
        for row in s.rows:
            db.execute(
                "INSERT INTO trials VALUES(?,?,?,?,?,?)",
                (
                    m.id,
                    row["phase"],
                    row["candidate"],
                    row["mode"],
                    row["outcome"]["seed"],
                    encode(row["outcome"]).decode(),
                ),
            )
        if timing:
            db.execute(
                "CREATE TABLE durations(run TEXT,generation INTEGER,seconds REAL,"
                "PRIMARY KEY(run,generation))"
            )
            db.execute("INSERT INTO durations VALUES(?,0,2.5)", (m.id,))
    return m


@pytest.mark.parametrize("timing", [False, True])
def test_upgrade(tmp_path: Path, timing: bool) -> None:
    path = tmp_path / "legacy.db"
    m = fixture(path, timing)
    with closing(connect(path, readonly=True)) as db:
        assert replay(db, m.id)["ticks"] == 19
        with pytest.raises(sqlite3.OperationalError):
            db.execute("DELETE FROM runs")
    assert not list(tmp_path.glob("*.bak"))
    with closing(connect(path)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (2,)
        assert not batch(db)
        assert replay(db, m.id)["ticks"] == 90
        seconds = db.execute("SELECT seconds FROM durations WHERE generation=0").fetchone()[0]
        assert seconds >= 2.5 if timing else seconds is None
        expected = db.execute("SELECT checksum FROM points WHERE tick=90").fetchone()
    before = path.read_bytes()
    connect(path).close()
    assert path.read_bytes() == before
    (backup,) = tmp_path.glob("*.bak")
    recovered = tmp_path / "recovered.db"
    copyfile(backup, recovered)
    with closing(connect(recovered)) as db:
        assert not batch(db)
        assert db.execute("SELECT checksum FROM points WHERE tick=90").fetchone() == expected


@pytest.mark.parametrize("operation", ["upgrade", "backup"])
def test_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str) -> None:
    path = tmp_path / "db"
    fixture(path)
    original = path.read_bytes()

    def fail(db: sqlite3.Connection, *args: object) -> None:
        if operation == "upgrade":
            db.execute("DROP TABLE trials")
        raise OSError("forced")

    monkeypatch.setattr(migrations, operation, fail)
    with pytest.raises(ValueError, match="Migration failed"):
        connect(path)
    assert path.read_bytes() == original
    assert len(list(tmp_path.glob("*.bak"))) == int(operation == "upgrade")


@pytest.mark.parametrize(
    "statement",
    ["PRAGMA user_version=99", "DROP TABLE trials", "ALTER TABLE runs RENAME COLUMN id TO other"],
)
def test_refusal(tmp_path: Path, statement: str) -> None:
    path = tmp_path / "db"
    fixture(path)
    with pytest.raises(ValueError, match="changed"):
        connect(path, [Manifest(SimulationConfig(), (5,), 21)])
    with closing(sqlite3.connect(path)) as db:
        db.execute(statement)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        connect(path)
    assert before == path.read_bytes() and not list(tmp_path.glob("*.bak"))
