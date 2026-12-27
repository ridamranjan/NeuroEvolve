"""Measure existing contention semantics without teaching policies any action."""

from random import Random

import pytest

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation
from neuroevolve.research.manifest import digest
from neuroevolve.simulation.ecosystem import Ecosystem
from neuroevolve.simulation.scenarios import Ecology


class Request:
    def __init__(self, food: bool):
        self.food = food

    def decide(self, view: Observation, rng: Random) -> Action:
        return Action(eat=self.food, drink=not self.food)


def run(eco: bool, food: bool, reverse: bool, offset: int) -> tuple[list[int], str]:
    cfg = SimulationConfig(
        initial_population=2, initial_obstacles=0, initial_food=1, initial_water=1
    )
    policy = Request(food)
    e = Ecosystem(cfg, Ecology(predators=0, plant_energy=1), policy) if eco else Engine(cfg, policy)
    obj = next(o for o in e.world.objects if o.kind == ("food" if food else "water"))
    for c in e.creatures:
        c.x, c.y = obj.x + offset * c.id, obj.y
        c.energy -= 30
        c.hydration -= 30
    if eco:
        e.initial_energy = e.energy()
    if reverse:
        e.creatures.reverse()
    e.step()
    winners = sorted(i for i, d in e.decisions.items() if d.executed.eat or d.executed.drink)
    assert obj.available == (not food)
    assert len(e.world._regrowing) == int(food)
    if eco:
        assert abs(e.report()["energy_residual"]) < 1e-7
        assert e.log.flows["vegetation"] == int(food)
    else:
        assert e.metrics.food == int(food)
        assert e.metrics.water == (0 if food else len(winners))
    return winners, digest([(c.id, c.energy, c.hydration, e.decisions[c.id]) for c in e.creatures])


@pytest.mark.parametrize("eco", [True, False])
@pytest.mark.parametrize("food", [True, False])
@pytest.mark.parametrize("offset", [0, 1, 40])
def test_contention(eco: bool, food: bool, offset: int) -> None:
    for reverse in (False, True):
        result = run(eco, food, reverse, offset)
        assert result == run(eco, food, reverse, offset)
        assert result[0] == ([0] if offset == 40 else [int(reverse)] if food else [0, 1])
