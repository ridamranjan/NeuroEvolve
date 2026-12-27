"""Command line for continuous climate runs and paired reports."""

import argparse
import json
from pathlib import Path

from neuroevolve.research.climate import compare
from neuroevolve.simulation.climate import DynamicEcosystem, scenario
from neuroevolve.storage.climate import resume, save


def command(argv: list[str], *, social: bool = False) -> None:
    from neuroevolve.research.social import compare_social
    from neuroevolve.simulation.social import Society, preset

    mode = "social" if social else "climate"
    parser = argparse.ArgumentParser(prog=f"neuroevolve {mode}")
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("run", "resume", "pair"):
        p = sub.add_parser(name)
        p.add_argument("source", type=Path)
        p.add_argument("--ticks", type=int, default=600)
        p.add_argument("--output", type=Path)
        if name == "pair":
            if not social:
                p.add_argument("--event", type=int, default=0)
            p.add_argument("--seeds", type=int, nargs="+", default=[49, 50, 51])
        else:
            p.add_argument("--headless", action="store_true")
            p.add_argument("--checkpoint", type=Path)
    a = parser.parse_args(argv)
    try:
        if a.ticks < 1:
            parser.error("Expected positive ticks")
        for dest in (a.output, getattr(a, "checkpoint", None)):
            if dest and dest.exists():
                parser.error(f"Destination exists: {dest}")
        if (
            a.output
            and getattr(a, "checkpoint", None)
            and a.output.resolve() == a.checkpoint.resolve()
        ):
            parser.error("Choose separate paths for report and checkpoint")
        if a.mode == "pair":
            if social:
                data = compare_social(*preset(a.source), a.seeds, a.ticks)
            else:
                data = compare(*scenario(a.source), a.event, a.seeds, a.ticks)
            summary = {k: v for k, v in data.items() if k != "runs"}
        else:
            if a.mode == "resume":
                e = resume(a.source)
                if isinstance(e, Society) != social:
                    parser.error("Checkpoint belongs to a different simulation mode")
            elif social:
                e = Society(*preset(a.source))
            else:
                e = DynamicEcosystem(*scenario(a.source))
            if a.headless:
                for _ in range(a.ticks):
                    e.step()
            else:
                from neuroevolve.visualization.renderer import run

                run(e)
            if a.checkpoint:
                save(e, a.checkpoint)
            data = e.report()
            summary = {
                k: data[k] for k in ("ticks", "population", "energy_residual", "ticks_per_second")
            }
        if a.output:
            a.output.parent.mkdir(parents=True, exist_ok=True)
            with a.output.open("x", encoding="utf8") as stream:
                json.dump(data, stream, allow_nan=False)
        print(json.dumps(summary))
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
