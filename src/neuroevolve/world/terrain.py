"""Bounded terrain, placement, resource lifetimes and swept obstacle tests."""

from collections import deque
from math import hypot, sqrt
from random import Random

from neuroevolve.core.config import SimulationConfig
from neuroevolve.world.spatial import SpatialGrid, WorldObject


class World:
    def __init__(self, config: SimulationConfig, rng: Random):
        self.width = config.world_width
        self.height = config.world_height
        self.rng = rng
        self.grid = SpatialGrid(config.cell_size)
        self.objects: list[WorldObject] = []
        self.regen_seconds = config.regen_seconds
        self.time = 0.0
        self._regrowing: deque[tuple[float, WorldObject]] = deque()
        for kind, radius, count in (
            ("rock", 14, config.initial_obstacles),
            ("water", 10, config.initial_water),
            ("food", 4, config.initial_food),
        ):
            for _ in range(count):
                x, y = self.spawn(radius)
                self.add(WorldObject(x, y, radius, kind))

    def add(self, obj: WorldObject) -> None:
        obj.id = len(self.objects)
        self.objects.append(obj)
        self.grid.add(obj)

    def biome(self, x: float) -> str:
        return ("forest", "grassland", "desert")[min(2, max(0, int(3 * x / self.width)))]

    def nearby(self, x: float, y: float, radius: float) -> list[WorldObject]:
        return self.grid.nearby(x, y, radius)

    def spawn(self, radius: float) -> tuple[float, float]:
        if 2 * radius > min(self.width, self.height):
            raise ValueError(f"World too small for radius {radius}")
        for _ in range(256):
            x = self.rng.uniform(radius, self.width - radius)
            y = self.rng.uniform(radius, self.height - radius)
            if not any(obj.kind == "rock" for obj in self.nearby(x, y, radius)):
                return x, y
        raise ValueError("Cannot place object clear of rocks. Reduce obstacles or enlarge world.")

    def move(self, x: float, y: float, dx: float, dy: float, radius: float) -> tuple[float, float]:
        """Slide once along a rock, sweeping the tangent against other obstacles too."""
        return self._sweep(x, y, dx, dy, radius, slide=True)

    def _sweep(
        self, x: float, y: float, dx: float, dy: float, radius: float, *, slide: bool
    ) -> tuple[float, float]:
        dx = min(self.width - radius, max(radius, x + dx)) - x
        dy = min(self.height - radius, max(radius, y + dy)) - y
        length = hypot(dx, dy)
        if length == 0:
            return x, y
        hit = None
        limit = length
        ux, uy = dx / length, dy / length
        for rock in self.nearby(x + dx / 2, y + dy / 2, radius + length / 2):
            if rock.kind != "rock":
                continue
            rx, ry = rock.x - x, rock.y - y
            along = rx * ux + ry * uy
            across = rx * uy - ry * ux
            gap = (rock.radius + radius) ** 2 - across**2
            if along > 0 and gap > 0:
                contact = max(0.0, along - sqrt(gap) - 1e-9)
                if contact < limit:
                    limit = contact
                    hit = rock
        if limit == length:
            return x + dx, y + dy
        x, y = x + ux * limit, y + uy * limit
        if not slide or hit is None:
            return x, y
        # Discard the inward component. A head-on impact has no tangential motion.
        nx, ny = x - hit.x, y - hit.y
        norm = hypot(nx, ny)
        if norm == 0:
            return x, y
        tx, ty = -ny / norm, nx / norm
        remaining = (length - limit) * (ux * tx + uy * ty)
        return self._sweep(x, y, remaining * tx, remaining * ty, radius, slide=False)

    def consume(self, obj: WorldObject) -> bool:
        """Grant one serving. Water is unlimited and each food patch holds one serving."""
        if not obj.available or obj.kind == "rock":
            return False
        if obj.kind == "food":
            obj.available = False
            self._regrowing.append((self.time + self.regen_seconds, obj))
        return True

    def advance(self, dt: float) -> None:
        self.time += dt
        while self._regrowing and self._regrowing[0][0] <= self.time + 1e-9:
            _, obj = self._regrowing.popleft()
            obj.available = True
