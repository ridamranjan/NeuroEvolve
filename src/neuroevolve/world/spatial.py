"""Static circles indexed by center. Each item belongs to exactly one cell."""

from dataclasses import dataclass
from math import floor, hypot
from typing import Literal


@dataclass(slots=True)
class WorldObject:
    x: float
    y: float
    radius: float
    kind: Literal["rock", "water", "food"]
    available: bool = True
    id: int = -1


class SpatialGrid:
    def __init__(self, cell_size: int):
        if cell_size <= 0:
            raise ValueError("cell_size must be positive")
        self.size = cell_size
        self.cells: dict[tuple[int, int], list[WorldObject]] = {}
        self.max_radius = 0.0

    def add(self, obj: WorldObject) -> None:
        key = floor(obj.x / self.size), floor(obj.y / self.size)
        self.cells.setdefault(key, []).append(obj)
        self.max_radius = max(self.max_radius, obj.radius)

    def nearby(self, x: float, y: float, radius: float) -> list[WorldObject]:
        """Find all circles touching the query disk in stable grid order."""
        reach = radius + self.max_radius
        left, right = floor((x - reach) / self.size), floor((x + reach) / self.size)
        top, bottom = floor((y - reach) / self.size), floor((y + reach) / self.size)
        hits = []
        if (right - left + 1) * (bottom - top + 1) > len(self.cells):
            # Avoid visiting millions of empty cells for sparse maps or very large queries.
            keys = (
                key
                for key in sorted(self.cells)
                if left <= key[0] <= right and top <= key[1] <= bottom
            )
        else:
            keys = ((i, j) for i in range(left, right + 1) for j in range(top, bottom + 1))
        for key in keys:
            for obj in self.cells.get(key, ()):
                if (obj.x - x) ** 2 + (obj.y - y) ** 2 <= (radius + obj.radius) ** 2:
                    hits.append(obj)
        return hits

    def centers(self, x: float, y: float, radius: float) -> list[tuple[float, int]]:
        """Center-distance queries for the bounded habitat, ignoring body radii."""
        hits = []
        for i in range(floor((x - radius) / self.size), floor((x + radius) / self.size) + 1):
            for j in range(floor((y - radius) / self.size), floor((y + radius) / self.size) + 1):
                for obj in self.cells.get((i, j), ()):
                    distance = hypot(obj.x - x, obj.y - y)
                    if distance <= radius:
                        hits.append((distance, obj.id))
        return hits
