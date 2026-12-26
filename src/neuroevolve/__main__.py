import argparse
import json
from dataclasses import replace

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.research.experiments import compare, run_trial


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run a NeuroEvolve simulation")
    parser.add_argument("--config")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--population", type=int)
    parser.add_argument("--weight-seed", type=int, help="Neural initialization seed")
    parser.add_argument("--controller", choices=["random", "rule", "neural"])
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--ticks", type=int, default=600, help="headless tick count")
    parser.add_argument("--compare", action="store_true", help="Run all three modes headlessly")
    args = parser.parse_args(argv)
    if args.ticks < 0:
        parser.error("ticks must be non-negative")
    try:
        config = SimulationConfig.from_toml(args.config) if args.config else SimulationConfig()
        if args.seed is not None:
            config = replace(config, seed=args.seed)
        if args.population is not None:
            config = replace(config, initial_population=args.population)
        if args.weight_seed is not None:
            config = replace(
                config, controller=replace(config.controller, weight_seed=args.weight_seed)
            )
        if args.controller:
            if args.compare:
                parser.error("--compare runs all modes, omit --controller")
            config = replace(config, controller=replace(config.controller, mode=args.controller))
        if args.compare:
            print(json.dumps(compare(config, args.ticks)))
        elif args.headless:
            print(json.dumps(run_trial(config, args.ticks)))
        else:
            from neuroevolve.visualization.renderer import run

            run(Engine(config))
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
