"""Fixed-budget social ablations. Timing and retained logs are separate from neural state."""

import sys
from dataclasses import asdict, replace
from statistics import mean
from time import perf_counter

from neuroevolve.core.config import SimulationConfig
from neuroevolve.intelligence.social import Social
from neuroevolve.research.analysis import paired
from neuroevolve.simulation.scenarios import Ecology
from neuroevolve.simulation.social import Society
from neuroevolve.world.weather import Climate

HYPOTHESES = {
    "memory": "Memory increases mean local movement alignment versus baseline.",
    "signals": "Signals reduce nearest neighbour distance versus baseline.",
    "combined": "Both capabilities increase transfer frequency versus baseline.",
    "shuffled": "Intact local messages increase alignment versus shuffled content.",
    "no_sharing": "Transfers increase final mean energy versus common resources alone.",
}


def trial(e: Society, ticks: int) -> dict:
    start = perf_counter()
    for _ in range(ticks):
        e.step()
    elapsed = perf_counter() - start
    sizes = [sys.getsizeof(v) + sum(map(sys.getsizeof, v)) for v in e.memory.values()]
    return {
        "measures": e.measures(),
        "totals": e.stats,
        "tick_ms": 1000 * elapsed / ticks,
        "memory_bytes": mean(sizes) if sizes else None,
        "energy_residual": e.report()["energy_residual"],
    }


def compare_social(
    cfg: SimulationConfig, eco: Ecology, climate: Climate, s: Social, seeds: list[int], ticks: int
) -> dict:
    if not (s.enabled and s.capacity and s.signals and s.sharing and not s.shuffle):
        raise ValueError("Comparison requires the full social preset")
    if len(set(seeds)) != len(seeds) or len(seeds) < 2 or ticks < 1:
        raise ValueError("Use distinct seeds and a positive budget")
    arms = {
        "baseline": replace(s, capacity=0, signals=False),
        "memory": replace(s, signals=False),
        "signals": replace(s, capacity=0),
        "combined": s,
        "shuffled": replace(s, shuffle=True),
        "no_sharing": replace(s, sharing=False),
    }
    runs = []
    for seed in seeds:
        config = replace(
            cfg, seed=seed, controller=replace(cfg.controller, seed=seed, weight_seed=seed)
        )
        runs.append(
            {name: trial(Society(config, eco, climate, arm), ticks) for name, arm in arms.items()}
        )
    estimates = {}
    for name in HYPOTHESES:
        a, b = ("combined", name) if name in ("shuffled", "no_sharing") else (name, "baseline")
        effects = {}
        for metric in runs[0][a]["measures"]:
            values = []
            for row in runs:
                x, y = (row[k]["measures"][metric] for k in (a, b))
                if x is not None and y is not None:
                    values.append(x - y)
            delta, se = paired(values)
            effects[metric] = {"delta": delta, "se": se, "n": len(values)}
        estimates[f"{a} minus {b}"] = effects
    return {
        "hypotheses": HYPOTHESES,
        "seeds": seeds,
        "ticks": ticks,
        "runs": runs,
        "settings": asdict(s),
        "arms": {name: asdict(arm) for name, arm in arms.items()},
        "climate": asdict(climate),
        "ecology": asdict(eco),
        "tick_rate": cfg.tick_rate,
        "controller": asdict(cfg.controller),
        "population": cfg.initial_population,
        "food": cfg.initial_food,
        "water": cfg.initial_water,
        "estimates": estimates,
    }
