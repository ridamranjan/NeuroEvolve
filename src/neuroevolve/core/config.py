import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from types import MappingProxyType
from typing import Self

from neuroevolve.biology.genome import validate_ranges


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    """Immutable configuration parameters for initializing and running a simulation.

    Purpose:
        Defines the fixed environment boundaries, timing rate, starting entity
        counts, and random seed required to set up a reproducible simulation run.

    Settings:
        world_width (int): Horizontal width of the simulation units.
        world_height (int): Vertical height of the simulation units.
        tick_rate (int): Target number of simulation updates processed per second.
        initial_population (int): Starting number of agents or entities spawned at launch.
        initial_food (int): Starting quantity of food resources placed in the world.
        seed (int): Deterministic random number generator seed for repeatable outcomes.

    Immutability:
        Enforced via ``frozen=True`` so world rules and initial conditions cannot be
        altered mid-run, immutability supports reproducibility and safe
        read-only sharing across simulation subsystems. Combined with ``slots=True``,
        it also lowers memory overhead and prevents dynamic attribute creation.
    """

    world_width: int = 1280
    world_height: int = 720
    tick_rate: int = 60
    initial_population: int = 100
    initial_food: int = 200
    seed: int = 49
    initial_water: int = 24
    initial_obstacles: int = 30
    cell_size: int = 48
    regen_seconds: int = 10
    traits: Mapping[str, tuple[float, float]] = field(default_factory=dict, hash=False)

    @classmethod
    def from_toml(cls, path: str | Path) -> Self:
        """Load the required [simulation] table, using defaults for omitted settings.

        File and TOML parsing errors propagate to the caller. Unknown keys are
        rejected so misspelled settings cannot silently fall back to defaults.
        """
        with Path(path).open("rb") as file:
            document = tomllib.load(file)

        if "simulation" not in document:
            raise ValueError(f"{path}: missing [simulation] table")
        settings = document["simulation"]
        if not isinstance(settings, dict):
            raise TypeError(f"{path}: expected a [simulation] table")

        extra = document.keys() - {"simulation", "traits"}
        if extra:
            raise ValueError(f"{path}: unknown top-level keys: {', '.join(sorted(extra))}")

        unknown = settings.keys() - {field.name for field in fields(cls)} | (
            {"traits"} & settings.keys()
        )
        if unknown:
            raise ValueError(f"{path}: unknown simulation settings: {', '.join(sorted(unknown))}")

        return cls(**settings, traits=document.get("traits", {}))

    def __post_init__(self) -> None:
        """Validate settings after initialization.

        Raises:
            TypeError: A field is a boolean or is not an integer.
            ValueError: A dimension or tick rate is below one, or a count or seed is negative.
        """
        positive_fields = ("world_width", "world_height", "tick_rate", "cell_size", "regen_seconds")
        non_negative_fields = (
            "initial_population",
            "initial_food",
            "seed",
            "initial_water",
            "initial_obstacles",
        )

        if not isinstance(self.traits, Mapping):
            raise TypeError("traits must be a table")
        validate_ranges(self.traits)
        object.__setattr__(
            self,
            "traits",
            MappingProxyType({name: tuple(bounds) for name, bounds in self.traits.items()}),
        )

        # 1. Runtime Type Validation (covers all fields, including seed)
        for field_info in fields(self):
            if field_info.name == "traits":
                continue
            value = getattr(self, field_info.name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_info.name} must be an int, got {type(value).__name__}")

        # 2. Grouped Value Validation Loops
        for name in positive_fields:
            value = getattr(self, name)
            if value <= 0:
                raise ValueError(f"{name} must be positive, got {value}")

        for name in non_negative_fields:
            value = getattr(self, name)
            if value < 0:
                raise ValueError(f"{name} cannot be negative, got {value}")
