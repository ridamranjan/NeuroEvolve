from dataclasses import replace

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine


def run_trial(config: SimulationConfig, ticks: int) -> dict:
    engine = Engine(config)
    for _ in range(ticks):
        engine.step()
    stats = engine.metrics.summary(len(engine.creatures), sum(c.age for c in engine.creatures))
    return dict(
        controller=config.controller.mode,
        untrained=config.controller.mode == "neural",
        seed=config.seed,
        controller_seed=config.controller.seed,
        weight_seed=config.controller.weight_seed,
        initial_population=config.initial_population,
        tick_rate=config.tick_rate,
        **stats,
    )


def compare(config: SimulationConfig, ticks: int) -> list[dict]:
    return [
        run_trial(replace(config, controller=replace(config.controller, mode=mode)), ticks)
        for mode in ("random", "rule", "neural")
    ]
