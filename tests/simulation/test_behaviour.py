from math import hypot

import numpy as np
import pytest

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.neural import NeuralController
from neuroevolve.world.spatial import WorldObject


def fixed_outputs(move: float, rest: float, turn: float = 0.0) -> Engine:
    config = ControllerConfig(mode="neural", hidden=())
    network = NeuralController(
        config, ((np.zeros((5, 13)), np.array([turn, move, 0.0, 0.0, rest])),)
    )
    engine = Engine(
        SimulationConfig(
            initial_population=1,
            initial_food=0,
            initial_water=0,
            initial_obstacles=0,
            controller=config,
        ),
        network,
    )
    c = engine.creatures[0]
    c.x = c.y = 100.0
    c.heading = 0.0
    return engine


@pytest.mark.parametrize(
    "move,rest,state",
    [(0.0, 0.0, "idle"), (0.8, 0.1, "moving"), (0.2, 0.9, "rest"), (0.5, 0.5, "rest")],
)
def test_neural_outputs_alone_control_motion(move, rest, state):
    engine = fixed_outputs(move, rest)
    c = engine.creatures[0]
    c.energy = c.hydration = 1
    for kind in ("food", "water"):
        engine.world.add(WorldObject(100, 100, 5, kind))
    engine.step()
    assert getattr(engine.metrics, state + "_steps") == 1
    assert engine.metrics.food == engine.metrics.water == 0
    assert c.energy < 1 and c.hydration < 1
    assert c.x == pytest.approx(
        100 + engine.dt * c.genome.speed * (np.tanh(move) if state == "moving" else 0)
    )


def test_no_forced_escape_or_free_survival():
    engine = fixed_outputs(1, 0)
    c = engine.creatures[0]
    c.x = engine.world.width - c.genome.radius
    c.energy = 0
    c.health = 0.1
    for _ in range(3):
        engine.step()
    assert engine.metrics.deaths == 1
    assert engine.metrics.blocked_steps == engine.metrics.decisions
    assert c.heading == 0 and engine.metrics.distance == 0


def test_turn_command_can_leave_wall():
    engine = fixed_outputs(1, 0, 1)
    c = engine.creatures[0]
    c.x = engine.world.width - c.genome.radius
    start = c.x
    for _ in range(60):
        engine.step()
        if c.x < start:
            break
    assert c.x < start


def test_glancing_collision_slides_and_sweeps_second_rock():
    world = fixed_outputs(0, 0).world
    world.add(WorldObject(50, 50, 8, "rock"))
    x, y = world.move(20, 44, 60, 0, 2)
    assert y < 44 and x > 42 and hypot(x - 50, y - 50) >= 10
    world.add(WorldObject(51, 32, 3, "rock"))
    x, y = world.move(20, 44, 60, 0, 2)
    assert hypot(x - 51, y - 32) == pytest.approx(5)
    assert world.move(20, 50, 60, 0, 2) == pytest.approx((40, 50))
