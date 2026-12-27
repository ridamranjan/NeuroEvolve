"""Run both experiment arms from scratch and measure them on this CPU."""

import json
import sys
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from statistics import mean
from time import perf_counter, process_time

from neuroevolve.core.engine import Engine
from neuroevolve.evolution.graph import REQUIRED
from neuroevolve.evolution.speciation import Individual
from neuroevolve.intelligence.graph import GraphController
from neuroevolve.research.manifest import Manifest, expand
from neuroevolve.storage.database import batch, connect, load_manifest, resume


def load_winner(path: Path, seed: int | None) -> Engine:
    """Open the selected graph in its first held-out scenario."""
    with closing(connect(path, readonly=True)) as db:
        matches = []
        for run, status in db.execute("SELECT id,status FROM runs"):
            m = load_manifest(db, run)
            if (
                m.neat
                and status == "complete"
                and (seed is None or m.config.evolution.seed == seed)
            ):
                matches.append(m)
        if len(matches) != 1:
            raise ValueError("Choose one completed graph run with --evolution-seed")
        m = matches[0]
        winner = resume(db, m).champion
        if not isinstance(winner, Individual):
            raise TypeError("No graph winner")
        return Engine(
            replace(m.config, seed=m.config.evolution.test_seeds[0]), GraphController(winner.genome)
        )


def measure(path: Path, manifests: list[Manifest]) -> dict:
    runs = []
    start = process_time()
    wall = perf_counter()
    with closing(connect(path, manifests)) as db:
        errors = batch(db)
        if errors:
            raise RuntimeError(str(errors))
        cpu = process_time() - start
        elapsed = perf_counter() - wall
        for m in manifests:
            state = resume(db, m)
            winner = state.champion
            assert winner is not None
            if isinstance(winner, Individual):
                policy = GraphController(winner.genome)
                hidden = len(winner.genome.nodes) - len(REQUIRED)
                edges = sum(e.enabled for e in winner.genome.edges)
            else:
                policy, _ = winner.genome.decode()
                hidden = sum(m.config.controller.hidden)
                edges = sum(w.size for w, _ in policy.layers)
            engine = Engine(m.config, policy)
            view = engine.observe(engine.creatures[0])
            policy.decide(view, engine.policy_rng)
            begin = perf_counter()
            for _ in range(5000):
                policy.decide(view, engine.policy_rng)
            latency = (perf_counter() - begin) * 1e6 / 5000
            trials = [
                r["outcome"] for r in state.rows if r["phase"] == "test" and r["mode"] == "neural"
            ]
            runs.append(
                {
                    "seed": m.config.evolution.seed,
                    "winner": winner.id,
                    "hidden": hidden,
                    "edges": edges,
                    "decision_us": latency,
                    "trials": len(state.rows),
                    "survival": mean(t["survival_seconds"] for t in trials),
                    "fitness": mean(t["fitness"] for t in trials),
                    "growth": [
                        (g["hidden"], g["enabled"], len(g["species"]))
                        for g in state.history
                        if "species" in g
                    ],
                }
            )
    return {
        "cpu_seconds": cpu,
        "wall_seconds": elapsed,
        "evaluations_per_second": sum(r["trials"] for r in runs) / elapsed,
        "runs": runs,
    }


def compare(folder: Path) -> dict:
    fixed, neat = [expand(Path(f"experiments/phase5-{name}.toml")) for name in ("fixed", "neat")]
    if any(
        a.neat or not b.neat or a != replace(b, neat=None) for a, b in zip(fixed, neat, strict=True)
    ):
        raise ValueError("Expected matched fixed and NEAT manifests")
    folder.mkdir(parents=True, exist_ok=False)
    result = {
        name: measure(folder / f"{name}.sqlite", arm)
        for name, arm in (("fixed", fixed), ("neat", neat))
    }
    (folder / "comparison.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply a new output folder")
    try:
        print(json.dumps(compare(Path(sys.argv[1]))))
    except (ValueError, RuntimeError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
