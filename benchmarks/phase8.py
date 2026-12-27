"""Run from the project root after installing NeuroEvolve."""

import json
from dataclasses import replace
from pathlib import Path

from neuroevolve.research.social import trial
from neuroevolve.simulation.social import Society, preset

if __name__ == "__main__":
    cfg, eco, climate, s = preset(Path("configs/phase8-group.toml"))
    for n in (20, 40, 80):
        e = Society(replace(cfg, initial_population=n), eco, climate, s)
        print(json.dumps({"population": n, **trial(e, 100)}))
