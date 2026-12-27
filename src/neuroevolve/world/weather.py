"""Tick-based regional conditions and temporary overlays on immutable terrain."""

from dataclasses import dataclass
from math import cos, isfinite, tau
from random import Random
from typing import NamedTuple

from neuroevolve.world.habitat import Cell, Habitat

KINDS = ("drought", "flood", "wildfire")
SEASONS = ("spring", "summer", "autumn", "winter")


def unit(x: float) -> float:
    return min(1.0, max(0.0, x))


@dataclass(frozen=True)
class Event:
    kind: str
    start: int
    duration: int
    area: tuple[int, int, int, int]
    intensity: float = 1.0
    fade: int = 0

    def __post_init__(self) -> None:
        if (
            self.kind not in KINDS
            or not isinstance(self.area, (list, tuple))
            or len(self.area) != 4
        ):
            raise ValueError("Unknown event or invalid area")
        object.__setattr__(self, "area", tuple(self.area))
        if any(
            type(v) is not int or v < 0 for v in (*self.area, self.start, self.duration, self.fade)
        ):
            raise ValueError("Event coordinates and times must be nonnegative integers")
        if not self.duration or not min(self.area[2:]):
            raise ValueError("Event duration and area must be positive")
        if type(self.intensity) not in (int, float) or not 0 < self.intensity <= 1:
            raise ValueError("Expected intensity in (0, 1]")

    @property
    def end(self) -> int:
        return self.start + self.duration + self.fade

    def level(self, tick: int) -> float:
        if tick < self.start or tick >= self.end:
            return 0.0
        if tick < self.start + self.duration:
            return self.intensity
        return self.intensity * (self.end - tick) / (self.fade + 1)


@dataclass(frozen=True)
class Climate:
    enabled: bool = True
    day: int = 120
    season: int = 300
    rain_interval: int = 30
    seed: int = 71
    warming_per_tick: float = 0.0001
    events: tuple[Event, ...] = ()
    recovery_fraction: float = 0.9
    hold: int = 10

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool:
            raise TypeError("enabled must be boolean")
        for n in (self.day, self.season, self.rain_interval, self.hold, self.seed):
            if type(n) is not int or n < 0:
                raise ValueError("Expected nonnegative integer calendar settings")
        if min(self.season, self.rain_interval, self.hold) < 1 or self.day < 2:
            raise ValueError("Invalid calendar length")
        for value in (self.warming_per_tick, self.recovery_fraction):
            if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Invalid climate or recovery fraction")
        if not self.recovery_fraction or any(not isinstance(e, Event) for e in self.events):
            raise ValueError("Invalid events or recovery threshold")


class Conditions(NamedTuple):
    daylight: float
    season: float
    rain: float
    warming: float
    drought: float
    flood: float
    fire: float

    @property
    def visibility(self) -> float:
        return (0.45 + 0.55 * self.daylight) * (1 - 0.2 * self.season)

    @property
    def growth(self) -> float:
        return min(
            2.0,
            (0.5 + self.daylight)
            * (0.65 + self.rain)
            * (1 - 0.45 * self.season)
            * (1 - 0.5 * self.warming)
            * (1 - self.drought)
            * (1 - self.fire),
        )


class Weather:
    def __init__(self, settings: Climate, world: Habitat, seed: int):
        self.settings = settings
        self.rng = Random(f"climate/{settings.seed}/{seed}")
        self.tick = -1
        self.regions = {
            (x, y): int(x >= world.cols // 2) + 2 * int(y >= world.rows // 2)
            for x, y in world.tiles
        }
        self.footprints = []
        for e in settings.events:
            x, y, w, h = e.area
            if x + w > world.cols or y + h > world.rows:
                raise ValueError("Event area outside map")
            self.footprints.append(
                tuple(
                    (i, j)
                    for i in range(x, x + w)
                    for j in range(y, y + h)
                    if (i, j) not in world.barriers
                )
            )
            if not self.footprints[-1]:
                raise ValueError("No habitable cells in event area")
        self.rain = [0.0] * 4
        self.rain_history = []
        self.event_history = []
        self.local: dict[Cell, Conditions] = {}
        self.active: dict[int, float] = {}

    def calendar(self, tick: int) -> tuple[int, int, float, float]:
        c = self.settings
        return (
            tick // c.day,
            (tick // c.season) % 4,
            unit(0.5 - 0.5 * cos(tau * (tick % c.day) / c.day)),
            unit(tick * c.warming_per_tick),
        )

    def rebuild(self) -> None:
        _, season, light, trend = self.calendar(self.tick)
        self.active = {
            i: e.level(self.tick)
            for i, e in enumerate(self.settings.events)
            if e.level(self.tick) > 0
        }
        effects = {}
        for i, level in self.active.items():
            slot = KINDS.index(self.settings.events[i].kind)
            for cell in self.footprints[i]:
                values = effects.setdefault(cell, [0.0, 0.0, 0.0])
                values[slot] = max(values[slot], level)
        base = [Conditions(light, season / 3, r, trend, 0.0, 0.0, 0.0) for r in self.rain]
        self.local = {cell: base[region] for cell, region in self.regions.items()}
        for cell, levels in effects.items():
            self.local[cell] = Conditions(*self.local[cell][:4], *levels)

    def advance(self, tick: int) -> None:
        if tick != self.tick + 1:
            raise ValueError("Weather must advance one tick at a time")
        self.tick = tick
        if tick % self.settings.rain_interval == 0:
            self.rain = [self.rng.random() if self.rng.random() < 0.6 else 0.0 for _ in range(4)]
            self.rain_history.append([tick, *self.rain])
        previous = self.active
        self.rebuild()
        if previous != self.active:
            self.event_history.append([tick, sorted(self.active.items())])
