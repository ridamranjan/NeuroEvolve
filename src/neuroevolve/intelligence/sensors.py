"""Stable input order. Distances use target centers, bearings are fractions of pi."""

from collections.abc import Iterable
from math import atan2, pi, sqrt, tau
from typing import NamedTuple

from neuroevolve.biology.creature import Creature
from neuroevolve.world.spatial import WorldObject
from neuroevolve.world.terrain import World


class Observation(NamedTuple):
    energy: float
    hydration: float
    health: float
    blocked: bool
    food_seen: bool
    food_distance: float
    food_angle: float
    water_seen: bool
    water_distance: float
    water_angle: float
    rock_seen: bool
    rock_distance: float
    rock_angle: float


def observe(world: World, c: Creature, blocked: bool) -> Observation:
    return sense(c, blocked, world.nearby(c.x, c.y, c.genome.vision))


def sense(
    c: Creature, blocked: bool, objects: Iterable[WorldObject], reach: float | None = None
) -> Observation:
    g = c.genome
    reach = g.vision if reach is None else reach
    nearest: dict[str, tuple[float, int, float, float]] = {}
    for obj in objects:
        dx, dy = obj.x - c.x, obj.y - c.y
        d2 = dx * dx + dy * dy
        if not obj.available or d2 > reach * reach:
            continue
        candidate = (d2, obj.id, dx, dy)
        if obj.kind not in nearest or candidate < nearest[obj.kind]:
            nearest[obj.kind] = candidate

    def target(kind: str) -> tuple[bool, float, float]:
        if kind not in nearest:
            return False, 0.0, 0.0
        d2, _, dx, dy = nearest[kind]
        angle = (atan2(dy, dx) - c.heading + pi) % tau - pi if d2 else 0.0
        return True, sqrt(d2) / g.vision, angle / pi

    return Observation(
        c.energy / g.max_energy,
        c.hydration / g.max_hydration,
        c.health / g.max_health,
        blocked,
        *target("food"),
        *target("water"),
        *target("rock"),
    )
