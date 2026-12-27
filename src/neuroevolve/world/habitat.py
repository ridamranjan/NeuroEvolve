"""Seeded contiguous patches and clearance-aware grid traversal."""

from dataclasses import replace
from math import ceil, floor, hypot
from random import Random

from neuroevolve.core.config import SimulationConfig
from neuroevolve.simulation.scenarios import BIOMES, ROLES, Ecology
from neuroevolve.world.spatial import WorldObject
from neuroevolve.world.terrain import World

type Cell = tuple[int, int]


class Habitat(World):
    def __init__(self, c: SimulationConfig, eco: Ecology, rng: Random):
        super().__init__(replace(c, initial_water=0, initial_food=0, initial_obstacles=0), rng)
        self.cols, self.rows = c.world_width // 32, c.world_height // 32
        if self.cols < 8 or self.rows < 6:
            raise ValueError("Ecosystem needs at least 256 x 192 units")
        self.dx = self.width / self.cols
        self.dy = self.height / self.rows
        # Every consecutive segment of this serpentine path is connected.
        path = [
            (x if y % 2 == 0 else self.cols - 1 - x, y)
            for y in range(self.rows)
            for x in range(self.cols)
        ]
        order = list(zip(BIOMES, eco.coverage, strict=True))
        rng.shuffle(order)
        self.tiles = {}
        end = 0
        for name, weight in order:
            start = end
            end += weight
            for cell in path[round(len(path) * start / 100) : round(len(path) * end / 100)]:
                self.tiles[cell] = name
        self.closed: set[Cell] = set()
        self.barriers = {}
        river = self.cols // 2
        bridge = rng.randrange(1, self.rows - 1)
        for y in range(self.rows):
            if eco.isolation or y != bridge:
                self.barriers[river, y] = "river"
        for y in range(self.rows // 3):
            self.barriers[river - 2, y] = "cliff"
        for cell in self.barriers:
            self.add(WorldObject(*self.center(cell), min(self.dx, self.dy) / 2, "rock"))
        free = [cell for cell in path if cell not in self.barriers]
        if c.initial_obstacles >= len(free):
            raise ValueError("Too many obstacles for habitat")
        for cell in rng.sample(free, c.initial_obstacles):
            self.barriers[cell] = "rock"
            self.add(WorldObject(*self.center(cell), 14, "rock"))
        self.components = {}
        for role, allowed in zip(
            ROLES, (eco.herbivore_habitats, eco.carnivore_habitats), strict=True
        ):
            labels = {}
            for cell in path:
                if cell in labels or cell in self.barriers or self.tiles[cell] not in allowed:
                    continue
                todo = [cell]
                labels[cell] = cell
                while todo:
                    x, y = todo.pop()
                    for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if (
                            n not in labels
                            and n not in self.barriers
                            and self.tiles.get(n) in allowed
                        ):
                            labels[n] = cell
                            todo.append(n)
            self.components[role] = labels
        herb, carn = (self.components[r] for r in ROLES)
        beds = [cell for cell in herb if self.tiles[cell] != "mountain"]
        if not beds or not c.initial_food or not c.initial_water:
            raise ValueError("Reachable vegetation and water required")
        # Prioritize the largest common regions for the first resource placements.
        shared = [cell for cell in beds if cell in carn] if eco.predators else []
        if eco.predators and not shared:
            raise ValueError("No shared habitat for hunting")
        pool = shared or beds
        anchors = {}
        for cell in pool:
            anchors.setdefault((herb[cell], carn.get(cell)), []).append(cell)
        starts = [rng.choice(group) for group in sorted(anchors.values(), key=len, reverse=True)]
        water = set()
        plants = set()
        for kind, count, choices, occupied in (
            ("water", c.initial_water, list(herb), water),
            ("food", c.initial_food, beds, plants),
        ):
            for i in range(count):
                cell = starts[i] if i < len(starts) else rng.choice(choices)
                occupied.add(cell)
                x, y = self.center(cell)
                self.add(
                    WorldObject(
                        x + rng.uniform(-6, 6),
                        y + rng.uniform(-6, 6),
                        5 if kind == "food" else 9,
                        kind,
                    )
                )
        self.spawns = {}
        for role, labels in self.components.items():
            wet = {labels[p] for p in water if p in labels}
            fed = {labels[p] for p in plants if p in labels}
            self.spawns[role] = [p for p in labels if labels[p] in wet & fed]
        if not self.spawns["herbivore"]:
            raise ValueError("No reachable spawn")

    def center(self, cell: Cell) -> tuple[float, float]:
        x, y = cell
        return (x + 0.5) * self.dx, (y + 0.5) * self.dy

    def cell(self, x: float, y: float) -> Cell:
        return floor(x / self.dx), floor(y / self.dy)

    def clear(self, role: str, x: float, y: float, r: float) -> bool:
        if x - r < 0 or y - r < 0 or x + r > self.width or y + r > self.height:
            return False
        return all(
            self.cell(x + i, y + j) in self.components[role] for i in (-r, r) for j in (-r, r)
        )

    def travel(
        self, role: str, x: float, y: float, dx: float, dy: float, r: float
    ) -> tuple[float, float]:
        steps = max(1, ceil(hypot(dx, dy) / r))
        for _ in range(steps):
            nx, ny = x + dx / steps, y + dy / steps
            origin = self.cell(x, y)

            def permitted(px: float, py: float, origin: Cell = origin) -> bool:
                cell = self.cell(px, py)
                return (cell not in self.closed or cell == origin) and self.clear(role, px, py, r)

            if permitted(nx, ny):
                x, y = nx, ny
            elif permitted(nx, y):
                x = nx
            elif permitted(x, ny):
                y = ny
            else:
                break
        return x, y
