from dataclasses import replace

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.controllers import Controller


def run_trial(config: SimulationConfig, ticks: int, network: Controller | None = None) -> dict:
    engine = Engine(config, network)
    for _ in range(ticks):
        engine.step()
    stats = engine.metrics.summary(len(engine.creatures), sum(c.age for c in engine.creatures))
    return dict(
        controller=config.controller.mode,
        untrained=config.controller.mode == "neural" and network is None,
        seed=config.seed,
        controller_seed=config.controller.seed,
        weight_seed=config.controller.weight_seed if network is None else None,
        initial_population=config.initial_population,
        tick_rate=config.tick_rate,
        **stats,
    )


def compare(config: SimulationConfig, ticks: int) -> list[dict]:
    return [
        run_trial(replace(config, controller=replace(config.controller, mode=mode)), ticks)
        for mode in ("random", "rule", "neural")
    ]
