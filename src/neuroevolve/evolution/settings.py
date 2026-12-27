from dataclasses import dataclass
from math import isfinite

EVOLVABLE = ("speed", "vision", "basal_rate")


@dataclass(frozen=True, slots=True)
class EvolutionConfig:
    population: int = 8
    generations: int = 3
    ticks: int = 1200
    seed: int = 42
    train_seeds: tuple[int, ...] = (11, 12)
    test_seeds: tuple[int, ...] = (31, 32, 33)
    traits: tuple[str, ...] = EVOLVABLE
    tournament: int = 2
    elites: int = 1
    crossover: float = 0.8
    mutation: float = 0.05
    sigma: float = 0.03
    survival_weight: float = 1.0
    efficiency_weight: float = 0.1
    vision_cost: float = 0.0

    def __post_init__(self) -> None:
        for name in ("population", "generations", "ticks", "seed", "tournament", "elites"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if not (
            1 <= self.tournament <= self.population
            and self.elites < self.population
            and self.generations
            and self.ticks
        ):
            raise ValueError("Invalid generation, tick, tournament or elite count")
        for name in ("traits", "train_seeds", "test_seeds"):
            values = getattr(self, name)
            if not isinstance(values, (list, tuple)):
                raise TypeError(f"{name} must be an array")
            if name == "traits":
                if any(t not in EVOLVABLE for t in values):
                    raise ValueError("Unsupported evolved trait")
            elif not values or any(type(i) is not int or i < 0 for i in values):
                raise ValueError("Expected nonempty arrays of nonnegative scenario seeds")
            if len(set(values)) != len(values):
                raise ValueError(f"Duplicate entries in {name}")
            object.__setattr__(self, name, tuple(values))
        if set(self.train_seeds).intersection(self.test_seeds):
            raise ValueError("Training and test seeds must be disjoint")
        for name in (
            "mutation",
            "crossover",
            "sigma",
            "survival_weight",
            "efficiency_weight",
            "vision_cost",
        ):
            v = getattr(self, name)
            if type(v) not in (float, int) or not isfinite(v) or v < 0:
                raise ValueError(f"Invalid {name}")
        if max(
            self.crossover, self.mutation, self.sigma
        ) > 1 or not 0 < self.survival_weight + self.efficiency_weight < float("inf"):
            raise ValueError("Check operator probabilities, sigma and fitness weights")
