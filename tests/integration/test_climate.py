from dataclasses import replace
from pathlib import Path

import pytest

from neuroevolve.evolution.genome import Chromosome
from neuroevolve.intelligence.actions import Action
from neuroevolve.research.climate import compare, outcomes
from neuroevolve.research.manifest import encode
from neuroevolve.simulation.climate import DynamicEcosystem, scenario
from neuroevolve.simulation.ecosystem import Ecosystem
from neuroevolve.storage.climate import resume, save, snapshot
from neuroevolve.world.weather import Climate, Event

PRESET = Path("configs/phase7-disturbance.toml")
AREA = (0, 0, 20, 12)


def engine(*events: Event) -> DynamicEcosystem:
    cfg, eco, _ = scenario(PRESET)
    return DynamicEcosystem(
        replace(cfg, initial_population=8),
        replace(eco, predators=1),
        Climate(events=events, day=4, season=5, rain_interval=2),
    )


@pytest.mark.parametrize(("duration", "intensity"), [(0, 1), (-1, 1), (1, 0), (1, 1.1), (True, 1)])
def test_invalid_event(duration: int, intensity: float) -> None:
    with pytest.raises(ValueError):
        Event("flood", 0, duration, AREA, intensity)


def test_calendar_and_weather() -> None:
    a, b = engine(), engine()
    w = a.weather
    assert w.calendar(2)[2] == 1
    assert w.calendar(4)[:3] == (1, 0, 0)
    assert w.calendar(5)[1] == 1
    assert w.calendar(20)[1] == 0
    assert w.calendar(20)[3] > w.calendar(5)[3]
    for _ in range(18):
        b.policy_rng.random()
        a.step()
        b.step()
    assert w.rain_history == b.weather.rain_history
    assert any(min(r[1:]) == 0 < max(r[1:]) for r in w.rain_history)


def test_overlapping_events_and_regrowth() -> None:
    fire = Event("wildfire", 0, 2, AREA)
    e = engine(fire, Event("drought", 0, 2, AREA), Event("drought", 1, 2, AREA, 0.6, 1))
    c = e.creatures[0]
    layout = c.chromosome.layout
    params = layout.size - len(layout.traits)
    c.chromosome = Chromosome(layout, (0.0,) * params + c.chromosome.genes[params:])
    c.brain = c.chromosome.decode()[0]
    e.step()
    assert e.decisions[c.id].requested == Action()
    assert e.decisions[c.id].inputs.fire == 1
    assert all(0 <= v <= 1 for v in e.decisions[c.id].inputs[-7:])
    assert not any(o.available for o in e.waters)
    assert sum(e.plants.values()) == 0
    assert outcomes(e, fire)["recovery_ticks"] is None
    for expected in (1, 0.6, 0.3, 0):
        e.step()
        assert e.conditions(c).drought == expected
    assert not e.weather.active
    assert e.log.flows["burned"] == e.initial_plants
    for _ in range(400):
        e.step()
    assert 0 < sum(e.plants.values()) <= e.initial_plants
    assert abs(e.report()["energy_residual"]) < 1e-6


def test_flood_stranding_and_expiry() -> None:
    e = engine(Event("flood", 0, 1, AREA))
    w = e.world
    terrain = w.tiles.copy()
    role = "herbivore"
    cells = w.components[role]
    p = next((x, y) for x, y in cells if (x + 1, y) in cells)
    x, y = w.center(p)
    e.step()
    assert p in w.closed
    assert w.cell(*w.travel(role, x, y, w.dx, 0, 2)) == p
    w.closed = {p}
    assert w.cell(*w.travel(role, x, y, w.dx, 0, 2)) != p
    e.step()
    assert not w.closed and w.tiles == terrain
    assert w.cell(*w.travel(role, x, y, w.dx, 0, 2)) != p


def test_static() -> None:
    cfg, eco, settings = scenario(Path("configs/phase7-static.toml"))
    a = DynamicEcosystem(cfg, eco, settings)
    b = Ecosystem(cfg, eco)
    for _ in range(25):
        a.step()
        b.step()
    assert a.decisions == b.decisions
    assert a.report() | {"ticks_per_second": 0} == b.report() | {"ticks_per_second": 0}


def test_resume_active(tmp_path: Path) -> None:
    a = DynamicEcosystem(*scenario(PRESET))
    for _ in range(220):
        a.step()
    assert len(a.weather.active) == 2 and a.log.births
    path = tmp_path / "active.bin"
    save(a, path)
    b = resume(path)
    assert encode(snapshot(a)) == encode(snapshot(b))
    for _ in range(180):
        a.step()
        b.step()
    assert a.decisions == b.decisions
    assert a.weather.local == b.weather.local

    def stable(e: DynamicEcosystem) -> bytes:
        data = snapshot(e)
        for k in ("weather_seconds", "active_seconds"):
            del data[k]
        for k in ("decision_seconds", "elapsed"):
            del data["metrics"][k]
        return encode(data)

    assert stable(a) == stable(b)
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        resume(path)


def test_pair_censored() -> None:
    e = engine(Event("wildfire", 2, 1, AREA))
    data = compare(e.config, e.eco, e.climate, 0, [49, 50], 15)
    assert data["estimates"]["recovery_ticks"] == {"delta": None, "se": None, "n": 0}
    assert data["unrecovered_seeds"] == {"control": [], "treatment": [49, 50]}
    for row in data["runs"]:
        a, b = (row[k]["report"] for k in ("control", "treatment"))
        assert a["rain"] == b["rain"]
        assert a["trace"][:2] == b["trace"][:2]
        assert a["trace"][2][1] > b["trace"][2][1]


def test_render() -> None:
    import pygame as pg

    from neuroevolve.visualization.renderer import SIZE, Renderer, fit

    pg.font.init()
    e = engine(Event("wildfire", 0, 1, AREA))
    e.step()
    before = encode(snapshot(e))
    Renderer(pg.Surface(SIZE)).draw(e, fit(e), 0, False, 1, 60)
    assert before == encode(snapshot(e))
