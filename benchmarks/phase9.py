"""Windows release measurements. Launch a new interpreter per workload and density."""

import argparse
import ctypes
import json
import os
import platform
import subprocess
import sys
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter, process_time

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.research.evolution import inherited, read_champion
from neuroevolve.research.manifest import digest
from neuroevolve.simulation.social import Society, preset

ROOT = Path("data/phase-9")
DEMO = Path("configs/phase9-demo.toml")


def peak_mib() -> float | None:
    if sys.platform != "win32":
        return None
    # PROCESS_MEMORY_COUNTERS begins with cb, PageFaultCount and PeakWorkingSetSize.
    counters = (ctypes.c_size_t * 12)()
    size = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), counters, size):
        raise OSError("GetProcessMemoryInfo failed")
    return counters[8 // ctypes.sizeof(ctypes.c_size_t)] / 2**20


def build(work: str, n: int) -> Engine:
    if work == "rule":
        return Engine(replace(SimulationConfig(), initial_population=n))
    if work == "evolved":
        cfg = SimulationConfig.from_toml("configs/phase3.toml")
        champion = read_champion(cfg, json.loads((ROOT / "champion.json").read_bytes()))
        cfg, brain = inherited(cfg, champion)
        return Engine(replace(cfg, initial_population=n), brain)
    cfg, eco, w, s = preset(DEMO)
    e = Society(
        replace(cfg, initial_population=n), replace(eco, limit=1500, predators=n // 5), w, s
    )
    e.reference_queries = work == "reference"
    return e


def measure(work: str, n: int) -> dict:
    ticks = 300 if work == "rule" else 60
    start = perf_counter()
    e = build(work, n)
    setup = perf_counter() - start
    for _ in range(5):
        e.step()
    rates = []
    cpu = []
    for _ in range(3):
        e.reset()
        start = perf_counter()
        before = process_time()
        for _ in range(ticks):
            e.step()
        elapsed = perf_counter() - start
        rates.append(ticks / elapsed)
        cpu.append(100 * (process_time() - before) / elapsed)
    peak = peak_mib()
    result = {
        "work": work,
        "n": n,
        "ticks": ticks,
        "setup_s": setup,
        "rates": rates,
        "median_tps": median(rates),
        "ms": 1000 / median(rates),
        "cpu": median(cpu),
        "peak_mib": peak,
        "seed": e.config.seed,
        "tick_rate": e.config.tick_rate,
    }
    if isinstance(e, Society):
        report = e.report()
        for name in ("weather_seconds", "ticks_per_second"):
            report.pop(name)
        result["digest"] = digest(report)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", choices=["rule", "evolved", "full", "reference"])
    parser.add_argument("--size", type=int, default=100)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(measure(args.worker, args.size)))
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    if not (ROOT / "champion.json").exists():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "neuroevolve",
                "--config",
                "configs/phase3.toml",
                "--evolve",
                str(ROOT / "champion.json"),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    cpu = platform.processor()
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0]
    meta = {
        "cpu": cpu,
        "threads": os.cpu_count(),
        "platform": platform.platform(),
        "python": sys.version,
        "numpy": version("numpy"),
        "pygame": version("pygame-ce"),
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source": digest(
            {
                str(p): p.read_text(encoding="utf8")
                for p in [
                    *Path("src").rglob("*.py"),
                    *Path("configs").glob("*.toml"),
                    Path(__file__),
                ]
            }
        ),
        "champion": digest(json.loads((ROOT / "champion.json").read_bytes())["champion"]),
    }
    rows = []
    for n in (100, 500, 1000):
        for work in ("rule", "evolved", "reference", "full"):
            output = subprocess.check_output(
                [sys.executable, __file__, "--worker", work, "--size", str(n)]
            )
            row = json.loads(output)
            if work == "full" and row["digest"] != rows[-1]["digest"]:
                raise RuntimeError("Reference divergence")
            rows.append(row)
            print(work, n, round(row["median_tps"], 2), flush=True)
            (ROOT / "matrix.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
