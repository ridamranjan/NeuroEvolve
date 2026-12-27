"""Measure SQLite checkpoint growth on identical fixed and NEAT budgets."""

import argparse
import json
import platform
import subprocess
import sys
from contextlib import closing
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter
from uuid import uuid4

from phase9 import peak_mib

from neuroevolve.core.config import ControllerConfig, SimulationConfig
from neuroevolve.evolution.settings import EvolutionConfig
from neuroevolve.evolution.speciation import NeatConfig
from neuroevolve.research.manifest import Manifest
from neuroevolve.research.provenance import execution
from neuroevolve.research.session import Session
from neuroevolve.storage.database import connect, resume, save
from neuroevolve.storage.replay import replay


def measure(path: Path, method: str, generations: int) -> dict:
    config = SimulationConfig(
        initial_population=1,
        controller=ControllerConfig(mode="neural", bias=False),
        evolution=EvolutionConfig(
            population=4,
            ticks=5,
            generations=generations,
            traits=(),
            train_seeds=(1,),
            test_seeds=(2,),
        ),
    )
    m = Manifest(config, (3,), 100, neat=NeatConfig() if method == "neat" else None)
    samples = []
    with closing(connect(path, [m])) as db:
        s = Session(m)
        save(db, s, "running")
        while s.engine:
            s.step()
            if s.tick % m.interval == 0:
                start = perf_counter()
                save(db, s, "paused")
                ms = (perf_counter() - start) * 1000
                size = db.execute(
                    "SELECT length(state) FROM points WHERE tick=?", (s.tick,)
                ).fetchone()[0]
                samples.append((s.tick, ms, size))
                if s.tick == generations * 20:
                    start = perf_counter()
                    restored = resume(db, m)
                    restore_ms = 1000 * (perf_counter() - start)
                    assert restored.tick == s.tick
                    s = restored
        save(db, s, "complete")
    with closing(connect(path, readonly=True)) as db:
        start = perf_counter()
        replay(db, m.id)
        verify_ms = 1000 * (perf_counter() - start)
    times = sorted(v[1] for v in samples)
    return {
        "method": method,
        "manifest": m.record(),
        "samples": samples,
        "count": len(samples),
        "median_ms": median(times),
        "p95_ms": times[ceil(0.95 * len(times)) - 1],
        "bytes": path.stat().st_size,
        "peak_mib": peak_mib(),
        "restore_ms": restore_ms,
        "verify_ms": verify_ms,
        "host": execution(),
        "processor": platform.processor(),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--worker", choices=("fixed", "neat"))
    p.add_argument("--path", type=Path)
    p.add_argument("--generations", type=int, default=10)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args()
    if args.worker:
        print(json.dumps(measure(args.path, args.worker, args.generations)))
        return
    root = Path("data/phase-10") / str(uuid4())
    root.mkdir(parents=True)
    print(root, flush=True)
    for method in ("fixed", "neat"):
        for n in [10] if args.smoke else [10, 50, 100]:
            for rep in range(1 if args.smoke else 2):
                path = root / f"{method}-{n}-{rep}.sqlite"
                raw = subprocess.check_output(
                    [
                        sys.executable,
                        __file__,
                        "--worker",
                        method,
                        "--generations",
                        str(n),
                        "--path",
                        str(path),
                    ]
                )
                path.with_suffix(".json").write_bytes(raw)
                row = json.loads(raw)
                print(
                    path.stem,
                    row["count"],
                    *[
                        round(row[k], 2)
                        for k in (
                            "median_ms",
                            "p95_ms",
                            "bytes",
                            "peak_mib",
                            "restore_ms",
                            "verify_ms",
                        )
                        if row[k] is not None
                    ],
                    row["samples"][0][2],
                    row["samples"][-1][2],
                    flush=True,
                )


if __name__ == "__main__":
    main()
