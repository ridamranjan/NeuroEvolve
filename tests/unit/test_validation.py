from pathlib import Path

import pytest

from neuroevolve.evolution.fitness import score
from neuroevolve.research.manifest import expand
from neuroevolve.research.validation import decode, validate_outcome


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("efficiency", 1.01),
        ("survival_seconds", 9999),
        ("survival_seconds", 0.01),
        ("food", -1),
        ("fitness", 999),
        ("distance", float("nan")),
        ("offered", float("inf")),
        ("seed", True),
    ],
)
def test_bad_score(field: str, value: float) -> None:
    m = expand(Path("experiments/phase5-fixed.toml"))[0]
    eff, fitness = score(m.config.evolution, 10, 1, 2)
    row = {
        "seed": 11,
        "survival_seconds": 1.0,
        "intake": 1,
        "offered": 2,
        "efficiency": eff,
        "fitness": fitness,
        "distance": 1,
        "food": 1,
        "water": 0,
    }
    validate_outcome(m, row, 11)
    with pytest.raises(ValueError):
        validate_outcome(m, {**row, field: value}, 11)


def test_duplicate() -> None:
    with pytest.raises(ValueError, match="Duplicate"):
        decode('{"seed":1,"seed":2}')
