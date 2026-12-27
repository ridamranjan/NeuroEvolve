"""Phase 6 settings are opt-in and do not alter historical run manifests."""

import tomllib
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from neuroevolve.core.config import SimulationConfig

BIOMES = ("forest", "grassland", "desert", "wetland", "tundra", "mountain")
ROLES = ("herbivore", "carnivore")


@dataclass(frozen=True, slots=True)
class Ecology:
    coverage: tuple[int, ...] = (22, 30, 12, 14, 12, 10)
    predators: int = 10
    limit: int = 250
    isolation: bool = False
    herbivore_speed: float = 1.0
    carnivore_speed: float = 1.2
    herbivore_habitats: tuple[str, ...] = BIOMES
    carnivore_habitats: tuple[str, ...] = BIOMES
    maturity: float = 10.0
    cooldown: float = 20.0
    parent_cost: float = 28.0
    mate_range: float = 28.0
    plant_energy: float = 35.0
    decay: float = 1.0
    sample_ticks: int = 100

    def __post_init__(self) -> None:
        for name in ("predators", "limit", "sample_ticks"):
            v = getattr(self, name)
            if type(v) is not int or v < int(name != "predators"):
                raise ValueError(f"Invalid {name}")
        if type(self.isolation) is not bool:
            raise TypeError("isolation must be boolean")
        for name in ("coverage", "herbivore_habitats", "carnivore_habitats"):
            values = getattr(self, name)
            if not isinstance(values, (tuple, list)) or not values:
                raise ValueError(f"Invalid {name}")
            object.__setattr__(self, name, tuple(values))
        if (
            len(self.coverage) != 6
            or any(type(w) is not int or w < 0 for w in self.coverage)
            or sum(self.coverage) != 100
        ):
            raise ValueError("Six integer biome percentages must sum to 100")
        for habitats in (self.herbivore_habitats, self.carnivore_habitats):
            if any(h not in BIOMES for h in habitats):
                raise ValueError("Unknown habitat")
        for name in (
            "herbivore_speed",
            "carnivore_speed",
            "maturity",
            "cooldown",
            "parent_cost",
            "mate_range",
            "plant_energy",
            "decay",
        ):
            v = getattr(self, name)
            if type(v) not in (int, float) or not isfinite(v) or v <= 0:
                raise ValueError(f"Invalid {name}")
        if (
            max(self.herbivore_speed, self.carnivore_speed) > 3
            or self.parent_cost > 50
            or self.mate_range > 64
        ):
            raise ValueError("Speed, parent cost or mate range exceeds limits")


def load(path: Path) -> tuple[SimulationConfig, Ecology]:
    with path.open("rb") as stream:
        doc = tomllib.load(stream)
    eco = doc.pop("ecosystem", None)
    if not isinstance(eco, dict):
        raise TypeError("Expected [ecosystem] table")
    return SimulationConfig.from_document(doc, path), Ecology(**eco)
