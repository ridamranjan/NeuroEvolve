from dataclasses import dataclass


@dataclass(slots=True)
class Metrics:
    intake: float = 0
    offered: float = 0
    distance: float = 0
    decision_seconds: float = 0
    decisions: int = 0
    moving_steps: int = 0
    rest_steps: int = 0
    idle_steps: int = 0
    blocked_steps: int = 0
    deaths: int = 0
    food: int = 0
    water: int = 0
    lifetime_seconds: float = 0
    elapsed: float = 0
    ticks: int = 0

    @property
    def ticks_per_second(self) -> float:
        return self.ticks / self.elapsed if self.elapsed else 0.0

    def summary(self, population: int, living_seconds: float) -> dict[str, int | float | None]:
        return {
            "population": population,
            "distance_units": self.distance,
            "creature_steps": self.decisions,
            "moving_steps": self.moving_steps,
            "rest_steps": self.rest_steps,
            "idle_steps": self.idle_steps,
            "blocked_steps": self.blocked_steps,
            "decision_seconds": self.decision_seconds,
            "mean_decision_us": self.decision_seconds * 1e6 / self.decisions
            if self.decisions
            else None,
            "mean_survival_seconds": (self.lifetime_seconds + living_seconds)
            / (population + self.deaths)
            if population + self.deaths
            else None,
            "ticks": self.ticks,
            "deaths": self.deaths,
            "food": self.food,
            "water": self.water,
            "mean_lifetime_seconds": self.lifetime_seconds / self.deaths if self.deaths else None,
            "mean_tick_ms": 1000 * self.elapsed / self.ticks if self.ticks else None,
            "ticks_per_second": self.ticks_per_second,
        }
