"""Creature state in world units, radians, simulated seconds and reserve points."""

from dataclasses import dataclass, field

from .genome import Genome

THIRST_FACTORS = {
    "forest": 0.8,
    "grassland": 1.0,
    "desert": 1.5,
    "wetland": 0.7,
    "tundra": 0.9,
    "mountain": 1.2,
}


@dataclass(slots=True)
class Creature:
    id: int
    x: float
    y: float
    heading: float
    genome: Genome
    energy: float = field(init=False)
    hydration: float = field(init=False)
    health: float = field(init=False)
    age: float = field(init=False, default=0.0)

    def __post_init__(self) -> None:
        self.energy = self.genome.max_energy
        self.hydration = self.genome.max_hydration
        self.health = self.genome.max_health

    @property
    def alive(self) -> bool:
        return self.health > 0 and self.age < self.genome.lifespan

    def eat(self) -> float:
        before = self.energy
        self.energy = min(self.genome.max_energy, before + self.genome.food_gain)
        return self.energy - before

    def drink(self) -> float:
        before = self.hydration
        self.hydration = min(self.genome.max_hydration, before + self.genome.water_gain)
        return self.hydration - before

    def update(self, dt: float, distance: float, biome: str, vision_cost: float = 0.0) -> None:
        """Charge actual travel and elapsed time, then apply damage for empty reserves."""
        g = self.genome
        self.age += dt
        self.energy = max(
            0.0,
            self.energy - (g.basal_rate + vision_cost * g.vision) * dt - distance * g.movement_cost,
        )
        self.hydration = max(0.0, self.hydration - g.thirst_rate * dt * THIRST_FACTORS[biome])
        damage = 0.0
        if self.energy == 0:
            damage += g.starvation_damage
        if self.hydration == 0:
            damage += g.dehydration_damage
        self.health = max(0.0, self.health - damage * dt)
