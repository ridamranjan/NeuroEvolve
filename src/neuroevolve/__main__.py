import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.research.experiments import compare, run_trial


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["demo"]:
        from neuroevolve.simulation.climate_cli import command

        command(argv[1:], social=True, demo=True)
        return
    if argv[:1] == ["social"]:
        from neuroevolve.simulation.climate_cli import command

        command(argv[1:], social=True)
        return
    if argv[:1] == ["climate"]:
        from neuroevolve.simulation.climate_cli import command

        command(argv[1:])
        return
    if argv[:1] == ["experiment"]:
        from neuroevolve.research.batch import command

        command(argv[1:])
        return
    parser = argparse.ArgumentParser(
        description="Try neuroevolve demo, social --help, climate --help or experiment --help."
    )
    parser.add_argument("--config")
    parser.add_argument("--output", type=Path, help="Save a new ecosystem JSON report")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--population", type=int)
    parser.add_argument("--weight-seed", type=int, help="Neural initialization seed")
    parser.add_argument("--controller", choices=["random", "rule", "neural"])
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--ticks", type=int, help="headless tick count (default 600)")
    parser.add_argument("--compare", action="store_true", help="Run all three modes headlessly")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--evolve", type=Path, metavar="REPORT", help="Write a new evolution JSON report"
    )
    group.add_argument(
        "--champion", type=Path, help="Load selected controller from an evolution report"
    )
    group.add_argument("--ecosystem", type=Path, help="Load a continuous ecosystem preset")
    group.add_argument("--graph-db", type=Path, help="View a saved NEAT winner")
    parser.add_argument("--evolution-seed", type=int)
    parser.add_argument("--allow-environment-change", action="store_true")
    args = parser.parse_args(argv)
    if args.ticks is not None and args.ticks < 0:
        parser.error("ticks must be non-negative")
    try:
        if args.allow_environment_change and not args.champion:
            parser.error("--allow-environment-change requires --champion")
        if args.output and not args.ecosystem and not args.champion:
            parser.error("--output requires --ecosystem or --champion")
        if args.ecosystem:
            from neuroevolve.simulation.scenarios import load

            if args.config or args.compare:
                parser.error("Ecosystems use a standalone preset")
            config, eco = load(args.ecosystem)
        else:
            config = SimulationConfig.from_toml(args.config) if args.config else SimulationConfig()
        if args.evolve or args.champion:
            from neuroevolve.research.evolution import champion_session, evolve

            if args.compare or args.controller or args.weight_seed is not None:
                parser.error("Evolution and champion use their own controller parameters")
        network = None
        if args.graph_db:
            import sqlite3

            from neuroevolve.research.topology import load_winner

            if args.config or args.controller or args.weight_seed is not None or args.compare:
                parser.error("Graph winners use the database settings")
            try:
                winner = load_winner(args.graph_db, args.evolution_seed)
            except sqlite3.Error as exc:
                parser.error(str(exc))
            config, network = winner.config, winner.controller
        if args.evolution_seed is not None and not args.graph_db:
            if not args.evolve:
                parser.error("--evolution-seed requires --evolve or --graph-db")
            config = replace(config, evolution=replace(config.evolution, seed=args.evolution_seed))
        if args.evolve:
            if args.seed is not None or args.population is not None or args.ticks is not None:
                parser.error("Use the [evolution] table for scenario seeds, population and ticks")
            args.evolve.parent.mkdir(parents=True, exist_ok=True)
            if args.evolve.exists():
                parser.error("Report already exists. Choose a new output path")
            report = evolve(config)
            with args.evolve.open("x", encoding="utf8") as output:
                json.dump(report, output, allow_nan=False)
            print(
                json.dumps(
                    {"champion_id": report["champion_id"], "comparison": report["comparison"]}
                )
            )
            return
        if args.champion:
            from neuroevolve.research.validation import decode

            saved = decode(args.champion.read_text(encoding="utf8"))
            config, network, conditions = champion_session(
                saved,
                config if args.config else None,
                args.seed,
                args.population,
                args.ticks,
                args.allow_environment_change,
            )
            if args.output and args.output.exists():
                parser.error("Choose a new evaluation output path")
            if args.headless:
                result = run_trial(config, conditions["duration_ticks"], network)
            else:
                from neuroevolve.visualization.renderer import run

                print(json.dumps(conditions), file=sys.stderr)
                engine = Engine(config, network)
                run(engine)
                conditions["duration_ticks"] = engine.ticks
                conditions.update(kind="interactive", preview=engine.ticks < config.evolution.ticks)
                result = {"ticks": engine.ticks}
            result["evaluation"] = conditions
            encoded = json.dumps(result, allow_nan=False)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with args.output.open("x", encoding="utf8") as f:
                    f.write(encoded)
            print(encoded)
            return
        if args.ticks is None:
            args.ticks = 600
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
        if args.ecosystem:
            from neuroevolve.simulation.ecosystem import Ecosystem

            if args.output and args.output.exists():
                parser.error("Choose a new report path")
            engine = Ecosystem(config, eco)
            if args.headless:
                for _ in range(args.ticks):
                    engine.step()
            else:
                from neuroevolve.visualization.renderer import run

                run(engine)
            if args.output or args.headless:
                result = engine.report()
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
                    with args.output.open("x", encoding="utf8") as output:
                        json.dump(result, output, allow_nan=False)
                    result = {
                        k: v
                        for k, v in result.items()
                        if k not in ("ancestry", "history", "events")
                    }
                print(json.dumps(result, allow_nan=False))
        elif args.compare:
            print(json.dumps(compare(config, args.ticks)))
        elif args.headless:
            print(json.dumps(run_trial(config, args.ticks, network)))
        else:
            from neuroevolve.visualization.renderer import run

            run(Engine(config, network))
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
