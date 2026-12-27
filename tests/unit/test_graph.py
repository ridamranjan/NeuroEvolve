from dataclasses import replace
from math import tanh
from random import Random

import pytest

from neuroevolve.evolution.graph import REQUIRED, Edge, Graph, Innovations, crossover, distance
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.evolution.speciation import Individual, NeatConfig, Population, allocate
from neuroevolve.intelligence.graph import GraphController
from neuroevolve.intelligence.sensors import Observation


def test_splits_and_graph_invariants():
    book = Innovations()
    a, b = [book.minimal(Random(seed)) for seed in (1, 2)]
    x, y = book.split(a, 0), book.split(b, 0)
    assert x.nodes == y.nodes and len(x.edges) == 67 and not x.edges[0].enabled
    assert x.edges[-1].innovation == y.edges[-1].innovation
    assert x.edges[-1].weight == a.edges[0].weight
    assert book.split(a, 1).nodes != x.nodes
    z = book.split(x, 1)
    linked = book.connect(z, 18, 19, 1.0)
    with pytest.raises(ValueError):
        book.connect(linked, 19, 18, 1.0)
    with pytest.raises(ValueError):
        book.connect(linked, 18, 19, 1.0)
    with pytest.raises(ValueError):
        book.split(x, 0)
    with pytest.raises(ValueError):
        Graph(REQUIRED[:-1], ())
    with pytest.raises(ValueError):
        book.connect(x, 13, 0, 0.0)
    with pytest.raises(ValueError):
        book.connect(x, 0, 18, 0.0)
    assert Innovations.load(book.record()) == book


def test_inference():
    g = Graph((*REQUIRED, 18), (Edge(1, 18, 13, 2), Edge(0, 0, 18, 0.5), Edge(2, 0, 14, 1, False)))
    view = Observation(1.0, *([0.0] * 12))
    net = GraphController(g)
    assert net.forward(view) == pytest.approx((tanh(2 * tanh(0.5)), 0, 0, 0, 0))
    action = net.decide(view, Random())
    assert action.throttle == 0 and not action.eat and not action.drink
    with pytest.raises(ValueError):
        net.forward(view._replace(energy=float("nan")))


def test_compatibility_crossover_and_assignment():
    a = Graph(REQUIRED, (Edge(0, 0, 13, 1), Edge(1, 1, 13, 2)))
    b = Graph(REQUIRED, (Edge(0, 0, 13, 0.5, False), Edge(2, 2, 13, 2)))
    assert distance(a, b) == distance(b, a) == pytest.approx(2.2)
    assert distance(a, a) == 0
    child = crossover(a, b, Random(1))
    assert not child.edges[0].enabled and child.edges[1:] == a.edges[1:]
    cohort = [Individual(0, a), Individual(1, b)]
    assert len(Population(NeatConfig(threshold=2.2)).assign(cohort)) == 1
    assert len(Population(NeatConfig(threshold=2.19)).assign(cohort)) == 2


def test_quotas_and_stagnation():
    assert allocate({0: 1, 1: 1, 2: 1}, 5) == {0: 2, 1: 2, 2: 1}
    assert allocate({0: 0, 1: 0}, 3) == {0: 2, 1: 1}
    pop = Population(NeatConfig(stagnation=1, threshold=0))
    settings = EvolutionConfig(population=3, elites=0, generations=4)
    a = Graph(REQUIRED, (Edge(0, 0, 13, 1),))
    b = Graph(REQUIRED, (Edge(0, 0, 13, 2),))
    cohort = [Individual(0, a), Individual(1, a), Individual(2, b)]
    scores = {c.id: {"fitness": 1} for c in cohort}
    for i in (0, 1):
        _, children, _ = pop.finish(cohort, scores, i, settings, Random(9), Random(2))
        assert len(children) == 3
        assert pop.groups[1].quota == (1 if i == 0 else 0)
    pop.assign(children[:1])
    assert 1 not in pop.groups


@pytest.mark.parametrize(
    "kwargs", [{"split": -1}, {"connect": 2}, {"stagnation": 0}, {"threshold": float("nan")}]
)
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        replace(NeatConfig(), **kwargs)


def test_multiple_mutations_preserve_executable_dag_and_no_autonomous_actions():
    pop = Population(NeatConfig(split=1, connect=1))
    rng = Random(34)
    graph = pop.innovations.minimal(rng)
    for _ in range(25):
        graph = pop.mutate(graph, EvolutionConfig(), rng)
        assert GraphController(graph).forward(Observation(*([0.0] * 13))) == (0.0,) * 5
        assert len({e.innovation for e in graph.edges}) == len(graph.edges)
    assert len(graph.nodes) == len(REQUIRED) + 25
