from math import atan2, cos, hypot, pi, sin, tau
from random import Random
from time import perf_counter

from neuroevolve.biology.creature import Creature
from neuroevolve.biology.genome import Genome
from neuroevolve.core.config import SimulationConfig
from neuroevolve.intelligence.controllers import Action, Controller, Observation, RuleController
from neuroevolve.research.metrics import Metrics
from neuroevolve.world.terrain import World


class Engine:
    """One seeded run. Controllers receive immutable observations before any movement."""

    def __init__(self, config: SimulationConfig, controller: Controller | None = None):
        self.config = config
        self.controller = controller or RuleController()
        self.dt = 1 / config.tick_rate
        self.reset()

    def reset(self) -> None:
        self.rng = Random(self.config.seed)
        self.world = World(self.config, self.rng)
        self.metrics = Metrics()
        self.creatures: list[Creature] = []
        self._escape_until: dict[int, int] = {}
        for uid in range(self.config.initial_population):
            genome = Genome.sample(self.rng, self.config.traits)
            x, y = self.world.spawn(genome.radius)
            self.creatures.append(Creature(uid, x, y, self.rng.random() * tau, genome))

    @property
    def ticks(self) -> int:
        return self.metrics.ticks

    def observe(self, c: Creature) -> Observation:
        g = c.genome
        nearest = {}
        for obj in self.world.nearby(c.x, c.y, g.vision):
            if obj.kind == "rock" or not obj.available:
                continue
            dx, dy = obj.x - c.x, obj.y - c.y
            distance_sq = dx * dx + dy * dy
            if obj.kind not in nearest or distance_sq < nearest[obj.kind][0]:
                nearest[obj.kind] = distance_sq, dx, dy

        def angle(kind: str) -> float | None:
            if kind not in nearest:
                return None
            _, dx, dy = nearest[kind]
            return (atan2(dy, dx) - c.heading + pi) % tau - pi

        return Observation(
            c.energy / g.max_energy,
            c.hydration / g.max_hydration,
            angle("food"),
            angle("water"),
            self.ticks < self._escape_until.get(c.id, 0),
        )

    def _apply(self, c: Creature, action: Action) -> None:
        g = c.genome
        limit = g.turn_rate * self.dt
        c.heading = (c.heading + max(-limit, min(limit, action.turn))) % tau
        length = g.speed * self.dt * max(0, min(1, action.throttle))
        x, y = self.world.move(c.x, c.y, length * cos(c.heading), length * sin(c.heading), g.radius)
        distance = hypot(x - c.x, y - c.y)
        if distance + 1e-8 < length:
            # Rotate away from a collision before resuming pursuit.
            self._escape_until[c.id] = self.ticks + 1 + int(2.1 / limit)
        c.x, c.y = x, y
        for obj in self.world.nearby(x, y, g.radius):
            if obj.kind == "food" and c.energy < 0.8 * g.max_energy and self.world.consume(obj):
                c.eat()
                self.metrics.food += 1
            elif obj.kind == "water" and c.hydration < 0.8 * g.max_hydration:
                c.drink()
                self.metrics.water += 1
        c.update(self.dt, distance, self.world.biome(x))

    def step(self) -> None:
        start = perf_counter()
        self.world.advance(self.dt)
        actions = [self.controller.decide(self.observe(c), self.rng) for c in self.creatures]
        survivors = []
        for c, action in zip(self.creatures, actions, strict=True):
            self._apply(c, action)
            if c.alive:
                survivors.append(c)
            else:
                self.metrics.deaths += 1
                self.metrics.lifetime_seconds += c.age
                self._escape_until.pop(c.id, None)
        self.creatures = survivors
        self.metrics.ticks += 1
        self.metrics.elapsed += perf_counter() - start
