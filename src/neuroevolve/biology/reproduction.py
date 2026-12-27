"""Ecological inheritance stays separate from evolutionary species."""

from dataclasses import dataclass, fields, replace
from random import Random

from neuroevolve.biology.creature import Creature
from neuroevolve.biology.genome import DEFAULT_RANGES, Genome
from neuroevolve.core.config import SimulationConfig
from neuroevolve.evolution.genome import Chromosome, Layout
from neuroevolve.evolution.selection import crossover, mutate
from neuroevolve.intelligence.neural import NeuralController


@dataclass(frozen=True, slots=True)
class Adaptations:
    grip: float
    insulation: float
    digestion: float
    armor: float
    strength: float
    fertility: float

    def __post_init__(self) -> None:
        for f in fields(self):
            x = getattr(self, f.name)
            if type(x) not in (int, float) or not 0 <= x <= 1:
                raise ValueError(f"Invalid {f.name}")

    def maintenance(self, biome: str) -> float:
        upkeep = sum(getattr(self, f.name) for f in fields(self)) * 0.06
        return upkeep + (0.45 * (1 - self.insulation) if biome in ("mountain", "tundra") else 0.0)

    def drag(self, biome: str) -> float:
        return 1 + {
            "wetland": 0.9 * (1 - self.grip),
            "forest": 0.35,
            "mountain": 0.6,
            "tundra": 0.2,
        }.get(biome, 0.0)


@dataclass(slots=True)
class Animal(Creature):
    role: str
    traits: Adaptations
    chromosome: Chromosome
    brain: NeuralController
    born: int = 0
    parents: tuple[int, ...] = ()
    lineage: int = 0
    ready: int = 0

    def fertile(self, tick: int, maturity: float, cost: float) -> bool:
        return (
            self.alive and tick >= self.ready and self.age >= maturity and self.energy >= cost * 1.5
        )


def create(
    c: SimulationConfig,
    rng: Random,
    uid: int,
    role: str,
    x: float,
    y: float,
    heading: float,
    tick: int = 0,
    pair: tuple[Animal, Animal] | None = None,
    layout_type: type[Layout] = Layout,
) -> Animal:
    if pair is None:
        dna = Chromosome.sample(c, rng, layout_type)
        body = Genome.sample(rng, c.traits)
        extra = Adaptations(*(rng.random() for _ in fields(Adaptations)))
    else:
        a, b = pair
        dna = a.chromosome
        if rng.random() < c.evolution.crossover:
            dna = crossover(dna, b.chromosome, rng)
        dna = mutate(dna, c.evolution, rng)

        def inherit(left: float, right: float, low: float, high: float) -> float:
            value = rng.choice((left, right))
            if rng.random() < c.evolution.mutation:
                value += rng.gauss(0, c.evolution.sigma * (high - low))
            return max(low, min(high, value))

        body = Genome(
            **{
                k: inherit(getattr(a.genome, k), getattr(b.genome, k), *c.traits.get(k, bounds))
                for k, bounds in DEFAULT_RANGES.items()
            }
        )
        extra = Adaptations(
            *(
                inherit(getattr(a.traits, f.name), getattr(b.traits, f.name), 0.0, 1.0)
                for f in fields(Adaptations)
            )
        )
    net, values = dna.decode()
    animal = Animal(
        uid,
        x,
        y,
        heading,
        replace(body, **values),
        role,
        extra,
        dna,
        net,
        tick,
        tuple(p.id for p in pair) if pair else (),
        pair[0].lineage if pair else uid,
    )
    return animal
