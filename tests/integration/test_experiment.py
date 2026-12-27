import json
import sqlite3
from contextlib import closing
from dataclasses import replace

import pytest

from neuroevolve.core.config import SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.research.analysis import paired, report
from neuroevolve.research.evolution import evolve
from neuroevolve.research.manifest import Input, Manifest, digest, expand
from neuroevolve.research.session import Session
from neuroevolve.storage.checkpoints import pack, restore, snapshot
from neuroevolve.storage.database import batch, connect, resume, save
from neuroevolve.storage.replay import replay


@pytest.fixture
def manifest():
    e = EvolutionConfig(population=3, generations=2, ticks=7, train_seeds=(1, 2), test_seeds=(3,))
    return Manifest(
        SimulationConfig(
            evolution=e, initial_population=1, initial_food=3, initial_water=1, initial_obstacles=0
        ),
        (4,),
        17,
    )


def test_manifest(tmp_path, manifest):
    with pytest.raises(ValueError):
        replace(manifest, validation=(1,))
    with pytest.raises(ValueError):
        replace(manifest, validation=(3,))
    with pytest.raises(ValueError):
        replace(manifest, interval=0)
    assert Manifest.restore(json.loads(json.dumps(manifest.record()))) == manifest
    (tmp_path / "config.toml").write_text("[simulation]")
    source = tmp_path / "batch.toml"
    source.write_text("""[experiment]
version = 1
seeds = [42, 43]
validation = [5]
config = "config.toml"
interval = 5
""")
    a, b = expand(source)
    assert a.id != b.id
    source.write_text(source.read_text().replace("[42, 43]", "[42, 42]"))
    with pytest.raises(ValueError):
        expand(source)


def test_simultaneous_inputs_and_mid_trial_checkpoint(manifest):
    m = replace(manifest, inputs=(Input(1, 0, True), Input(1, 0, False), Input(4, 0, True)))
    s = Session(m)
    s.engine.world.consume(s.engine.world.objects[2])
    s.step()
    s.step()
    assert not s.engine.world.objects[1].available
    blob, checksum = pack(s)
    other = restore(m, blob, checksum)
    assert other.engine.world._regrowing[0][1] is other.engine.world.objects[2]
    while s.engine:
        s.step()
        other.step()
        if s.tick == 5:
            assert s.engine.world.objects[1].available
        if s.tick % 17 == 0:
            assert digest(snapshot(s)) == digest(snapshot(other))
    assert digest(snapshot(s)) == digest(snapshot(other))
    for bad in (blob[:-7], b"broken", b""):
        with pytest.raises(ValueError):
            restore(m, bad, checksum)
    with pytest.raises(ValueError):
        restore(manifest, blob, checksum)


def test_interruption_and_replay(tmp_path, manifest):
    path = tmp_path / "batch.sqlite"
    with closing(connect(path, [manifest])) as db:
        assert not batch(db, stop_after=53)
        assert resume(db, manifest).tick == 53
    with closing(connect(path)) as db:
        assert not batch(db)
        finished = resume(db, manifest)
        original = evolve(manifest.config)
        assert digest(finished.history) == digest(original["history"])
        for mode, summary in original["comparison"].items():
            assert [
                r["outcome"] for r in finished.rows if r["mode"] == mode and r["phase"] == "test"
            ] == summary["outcomes"]
        assert replay(db, manifest.id)["ticks"] == 126
        assert not batch(db)
        assert db.execute("SELECT count(*) FROM trials").fetchone() == (18,)
        assert db.execute("SELECT count(*) FROM generations").fetchone() == (2,)
        db.execute("UPDATE points SET checksum='wrong' WHERE tick=53")
        with pytest.raises(ValueError, match="53"):
            replay(db, manifest.id)


def test_atomic_failure_and_corruption(tmp_path, manifest):
    with closing(connect(tmp_path / "data.db", [manifest])) as db:
        assert not batch(db, stop_after=2)
        s = resume(db, manifest)
        s.step()
        db.execute(
            "CREATE TRIGGER fail BEFORE INSERT ON points BEGIN SELECT RAISE(ABORT,'fail'); END"
        )
        with pytest.raises(sqlite3.IntegrityError):
            save(db, s, "paused")
        assert resume(db, manifest).tick == 2
        db.execute("UPDATE points SET state=x'00' WHERE tick=2")
        db.commit()
        assert manifest.id in batch(db)
        assert db.execute("SELECT status FROM runs").fetchone() == ("failed",)


