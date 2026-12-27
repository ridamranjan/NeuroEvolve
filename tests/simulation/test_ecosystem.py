from dataclasses import replace
from pathlib import Path

import pytest

from neuroevolve.biology.reproduction import Adaptations
from neuroevolve.core.config import SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.intelligence.actions import Action
from neuroevolve.simulation.ecosystem import Ecosystem
from neuroevolve.simulation.scenarios import BIOMES, Ecology, load


class Eat:
    def decide(self, view, rng):
        return Action(eat=True)


class Idle:
    def decide(self, view, rng):
        return Action()


def small(n=2, predators=0, policy=None, **settings):
    config = SimulationConfig(
        world_width=320,
        world_height=256,
        initial_population=n,
        initial_food=1,
        initial_water=1,
        initial_obstacles=0,
        tick_rate=10,
        regen_seconds=1,
        evolution=EvolutionConfig(mutation=0),
    )
    return Ecosystem(config, Ecology(predators=predators, **settings), policy or Idle())


@pytest.mark.parametrize("name", ["isolated", "shared", "mixed"])
def test_presets(name):
    config, eco = load(Path(f"configs/phase6-{name}.toml"))
    e = Ecosystem(config, eco)
    assert set(e.world.tiles.values()) == set(BIOMES)
    for c in e.creatures:
        labels = e.world.components[c.role]
        region = labels[e.world.cell(c.x, c.y)]
        assert e.world.clear(c.role, c.x, c.y, c.genome.radius)
        assert any(
            o.kind == "water" and labels.get(e.world.cell(o.x, o.y)) == region
            for o in e.world.objects
        )
        if c.role == "herbivore":
            assert any(
                o.kind == "food" and labels.get(e.world.cell(o.x, o.y)) == region
                for o in e.world.objects
            )
        else:
            assert any(
                a.role == "herbivore" and labels.get(e.world.cell(a.x, a.y)) == region
                for a in e.creatures
            )
    for _ in range(12):
        e.step()
    state = e.report()
    state.pop("ticks_per_second")
    tiles = e.world.tiles
    e.reset()
    assert e.world.tiles == tiles
    for _ in range(12):
        e.step()
    actual = e.report()
    actual.pop("ticks_per_second")
    assert state == actual


def test_terrain_and_isolation():
    e = small(isolation=True)
    world = e.world
    for cell in world.barriers:
        assert not world.clear("herbivore", *world.center(cell), 4)
    y = world.height - 16
    x, _ = world.travel("herbivore", 16, y, 500, 0, 5)
    assert x + 5 <= world.width / 2
    a, b = e.creatures
    a.x, a.y = 16, y
    b.x, b.y = world.width - 16, y
    assert (
        world.components[a.role][world.cell(a.x, a.y)]
        != world.components[b.role][world.cell(b.x, b.y)]
    )
    assert world.travel(a.role, 16, y, -500, 0, 4)[0] >= 4


def test_competition_and_regrowth():
    e = small(policy=Eat(), plant_energy=5)
    plant = next(o for o in e.world.objects if o.kind == "food")
    for c in e.creatures:
        c.x, c.y, c.energy = plant.x, plant.y, 1
    e.step()
    assert e.decisions[0].executed.eat and not e.decisions[1].executed.eat
    assert not plant.available and e.log.flows["vegetation"] == 5
    e.controller = Idle()
    for _ in range(10):
        e.step()
    assert plant.available and e.log.flows["regenerated"] == 5


def test_hunt_and_diet():
    e = small(3, 2, Eat())
    prey, hunter, other = e.creatures
    plant = next(o for o in e.world.objects if o.kind == "food")
    hunter.x, hunter.y, hunter.energy = plant.x, plant.y, 1
    prey.x, prey.y = 16, 16
    if abs(plant.x - 16) < 24:
        prey.x = 280
    e.index()
    assert not e.feed(hunter)
    for c in e.creatures:
        c.x, c.y, c.energy = prey.x, prey.y, 1
    prey.health = 0.01
    e.step()
    assert e.log.deaths["hunted"] == 1 and e.log.encounters == 1
    assert e.log.flows["meat"] == 1 and not e.carcasses
    assert not e.decisions[other.id].executed.eat


