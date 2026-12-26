from random import Random

import numpy as np
import pytest

from neuroevolve.core.config import ControllerConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.intelligence.controllers import RandomController, RuleController
from neuroevolve.intelligence.neural import NeuralController
from neuroevolve.intelligence.sensors import Observation

VIEW = Observation(0.5, 1.0, 1.0, False, True, 0.2, -0.25, False, 0.0, 0.0, False, 0.0, 0.0)


def test_policy_limits_and_responses():
    assert Action(-2, 5).bounded() == Action(-1, 1)
    with pytest.raises(ValueError):
        Action(float("nan")).bounded()
    assert RuleController().decide(VIEW, Random(0)) == Action(-1, 0, True)
    assert RandomController().decide(VIEW, Random(1)) == RandomController().decide(VIEW, Random(1))


def test_forward_pass():
    first = np.zeros((1, 13))
    first[0, 0] = 2
    weights = np.array([[1.0], [-1.0], [0.0], [0.0], [0.0]])
    net = NeuralController(
        ControllerConfig(hidden=(1,), activation="relu"),
        ((first, np.array([-0.25])), (weights, np.array([0.0, 0.0, 1.0, -1.0, 0.0]))),
    )
    first[:] = 0
    np.testing.assert_allclose(net.forward(VIEW), np.tanh([0.75, -0.75, 1.0, -1.0, 0.0]))
    assert net.decide(VIEW, Random()).eat
    assert not net.decide(VIEW, Random()).rest
    assert not net.layers[0][0].flags.writeable


@pytest.mark.parametrize("inputs", [np.zeros(12), np.zeros((13, 1)), np.full(13, np.inf)])
def test_reject_inputs(inputs):
    with pytest.raises(ValueError):
        NeuralController(ControllerConfig()).forward(inputs)


@pytest.mark.parametrize("w", [np.zeros((4, 13)), np.full((5, 13), np.nan)])
def test_reject_layers(w):
    with pytest.raises(ValueError):
        NeuralController(ControllerConfig(hidden=()), ((w, np.zeros(5)),))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"hidden": [True]},
        {"hidden": [0]},
        {"activation": "oops"},
        {"weight_seed": -1},
        {"mode": "unknown"},
        {"bias": 1},
    ],
)
def test_invalid_config(kwargs):
    with pytest.raises((ValueError, TypeError)):
        ControllerConfig(**kwargs)
