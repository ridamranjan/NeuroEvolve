from contextlib import closing
from dataclasses import replace

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.evolution.speciation import NeatConfig
from neuroevolve.research.analysis import report
from neuroevolve.research.manifest import Manifest, digest
from neuroevolve.research.topology import load_winner
from neuroevolve.storage.checkpoints import snapshot
from neuroevolve.storage.database import batch, connect, resume
from neuroevolve.storage.replay import replay


def test_structural_restart(tmp_path):
    settings = EvolutionConfig(
        population=4, generations=3, traits=(), ticks=5, train_seeds=(1,), test_seeds=(2,)
    )
    config = SimulationConfig(
        controller=ControllerConfig(mode="neural", bias=False),
        evolution=settings,
        initial_population=1,
    )
    m = Manifest(config, (3,), 11, neat=NeatConfig(split=1, connect=1))
    assert m.id != replace(m, neat=None).id
    with closing(connect(tmp_path / "a.sqlite", [m])) as db:
        assert not batch(db)
        original = resume(db, m)
    path = tmp_path / "b.sqlite"
    with closing(connect(path, [m])) as db:
        assert not batch(db, 19)
    with closing(connect(path)) as db:
        assert not batch(db, 20)
        state = resume(db, m)
        assert state.population.innovations.splits
        assert sum(g.quota for g in state.population.groups.values()) == 4
        assert not batch(db)
        assert digest(snapshot(original)) == digest(snapshot(resume(db, m)))
        assert replay(db, m.id)["ticks"] == 90
        report(db, tmp_path / "neat.md")

    winner = load_winner(path, settings.seed)
    for _ in range(settings.ticks):
        winner.step()
    trial = next(r for r in original.rows if r["phase"] == "test" and r["mode"] == "neural")
    assert winner.metrics.distance == trial["outcome"]["distance"]


def test_migrated_graph_restart(tmp_path):
    import sqlite3

    from neuroevolve.storage.database import load_manifest

    m = Manifest(
        SimulationConfig(
            initial_population=1,
            controller=ControllerConfig(mode="neural", bias=False),
            evolution=EvolutionConfig(
                population=4, generations=3, traits=(), ticks=5, train_seeds=(1,), test_seeds=(2,)
            ),
        ),
        (3,),
        11,
        neat=NeatConfig(split=1, connect=1),
    ).legacy()
    with closing(connect(tmp_path / "control", [m])) as db:
        assert not batch(db)
        expected = digest(snapshot(resume(db, m)))
    path = tmp_path / "paused"
    with closing(connect(path, [m])) as db:
        assert not batch(db, 39)
    with closing(sqlite3.connect(path)) as db:
        db.executescript("DROP TABLE executions;DROP TABLE durations;PRAGMA user_version=1;")
    with closing(connect(path)) as db:
        stored = load_manifest(db, m.id)
        assert stored.id == m.id and "source" not in stored.record()["software"]
        state = resume(db, stored)
        assert state.population.innovations.splits and state.population.groups
        assert not batch(db)
        assert digest(snapshot(resume(db, stored))) == expected
        assert replay(db, m.id)["ticks"] == 90
