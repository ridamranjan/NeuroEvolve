"""Bounded channels for controller-owned writes, messages and offers."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite
from typing import NamedTuple

from neuroevolve.intelligence.actions import Action

SLOTS = 4
TOKENS = 3


@dataclass(frozen=True, slots=True)
class Social:
    enabled: bool = True
    capacity: int = 4
    initial: float = 0.0
    signals: bool = True
    radius: float = 64.0
    lifetime: int = 2
    cost: float = 0.02
    shuffle: bool = False
    sharing: bool = True
    contact: float = 18.0
    amount: float = 0.5
    efficiency: float = 0.8

    def __post_init__(self) -> None:
        for flag in (self.enabled, self.signals, self.shuffle, self.sharing):
            if type(flag) is not bool:
                raise ValueError("Expected boolean social flags")
        if type(self.capacity) is not int or not 0 <= self.capacity <= SLOTS:
            raise ValueError("Memory capacity must be 0..4")
        if type(self.lifetime) is not int or not 1 <= self.lifetime <= 32:
            raise ValueError("Signal lifetime must be 1..32 ticks")
        for x in (self.initial, self.radius, self.cost, self.contact, self.amount, self.efficiency):
            if type(x) not in (int, float) or not isfinite(x):
                raise ValueError("Expected finite social settings")
        if not (
            -1 <= self.initial <= 1
            and 0 < self.contact <= self.radius <= 512
            and 0 <= self.cost <= 100
            and 0 < self.amount <= 100
            and 0 < self.efficiency <= 1
        ):
            raise ValueError("Social parameters outside bounds")
        if self.shuffle and not self.signals:
            raise ValueError("Shuffling requires signals")


class Request(NamedTuple):
    action: Action
    memory: tuple[float, ...]
    token: int
    offer: float

    @classmethod
    def decode(cls, values: Sequence[float], settings: Social) -> "Request":
        scores = values[5 + SLOTS : -1]
        token = 0
        if settings.signals and max(scores) > 0:
            token = 1 + max(range(TOKENS), key=scores.__getitem__)
        return cls(
            Action.from_outputs(values[:5]).bounded(),
            tuple(map(float, values[5 : 5 + settings.capacity])),
            token,
            max(0.0, float(values[-1])) if settings.sharing else 0.0,
        )
