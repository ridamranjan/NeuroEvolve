from dataclasses import dataclass


@dataclass(slots=True)
class Metrics:
    deaths: int = 0
    food: int = 0
    water: int = 0
    lifetime_seconds: float = 0
    elapsed: float = 0
    ticks: int = 0

    @property
    def ticks_per_second(self) -> float:
        return self.ticks / self.elapsed if self.elapsed else 0.0

    def summary(self, population: int) -> dict[str, int | float | None]:
        return {
            "population": population,
            "ticks": self.ticks,
            "deaths": self.deaths,
            "food": self.food,
            "water": self.water,
            "mean_lifetime_seconds": self.lifetime_seconds / self.deaths if self.deaths else None,
            "mean_tick_ms": 1000 * self.elapsed / self.ticks if self.ticks else None,
            "ticks_per_second": self.ticks_per_second,
        }
