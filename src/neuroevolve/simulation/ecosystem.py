"""Opt-in continuous ecology. No species or fitness information enters controller inputs."""

from dataclasses import asdict, dataclass
from math import ceil, cos, hypot, sin, tau
from random import Random
from time import perf_counter

from neuroevolve.biology.reproduction import Animal, create
from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.evolution.genome import Layout
from neuroevolve.intelligence.actions import Action, Decision
from neuroevolve.intelligence.controllers import Controller
from neuroevolve.intelligence.sensors import Observation, sense
from neuroevolve.research.ecology import Ledger
from neuroevolve.research.metrics import Metrics
from neuroevolve.simulation.scenarios import Ecology
from neuroevolve.world.habitat import Habitat
from neuroevolve.world.spatial import SpatialGrid, WorldObject


@dataclass(slots=True)
class Carcass:
    x: float
    y: float
    energy: float


class Ecosystem(Engine):
    layout_type = Layout

    def __init__(
        self, config: SimulationConfig, eco: Ecology, controller: Controller | None = None
    ):
        self.eco = eco
        if config.initial_population > eco.limit or (
            eco.predators and eco.predators >= config.initial_population
        ):
            raise ValueError("Population must fit limit and include prey for predators")
        super().__init__(config, controller)

    def reset(self) -> None:
        cfg = self.config
        self.rng = Random(cfg.seed)
        self.policy_rng = Random(cfg.controller.seed)
        self.genetics = Random(cfg.controller.weight_seed)
        self.world = Habitat(cfg, self.eco, self.rng)
        self.metrics = Metrics()
        self.log = Ledger()
        self.decisions = {}
        self._escape_until = {}
        self.creatures: list[Animal] = []
        self.carcasses: dict[int, Carcass] = {}
        self.plants = {o.id: self.eco.plant_energy for o in self.world.objects if o.kind == "food"}
        self.next_id = cfg.initial_population
        carn = self.world.components["carnivore"]
        occupied = set()
        predators = set(self.world.spawns["carnivore"])
        hunting_grounds = []
        for uid in range(cfg.initial_population):
            role = (
                "carnivore" if uid >= cfg.initial_population - self.eco.predators else "herbivore"
            )
            options = self.world.spawns[role]
            if uid == 0 and self.eco.predators:
                options = [p for p in options if p in predators]
            if role == "carnivore":
                if not hunting_grounds:
                    hunting_grounds = [p for p in options if carn[p] in occupied]
                options = hunting_grounds
            if not options:
                raise ValueError(f"No reachable resources for {role}")
            cell = self.rng.choice(options)
            if role == "herbivore" and cell in carn:
                occupied.add(carn[cell])
            x, y = self.world.center(cell)
            c = create(
                cfg,
                self.genetics,
                uid,
                role,
                x + self.rng.uniform(-7, 7),
                y + self.rng.uniform(-7, 7),
                self.rng.random() * tau,
                layout_type=self.layout_type,
            )
            self.creatures.append(c)
            self.log.register(c)
        self.index()
        self.active_seconds = 0.0
        self.active_ticks = 0
        self.initial_energy = self.energy()
        self.log.sample(0, self.creatures, self.world, self.initial_energy)

    def energy(self) -> float:
        return (
            sum(c.energy for c in self.creatures)
            + sum(self.plants.values())
            + sum(body.energy for body in self.carcasses.values())
        )

    def index(self) -> None:
        self.grid = SpatialGrid(self.config.cell_size)
        self.live = {c.id: c for c in self.creatures}
        for c in self.creatures:
            self.grid.add(WorldObject(c.x, c.y, c.genome.radius, "food", id=c.id))
        for uid, body in self.carcasses.items():
            self.grid.add(WorldObject(body.x, body.y, 4, "food", id=uid))

    def observe(self, c: Animal, visibility: float = 1.0) -> Observation:
        reach = c.genome.vision * visibility
        nearby = self.world.nearby(c.x, c.y, reach)
        if c.role == "carnivore":
            nearby = [o for o in nearby if o.kind != "food"]
            nearby.extend(
                o
                for o in self.grid.nearby(c.x, c.y, reach)
                if o.id in self.carcasses or self.live[o.id].role == "herbivore"
            )
        return sense(c, self.ticks < self._escape_until.get(c.id, 0), nearby, reach)

    def replenish(self) -> None:
        self.world.advance(self.dt)
        for uid, amount in self.plants.items():
            if amount == 0 and self.world.objects[uid].available:
                self.plants[uid] = self.eco.plant_energy
                self.log.flows["regenerated"] += self.eco.plant_energy
        for uid, body in list(self.carcasses.items()):
            loss = min(body.energy, self.eco.decay * self.dt)
            self.log.flows["decay"] += loss
            body.energy -= loss
            if body.energy <= 0:
                del self.carcasses[uid]

    def move(self, c: Animal, a: Action) -> float:
        g = c.genome
        biome = self.world.tiles[self.world.cell(c.x, c.y)]
        drag = c.traits.drag(biome)
        speed = g.speed * (
            self.eco.herbivore_speed if c.role == "herbivore" else self.eco.carnivore_speed
        )
        c.heading = (c.heading + g.turn_rate * self.dt * a.turn) % tau
        length = 0 if a.resting else speed * self.dt * a.throttle / drag
        x, y = self.world.travel(
            c.role, c.x, c.y, length * cos(c.heading), length * sin(c.heading), g.radius
        )
        distance = hypot(c.x - x, c.y - y)
        if distance + 1e-8 < length:
            self._escape_until[c.id] = self.ticks + 2
        self.metrics.distance += distance
        c.x, c.y = x, y
        return distance

    def die(self, c: Animal, cause: str) -> None:
        c.health = 0
        self.log.deaths[cause] += 1
        self.log.events.append(
            {"tick": self.ticks + 1, "id": c.id, "death": cause, "energy": c.energy}
        )
        if c.energy > 0:
            self.carcasses[c.id] = Carcass(c.x, c.y, c.energy)
            self.log.flows["carcass_created"] += c.energy
            c.energy = 0
        self.metrics.deaths += 1
        self.metrics.lifetime_seconds += c.age
        self._escape_until.pop(c.id, None)

    def absorb(self, c: Animal, available: float, kind: str) -> float:
        efficiency = 0.6 + 0.4 * c.traits.digestion
        amount = min(available, c.genome.food_gain, (c.genome.max_energy - c.energy) / efficiency)
        gain = amount * efficiency
        c.energy += gain
        self.log.flows[kind] += amount
        self.log.flows["digestion_loss"] += amount - gain
        self.metrics.food += 1
        return amount

    def feed(self, c: Animal) -> bool:
        if c.energy >= c.genome.max_energy:
            return False
        if c.role == "herbivore":
            for o in self.world.nearby(c.x, c.y, c.genome.radius):
                if o.kind == "food" and o.available:
                    self.plants[o.id] -= self.absorb(c, self.plants[o.id], "vegetation")
                    if self.plants[o.id] <= 0:
                        self.world.consume(o)
                    return True
            return False
        for o in sorted(self.grid.nearby(c.x, c.y, c.genome.radius), key=lambda o: o.id):
            prey = self.live.get(o.id)
            if prey and prey.alive and prey.role == "herbivore":
                self.log.encounters += 1
                prey.health -= (
                    self.dt * (40 + 80 * c.traits.strength) * (1 - 0.6 * prey.traits.armor)
                )
                if prey.health > 0:
                    return False
                self.die(prey, "hunted")
            if o.id in self.carcasses:
                body = self.carcasses[o.id]
                body.energy -= self.absorb(c, body.energy, "meat")
                if body.energy <= 0:
                    del self.carcasses[o.id]
                return True
        return False

    def metabolize(self, c: Animal, distance: float) -> None:
        biome = self.world.tiles[self.world.cell(c.x, c.y)]
        before = c.energy
        maintenance = min(before, c.traits.maintenance(biome) * self.dt)
        c.energy -= maintenance
        self.log.flows["adaptation_cost"] += maintenance
        c.update(self.dt, distance * c.traits.drag(biome), biome, self.config.evolution.vision_cost)
        self.log.flows["metabolism"] += before - c.energy - maintenance
        record = self.log.ancestry[c.id]
        record["maintenance"] += maintenance
        record["metabolism"] += before - c.energy - maintenance
        if not c.alive:
            reason = (
                "age"
                if c.age >= c.genome.lifespan
                else "dehydration"
                if not c.hydration
                else "starvation"
            )
            self.die(c, reason)

    def reproduce(self, survivors: list[Animal]) -> list[Animal]:
        eco = self.eco
        tick = self.ticks + 1
        babies = []

        def eligible(c: Animal) -> bool:
            return c.fertile(tick, eco.maturity, eco.parent_cost)

        for a in survivors:
            if not eligible(a):
                continue
            for obj in sorted(self.grid.nearby(a.x, a.y, eco.mate_range), key=lambda o: o.id):
                b = self.live.get(obj.id)
                if not b or b.id <= a.id or a.role != b.role or not eligible(b):
                    continue
                if hypot(a.x - b.x, a.y - b.y) > eco.mate_range:
                    continue
                labels = self.world.components[a.role]
                if labels[self.world.cell(a.x, a.y)] != labels[self.world.cell(b.x, b.y)]:
                    continue
                if len(survivors) + len(babies) >= eco.limit:
                    self.log.limited += 1
                    return babies
                if not self.world.clear(a.role, a.x, a.y, 6):
                    continue
                child = create(
                    self.config,
                    self.genetics,
                    self.next_id,
                    a.role,
                    a.x,
                    a.y,
                    self.rng.random() * tau,
                    tick,
                    pair=(a, b),
                )
                child.energy = 1.6 * eco.parent_cost
                child.hydration = 0.25 * (a.hydration + b.hydration)
                for parent in (a, b):
                    parent.energy -= eco.parent_cost
                    parent.hydration *= 0.75
                    parent.ready = tick + ceil(
                        eco.cooldown * (1 - 0.4 * parent.traits.fertility) / self.dt
                    )
                self.log.flows["birth_loss"] += 2 * eco.parent_cost - child.energy
                self.log.flows["parental_transfer"] += child.energy
                self.next_id += 1
                self.log.births += 1
                self.log.register(child)
                babies.append(child)
                break
        return babies

    def choose(self, views: list[Observation]) -> list[Action]:
        neural = self.config.controller.mode == "neural" and not self.custom_controller
        return [
            (c.brain if neural else self.controller).decide(v, self.policy_rng).bounded()
            for c, v in zip(self.creatures, views, strict=True)
        ]

    def interact(self) -> None:
        """Optional simultaneous requests resolve after feeding, before metabolism."""

    def step(self) -> None:
        start = perf_counter()
        self.replenish()
        self.index()
        views = [self.observe(c) for c in self.creatures]
        before = perf_counter()
        actions = self.choose(views)
        self.metrics.decision_seconds += perf_counter() - before
        self.metrics.decisions += len(actions)
        distances = [self.move(c, a) for c, a in zip(self.creatures, actions, strict=True)]
        self.index()
        self.decisions = {}
        for c, v, a, d in zip(self.creatures, views, actions, distances, strict=True):
            if not c.alive:
                continue
            ate = a.eat and self.feed(c)
            drank = False
            if (
                a.drink
                and c.hydration < c.genome.max_hydration
                and any(
                    o.kind == "water" and o.available
                    for o in self.world.nearby(c.x, c.y, c.genome.radius)
                )
            ):
                self.log.flows["water"] += c.drink()
                self.metrics.water += 1
                drank = True
            scale = self.eco.herbivore_speed if c.role == "herbivore" else self.eco.carnivore_speed
            self.decisions[c.id] = Decision(
                v,
                a,
                Action(
                    a.turn, d / (scale * c.genome.speed * self.dt), ate, drank, float(a.resting)
                ),
            )
        self.interact()
        for c, d in zip(self.creatures, distances, strict=True):
            if c.alive:
                self.metabolize(c, d)
        survivors = [c for c in self.creatures if c.alive]
        self.creatures = survivors + self.reproduce(survivors)
        self.metrics.ticks += 1
        if self.ticks % self.eco.sample_ticks == 0 or (not self.creatures and actions):
            self.log.sample(self.ticks, self.creatures, self.world, self.energy())
        elapsed = perf_counter() - start
        self.metrics.elapsed += elapsed
        if actions:
            self.active_seconds += elapsed
            self.active_ticks += 1

    def report(self) -> dict:
        flows = self.log.flows
        total = self.energy()
        balance = (
            self.initial_energy
            + flows["regenerated"]
            - total
            - sum(
                flows[k]
                for k in (
                    "decay",
                    "digestion_loss",
                    "metabolism",
                    "adaptation_cost",
                    "birth_loss",
                    "burned",
                    "signal_cost",
                    "sharing_loss",
                )
            )
        )
        result = asdict(self.log)
        result["flows"] = dict(flows)
        result["deaths"] = dict(self.log.deaths)
        if self.log.history[-1]["tick"] != self.ticks:
            result["history"].append(self.current())
        return {
            **result,
            "controller": asdict(self.config.controller),
            "tick_rate": self.config.tick_rate,
            "terrain": {name: len(cells) for name, cells in self.world.components.items()},
            "initial_population": self.config.initial_population,
            "seed": self.config.seed,
            "population": len(self.creatures),
            "ticks": self.ticks,
            "settings": asdict(self.eco),
            "initial_energy": self.initial_energy,
            "remaining_energy": total,
            "energy_residual": balance,
            "active_ticks": self.active_ticks,
            "ticks_per_second": self.active_ticks / self.active_seconds
            if self.active_seconds
            else None,
        }

    def current(self) -> dict:
        temp = Ledger(
            self.log.flows, self.log.deaths, self.log.births, self.log.encounters, self.log.limited
        )
        temp.sample(self.ticks, self.creatures, self.world, self.energy())
        return temp.history[0]