def test_birth_and_death_same_step():
    e = small(3, decay=1000)
    a, b, old = e.creatures
    a.x, a.y = b.x, b.y = e.world.center((1, 1))
    a.age = b.age = 11
    old.age = old.genome.lifespan - 0.01
    a.traits = replace(a.traits, fertility=1)
    b.traits = replace(b.traits, fertility=0)
    e.step()
    child = e.creatures[-1]
    assert child.id == 3 and child.born == 1 and child.parents == (0, 1)
    assert child.energy == pytest.approx(1.6 * e.eco.parent_cost)
    assert a.energy < a.genome.max_energy - e.eco.parent_cost and a.ready < b.ready
    assert all(
        x in (l, r)
        for x, l, r in zip(
            child.chromosome.genes, a.chromosome.genes, b.chromosome.genes, strict=True
        )
    )
    assert e.log.births == 1 and e.log.deaths == {"age": 1} and old.id in e.carcasses
    assert abs(e.report()["energy_residual"]) < 1e-8
    for _ in range(2):
        e.step()
    assert e.log.births == 1 and not e.carcasses and e.log.flows["decay"] > 0
    assert abs(e.report()["energy_residual"]) < 1e-8


def test_limits_and_extinction():
    e = small(limit=2)
    a, b = e.creatures
    a.x, a.y = b.x, b.y = e.world.center((1, 1))
    e.step()
    assert e.log.limited == 0
    a.age = b.age = 11
    b.energy = 1
    e.step()
    assert e.log.limited == 0
    b.energy = 80
    e.step()
    assert e.log.limited == 1 and not e.log.births
    for c in e.creatures:
        c.energy = 0
        c.health = 0.01
    e.step()
    e.step()
    assert not e.creatures and e.log.deaths["starvation"] == 2
    assert e.report()["history"][-1]["lineages"] == 0


def test_trait_costs_and_effects():
    low = Adaptations(0, 0, 0, 0, 0, 0)
    high = Adaptations(1, 1, 1, 1, 1, 1)
    assert high.maintenance("forest") > low.maintenance("forest")
    assert high.maintenance("tundra") < low.maintenance("tundra")
    assert low.drag("wetland") > high.drag("wetland")
    e = small(2, 1)
    prey, hunter = e.creatures
    prey.x, prey.y = hunter.x, hunter.y = e.world.center((1, 1))
    e.index()
    damage = []
    for defense, attack in ((low, low), (high, low), (low, high)):
        prey.traits, hunter.traits = defense, attack
        hunter.energy = 1
        before = prey.health
        e.feed(hunter)
        damage.append(before - prey.health)
        e.absorb(hunter, 5, "meat")
        assert hunter.energy == (6 if attack == high else 4)
    assert damage[1] < damage[0] < damage[2]


def test_incompatible_habitats_and_ranges():
    with pytest.raises(ValueError):
        small(2, 1, herbivore_habitats=("forest",), carnivore_habitats=("desert",))
    with pytest.raises(ValueError):
        small(2, 2)
    with pytest.raises(ValueError):
        small(coverage=(10, 10))
    with pytest.raises(ValueError):
        small(maturity=-1)
    with pytest.raises(ValueError):
        Adaptations(0, 0, 0, 0, 0, 2)


def test_zero_network_does_not_hunt_forage_or_steer():
    config, eco = load(Path("configs/phase6-mixed.toml"))
    engine = Ecosystem(replace(config, initial_population=2), replace(eco, predators=1))
    plant = next(o for o in engine.world.objects if o.kind == "food")
    positions = []
    for c in engine.creatures:
        c.x, c.y = plant.x, plant.y
        c.energy = c.hydration = 1
        positions.append((c.x, c.y, c.heading))
        zero = replace(
            c.chromosome, genes=(0.0,) * (len(c.chromosome.genes) - 3) + c.chromosome.genes[-3:]
        )
        c.brain, _ = zero.decode()
    engine.step()
    assert [(c.x, c.y, c.heading) for c in engine.creatures] == positions
    assert all(d.requested == Action() for d in engine.decisions.values())
    assert not engine.log.encounters and plant.available
    assert all(c.energy < 1 and c.hydration < 1 for c in engine.creatures)


def test_restricted_cells_block_traversal():
    e = small(herbivore_habitats=("grassland",))
    for cell, name in e.world.tiles.items():
        if name != "grassland":
            assert not e.world.clear("herbivore", *e.world.center(cell), 3)
