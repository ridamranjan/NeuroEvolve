from collections import Counter
from dataclasses import asdict, dataclass, field

from neuroevolve.biology.reproduction import Animal
from neuroevolve.world.habitat import Habitat


@dataclass
class Ledger:
    flows: Counter = field(default_factory=Counter)
    deaths: Counter = field(default_factory=Counter)
    births: int = 0
    encounters: int = 0
    limited: int = 0
    ancestry: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)

    def register(self, c: Animal) -> None:
        self.ancestry.append(
            {
                "id": c.id,
                "role": c.role,
                "born": c.born,
                "parents": c.parents,
                "lineage": c.lineage,
                "genome": asdict(c.genome),
                "adaptations": asdict(c.traits),
                "maintenance": 0.0,
                "metabolism": 0.0,
            }
        )

    def sample(self, tick: int, pop: list[Animal], world: Habitat, energy: float) -> None:
        self.history.append(
            {
                "tick": tick,
                "population": len(pop),
                "births": self.births,
                "deaths": sum(self.deaths.values()),
                "roles": dict(Counter(c.role for c in pop)),
                "habitats": dict(
                    Counter((c.role + "/" + world.tiles[world.cell(c.x, c.y)]) for c in pop)
                ),
                "lineages": len({c.lineage for c in pop}),
                "energy": energy,
                "encounters": self.encounters,
                "limited": self.limited,
                "flows": dict(self.flows),
            }
        )
