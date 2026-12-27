"""Versioned, immutable chromosome. W (row-major), optional b per layer, then traits."""

from dataclasses import dataclass, field, replace
from itertools import pairwise
from random import Random

import numpy as np

from neuroevolve.biology.genome import DEFAULT_RANGES
from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.neural import NeuralController
from neuroevolve.intelligence.sensors import Observation

VERSION = 1
PARAM_LIMIT = 5.0


@dataclass(frozen=True, slots=True)
class Layout:
    hidden: tuple[int, ...]
    activation: str
    bias: bool
    traits: tuple[str, ...]
    bounds: tuple[tuple[float, float], ...]
    version: int = VERSION
    size: int = field(init=False)

    def __post_init__(self) -> None:
        count = sum((n + self.bias) * m for n, m in pairwise(self.widths))
        object.__setattr__(self, "size", count + len(self.traits))

    @classmethod
    def from_config(cls, c: SimulationConfig) -> "Layout":
        net = c.controller
        names = c.evolution.traits
        return cls(
            net.hidden,
            net.activation,
            net.bias,
            names,
            tuple(c.traits.get(t, DEFAULT_RANGES[t]) for t in names),
        )

    @property
    def widths(self) -> tuple[int, ...]:
        return (len(Observation._fields), *self.hidden, len(Action._fields))

    def limits(self, index: int) -> tuple[float, float]:
        offset = index - (self.size - len(self.traits))
        return self.bounds[offset] if offset >= 0 else (-PARAM_LIMIT, PARAM_LIMIT)


@dataclass(frozen=True, slots=True)
class Chromosome:
    layout: Layout
    genes: tuple[float, ...]

    def __post_init__(self) -> None:
        if self.layout.version != VERSION or len(self.genes) != self.layout.size:
            raise ValueError("Unsupported genome version or length")
        for i, x in enumerate(self.genes):
            lo, hi = self.layout.limits(i)
            if type(x) not in (float, int) or not lo <= x <= hi:
                raise ValueError(f"Invalid gene at {i}")

    @classmethod
    def encode(
        cls, layout: Layout, net: NeuralController, traits: dict[str, float]
    ) -> "Chromosome":
        if (
            net.activation != layout.activation
            or len(net.layers) != len(layout.widths) - 1
            or set(traits) != set(layout.traits)
        ):
            raise ValueError("Incompatible network or traits")
        genes = []
        for (w, b), (n, m) in zip(net.layers, pairwise(layout.widths), strict=True):
            if w.shape != (m, n) or (not layout.bias and b.any()):
                raise ValueError("Incompatible network layout")
            genes.extend(w.ravel().tolist())
            if layout.bias:
                genes.extend(b.tolist())
        genes.extend(traits[name] for name in layout.traits)
        return cls(layout, tuple(genes))

    def decode(self) -> tuple[NeuralController, dict[str, float]]:
        lyt = self.layout
        params = np.asarray(self.genes)
        layers = []
        pos = 0
        for n, m in pairwise(lyt.widths):
            w = params[pos : pos + n * m].reshape(m, n)
            pos += n * m
            b = params[pos : pos + m] if lyt.bias else np.zeros(m)
            pos += m * lyt.bias
            layers.append((w, b))
        config = ControllerConfig(
            mode="neural", hidden=lyt.hidden, bias=lyt.bias, activation=lyt.activation
        )
        return NeuralController(
            config, tuple(layers), inputs=lyt.widths[0], outputs=lyt.widths[-1]
        ), dict(zip(lyt.traits, self.genes[pos:], strict=True))

    @classmethod
    def sample(
        cls, config: SimulationConfig, rng: Random, layout_type: type[Layout] = Layout
    ) -> "Chromosome":
        layout = layout_type.from_config(config)
        net = NeuralController(
            replace(config.controller, weight_seed=rng.getrandbits(64)),
            inputs=layout.widths[0],
            outputs=layout.widths[-1],
        )
        traits = {
            t: rng.uniform(*bounds) for t, bounds in zip(layout.traits, layout.bounds, strict=True)
        }
        return cls.encode(layout, net, traits)
