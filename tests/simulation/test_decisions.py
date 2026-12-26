from math import pi

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.actions import Action
from neuroevolve.research.experiments import compare
from neuroevolve.world.spatial import WorldObject


def empty_map():
    return SimulationConfig(
        initial_population=2,
        initial_food=0,
        initial_obstacles=0,
        initial_water=0,
        traits={"vision": (60, 60)},
    )


def test_visibility_and_stable_ties():
    engine = Engine(empty_map())
    c = engine.creatures[0]
    c.x, c.y, c.heading = 65, 6, pi / 2
    for obj in (
        WorldObject(125, 6, 4, "food"),
        WorldObject(5, 6, 4, "food"),
        WorldObject(126, 6, 5, "rock"),
        WorldObject(65, 6, 4, "water"),
    ):
        engine.world.add(obj)
    v = engine.observe(c)
    assert v.food_seen and v.food_angle == -0.5 and v.food_distance == 1
    assert not v.rock_seen and v.rock_distance == 0
    assert v.water_seen and v.water_distance == 0
    engine.world.consume(engine.world.objects[0])
    assert engine.observe(c).food_angle == 0.5


def test_snapshot_contention():
    engine = Engine(empty_map())
    for c in engine.creatures:
        c.x = c.y = 100
        c.energy = 1
    engine.world.add(WorldObject(100, 100, 4, "food"))
    engine.step()
    a, b = engine.decisions.values()
    assert a.inputs.food_seen and b.inputs.food_seen
    assert a.executed.eat and b.requested.eat and not b.executed.eat


class Resting:
    def decide(self, view, rng):
        return Action(2, 2, True, True, True)


def test_rest_stops_translation_but_allows_rotation_and_intake():
    engine = Engine(empty_map(), Resting())
    c = engine.creatures[0]
    start = (c.x, c.y, c.heading)
    c.energy = c.hydration = 1
    for kind in ("food", "water"):
        engine.world.add(WorldObject(c.x, c.y, 4, kind))
    engine.step()
    assert engine.decisions[0].requested == Action(1, 1, True, True, True)
    assert engine.decisions[0].executed == Action(1, 0, True, True, 1)
    assert start[:2] == (c.x, c.y) and start[2] != c.heading
    assert c.energy > 1 and c.hydration > 1


def test_matched_initial_states_and_rng_isolation():
    base = Engine(SimulationConfig())
    for mode in ("rule", "neural", "random"):
        engine = Engine(SimulationConfig(controller=ControllerConfig(mode=mode)))
        assert engine.creatures == base.creatures
        assert engine.world.objects == base.world.objects
        engine.step()
        assert engine.rng.getstate() == base.rng.getstate()


def test_matched_replay(tmp_path):
    path = tmp_path / "scenario.toml"
    path.write_text(
        '[simulation]\ninitial_population = 12\n[controller]\nmode = "neural"\nhidden = [8, 4]'
    )
    config = SimulationConfig.from_toml(path)
    assert config.controller.hidden == (8, 4)
    assert config.controller.mode == "neural"
    a, b = compare(config, 80), compare(config, 80)
    assert [r["controller"] for r in a] == ["random", "rule", "neural"]
    for row in a + b:
        for key in ("mean_tick_ms", "ticks_per_second", "mean_decision_us", "decision_seconds"):
            assert row.pop(key) > 0
    assert a == b
