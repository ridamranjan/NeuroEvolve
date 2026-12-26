from copy import deepcopy

import pytest

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.controllers import RandomController, RuleController
from neuroevolve.world.spatial import WorldObject


@pytest.mark.parametrize("policy", [RandomController, RuleController])
def test_replay(policy):
    engine = Engine(SimulationConfig(initial_population=10), policy())

    def simulate():
        for _ in range(50):
            engine.step()
        return deepcopy((engine.creatures, engine.world.objects, engine.rng.getstate()))

    start = deepcopy(engine.creatures)
    result = simulate()
    assert start[0].x != result[0][0].x
    engine.reset()
    assert simulate() == result
    assert Engine(SimulationConfig(seed=1)).creatures[0] != start[0]


def test_competition_and_removal():
    engine = Engine(
        SimulationConfig(initial_population=2, initial_food=0, initial_water=0, initial_obstacles=0)
    )
    for c in engine.creatures:
        c.x = c.y = 100
        c.energy = c.hydration = 1
    for kind in ("water", "food"):
        engine.world.add(WorldObject(100, 100, 4, kind))
    engine.step()
    first, second = engine.creatures
    assert first.energy > 1 > second.energy
    assert engine.metrics.food == 1 and engine.metrics.water == 2
    second.energy = 0
    second.health = 0.001
    engine.step()
    assert engine.creatures == [first]
    assert engine.metrics.deaths == 1
    assert engine.metrics.lifetime_seconds == 2 * engine.dt
