from dataclasses import dataclass, fields


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    """Immutable configuration parameters for initializing and running a simulation.

    Purpose:
        Defines the fixed environment boundaries, timing rate, starting entity
        counts, and random seed required to set up a reproducible simulation run.

    Settings:
        world_width (int): Horizontal width of the simulation units.
        world_height (int): Vertical height of the simulation units.
        tick_rate (int): Target number of simulation updates processed per second.
        initial_population (int): Starting number of agents or entities spawned at launch.
        initial_food (int): Starting quantity of food resources placed in the world.
        seed (int): Deterministic random number generator seed for repeatable outcomes.

    Immutability:
        Enforced via ``frozen=True`` so world rules and initial conditions cannot be
        altered mid-run, immutability supports reproducibility and safe
        read-only sharing across simulation subsystems. Combined with ``slots=True``,
        it also lowers memory overhead and prevents dynamic attribute creation.
    """

    world_width: int = 1280
    world_height: int = 720
    tick_rate: int = 60
    initial_population: int = 100
    initial_food: int = 200
    seed: int = 49

    def __post_init__(self) -> None:
        """Validate settings after initialization.

        Raises:
            TypeError: A field is a boolean or is not an integer.
            ValueError: A dimension or tick rate is below one, or a count or seed is negative.
        """
        positive_fields = ("world_width", "world_height", "tick_rate")
        non_negative_fields = ("initial_population", "initial_food", "seed")

        # 1. Runtime Type Validation (covers all fields, including seed)
        for field_info in fields(self):
            value = getattr(self, field_info.name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_info.name} must be an int, got {type(value).__name__}")

        # 2. Grouped Value Validation Loops
        for name in positive_fields:
            value = getattr(self, name)
            if value <= 0:
                raise ValueError(f"{name} must be positive, got {value}")

        for name in non_negative_fields:
            value = getattr(self, name)
            if value < 0:
                raise ValueError(f"{name} cannot be negative, got {value}")