def test_incomplete_report(tmp_path, manifest):
    assert paired([1.0, 2.0, 3.0]) == pytest.approx((2.0, 3**-0.5))
    assert paired([]) == (None, None)
    assert paired([1]) == (1, None)
    other = replace(
        manifest,
        config=replace(manifest.config, evolution=replace(manifest.config.evolution, seed=9)),
    )
    path = tmp_path / "report.md"
    with closing(connect(tmp_path / "stats.db", [manifest, other])) as db:
        assert not batch(db, stop_after=126)
        db.execute("UPDATE runs SET status='failed' WHERE id=?", (other.id,))
        report(db, path)
        assert "failed" in path.read_text(encoding="utf8")
        assert "| survival_seconds | 1 |" in path.read_text(encoding="utf8")
        db.execute("DELETE FROM trials WHERE phase='test'")
        previous = path.read_bytes()
        with pytest.raises(ValueError, match="trial"):
            report(db, path)
        assert path.read_bytes() == previous


def test_invalid_database(tmp_path):
    path = tmp_path / "invalid.db"
    path.write_bytes(b"")
    with pytest.raises(ValueError):
        connect(path)
    path.write_bytes(b"not a database")
    with pytest.raises(sqlite3.DatabaseError):
        connect(path)


def test_ordered_event_replay(tmp_path, manifest):
    m = replace(manifest, inputs=(Input(0, 0, True), Input(0, 0, False)))
    with closing(connect(tmp_path / "events.db", [m])) as db:
        assert not batch(db, stop_after=1)
        assert not resume(db, m).engine.world.objects[1].available
        assert not batch(db, stop_after=91)
        assert replay(db, m.id)["ticks"] == 92
        assert not batch(db)
        assert replay(db, m.id)["ticks"] == 126
        db.execute("UPDATE trials SET outcome='{}' WHERE phase='validation'")
        with pytest.raises(ValueError, match="Trial records"):
            replay(db, m.id)


def test_report_without_legacy_timings(tmp_path, manifest):
    with closing(connect(tmp_path / "legacy.sqlite", [manifest])) as db:
        assert not batch(db)
        db.execute("DROP TABLE durations")
        path = tmp_path / "legacy.md"
        report(db, path)
        text = path.read_text(encoding="utf8")
        assert "| n/a | n/a |" in text
        assert "| survival_seconds | 1 |" in text


@pytest.mark.parametrize("unverified", [False, True])
def test_altered_fitness(tmp_path, manifest, unverified):
    from neuroevolve.__main__ import main

    dbpath = tmp_path / "audit.db"
    path = tmp_path / "report.md"
    with closing(connect(dbpath, [manifest])) as db:
        assert not batch(db)
        report(db, path, unverified=unverified)
        for target in (path, path.with_suffix(".svg")):
            assert ("UNVERIFIED" if unverified else "VERIFIED") in target.read_text(encoding="utf8")
        before = [p.read_bytes() for p in (path, path.with_suffix(".svg"))]
        db.execute("""UPDATE trials SET outcome=json_set(outcome,'$.fitness',999)
                    WHERE phase='test' AND mode='neural'""")
        db.commit()
        with pytest.raises(ValueError, match="fitness"):
            replay(db, manifest.id)
    with pytest.raises(SystemExit, match="2"):
        main(
            ["experiment", "report", str(dbpath), "--output", str(path)]
            + (["--unverified"] if unverified else [])
        )
    assert [p.read_bytes() for p in (path, path.with_suffix(".svg"))] == before


def test_status_only_and_divergence(tmp_path, manifest):
    path = tmp_path / "stats.md"
    with closing(connect(tmp_path / "trial.db", [manifest])) as db:
        report(db, path)
        assert "Included 0/1" in path.read_text(encoding="utf8")
        assert "Paired differences" not in path.read_text(encoding="utf8")
        assert not path.with_suffix(".svg").exists()
        assert not batch(db)
        db.execute("UPDATE points SET checksum='bad' WHERE tick=17")
        with pytest.raises(ValueError, match="17"):
            report(db, path)
        report(db, path, unverified=True)
        assert "UNVERIFIED" in path.with_suffix(".svg").read_text(encoding="utf8")


def test_write_failure(tmp_path, manifest, monkeypatch):
    import os

    old = os.replace
    path = tmp_path / "out.md"
    svg = path.with_suffix(".svg")
    path.write_text("prior")
    svg.write_text("chart")

    def fail(src, dest):
        if dest == path:
            raise OSError("denied")
        old(src, dest)

    monkeypatch.setattr(os, "replace", fail)
    with closing(connect(tmp_path / "run.db", [manifest])) as db:
        assert not batch(db)
        with pytest.raises(OSError):
            report(db, path)
    assert path.read_text() == "prior" and svg.read_text() == "chart"
