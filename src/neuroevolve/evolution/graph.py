"""Feedforward graph genes and run-wide structural innovation history."""

from dataclasses import dataclass, field, replace
from graphlib import TopologicalSorter
from math import isfinite
from random import Random

from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation

INPUTS = tuple(range(len(Observation._fields)))
OUTPUTS = tuple(range(len(INPUTS), len(INPUTS) + len(Action._fields)))
REQUIRED = INPUTS + OUTPUTS


@dataclass(frozen=True, slots=True)
class Edge:
    innovation: int
    source: int
    target: int
    weight: float
    enabled: bool = True


@dataclass(frozen=True, slots=True)
class Graph:
    nodes: tuple[int, ...]
    edges: tuple[Edge, ...]
    version: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.version) is not int
            or self.version != 1
            or not set(REQUIRED) <= set(self.nodes)
            or tuple(sorted(set(self.nodes))) != self.nodes
        ):
            raise ValueError("Invalid node set or graph version")
        if any(type(i) is not int or i < 0 for i in self.nodes):
            raise ValueError("Invalid node ID")
        pairs = set()
        innovations = set()
        for edge in self.edges:
            a, b = edge.source, edge.target
            if (
                type(edge.innovation) is not int
                or edge.innovation < 0
                or edge.innovation in innovations
                or (a, b) in pairs
                or type(a) is not int
                or type(b) is not int
                or a not in self.nodes
                or b not in self.nodes
                or a in OUTPUTS
                or b in INPUTS
                or a == b
                or type(edge.enabled) is not bool
                or type(edge.weight) not in (float, int)
                or not isfinite(edge.weight)
                or abs(edge.weight) > 5
            ):
                raise ValueError("Invalid or duplicate connection")
            pairs.add((a, b))
            innovations.add(edge.innovation)
        self.order()

    def order(self) -> tuple[int, ...]:
        # Include disabled genes so re-enabling a matching gene cannot create a cycle.
        deps = {n: [] for n in self.nodes}
        for edge in sorted(self.edges, key=lambda e: e.innovation):
            deps[edge.target].append(edge.source)
        return tuple(TopologicalSorter(deps).static_order())

    @classmethod
    def load(cls, row: dict) -> "Graph":
        return cls(tuple(row["nodes"]), tuple(Edge(**e) for e in row["edges"]), row["version"])


@dataclass
class Innovations:
    links: dict[tuple[int, int], int] = field(default_factory=dict)
    splits: dict[int, int] = field(default_factory=dict)

    def register(self, graph: Graph) -> None:
        """Reserve existing innovations before mutating an imported graph."""
        known = {value: key for key, value in self.links.items()}
        for e in graph.edges:
            pair = (e.source, e.target)
            if (
                known.get(e.innovation, pair) != pair
                or self.links.get(pair, e.innovation) != e.innovation
            ):
                raise ValueError("Conflicting innovation history")
        self.links.update({(e.source, e.target): e.innovation for e in graph.edges})

    def link(self, a: int, b: int) -> int:
        if (a, b) not in self.links:
            self.links[a, b] = max(self.links.values(), default=-1) + 1
        return self.links[a, b]

    def minimal(self, rng: Random) -> Graph:
        return Graph(
            REQUIRED,
            tuple(
                Edge(self.link(a, b), a, b, rng.gauss(0, len(INPUTS) ** -0.5))
                for a in INPUTS
                for b in OUTPUTS
            ),
        )

    def connect(self, g: Graph, a: int, b: int, weight: float) -> Graph:
        self.register(g)
        edge = Edge(self.links.get((a, b), max(self.links.values(), default=-1) + 1), a, b, weight)
        result = replace(g, edges=(*g.edges, edge))
        self.link(a, b)
        return result

    def split(self, g: Graph, innovation: int) -> Graph:
        edge = next((e for e in g.edges if e.innovation == innovation and e.enabled), None)
        if edge is None or self.splits.get(innovation) in g.nodes:
            raise ValueError("Unavailable split")
        self.register(g)
        highest = max(
            max(g.nodes),
            max(self.splits.values(), default=-1),
            max(max(pair) for pair in self.links),
        )
        node = self.splits.setdefault(innovation, highest + 1)
        edges = [replace(e, enabled=False) if e == edge else e for e in g.edges]
        edges.extend(
            [
                Edge(self.link(edge.source, node), edge.source, node, 1.0),
                Edge(self.link(node, edge.target), node, edge.target, edge.weight),
            ]
        )
        return Graph(tuple(sorted((*g.nodes, node))), tuple(edges))

    def record(self) -> dict:
        return {
            "links": [(*key, v) for key, v in self.links.items()],
            "splits": list(self.splits.items()),
        }

    @classmethod
    def load(cls, data: dict) -> "Innovations":
        return cls({(a, b): v for a, b, v in data["links"]}, dict(data["splits"]))


def crossover(fitter: Graph, other: Graph, rng: Random) -> Graph:
    aligned = {e.innovation: e for e in other.edges}
    edges = []
    for a in fitter.edges:
        b = aligned.get(a.innovation)
        if b is None:
            edges.append(a)
            continue
        if (a.source, a.target) != (b.source, b.target):
            raise ValueError("Innovation mismatch")
        gene = rng.choice((a, b))
        edges.append(replace(gene, enabled=(a.enabled and b.enabled) or rng.random() >= 0.75))
    return replace(fitter, edges=tuple(edges))


def distance(a: Graph, b: Graph) -> float:
    left = {e.innovation: e.weight for e in a.edges}
    right = {e.innovation: e.weight for e in b.edges}
    shared = left.keys() & right.keys()
    cutoff = min(max(left, default=-1), max(right, default=-1))
    unmatched = left.keys() ^ right.keys()
    excess = sum(i > cutoff for i in unmatched)
    disjoint = len(unmatched) - excess
    n = max(len(left), len(right))
    delta = sum(abs(left[i] - right[i]) for i in sorted(shared)) / max(1, len(shared))
    return (excess + disjoint) / (n if n >= 20 else 1) + 0.4 * delta
