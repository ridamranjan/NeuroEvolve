"""Genetic compatibility groups are independent of ecological roles."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from math import floor, isfinite
from random import Random
from statistics import mean, median

from neuroevolve.evolution.graph import (
    INPUTS,
    OUTPUTS,
    REQUIRED,
    Graph,
    Innovations,
    crossover,
    distance,
)
from neuroevolve.evolution.settings import EvolutionConfig


@dataclass(frozen=True)
class NeatConfig:
    threshold: float = 0.16
    stagnation: int = 5
    split: float = 0.25
    connect: float = 0.3

    def __post_init__(self) -> None:
        if type(self.stagnation) is not int or self.stagnation < 1:
            raise ValueError("Invalid stagnation limit")
        for x in (self.threshold, self.split, self.connect):
            if type(x) not in (int, float) or not isfinite(x) or x < 0:
                raise ValueError("Invalid NEAT setting")
        if max(self.split, self.connect) > 1:
            raise ValueError("Structural probabilities exceed one")


@dataclass(frozen=True)
class Individual:
    id: int
    genome: Graph
    parents: tuple[int, ...] = ()
    elite: bool = False

    @classmethod
    def load(cls, row: dict) -> "Individual":
        return cls(row["id"], Graph.load(row["genome"]), tuple(row["parents"]), row["elite"])


@dataclass
class Species:
    representative: Graph
    best: float = -1.0
    stale: int = 0
    age: int = 0
    quota: int = 0


def allocate(weights: dict[int, float], slots: int) -> dict[int, int]:
    total = sum(weights.values())
    exact = {i: slots * w / total if total else slots / len(weights) for i, w in weights.items()}
    result = {i: floor(v) for i, v in exact.items()}
    order = sorted(weights, key=lambda i: (result[i] - exact[i], i))
    for i in order[: slots - sum(result.values())]:
        result[i] += 1
    return result


class Population:
    def __init__(self, params: NeatConfig):
        self.params = params
        self.innovations = Innovations()
        self.groups: dict[int, Species] = {}
        self.next_species = 0

    def record(self) -> dict:
        return {
            "innovations": self.innovations.record(),
            "next_species": self.next_species,
            "groups": [(i, asdict(g)) for i, g in self.groups.items()],
        }

    def restore(self, data: dict) -> None:
        self.innovations = Innovations.load(data["innovations"])
        self.next_species = data["next_species"]
        self.groups = {
            i: Species(**{**g, "representative": Graph.load(g["representative"])})
            for i, g in data["groups"]
        }

    def assign(self, cohort: list[Individual]) -> dict[int, list[Individual]]:
        members = defaultdict(list)
        for c in sorted(cohort, key=lambda x: x.id):
            nearest = min(
                ((distance(c.genome, g.representative), i) for i, g in self.groups.items()),
                default=(float("inf"), -1),
            )
            d, i = nearest
            if d > self.params.threshold:
                i = self.next_species
                self.next_species += 1
                self.groups[i] = Species(c.genome)
            members[i].append(c)
        self.groups = {i: self.groups[i] for i in sorted(members)}
        return dict(members)

    def mutate(self, g: Graph, settings: EvolutionConfig, rng: Random) -> Graph:
        g = replace(
            g,
            edges=tuple(
                replace(e, weight=max(-5.0, min(5.0, e.weight + rng.gauss(0, 10 * settings.sigma))))
                if rng.random() < settings.mutation
                else e
                for e in g.edges
            ),
        )
        if rng.random() < self.params.split:
            options = [
                e.innovation
                for e in g.edges
                if e.enabled and self.innovations.splits.get(e.innovation) not in g.nodes
            ]
            if options:
                g = self.innovations.split(g, rng.choice(options))
        if rng.random() < self.params.connect:
            links = {(e.source, e.target) for e in g.edges}
            options = [
                (a, b)
                for a in g.nodes
                if a not in OUTPUTS
                for b in g.nodes
                if b not in INPUTS and a != b and (a, b) not in links
            ]
            rng.shuffle(options)
            for a, b in options:
                try:
                    return self.innovations.connect(g, a, b, rng.uniform(-1, 1))
                except ValueError:
                    continue
        return g

    def finish(
        self,
        cohort: list[Individual],
        scores: dict[int, dict],
        generation: int,
        settings: EvolutionConfig,
        selection: Random,
        mutation: Random,
    ) -> tuple[dict, list[Individual], Individual]:
        def rank(c: Individual) -> tuple[float, int]:
            return (-scores[c.id]["fitness"], c.id)

        members = self.assign(cohort)
        species = {c.id: i for i, group in members.items() for c in group}
        ranked = sorted(cohort, key=rank)
        leader = ranked[0]
        weights = {}
        for i, group in members.items():
            g = self.groups[i]
            best = min(group, key=rank)
            g.representative = best.genome
            fitness = scores[best.id]["fitness"]
            g.age += 1
            g.stale = g.stale + 1 if fitness <= g.best else 0
            g.best = max(g.best, fitness)
            g.quota = 0
            if g.stale < self.params.stagnation or i == species[leader.id]:
                weights[i] = mean(scores[c.id]["fitness"] for c in group)

        children = []
        if generation + 1 < settings.generations:
            elites = [c for c in ranked if species[c.id] in weights][: settings.elites]
            quotas = allocate(weights, settings.population - len(elites))
            start = max(c.id for c in cohort) + 1
            for c in elites:
                self.groups[species[c.id]].quota += 1
                children.append(Individual(start + len(children), c.genome, (c.id,), True))
            for i, n in sorted(quotas.items()):
                self.groups[i].quota += n
                group = members[i]
                for _ in range(n):
                    a = min(selection.sample(group, min(settings.tournament, len(group))), key=rank)
                    genome = a.genome
                    parents = (a.id,)
                    if len(group) > 1 and selection.random() < settings.crossover:
                        b = selection.choice([c for c in group if c.id != a.id])
                        first, second = sorted([a, b], key=rank)
                        genome = crossover(first.genome, second.genome, selection)
                        parents = (first.id, second.id)
                    child = self.mutate(genome, settings, mutation)
                    children.append(Individual(start + len(children), child, parents))
        counts = Counter(pid for child in children for pid in child.parents)
        summary = {
            "generation": generation,
            "best_id": leader.id,
            "best": scores[leader.id]["fitness"],
            "median": median(r["fitness"] for r in scores.values()),
            "evaluations": len(cohort) * len(settings.train_seeds),
            "enabled": mean(sum(e.enabled for e in c.genome.edges) for c in cohort),
            "hidden": mean(len(c.genome.nodes) - len(REQUIRED) for c in cohort),
            "species": [
                {"id": i, "size": len(members[i]), "age": g.age, "stale": g.stale, "quota": g.quota}
                for i, g in self.groups.items()
            ],
            "candidates": [
                {**asdict(c), **scores[c.id], "species": species[c.id], "offspring": counts[c.id]}
                for c in cohort
            ],
        }
        return summary, children, leader
