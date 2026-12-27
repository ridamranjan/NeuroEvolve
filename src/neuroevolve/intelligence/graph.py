"""Compile once per evaluation. Inference reads only the fixed observation vector."""

from math import isfinite, tanh
from random import Random

from neuroevolve.evolution.graph import INPUTS, OUTPUTS, Graph
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation


class GraphController:
    def __init__(self, graph: Graph):
        incoming = {n: [] for n in graph.nodes}
        for e in sorted(graph.edges, key=lambda e: e.innovation):
            if e.enabled:
                incoming[e.target].append((e.source, e.weight))
        self.program = tuple((n, tuple(incoming[n])) for n in graph.order() if n not in INPUTS)

    def forward(self, view: Observation) -> tuple[float, ...]:
        if len(view) != len(INPUTS) or not all(map(isfinite, view)):
            raise ValueError("Invalid observation")
        values = dict(enumerate(view))
        for n, links in self.program:
            values[n] = tanh(sum(values[i] * w for i, w in links))
        return tuple(values[i] for i in OUTPUTS)

    def decide(self, view: Observation, rng: Random) -> Action:
        return Action.from_outputs(self.forward(view))
