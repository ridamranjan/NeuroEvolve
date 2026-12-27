from dataclasses import replace
from random import Random

import numpy as np
import pytest

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.evolution.fitness import score
from neuroevolve.evolution.genome import Chromosome
from neuroevolve.evolution.selection import Candidate, breed, crossover, mutate, tournament
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.research.evolution import inherited


@pytest.mark.parametrize("hidden,bias", [((), False), ((3, 4), True), ((16,), False)])
def test_round_trip(hidden, bias):
    config = SimulationConfig(controller=ControllerConfig(hidden=hidden, bias=bias))
    genome = Chromosome.sample(config, Random(4))
    net, traits = genome.decode()
    assert Chromosome.encode(genome.layout, net, traits) == genome
    other, _ = genome.decode()
    assert not np.shares_memory(net.layers[0][0], other.layers[0][0])
    with pytest.raises(ValueError):
        replace(genome, genes=genome.genes[:-1])
    with pytest.raises(ValueError):
        replace(genome, genes=(*genome.genes[:-1], float("nan")))


def test_genetic_operators():
    config = SimulationConfig()
    rng = Random(7)
    a, b = [Chromosome.sample(config, rng) for _ in range(2)]
    original = a.genes, b.genes
    child = crossover(a, b, rng)
    assert child != a and child != b
    assert all(z in (x, y) for x, y, z in zip(a.genes, b.genes, child.genes, strict=True))
    assert mutate(child, EvolutionConfig(mutation=0), rng) == child
    changed = mutate(child, EvolutionConfig(mutation=1, sigma=1), rng)
    assert all(x != y for x, y in zip(changed.genes, child.genes, strict=True))
    assert (a.genes, b.genes) == original
    with pytest.raises(ValueError):
        crossover(
            a, Chromosome.sample(SimulationConfig(controller=ControllerConfig(hidden=())), rng), rng
        )
    ranked = [Candidate(0, a), Candidate(1, b)]
    assert tournament(ranked, 2, rng) == ranked[0]
    elite = breed(ranked, EvolutionConfig(population=2, mutation=1), rng, rng)[0]
    assert elite.elite and elite.genome == a and elite.parents == (0,)


def test_fitness():
    settings = EvolutionConfig(ticks=100)
    assert score(settings, 0, 0, 0) == (0, 0)
    assert score(settings, 50, 0, 0) == (0, 0.5)
    assert score(settings, 50, 6, 10) == pytest.approx((0.6, 0.53))


def test_refill_roundoff_cannot_exceed_full_efficiency():
    settings = EvolutionConfig(ticks=100)
    efficiency, fitness = score(settings, 100, 33.41407735413848, 33.41407735413847)
    assert efficiency == 1.0
    assert fitness == settings.survival_weight + settings.efficiency_weight


@pytest.mark.parametrize(
    "kwargs",
    [
        {"traits": ["health"]},
        {"elites": 8},
        {"tournament": 0},
        {"mutation": 1.1},
        {"sigma": -1},
        {"train_seeds": [31]},
        {"test_seeds": []},
        {"seed": True},
        {"vision_cost": float("nan")},
        {"generations": 0},
    ],
)
def test_invalid_evolution_settings(kwargs):
    with pytest.raises(ValueError):
        EvolutionConfig(**kwargs)


def test_inherited_costs():
    config = SimulationConfig(
        evolution=EvolutionConfig(vision_cost=0.002), initial_population=1, initial_obstacles=0
    )
    genome = Chromosome.sample(config, Random(7))
    losses = []
    for values in [(24, 60, 0.8), (48, 60, 0.8), (24, 120, 0.8), (24, 60, 1.2)]:
        altered = replace(genome, genes=(*genome.genes[:-3], *values))
        scenario, _ = inherited(config, altered)
        engine = Engine(scenario)
        c = engine.creatures[0]
        c.x = c.y = 100

        engine._apply(c, Action(throttle=1))
        losses.append(c.genome.max_energy - c.energy)
    assert min(losses[1:]) > losses[0]
