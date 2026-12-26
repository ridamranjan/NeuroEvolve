"""Bounded inherited traits. Mutable reserves belong to the creature."""

from collections.abc import Mapping
from dataclasses import dataclass, fields
from random import Random
from typing import Self

type Ranges = Mapping[str, tuple[float, float] | list[float]]

# Inclusive trait limits, also used for uniform sampling unless narrowed by TOML.
DEFAULT_RANGES: dict[str, tuple[float, float]] = {
    "radius": (3, 6),
    "speed": (24, 48),
    "turn_rate": (2, 5),
    "vision": (60, 120),
    "lifespan": (120, 240),
    "max_energy": (80, 120),
    "max_hydration": (80, 120),
    "max_health": (80, 120),
    "basal_rate": (0.8, 1.2),
    "movement_cost": (0.02, 0.04),
    "thirst_rate": (1, 2),
    "food_gain": (25, 45),
    "water_gain": (35, 55),
    "starvation_damage": (4, 8),
    "dehydration_damage": (6, 10),
}


def validate_ranges(ranges: Ranges) -> None:
    """Accept partial overrides and fixed traits (equal endpoints)."""
    if not isinstance(ranges, Mapping):
        raise TypeError("Expected a table of trait ranges")
    for name, limits in ranges.items():
        if name not in DEFAULT_RANGES:
            raise ValueError(f"Unknown trait: {name}")
        if not isinstance(limits, (tuple, list)) or len(limits) != 2:
            raise ValueError(f"{name} requires [minimum, maximum]")
        if any(type(value) not in (float, int) for value in limits):
            raise TypeError(f"{name} requires numeric limits")
        low, high = DEFAULT_RANGES[name]
        if not low <= limits[0] <= limits[1] <= high:
            raise ValueError(f"{name} requires {low} <= minimum <= maximum <= {high}")


@dataclass(frozen=True, slots=True)
class Genome:
    """An immutable set of traits that can be passed intact to another creature."""

    radius: float = 4.5  # world units
    speed: float = 36  # units/s
    turn_rate: float = 3.5  # radians/s
    vision: float = 90  # units
    lifespan: float = 180  # seconds
    max_energy: float = 100  # points
    max_hydration: float = 100
    max_health: float = 100
    basal_rate: float = 1  # energy/s
    movement_cost: float = 0.03  # energy/unit travelled
    thirst_rate: float = 1.5  # hydration/s
    food_gain: float = 35  # energy/meal
    water_gain: float = 45  # hydration/drink
    starvation_damage: float = 6  # health/s
    dehydration_damage: float = 8  # health/s

    def __post_init__(self) -> None:
        for trait in fields(self):
            low, high = DEFAULT_RANGES[trait.name]
            value = getattr(self, trait.name)
            if type(value) not in (float, int) or not low <= value <= high:
                raise ValueError(f"{trait.name} must be between {low} and {high}")

    @classmethod
    def sample(cls, rng: Random, ranges: Ranges) -> Self:
        validate_ranges(ranges)
        return cls(
            **{
                name: rng.uniform(*ranges.get(name, bounds))
                for name, bounds in DEFAULT_RANGES.items()
            }
        )
