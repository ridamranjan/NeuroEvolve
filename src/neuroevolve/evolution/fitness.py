from dataclasses import dataclass

from neuroevolve.evolution.settings import EvolutionConfig


@dataclass(frozen=True, slots=True)
class Outcome:
    seed: int
    survival_seconds: float
    food: int
    water: int
    intake: float
    offered: float
    distance: float
    efficiency: float
    fitness: float


def score(
    settings: EvolutionConfig, alive_ticks: int, intake: float, offered: float
) -> tuple[float, float]:
    # Subtracting reserves before and after a refill can round intake slightly upward.
    efficiency = min(1.0, intake / offered) if offered else 0.0
    survival = alive_ticks / settings.ticks
    fitness = survival * (settings.survival_weight + settings.efficiency_weight * efficiency)
    return efficiency, fitness
