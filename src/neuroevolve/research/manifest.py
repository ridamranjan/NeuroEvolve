"""Resolve an experiment into self-contained deterministic run manifests."""

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.evolution.speciation import NeatConfig
from neuroevolve.research.provenance import SOFTWARE

INPUT_FORMAT = 1
MANIFEST_FORMAT = 2
MODES = ("neural", "random", "rule")


def encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


@dataclass(frozen=True)
class Input:
    tick: int
    food: int
    available: bool


@dataclass(frozen=True)
class Manifest:
    config: SimulationConfig
    validation: tuple[int, ...]
    interval: int
    inputs: tuple[Input, ...] = ()
    neat: NeatConfig | None = None
    format_version: int = MANIFEST_FORMAT
    origin: tuple[tuple[str, object], ...] = tuple(sorted(SOFTWARE.items()))

    def compatible(self) -> None:
        expected = SOFTWARE.copy()
        if self.format_version == 1:
            expected.pop("source")
        actual = dict(self.origin)
        changes = [
            f"{k}: stored {actual.get(k)!r}, current {expected.get(k)!r}"
            for k in sorted(actual.keys() | expected.keys())
            if actual.get(k) != expected.get(k)
        ]
        if changes:
            raise ValueError("Incompatible software or protocol: " + ", ".join(changes))

    def legacy(self) -> "Manifest":
        return replace(
            self, format_version=1, origin=tuple((k, v) for k, v in self.origin if k != "source")
        )

    def __post_init__(self) -> None:
        e = self.config.evolution
        if self.neat and (
            e.traits or self.config.controller.bias or self.config.controller.activation != "tanh"
        ):
            raise ValueError("NEAT requires traits = [], bias = false and tanh")
        if type(self.interval) is not int or self.interval < 1:
            raise ValueError("interval must be a positive tick count")
        if not self.validation or any(type(s) is not int or s < 0 for s in self.validation):
            raise ValueError("Invalid validation seeds")
        if len(set(self.validation)) != len(self.validation) or set(self.validation).intersection(
            e.train_seeds + e.test_seeds
        ):
            raise ValueError("Scenario partitions must be disjoint with unique seeds")
        for event in self.inputs:
            if (
                type(event.tick) is not int
                or not 0 <= event.tick < e.ticks
                or type(event.food) is not int
                or not 0 <= event.food < self.config.initial_food
                or type(event.available) is not bool
            ):
                raise ValueError("Invalid external food input")

    def record(self) -> dict:
        c = self.config
        return {
            **({"neat": asdict(self.neat)} if self.neat else {}),
            **({"format": self.format_version} if self.format_version != 1 else {}),
            "software": dict(self.origin),
            "modes": MODES,
            "simulation": {
                f.name: getattr(c, f.name)
                for f in fields(c)
                if f.name not in ("traits", "evolution", "controller")
            },
            "evolution": asdict(c.evolution),
            "controller": asdict(c.controller),
            "traits": dict(c.traits),
            "validation": self.validation,
            "interval": self.interval,
            "inputs": [asdict(i) for i in self.inputs],
        }

    @property
    def id(self) -> str:
        return digest(self.record())

    @classmethod
    def restore(cls, record: dict, *, execute: bool = True) -> "Manifest":
        fmt = record.get("format", 1)
        if type(fmt) is not int or fmt not in (1, MANIFEST_FORMAT):
            raise ValueError("Unsupported stored manifest format")
        origin = record["software"]
        if not isinstance(origin, dict) or set(origin) != set(SOFTWARE) - (
            {"source"} if fmt == 1 else set()
        ):
            raise ValueError("Invalid software record")
        if type(origin["protocol"]) is not int or any(
            type(v) is not str for k, v in origin.items() if k != "protocol"
        ):
            raise ValueError("Invalid software version")
        c = SimulationConfig(
            **record["simulation"],
            controller=ControllerConfig(**record["controller"]),
            evolution=EvolutionConfig(**record["evolution"]),
            traits=record["traits"],
        )
        result = cls(
            c,
            tuple(record["validation"]),
            record["interval"],
            tuple(Input(**i) for i in record["inputs"]),
            NeatConfig(**record["neat"]) if "neat" in record else None,
            fmt,
            tuple(sorted(origin.items())),
        )
        if result.id != digest(record):
            raise ValueError("Invalid run manifest")
        if execute:
            result.compatible()
        return result


def expand(path: Path) -> list[Manifest]:
    doc = tomllib.loads(path.read_text(encoding="utf8"))
    if set(doc) - {"experiment", "inputs", "neat"} or not isinstance(doc.get("experiment"), dict):
        raise ValueError("Expected [experiment] and optional [[inputs]]")
    spec = doc["experiment"]
    if (
        set(spec) != {"version", "config", "seeds", "validation", "interval"}
        or type(spec["version"]) is not int
        or spec["version"] != INPUT_FORMAT
    ):
        raise ValueError("Unsupported or incomplete experiment manifest")
    seeds = spec["seeds"]
    if not isinstance(seeds, list) or not seeds or len(seeds) != len(set(seeds)):
        raise ValueError("Expected unique evolution seeds")
    if not isinstance(spec["validation"], list) or not isinstance(doc.get("inputs", []), list):
        raise TypeError("Expected arrays for validation and inputs")
    config = SimulationConfig.from_toml(path.parent / spec["config"])
    events = tuple(sorted((Input(**row) for row in doc.get("inputs", [])), key=lambda i: i.tick))
    return [
        Manifest(
            replace(
                config,
                initial_population=1,
                evolution=replace(config.evolution, seed=s),
                controller=replace(config.controller, mode="neural"),
            ),
            tuple(spec["validation"]),
            spec["interval"],
            events,
            NeatConfig(**doc["neat"]) if "neat" in doc else None,
        )
        for s in seeds
    ]
