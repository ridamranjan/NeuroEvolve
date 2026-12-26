import argparse
import json
from dataclasses import replace

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.intelligence.controllers import RandomController, RuleController


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run a NeuroEvolve simulation")
    parser.add_argument("--config")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--population", type=int)
    parser.add_argument("--controller", choices=["random", "rule"], default="rule")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--ticks", type=int, default=600, help="headless tick count")
    args = parser.parse_args(argv)
    if args.ticks < 0:
        parser.error("ticks must be non-negative")
    try:
        config = SimulationConfig.from_toml(args.config) if args.config else SimulationConfig()
        if args.seed is not None:
            config = replace(config, seed=args.seed)
        if args.population is not None:
            config = replace(config, initial_population=args.population)
        controller = RandomController() if args.controller == "random" else RuleController()
        engine = Engine(config, controller)
        if args.headless:
            for _ in range(args.ticks):
                engine.step()
            print(json.dumps(engine.metrics.summary(len(engine.creatures))))
        else:
            from neuroevolve.visualization.renderer import run

            run(engine)
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
