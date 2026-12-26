"""One untrained feedforward network shared by a population."""

import itertools
from random import Random

import numpy as np

from neuroevolve.core.config import ControllerConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.sensors import Observation

type Layer = tuple[np.ndarray, np.ndarray]


class NeuralController:
    def __init__(self, config: ControllerConfig, layers: tuple[Layer, ...] | None = None):
        widths = (len(Observation._fields), *config.hidden, len(Action._fields))
        rng = np.random.default_rng(config.weight_seed)
        self.activation = config.activation
        if layers is not None and len(layers) != len(widths) - 1:
            raise ValueError("Wrong layer count")
        params = []
        for i, (n, m) in enumerate(itertools.pairwise(widths)):
            if layers is None:
                w = rng.normal(0, n**-0.5, (m, n))
                b = rng.normal(0, 0.1, m) if config.bias else np.zeros(m)
            else:
                w, b = (np.array(a, dtype=float, copy=True) for a in layers[i])
            if w.shape != (m, n) or b.shape != (m,) or (not config.bias and b.any()):
                raise ValueError("Invalid layer shape or bias")
            if not np.isfinite(w).all() or not np.isfinite(b).all():
                raise ValueError("Non-finite parameters")
            w.flags.writeable = b.flags.writeable = False
            params.append((w, b))
        self.layers = tuple(params)

    def forward(self, inputs: Observation | np.ndarray) -> np.ndarray:
        x = np.asarray(inputs, dtype=float)
        if x.shape != (len(Observation._fields),) or not np.isfinite(x).all():
            raise ValueError("Invalid observation")
        with np.errstate(over="raise", invalid="raise"):
            try:
                for w, b in self.layers[:-1]:
                    x = w @ x + b
                    x = np.tanh(x) if self.activation == "tanh" else np.maximum(0, x)
                w, b = self.layers[-1]
                logits = w @ x + b
            except FloatingPointError as exc:
                raise ValueError("Non-finite network calculation") from exc
        if not np.isfinite(logits).all():
            raise ValueError("Non-finite network output")
        return np.tanh(logits)

    def decide(self, view: Observation, rng: Random) -> Action:
        turn, move, eat, drink, rest = self.forward(view)
        return Action(
            float(turn),
            max(0.0, float(move)),
            bool(eat > 0),
            bool(drink > 0),
            max(0.0, float(rest)),
        )
