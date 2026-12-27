"""Evaluate isolated candidates, then replace the whole cohort at the generation boundary."""

from collections import Counter
from dataclasses import asdict, fields, replace
from random import Random
from statistics import mean, median
from time import perf_counter

import numpy as np

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.evolution.fitness import Outcome, score
from neuroevolve.evolution.genome import Chromosome, Layout
from neuroevolve.evolution.selection import Candidate, breed
from neuroevolve.intelligence.controllers import Controller


def inherited(config: SimulationConfig, genome: Chromosome) -> tuple[SimulationConfig, Controller]:
    if genome.layout != Layout.from_config(config):
        raise ValueError("Genome and configuration layouts differ")
    net, traits = genome.decode()
    fixed = {name: (value, value) for name, value in traits.items()}
    return replace(
        config,
        traits={**config.traits, **fixed},
        controller=replace(config.controller, mode="neural"),
    ), net


def evaluate(
    config: SimulationConfig, genome: Chromosome, seeds: tuple[int, ...], mode: str = "neural"
) -> list[Outcome]:
    config, network = inherited(config, genome)
    settings = config.evolution
    results = []
    for seed in seeds:
        scenario = replace(
            config,
            seed=seed,
            initial_population=1,
            controller=replace(config.controller, mode=mode),
        )
        engine = Engine(scenario, network if mode == "neural" else None)
        for _ in range(settings.ticks):
            engine.step()
            if not engine.creatures:
                break
        results.append(outcome(engine))
    return results


def outcome(engine: Engine) -> Outcome:
    config = engine.config
    m = engine.metrics
    efficiency, fitness = score(config.evolution, engine.ticks, m.intake, m.offered)
    return Outcome(
        config.seed,
        engine.ticks / config.tick_rate,
        m.food,
        m.water,
        m.intake,
        m.offered,
        m.distance,
        efficiency,
        fitness,
    )


def summarize(rows: list[Outcome]) -> dict:
    return {
        "fitness": mean(r.fitness for r in rows),
        "survival_seconds": mean(r.survival_seconds for r in rows),
        "efficiency": mean(r.efficiency for r in rows),
        "outcomes": [asdict(r) for r in rows],
    }


def finish_generation(
    config: SimulationConfig,
    generation: int,
    cohort: list[Candidate],
    scores: dict[int, dict],
    selection: Random,
    mutation: Random,
) -> tuple[dict, list[Candidate], Candidate]:
    settings = config.evolution
    ranked = sorted(cohort, key=lambda c: (-scores[c.id]["fitness"], c.id))
    leader = ranked[0]
    children = (
        breed(ranked, settings, selection, mutation)
        if generation + 1 < settings.generations
        else []
    )
    counts = Counter(pid for child in children for pid in child.parents)
    genes = np.asarray([c.genome.genes for c in cohort])
    ranges = {
        name: [float(col.min()), float(col.max())]
        for name, col in zip(
            settings.traits, genes[:, genes.shape[1] - len(settings.traits) :].T, strict=True
        )
    }
    bounds = np.array([leader.genome.layout.limits(i) for i in range(genes.shape[1])])
    spread = np.std(genes, axis=0)
    widths = bounds[:, 1] - bounds[:, 0]
    diversity = float(np.divide(spread, widths, out=np.zeros_like(spread), where=widths > 0).mean())
    evaluations = len(cohort) * len(settings.train_seeds)
    summary = {
        "generation": generation,
        "best_id": leader.id,
        "best": scores[leader.id]["fitness"],
        "median": median(s["fitness"] for s in scores.values()),
        "trait_ranges": ranges,
        "diversity": diversity,
        "evaluations": evaluations,
        "candidates": [
            dict(
                id=c.id,
                parents=c.parents,
                elite=c.elite,
                offspring=counts[c.id],
                genes=c.genome.genes,
                **scores[c.id],
            )
            for c in cohort
        ],
    }
    return summary, children, leader


def evolve(config: SimulationConfig) -> dict:
    settings = config.evolution
    root = Random(settings.seed)
    init, selection, mutation = (Random(root.getrandbits(128)) for _ in range(3))
    cohort = [Candidate(i, Chromosome.sample(config, init)) for i in range(settings.population)]
    history = []
    timing = []
    champion = None
    best = -1.0
    for generation in range(settings.generations):
        start = perf_counter()
        scores = {c.id: summarize(evaluate(config, c.genome, settings.train_seeds)) for c in cohort}
        summary, children, leader = finish_generation(
            config, generation, cohort, scores, selection, mutation
        )
        history.append(summary)
        if scores[leader.id]["fitness"] > best:
            champion = leader
            best = scores[leader.id]["fitness"]
        seconds = perf_counter() - start
        timing.append(
            {"seconds": seconds, "evaluations_per_second": summary["evaluations"] / seconds}
        )
        cohort = children
    assert champion is not None
    comparison = {
        mode: summarize(evaluate(config, champion.genome, settings.test_seeds, mode))
        for mode in ("neural", "random", "rule")
    }
    return {
        "settings": asdict(settings),
        "simulation": {
            f.name: getattr(config, f.name)
            for f in fields(config)
            if f.name not in ("controller", "traits", "evolution")
        },
        "controller": asdict(config.controller),
        "traits": dict(config.traits),
        "champion_id": champion.id,
        "champion": asdict(champion.genome),
        "history": history,
        "comparison": comparison,
        "timing": timing,
    }


def read_champion(config: SimulationConfig, report: dict) -> Chromosome:
    layout = Layout.from_config(config)
    saved = report.get("champion")
    if not isinstance(saved, dict) or not isinstance(saved.get("layout"), dict):
        raise TypeError("Missing champion layout")
    data = dict(saved["layout"])
    data.setdefault("size", layout.size)
    data["hidden"] = tuple(data.get("hidden", ()))
    data["traits"] = tuple(data.get("traits", ()))
    data["bounds"] = tuple(tuple(pair) for pair in data.get("bounds", ()))
    if data != asdict(layout):
        raise ValueError("Invalid champion or incompatible genome layout")
    if not isinstance(saved.get("genes"), (list, tuple)):
        raise TypeError("Missing champion genes")
    return Chromosome(layout, tuple(saved["genes"]))
