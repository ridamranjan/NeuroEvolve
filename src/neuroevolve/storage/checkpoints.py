"""Versioned JSON boundary snapshots. Static geometry and weights rebuild from the manifest."""

import json
import zlib
from collections import deque
from dataclasses import asdict, fields
from random import Random

from neuroevolve.evolution.genome import Chromosome, Layout
from neuroevolve.evolution.selection import Candidate
from neuroevolve.evolution.speciation import Individual
from neuroevolve.intelligence.actions import Action, Decision
from neuroevolve.intelligence.sensors import Observation
from neuroevolve.research.manifest import Manifest, digest, encode
from neuroevolve.research.metrics import Metrics
from neuroevolve.research.session import Session

CHECKPOINT_FORMAT = 1


def snapshot(s: Session) -> dict:
    data = {
        "version": CHECKPOINT_FORMAT,
        "run": s.manifest.id,
        "tick": s.tick,
        "phase": s.phase,
        "index": s.index,
        "best": s.best,
        "history": s.history,
        "rows": s.rows,
        "selection": s.selection.getstate(),
        "mutation": s.mutation.getstate(),
        "cohort": [asdict(c) for c in s.cohort],
        "champion": asdict(s.champion) if s.champion else None,
        "trial": None,
    }
    if s.population:
        data["population"] = s.population.record()
    e = s.engine
    if e is not None:
        m = asdict(e.metrics)
        del m["elapsed"], m["decision_seconds"]
        data["trial"] = {
            "metrics": m,
            "world_rng": e.rng.getstate(),
            "policy_rng": e.policy_rng.getstate(),
            "time": e.world.time,
            "available": [obj.available for obj in e.world.objects],
            "pending": [(t, obj.id) for t, obj in e.world._regrowing],
            "escape": list(e._escape_until.items()),
            "decisions": list(e.decisions.items()),
            "creatures": [asdict(c) for c in e.creatures],
        }
    return data


def pack(s: Session) -> tuple[bytes, str]:
    state = snapshot(s)
    return zlib.compress(encode(state), 1), digest(state)


def restore_rng(rng: Random, state: list) -> None:
    version, values, gauss = state
    rng.setstate((version, tuple(values), gauss))


def restore(manifest: Manifest, blob: bytes, checksum: str) -> Session:
    try:
        data = json.loads(zlib.decompress(blob))
        if (
            digest(data) != checksum
            or data["version"] != CHECKPOINT_FORMAT
            or data["run"] != manifest.id
        ):
            raise ValueError("Checkpoint integrity or version mismatch")
        s = Session(manifest)
        layout = Layout.from_config(s.config)

        if s.population:
            s.population.restore(data["population"])

        def candidate(row: dict) -> Candidate | Individual:
            if s.population:
                return Individual.load(row)
            chromosome = Chromosome(layout, tuple(row["genome"]["genes"]))
            return Candidate(row["id"], chromosome, tuple(row["parents"]), row["elite"])

        s.tick, s.phase, s.index = data["tick"], data["phase"], data["index"]
        s.history, s.rows, s.best = data["history"], data["rows"], data["best"]
        s.cohort = [candidate(c) for c in data["cohort"]]
        s.champion = candidate(data["champion"]) if data["champion"] else None
        restore_rng(s.selection, data["selection"])
        restore_rng(s.mutation, data["mutation"])
        s.engine = None if s.phase == "complete" else s.start_trial()
        e = s.engine
        if e is not None:
            t = data["trial"]
            e.metrics = Metrics(**t["metrics"])
            restore_rng(e.rng, t["world_rng"])
            restore_rng(e.policy_rng, t["policy_rng"])
            e.world.time = t["time"]
            for obj, value in zip(e.world.objects, t["available"], strict=True):
                obj.available = value
            e.world._regrowing = deque((when, e.world.objects[i]) for when, i in t["pending"])
            e._escape_until = dict(t["escape"])
            e.decisions = {
                i: Decision(Observation(*v), Action(*a), Action(*b))
                for i, (v, a, b) in t["decisions"]
            }
            for c, row in zip(e.creatures, t["creatures"], strict=True):
                for f in fields(c):
                    if f.name not in ("id", "genome"):
                        setattr(c, f.name, row[f.name])
        if digest(snapshot(s)) != checksum:
            raise ValueError("Reconstructed state mismatch")
        return s
    except (
        IndexError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
        zlib.error,
        OverflowError,
    ) as exc:
        raise ValueError(f"Invalid checkpoint: {exc}") from exc
