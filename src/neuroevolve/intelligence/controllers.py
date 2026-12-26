from random import Random
from typing import Protocol

from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation


class Controller(Protocol):
    def decide(self, view: Observation, rng: Random) -> Action: ...


class RandomController:
    def decide(self, view: Observation, rng: Random) -> Action:
        return Action(
            rng.uniform(-1, 1),
            rng.random(),
            rng.random() < 0.5,
            rng.random() < 0.5,
            float(rng.random() < 0.1),
        )


class RuleController:
    def decide(self, view: Observation, rng: Random) -> Action:
        hungry, thirsty = view.energy < 0.8, view.hydration < 0.8
        if view.blocked:
            return Action(1, 0, hungry, thirsty)
        needs = [
            (view.energy, view.food_seen, view.food_angle),
            (view.hydration, view.water_seen, view.water_angle),
        ]
        for level, seen, angle in sorted(needs):
            if level < 0.8 and seen:
                return Action(max(-1, min(1, angle * 10)), float(abs(angle) < 0.2), hungry, thirsty)
        return Action(rng.uniform(-1, 1), 1, hungry, thirsty)
