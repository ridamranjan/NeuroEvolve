"""Strict checks used even when exploratory reporting skips the simulation."""

import json
from math import isclose, isfinite
from sqlite3 import Connection
from statistics import mean, median

from neuroevolve.evolution.fitness import Outcome, score
from neuroevolve.research.manifest import MODES, Manifest, encode


def unique(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key {key}")
        result[key] = value
    return result


def decode(raw: str) -> dict:
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise TypeError("Expected JSON object")
    encode(data)
    return data


def close(a: float, b: float) -> bool:
    return type(a) in (int, float) and isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


def validate_outcome(m: Manifest, data: dict, seed: int) -> None:
    o = Outcome(**data)
    e = m.config.evolution
    if any(type(v) not in (float, int) or not isfinite(v) or v < 0 for v in data.values()):
        raise ValueError("Invalid trial number")
    if any(type(x) is not int for x in (o.seed, o.food, o.water)) or o.seed != seed:
        raise ValueError("Invalid trial seed or counts")
    alive = o.survival_seconds * m.config.tick_rate
    ticks = round(alive)
    if not close(alive, ticks) or not 1 <= ticks <= e.ticks or max(o.food, o.water) > ticks:
        raise ValueError("Invalid trial duration or intake counts")
    if o.intake > o.offered and not close(o.intake, o.offered):
        raise ValueError("Intake exceeds offered energy")
    efficiency, fitness = score(e, ticks, o.intake, o.offered)
    if o.efficiency > 1 or not close(o.efficiency, efficiency) or not close(o.fitness, fitness):
        raise ValueError("Efficiency or fitness mismatch")


def validate(db: Connection, m: Manifest) -> None:
    e = m.config.evolution
    run = m.id
    trials = {}
    for phase, candidate, mode, seed, raw in db.execute(
        "SELECT phase,candidate,mode,seed,outcome FROM trials WHERE run=?", (run,)
    ):
        key = phase, candidate, mode, seed
        try:
            if key in trials or type(candidate) is not int or type(seed) is not int:
                raise ValueError("Invalid or duplicate trial key")
            data = decode(raw)
            validate_outcome(m, data, seed)
            trials[key] = data
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f"Trial records {key}: {exc}") from exc
    generations = db.execute(
        "SELECT generation,summary FROM generations WHERE run=? ORDER BY generation", (run,)
    ).fetchall()
    if len(generations) != e.generations:
        raise ValueError("Missing generations")
    best = -1
    for i, (index, raw) in enumerate(generations):
        g = decode(raw)
        cohort = g["candidates"]
        if (
            index != i
            or g["generation"] != i
            or len(cohort) != e.population
            or g["evaluations"] != e.population * len(e.train_seeds)
        ):
            raise ValueError(f"Invalid generation {i}")
        scores = {}
        for c in cohort:
            uid = c["id"]
            if type(uid) is not int or uid in scores or uid // e.population != i:
                raise ValueError(f"Invalid candidate {uid}")
            rows = [trials.pop(("train", uid, "neural", seed), None) for seed in e.train_seeds]
            if None in rows or rows != c["outcomes"]:
                raise ValueError(f"Training trials differ for candidate {uid}")
            for field in ("fitness", "efficiency", "survival_seconds"):
                if not close(c[field], mean(r[field] for r in rows)):
                    raise ValueError(f"Invalid candidate {uid} {field}")
            scores[uid] = c["fitness"]
        leader = min(scores, key=lambda k: (-scores[k], k))
        if (
            g["best_id"] != leader
            or not close(g["best"], scores[leader])
            or not close(g["median"], median(scores.values()))
        ):
            raise ValueError(f"Invalid summary {i}")
        if scores[leader] > best:
            best = scores[leader]
            champion = leader
    expected = {
        (phase, champion, mode, seed)
        for phase, seeds in (("validation", m.validation), ("test", e.test_seeds))
        for seed in seeds
        for mode in MODES
    }
    if set(trials) != expected:
        raise ValueError(f"Unexpected or missing trial key {next(iter(set(trials) ^ expected))}")
