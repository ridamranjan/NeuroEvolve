from math import cos, hypot, sin, tau
from random import Random
from time import perf_counter

from neuroevolve.biology.creature import Creature
from neuroevolve.biology.genome import Genome
from neuroevolve.core.config import SimulationConfig
from neuroevolve.intelligence.actions import Action, Decision
from neuroevolve.intelligence.controllers import Controller, RandomController, RuleController
from neuroevolve.intelligence.sensors import Observation, observe
from neuroevolve.research.metrics import Metrics
from neuroevolve.world.terrain import World


class Engine:
    """One seeded run. Controllers receive immutable observations before any movement."""

    def __init__(self, config: SimulationConfig, controller: Controller | None = None):
        self.config = config
        self.custom_controller = controller is not None
        if controller is None:
            match config.controller.mode:
                case "neural":
                    from neuroevolve.intelligence.neural import NeuralController

                    controller = NeuralController(config.controller)
                case "random":
                    controller = RandomController()
                case _:
                    controller = RuleController()
        self.controller = controller
        self.dt = 1 / config.tick_rate
        self.reset()

    def reset(self) -> None:
        self.rng = Random(self.config.seed)
        self.policy_rng = Random(self.config.controller.seed)
        self.decisions: dict[int, Decision] = {}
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
        return observe(self.world, c, self.ticks < self._escape_until.get(c.id, 0))

    def _apply(self, c: Creature, action: Action) -> Action:
        g = c.genome
        limit = g.turn_rate * self.dt
        c.heading = (c.heading + limit * action.turn) % tau
        length = 0.0 if action.resting else g.speed * self.dt * action.throttle
        x, y = self.world.move(c.x, c.y, length * cos(c.heading), length * sin(c.heading), g.radius)
        distance = hypot(x - c.x, y - c.y)
        if action.resting:
            self.metrics.rest_steps += 1
        elif not length:
            self.metrics.idle_steps += 1
        elif distance > 1e-8:
            self.metrics.moving_steps += 1
        else:
            self.metrics.blocked_steps += 1
        if distance + 1e-8 < length:
            # Rotate away from a collision before resuming pursuit.
            self._escape_until[c.id] = self.ticks + 1 + max(1, int(2.1 / limit))
        c.x, c.y = x, y
        self.metrics.distance += distance
        ate = drank = False
        if action.eat or action.drink:
            for obj in self.world.nearby(x, y, g.radius):
                if (
                    obj.kind == "food"
                    and action.eat
                    and not ate
                    and c.energy < g.max_energy
                    and self.world.consume(obj)
                ):
                    self.metrics.intake += c.eat()
                    self.metrics.offered += g.food_gain
                    ate = True
                    self.metrics.food += 1
                if (
                    obj.kind == "water"
                    and action.drink
                    and not drank
                    and c.hydration < g.max_hydration
                    and self.world.consume(obj)
                ):
                    self.metrics.intake += c.drink()
                    self.metrics.offered += g.water_gain
                    drank = True
                    self.metrics.water += 1
        c.update(self.dt, distance, self.world.biome(x), self.config.evolution.vision_cost)
        return Action(
            action.turn,
            min(action.throttle, distance / (g.speed * self.dt)),
            ate,
            drank,
            float(action.resting),
        )

    def step(self) -> None:
        start = perf_counter()
        self.world.advance(self.dt)
        views = [self.observe(c) for c in self.creatures]
        before = perf_counter()
        actions = [self.controller.decide(v, self.policy_rng).bounded() for v in views]
        self.metrics.decision_seconds += perf_counter() - before
        self.metrics.decisions += len(actions)
        self.decisions = {}
        survivors = []
        for c, view, action in zip(self.creatures, views, actions, strict=True):
            executed = self._apply(c, action)
            self.decisions[c.id] = Decision(view, action, executed)
            if c.alive:
                survivors.append(c)
            else:
                self.metrics.deaths += 1
                self.metrics.lifetime_seconds += c.age
                self._escape_until.pop(c.id, None)
        self.creatures = survivors
        self.metrics.ticks += 1
        self.metrics.elapsed += perf_counter() - start
