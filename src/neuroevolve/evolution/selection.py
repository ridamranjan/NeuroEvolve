from dataclasses import dataclass
from random import Random

from neuroevolve.evolution.genome import Chromosome
from neuroevolve.evolution.settings import EvolutionConfig


@dataclass(frozen=True, slots=True)
class Candidate:
    id: int
    genome: Chromosome
    parents: tuple[int, ...] = ()
    elite: bool = False


def tournament(ranked: list[Candidate], size: int, rng: Random) -> Candidate:
    """Rank order is descending fitness, then ascending ID."""
    return ranked[min(rng.sample(range(len(ranked)), size))]


def crossover(a: Chromosome, b: Chromosome, rng: Random) -> Chromosome:
    if a.layout != b.layout:
        raise ValueError("Incompatible chromosomes")
    return Chromosome(
        a.layout, tuple(rng.choice(pair) for pair in zip(a.genes, b.genes, strict=True))
    )


def mutate(parent: Chromosome, settings: EvolutionConfig, rng: Random) -> Chromosome:
    genes = list(parent.genes)
    for i, x in enumerate(genes):
        if rng.random() < settings.mutation:
            lo, hi = parent.layout.limits(i)
            genes[i] = max(lo, min(hi, x + rng.gauss(0, settings.sigma * (hi - lo))))
    return Chromosome(parent.layout, tuple(genes))


def breed(
    ranked: list[Candidate], settings: EvolutionConfig, selection: Random, mutation: Random
) -> list[Candidate]:
    start = max(c.id for c in ranked) + 1
    children = [
        Candidate(start + i, c.genome, (c.id,), True)
        for i, c in enumerate(ranked[: settings.elites])
    ]
    while len(children) < settings.population:
        a = tournament(ranked, settings.tournament, selection)
        genome = a.genome
        parents = (a.id,)
        if selection.random() < settings.crossover and len(ranked) > 1:
            others = [c for c in ranked if c.id != a.id]
            b = tournament(others, min(settings.tournament, len(others)), selection)
            genome = crossover(genome, b.genome, selection)
            parents += (b.id,)
        children.append(
            Candidate(start + len(children), mutate(genome, settings, mutation), parents)
        )
    return children
