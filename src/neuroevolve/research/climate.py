"""Matched regional disturbance trials."""

from dataclasses import replace
from statistics import mean
from time import perf_counter

from neuroevolve.core.config import SimulationConfig
from neuroevolve.research.analysis import paired
from neuroevolve.simulation.climate import DynamicEcosystem
from neuroevolve.simulation.scenarios import Ecology
from neuroevolve.world.weather import Climate, Event


def outcomes(engine: DynamicEcosystem, event: Event) -> dict:
    cfg, climate = engine.config, engine.climate
    trace = engine.trace
    before = [r[1] for r in trace[max(0, event.start - 10) : event.start]]
    baseline = mean(before) if before else engine.initial_plants
    threshold = baseline * climate.recovery_fraction
    streak = 0
    recovery = None
    for tick, energy, *_ in trace[event.end :]:
        streak = streak + 1 if threshold and energy >= threshold else 0
        if streak >= climate.hold:
            recovery = tick - event.end
            break
    lost = sum(
        engine.ticks - r["tick"] for r in engine.log.events if r["id"] < cfg.initial_population
    )
    return {
        "founder_seconds": (engine.ticks - lost / cfg.initial_population) / cfg.tick_rate,
        "transitions": engine.transitions,
        "depletion": max(0, 1 - min(r[1] for r in trace[event.start :]) / baseline)
        if baseline
        else None,
        "recovery_ticks": recovery,
        "minimum_water": min(r[2] for r in trace[event.start :]),
    }


def compare(
    cfg: SimulationConfig, eco: Ecology, climate: Climate, index: int, seeds: list[int], ticks: int
) -> dict:
    if not climate.enabled or not 0 <= index < len(climate.events):
        raise ValueError("Select a valid zero-based disturbance index")
    event = climate.events[index]
    if ticks <= event.start or len(set(seeds)) != len(seeds) or len(seeds) < 2:
        raise ValueError("Observe the disturbance with at least two distinct seeds")
    control = replace(climate, events=climate.events[:index] + climate.events[index + 1 :])
    runs = []
    for seed in seeds:
        config = replace(
            cfg, seed=seed, controller=replace(cfg.controller, weight_seed=seed, seed=seed)
        )
        row = {"seed": seed}
        for label, settings in (("control", control), ("treatment", climate)):
            engine = DynamicEcosystem(config, eco, settings)
            start = perf_counter()
            active = 0.0
            for t in range(ticks):
                previous = engine.weather_seconds
                engine.step()
                if event.start <= t < event.end:
                    active += engine.weather_seconds - previous
            elapsed = perf_counter() - start
            row[label] = {
                "report": engine.report(),
                "metrics": outcomes(engine, event),
                "weather_us": 1e6 * engine.weather_seconds / ticks,
                "event_window_us": 1e6 * active / (min(ticks, event.end) - event.start),
                "throughput": ticks / elapsed,
            }
        runs.append(row)
    estimates = {}
    for key in runs[0]["control"]["metrics"]:
        values = []
        for row in runs:
            a, b = (row[k]["metrics"][key] for k in ("control", "treatment"))
            if a is not None and b is not None:
                values.append(b - a)
        delta, se = paired(values)
        estimates[key] = {"delta": delta, "se": se, "n": len(values)}
    unrecovered = {
        arm: [row["seed"] for row in runs if row[arm]["metrics"]["recovery_ticks"] is None]
        for arm in ("control", "treatment")
    }
    return {
        "event_index": index,
        "runs": runs,
        "estimates": estimates,
        "unrecovered_seeds": unrecovered,
    }
