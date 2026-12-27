from collections.abc import Iterable
from math import isfinite
from typing import NamedTuple

from neuroevolve.intelligence.sensors import Observation


class Action(NamedTuple):
    turn: float = 0.0
    throttle: float = 0.0
    eat: bool = False
    drink: bool = False
    rest: float = 0.0

    @classmethod
    def from_outputs(cls, outputs: Iterable[float]) -> "Action":
        turn, move, eat, drink, rest = outputs
        return cls(
            float(turn),
            max(0.0, float(move)),
            bool(eat > 0),
            bool(drink > 0),
            max(0.0, float(rest)),
        )

    @property
    def resting(self) -> bool:
        """A positive rest command wins ties with propulsion."""
        return self.rest > 0 and self.rest >= self.throttle

    def bounded(self) -> "Action":
        if not isfinite(self.turn) or not isfinite(self.throttle) or not isfinite(self.rest):
            raise ValueError("Action must be finite")
        if any(type(flag) is not bool for flag in (self.eat, self.drink)):
            raise TypeError("Action flags must be booleans")
        return Action(
            max(-1, min(1, self.turn)),
            max(0, min(1, self.throttle)),
            self.eat,
            self.drink,
            max(0.0, min(1.0, self.rest)),
        )


class Decision(NamedTuple):
    inputs: Observation
    requested: Action
    executed: Action
