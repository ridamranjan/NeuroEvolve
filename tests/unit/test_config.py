import tomllib
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from neuroevolve.core.config import SimulationConfig


def test_default_initialization():
    """Verify that default values are set accurately."""
    config = SimulationConfig()
    assert config.world_width == 1280
    assert config.world_height == 720
    assert config.tick_rate == 60
    assert config.initial_population == 100
    assert config.initial_food == 200
    assert config.seed == 49


def test_custom_initialization():
    """Verify valid custom arguments and zero-value edge cases."""
    config = SimulationConfig(
        world_width=800,
        world_height=600,
        tick_rate=30,
        initial_population=0,
        initial_food=0,
        seed=0,
    )
    assert config.world_width == 800
    assert config.world_height == 600
    assert config.tick_rate == 30
    assert config.initial_population == 0
    assert config.initial_food == 0
    assert config.seed == 0


def test_immutability():
    """Verify frozen=True prevents attribute reassignment."""
    config = SimulationConfig()
    with pytest.raises(FrozenInstanceError):
        config.world_width = 1920


POSITIVE_FIELDS = ("world_width", "world_height", "tick_rate")
NON_NEGATIVE_FIELDS = ("initial_population", "initial_food", "seed")
ALL_FIELDS = POSITIVE_FIELDS + NON_NEGATIVE_FIELDS


@pytest.mark.parametrize("field", ALL_FIELDS)
@pytest.mark.parametrize("invalid_value", [60.0, "1280", True, False, None, []])
def test_invalid_types_raise_type_error(field, invalid_value):
    with pytest.raises(TypeError, match=field):
        SimulationConfig(**{field: invalid_value})


@pytest.mark.parametrize("field", ALL_FIELDS)
def test_negative_values_are_rejected(field):
    with pytest.raises(ValueError, match=field):
        SimulationConfig(**{field: -1})


@pytest.mark.parametrize("field", POSITIVE_FIELDS)
def test_zero_is_rejected_for_positive_fields(field):
    with pytest.raises(ValueError, match=field):
        SimulationConfig(**{field: 0})


@pytest.mark.parametrize("field", NON_NEGATIVE_FIELDS)
def test_zero_is_allowed_for_non_negative_fields(field):
    config = SimulationConfig(**{field: 0})
    assert getattr(config, field) == 0


@pytest.mark.parametrize("field", ALL_FIELDS)
def test_one_is_valid_for_every_field(field):
    config = SimulationConfig(**{field: 1})
    assert getattr(config, field) == 1


def test_default_toml_matches_constructor():
    path = Path(__file__).resolve().parents[2] / "configs" / "default.toml"
    assert SimulationConfig.from_toml(path) == SimulationConfig()


def test_partial_toml_uses_defaults(tmp_path):
    path = tmp_path / "partial.toml"
    path.write_text("[simulation]\nseed = 0\ntick_rate = 30", encoding="utf-8")
    assert SimulationConfig.from_toml(str(path)) == SimulationConfig(seed=0, tick_rate=30)


@pytest.mark.parametrize(
    "content, error, message",
    [
        ("[world]", ValueError, "simulation"),
        ("simulation = 1", TypeError, "simulation"),
        ("[simulation]\n[other]", ValueError, "other"),
        ("[simulation]\ninitial_populaton = 50", ValueError, "initial_populaton"),
        ("[simulation]\nseed = true", TypeError, "seed"),
        ("[simulation]\ninitial_population = -1", ValueError, "initial_population"),
        ("[simulation", tomllib.TOMLDecodeError, None),
    ],
)
def test_invalid_toml(tmp_path, content, error, message):
    path = tmp_path / "invalid.toml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(error, match=message):
        SimulationConfig.from_toml(path)


def test_missing_toml_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        SimulationConfig.from_toml(tmp_path / "missing.toml")
