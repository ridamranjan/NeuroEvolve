from math import hypot
from random import Random

import pytest

from neuroevolve.core.config import SimulationConfig
from neuroevolve.world.spatial import SpatialGrid
from neuroevolve.world.terrain import World, WorldObject


@pytest.fixture
def world():
    config = SimulationConfig(initial_obstacles=0, initial_water=0, initial_food=0, regen_seconds=1)
    return World(config, Random(7))


@pytest.mark.parametrize("size", [1, 16, 64])
def test_grid_matches_exhaustive_search(size):
    rng = Random(2)
    grid = SpatialGrid(size)
    objects = [
        WorldObject(rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(1, 10), "food")
        for _ in range(100)
    ]
    for obj in objects:
        grid.add(obj)
    for x, y, radius in [(-20, 10, 1), (0, 0, 50), (12, 64, 20), (80, -3, 2)]:
        expected = [o for o in objects if hypot(o.x - x, o.y - y) <= radius + o.radius]
        actual = grid.nearby(x, y, radius)
        assert len(actual) == len(expected)
        assert all(obj in actual for obj in expected)


def test_movement(world):
    world.add(WorldObject(60, 20, 10, "rock"))
    world.add(WorldObject(30, 20, 10, "rock"))
    assert world.move(10, 20, 100, 0, 2) == pytest.approx((18, 20))
    assert world.move(18, 20, -100, 0, 2) == (2, 20)
    assert world.move(10, 32, 100, 0, 2) == (110, 32)
    assert world.move(100, 100, 9999, 9999, 2) == (world.width - 2, world.height - 2)


def test_placement(world):
    world.add(WorldObject(20, 20, 10_000, "rock"))
    with pytest.raises(ValueError, match="rocks"):
        world.spawn(2)
    with pytest.raises(ValueError, match="too small"):
        world.spawn(world.width)


def test_consumption_and_regrowth(world):
    food = WorldObject(5, 5, 4, "food")
    water = WorldObject(15, 15, 10, "water")
    world.add(food)
    world.add(water)
    assert world.consume(water) and world.consume(water)
    assert world.consume(food)
    assert not world.consume(food)
    for _ in range(59):
        world.advance(1 / 60)
        assert not food.available
    world.advance(1 / 60)
    assert world.consume(food)


def test_biomes(world):
    assert [world.biome(world.width * i / 3) for i in range(3)] == ["forest", "grassland", "desert"]


def test_seeded_placement_respects_bounds_and_rock_clearance():
    config = SimulationConfig()
    world = World(config, Random(config.seed))
    assert world.objects == World(config, Random(config.seed)).objects
    rocks = [o for o in world.objects if o.kind == "rock"]
    assert len(rocks) == config.initial_obstacles
    assert sum(o.kind == "food" for o in world.objects) == config.initial_food
    assert sum(o.kind == "water" for o in world.objects) == config.initial_water
    for obj in world.objects:
        assert obj.radius <= obj.x <= world.width - obj.radius
        assert obj.radius <= obj.y <= world.height - obj.radius
        for rock in rocks:
            if obj is not rock:
                assert hypot(obj.x - rock.x, obj.y - rock.y) > obj.radius + rock.radius
