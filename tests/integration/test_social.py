from dataclasses import replace
from pathlib import Path

import pytest

from neuroevolve.evolution.genome import Chromosome
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.social import Social
from neuroevolve.research.manifest import encode
from neuroevolve.research.social import compare_social
from neuroevolve.simulation.climate import DynamicEcosystem
from neuroevolve.simulation.social import Society, alignment, preset
from neuroevolve.storage.climate import resume, save, snapshot

GROUP = Path("configs/phase8-group.toml")


def setup(**kwargs: object) -> Society:
    cfg, eco, climate, s = preset(GROUP)
    return Society(replace(cfg, initial_population=4), eco, climate, replace(s, **kwargs))


@pytest.mark.parametrize(
    "invalid",
    [
        {"capacity": 5},
        {"lifetime": 0},
        {"cost": -1},
        {"signals": 1},
        {"initial": float("nan")},
        {"efficiency": 1.1},
        {"radius": 0},
    ],
)
def test_settings(invalid: dict) -> None:
    with pytest.raises(ValueError):
        Social(**invalid)


def test_lifecycle() -> None:
    e = setup(initial=0.25, capacity=2)
    e.step()
    assert e.memory[0] != e.memory[1]
    assert all(len(v) == 2 and all(-1 <= x <= 1 for x in v) for v in e.memory.values())
    e.reset()
    assert set(e.memory.values()) == {(0.25, 0.25)}
    assert not e.history and not e.messages
    a, b = e.creatures[:2]
    b.x, b.y = a.x, a.y
    a.age = b.age = 12
    e.step()
    assert e.log.births and e.memory[4] == (0.25, 0.25)


def test_range_order_expiry_and_dead_sender() -> None:
    e = setup(radius=30, lifetime=2)
    for c, x in zip(e.creatures, [100, 130, 70, 130.001], strict=True):
        c.x, c.y = x, 100
    e.index()
    peers = e.neighbours(e.creatures[0], 30)
    assert peers == [(30, 1), (30, 2)]
    e.messages = {2: (0, 2), 1: (0, 1)}
    assert e.receive(0, peers) is None
    e.metrics.ticks = 1
    assert e.receive(0, peers) == (1, 0, 1)
    e.creatures[1].health = 0
    e.metrics.ticks = 2
    peers = e.neighbours(e.creatures[0], 30)
    assert e.receive(0, peers) == (2, 0, 2)
    e.metrics.ticks = 3
    assert e.receive(0, peers) is None


def test_no_implied_actions() -> None:
    e = setup(initial=1)
    for c in e.creatures:
        layout = c.chromosome.layout
        n = layout.size - len(layout.traits)
        c.chromosome = Chromosome(layout, (0.0,) * n + c.chromosome.genes[n:])
        c.brain = c.chromosome.decode()[0]
        c.energy = c.hydration = 1
    e.step()
    assert not e.history and not e.messages
    assert all(d.requested == Action() for d in e.decisions.values())
    assert set(e.memory.values()) == {(0.0,) * 4}


def test_transfer() -> None:
    e = setup()
    a, b = e.creatures[:2]
    a.energy = 0.3
    b.energy -= 1
    before = e.energy()
    e.transfer(a, b, 0.5)
    assert a.energy == 0
    assert b.energy == pytest.approx(b.genome.max_energy - 0.76)
    assert before - e.energy() == pytest.approx(0.06)
    assert e.log.flows["sharing_loss"] == pytest.approx(0.06)


def test_replay(tmp_path: Path) -> None:
    a = Society(*preset(GROUP))
    for _ in range(15):
        a.step()
        if a.pending and a.messages:
            break
    assert a.pending and a.messages
    p = tmp_path / "social.bin"
    save(a, p)
    b = resume(p)
    assert encode(snapshot(a)) == encode(snapshot(b))
    assert a.recent == b.recent
    for _ in range(25):
        a.step()
        b.step()
    assert a.history == b.history
    assert a.memory == b.memory and a.messages == b.messages
    assert a.measures() == b.measures()
    assert a.stats["delivered"] and a.stats["recipient_alive"]
    assert all(row["sent"] < row["tick"] for row in a.history if row["kind"] == "delivery")
    assert abs(a.report()["energy_residual"]) < 1e-6


def test_legacy() -> None:
    e = setup(enabled=False)
    old = DynamicEcosystem(e.config, e.eco, e.climate)
    for _ in range(20):
        e.step()
        old.step()
    assert e.decisions == old.decisions
    assert e.energy() == old.energy()
    assert not e.history and not e.messages


def test_controls() -> None:
    cfg, eco, climate, s = preset(Path("configs/phase8-shared.toml"))
    result = compare_social(cfg, eco, climate, s, [49, 50], 5)
    for row in result["runs"]:
        assert row["memory"]["totals"]["sent"] == 0
        assert row["signals"]["totals"]["sent"] > 0
        assert row["no_sharing"]["totals"]["transfers"] == 0
        assert all(v["totals"]["steps"] == 200 for v in row.values())
    assert result["estimates"]["combined minus no_sharing"]["recipient_energy"]["n"] == 0


def test_alignment() -> None:
    assert alignment((0, 0), (0, 0)) is None
    assert alignment((1, 0), (2, 0)) == 1
    assert alignment((0, 1), (0, -1)) == -1
    assert alignment((1, 0), (0, 2)) == 0


def test_inspection() -> None:
    import pygame as pg

    from neuroevolve.visualization.renderer import SIZE, Renderer, fit

    pg.font.init()
    e = setup()
    e.step()
    e.step()
    before = encode(snapshot(e))
    Renderer(pg.Surface(SIZE)).draw(e, fit(e), 0, True, 1, 60)
    assert before == encode(snapshot(e))


def test_stationary_distance_and_bounded_delivery() -> None:
    cfg, eco, climate, s = preset(GROUP)
    e = Society(replace(cfg, initial_population=12), eco, climate, s)
    for c in e.creatures:
        c.x, c.y = 100 + c.id * 2, 100
    e.index()
    assert len(e.neighbours(e.creatures[0], 64)) == 8
    e.messages = {c.id: (0, 1) for c in e.creatures}
    e.metrics.ticks = 1
    e.choose([e.observe(c) for c in e.creatures])
    e.interact()
    assert e.measures()["distance"] == 2
    assert e.measures()["alignment"] is None
    assert e.stats["delivered"] == 12


def test_shuffled_checkpoint(tmp_path: Path) -> None:
    e = setup(shuffle=True, radius=512, capacity=0)
    e.step()
    path = tmp_path / "shuffle.bin"
    save(e, path)
    other = resume(path)
    for _ in range(6):
        e.step()
        other.step()
    assert other.history == e.history
    assert other.recent == e.recent
    assert e.stats["delivered"] > 0
    assert all(not v for v in e.memory.values())
    sends = {(r["sender"], r["tick"]): r["token"] for r in e.history if r["kind"] == "send"}
    for r in e.history:
        if r["kind"] == "delivery":
            assert sends[r["sender"], r["sent"]] == r["token"]
