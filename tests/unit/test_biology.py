from dataclasses import FrozenInstanceError, asdict
from random import Random

import pytest

from neuroevolve.biology.creature import Creature
from neuroevolve.biology.genome import DEFAULT_RANGES, Genome, validate_ranges


def test_seeded_genome_and_fixed_traits():
    genome = Genome.sample(Random(2), {"vision": [60, 60]})
    assert genome == Genome.sample(Random(2), {"vision": (60, 60)})
    assert genome.vision == 60
    assert len(DEFAULT_RANGES) == 15
    assert asdict(genome).keys() == DEFAULT_RANGES.keys()
    with pytest.raises(FrozenInstanceError):
        genome.speed = 30


@pytest.mark.parametrize(
    "invalid",
    [
        {"other": [0, 1]},
        {"radius": [5]},
        {"speed": [48, 24]},
        {"vision": [0, 100]},
        {"speed": [28, float("nan")]},
        {"basal_rate": [True, 1.2]},
        {"radius": "34"},
    ],
)
def test_invalid_traits(invalid):
    with pytest.raises((TypeError, ValueError)):
        validate_ranges(invalid)


def test_invalid_genome():
    with pytest.raises(ValueError, match="max_health"):
        Genome(max_health=-1)


@pytest.mark.parametrize("biome,factor", [("grassland", 1), ("forest", 0.8), ("desert", 1.5)])
def test_reserves_and_intake(biome, factor):
    c = Creature(1, 5, 5, 0, Genome())
    c.update(0.5, 10, biome)
    assert c.age == 0.5
    assert c.energy == pytest.approx(99.2)
    assert c.hydration == pytest.approx(100 - 0.75 * factor)
    assert c.eat() == pytest.approx(0.8)
    assert c.drink() == pytest.approx(0.75 * factor)
    assert c.eat() == c.drink() == 0
    assert c.health == c.energy == c.hydration == 100


def test_damage_and_replenishment():
    c = Creature(1, 5, 5, 0, Genome())
    c.energy = c.hydration = 0
    c.update(1, 0, "forest")
    assert c.health == 86
    assert c.eat() == 35
    assert c.drink() == 45
    c.update(1, 0, "forest")
    assert c.health == 86
    c.update(30, 0, "desert")
    assert c.health == 0
    assert not c.alive


def test_lifespan():
    c = Creature(1, 5, 5, 0, Genome())
    c.age = c.genome.lifespan - 1
    assert c.alive
    c.update(1, 0, "forest")
    assert c.health > 0
    assert not c.alive
