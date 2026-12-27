"""Opt-in CPU profile and offscreen rendering/storage measurements for Phase 9."""

import cProfile
import json
import os
import pstats
from collections.abc import Callable
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from phase9 import ROOT, build

from neuroevolve.storage.climate import resume, save


def sample(operation: Callable[[], object]) -> dict:
    operation()
    times = []
    for _ in range(5):
        start = perf_counter()
        operation()
        times.append((perf_counter() - start) * 1000)
    return {"median_ms": median(times), "times_ms": times}


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    results = {}
    for mode in ("reference", "full"):
        e = build(mode, 500)
        for _ in range(5):
            e.step()
        profile = cProfile.Profile()
        with profile:
            for _ in range(10):
                e.step()
        profile.dump_stats(str(ROOT / f"{mode}.prof"))
        stats = pstats.Stats(profile).strip_dirs()
        results[mode] = {"total": stats.total_tt}
        for (file, _, name), (_, calls, own, total, _) in stats.stats.items():
            if name in ("nearby", "centers", "neighbours", "forward", "step", "interact", "choose"):
                results[mode][f"{file}/{name}"] = [calls, own, total]

    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    from neuroevolve.visualization.renderer import SIZE, Renderer, fit, pg

    pg.font.init()
    canvas = Renderer(pg.Surface(SIZE))
    camera = fit(e)
    results["frame"] = sample(lambda: canvas.draw(e, camera, 0, True, 1, 60))
    with TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp) / "profile.bin"
        results["save"] = sample(lambda: save(e, path))
        results["restore"] = sample(lambda: resume(path))
        results["bytes"] = path.stat().st_size
    (ROOT / "profile.json").write_text(json.dumps(results, indent=2))
    print(results)


if __name__ == "__main__":
    main()
