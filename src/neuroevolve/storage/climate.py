"""Self-contained ecosystem checkpoints. Terrain is regenerated from its seed."""

import json
import os
import zlib
from collections import Counter, deque
from dataclasses import asdict, fields
from pathlib import Path
from tempfile import NamedTemporaryFile

from neuroevolve.biology.reproduction import Adaptations, Animal, Genome
from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.evolution.genome import Chromosome
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.intelligence.actions import Action, Decision
from neuroevolve.intelligence.sensors import Observation
from neuroevolve.research.ecology import Ledger
from neuroevolve.research.manifest import digest, encode
from neuroevolve.research.metrics import Metrics
from neuroevolve.simulation.climate import DynamicEcosystem, LocalView
from neuroevolve.simulation.ecosystem import Carcass
from neuroevolve.simulation.scenarios import Ecology
from neuroevolve.storage.checkpoints import restore_rng
from neuroevolve.world.weather import Climate, Event


def animal_state(c: Animal) -> dict:
    return {
        **{
            f.name: getattr(c, f.name)
            for f in fields(c)
            if f.name not in ("brain", "chromosome", "genome", "traits")
        },
        "traits": asdict(c.traits),
        "genome": asdict(c.genome),
        "genes": c.chromosome.genes,
    }


def snapshot(e: DynamicEcosystem) -> dict:
    cfg = e.config
    w = e.weather
    config = {
        f.name: getattr(cfg, f.name)
        for f in fields(cfg)
        if f.name not in ("controller", "evolution", "traits")
    }
    config.update(
        controller=asdict(cfg.controller), evolution=asdict(cfg.evolution), traits=dict(cfg.traits)
    )
    from neuroevolve.simulation.social import Society

    extra = {}
    if isinstance(e, Society):
        extra["society"] = {
            "settings": asdict(e.social),
            "memory": sorted(e.memory.items()),
            "messages": sorted(e.messages.items()),
            "history": e.history,
            "stats": e.stats,
            "pending": e.pending,
        }
    return {
        **extra,
        "version": 1,
        "config": config,
        "eco": asdict(e.eco),
        "climate": asdict(e.climate),
        "weather": {
            "tick": w.tick,
            "rain": w.rain,
            "rain_history": w.rain_history,
            "event_history": w.event_history,
            "rng": w.rng.getstate(),
        }
        if w
        else None,
        "rng": [r.getstate() for r in (e.rng, e.policy_rng, e.genetics)],
        "population": [animal_state(c) for c in e.creatures],
        "metrics": asdict(e.metrics),
        "time": e.world.time,
        "available": [o.available for o in e.world.objects],
        "queue": [(due, o.id) for due, o in e.world._regrowing],
        "plants": list(e.plants.items()),
        "carcasses": [(k, asdict(v)) for k, v in e.carcasses.items()],
        "escape": list(e._escape_until.items()),
        "decisions": list(e.decisions.items()),
        "ledger": vars(e.log),
        "next_id": e.next_id,
        "trace": e.trace,
        "transitions": e.transitions,
        "active_ticks": e.active_ticks,
        "active_seconds": e.active_seconds,
        "weather_seconds": e.weather_seconds,
    }


def save(e: DynamicEcosystem, path: Path) -> None:
    state = snapshot(e)
    blob = zlib.compress(encode([digest(state), state]))
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(blob)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def restore_animal(row: dict, e: DynamicEcosystem) -> Animal:
    dna = Chromosome(e.layout_type.from_config(e.config), tuple(row.pop("genes")))
    reserves = {k: row.pop(k) for k in ("age", "health", "hydration", "energy")}
    row.update(
        genome=Genome(**row["genome"]),
        traits=Adaptations(**row["traits"]),
        parents=tuple(row["parents"]),
    )
    c = Animal(**row, chromosome=dna, brain=dna.decode()[0])
    for k, v in reserves.items():
        setattr(c, k, v)
    return c


def resume(path: Path) -> DynamicEcosystem:
    try:
        checksum, d = json.loads(zlib.decompress(path.read_bytes()))
        if digest(d) != checksum or d["version"] != 1:
            raise ValueError("Invalid climate checkpoint")
        config = d["config"]
        config.update(
            controller=ControllerConfig(**config["controller"]),
            evolution=EvolutionConfig(**config["evolution"]),
        )
        settings = d["climate"]
        settings["events"] = tuple(Event(**r) for r in settings["events"])
        args = SimulationConfig(**config), Ecology(**d["eco"]), Climate(**settings)
        if "society" in d:
            from neuroevolve.simulation.social import Social, Society

            state = d["society"]
            e = Society(*args, Social(**state["settings"]))
            e.memory = {k: tuple(v) for k, v in state["memory"]}
            e.messages = {k: tuple(v) for k, v in state["messages"]}
            e.history = state["history"]
            e.stats = state["stats"]
            e.pending = [tuple(pair) for pair in state["pending"]]
            for event in e.history:
                if event.get("action") is not None:
                    event["action"] = Action(*event["action"])
                if "memory" in event:
                    event["memory"] = tuple(event["memory"])
                e.remember_event(event)
        else:
            e = DynamicEcosystem(*args)
        e.metrics = Metrics(**d["metrics"])
        e.creatures = [restore_animal(row, e) for row in d["population"]]
        e.log = Ledger(**d["ledger"])
        e.log.flows = Counter(e.log.flows)
        e.log.deaths = Counter(e.log.deaths)
        for row in e.log.ancestry:
            row["parents"] = tuple(row["parents"])
        for name in (
            "trace",
            "next_id",
            "transitions",
            "active_ticks",
            "active_seconds",
            "weather_seconds",
        ):
            setattr(e, name, d[name])
        e._escape_until = dict(d["escape"])
        e.carcasses = {uid: Carcass(**row) for uid, row in d["carcasses"]}
        e.plants = dict(d["plants"])
        e.world.time = d["time"]
        objects = e.world.objects
        for o, flag in zip(objects, d["available"], strict=True):
            o.available = flag
        e.world._regrowing = deque((t, objects[i]) for t, i in d["queue"])
        for rng, state in zip((e.rng, e.policy_rng, e.genetics), d["rng"], strict=True):
            restore_rng(rng, state)
        w = e.weather
        if w:
            weather = d["weather"]
            restore_rng(w.rng, weather["rng"])
            w.tick = weather["tick"]
            w.rain = weather["rain"]
            w.rain_history = weather["rain_history"]
            w.event_history = [
                [t, [tuple(item) for item in items]] for t, items in weather["event_history"]
            ]
            if w.tick != e.ticks - 1:
                raise ValueError("Weather tick mismatch")
            if w.tick >= 0:
                w.rebuild()
                e.world.closed = {cell for cell, v in w.local.items() if v.flood >= 0.5}
        view = LocalView if w else Observation
        e.decisions = {
            i: Decision(view(*v), Action(*a), Action(*b)) for i, (v, a, b) in d["decisions"]
        }
        e.index()
        return e
    except (KeyError, IndexError, TypeError, zlib.error) as exc:
        raise ValueError("Invalid climate checkpoint") from exc
