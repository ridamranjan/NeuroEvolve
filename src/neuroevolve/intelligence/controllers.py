"""Stateless baseline policies. Angles in radians, distances in world units."""

from dataclasses import dataclass
from math import pi
from random import Random
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Observation:
    energy: float
    hydration: float
    food_angle: float | None
    water_angle: float | None
    blocked: bool


@dataclass(frozen=True, slots=True)
class Action:
    turn: float  # requested relative angle, limited by the genome during movement
    throttle: float = 1.0


class Controller(Protocol):
    def decide(self, view: Observation, rng: Random) -> Action: ...


class RandomController:
    def decide(self, view: Observation, rng: Random) -> Action:
        return Action(rng.uniform(-pi, pi))


class RuleController:
    def decide(self, view: Observation, rng: Random) -> Action:
        if view.blocked:
            return Action(pi, 0)
        needs = [(view.energy, view.food_angle), (view.hydration, view.water_angle)]
        for level, angle in sorted(needs, key=lambda item: item[0]):
            if level < 0.8 and angle is not None:
                return Action(angle, 1.0 if abs(angle) < 0.6 else 0.0)
        return Action(rng.uniform(-0.1, 0.1))
