"""Regional weather affects the world, never overrides controller actions."""

import tomllib
from collections import deque, namedtuple
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from neuroevolve.biology.reproduction import Animal
from neuroevolve.core.config import SimulationConfig
from neuroevolve.evolution.genome import Layout
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation
from neuroevolve.simulation.ecosystem import Ecosystem
from neuroevolve.simulation.scenarios import Ecology, load
from neuroevolve.world.weather import Climate, Conditions, Event, Weather, unit

LocalView = namedtuple("LocalView", Observation._fields + Conditions._fields)


class ClimateLayout(Layout):
    @property
    def widths(self) -> tuple[int, ...]:
        return (len(LocalView._fields), *super().widths[1:])


def scenario(path: Path) -> tuple[SimulationConfig, Ecology, Climate]:
    doc = tomllib.loads(path.read_text(encoding="utf8"))
    if set(doc) - {"base", "climate", "events"} or not isinstance(doc.get("climate"), dict):
        raise ValueError("Expected [base], [climate] and optional [[events]]")
    base = doc.get("base")
    if not isinstance(base, dict) or set(base) != {"preset"}:
        raise ValueError("Expected base.preset")
    events = tuple(Event(**row) for row in doc.get("events", []))
    return *load(path.parent / base["preset"]), Climate(**doc["climate"], events=events)


class DynamicEcosystem(Ecosystem):
    dynamic_layout = ClimateLayout

    def __init__(self, config: SimulationConfig, eco: Ecology, climate: Climate):
        self.climate = climate
        self.layout_type = self.dynamic_layout if climate.enabled else Layout
        super().__init__(config, eco)

    def reset(self) -> None:
        super().reset()
        self.weather = (
            Weather(self.climate, self.world, self.config.seed) if self.climate.enabled else None
        )
        self.transitions = 0
        self.weather_seconds = 0.0
        self.trace: list[list] = []
        self.initial_plants = sum(self.plants.values())
        self.waters = [o for o in self.world.objects if o.kind == "water"]

    def conditions(self, c: Animal) -> Conditions:
        return self.weather.local[self.world.cell(c.x, c.y)]

    def observe(self, c: Animal) -> Observation | LocalView:
        if not self.weather:
            return super().observe(c)
        if self.weather.tick < 0:
            return LocalView(*super().observe(c), *([0.0] * 7))
        local = self.conditions(c)
        return LocalView(*super().observe(c, local.visibility), *local)

    def replenish(self) -> None:
        w = self.weather
        if w:
            start = perf_counter()
            w.advance(self.ticks)
            world = self.world
            world.closed = {cell for cell, v in w.local.items() if v.flood >= 0.5}
            for o in self.waters:
                v = w.local[world.cell(o.x, o.y)]
                # A stable per-source threshold avoids drawing from simulation RNG.
                threshold = ((o.id * 2654435761 + self.config.seed) % 65536 + 0.5) / 65536
                o.available = threshold >= unit(
                    v.drought + 0.35 * v.warming - 0.25 * v.rain * (1 - v.drought)
                )
            if any(self.climate.events[i].kind == "wildfire" for i in w.active):
                for uid, amount in self.plants.items():
                    o = world.objects[uid]
                    if amount and w.local[world.cell(o.x, o.y)].fire:
                        self.log.flows["burned"] += amount
                        self.plants[uid] = 0.0
                        world.consume(o)
            # Adjust due dates by the part of this step lost to slow growth.
            pending = []
            for due, o in world._regrowing:
                local = w.local[world.cell(o.x, o.y)]
                rate = 0.0 if local.fire else local.growth
                pending.append((due + self.dt * (1 - rate), o))
            world._regrowing = deque(sorted(pending, key=lambda item: item[0]))
            self.weather_seconds += perf_counter() - start
        super().replenish()

    def move(self, c: Animal, a: Action) -> float:
        origin = self.world.tiles[self.world.cell(c.x, c.y)]
        if self.weather:
            a = a._replace(throttle=a.throttle * (1 - 0.75 * self.conditions(c).flood))
        distance = super().move(c, a)
        self.transitions += int(origin != self.world.tiles[self.world.cell(c.x, c.y)])
        return distance

    def metabolize(self, c: Animal, distance: float) -> None:
        if self.weather:
            v = self.conditions(c)
            c.hydration = max(
                0.0, c.hydration - self.dt * c.genome.thirst_rate * (v.drought + v.warming)
            )
            c.health -= self.dt * 10 * v.fire
            if c.health <= 0:
                self.die(c, "wildfire")
                return
        super().metabolize(c, distance)

    def step(self) -> None:
        super().step()
        if self.weather:
            self.trace.append(
                [
                    self.ticks,
                    sum(self.plants.values()),
                    sum(o.available for o in self.waters),
                    len(self.creatures),
                    self.transitions,
                ]
            )

    def report(self) -> dict:
        data = super().report()
        w = self.weather
        if w:
            data.update(
                climate=asdict(self.climate),
                rain=w.rain_history,
                footprints=w.footprints,
                intensities=w.event_history,
                weather_seconds=self.weather_seconds,
                trace=self.trace,
                transitions=self.transitions,
            )
        return data
