"""A tick-addressable Phase 3 run. No storage calls in simulation steps."""

from collections import deque
from dataclasses import asdict, replace
from random import Random

from neuroevolve.core.engine import Engine
from neuroevolve.evolution.fitness import Outcome
from neuroevolve.evolution.genome import Chromosome
from neuroevolve.evolution.selection import Candidate
from neuroevolve.research.evolution import finish_generation, inherited, outcome, summarize
from neuroevolve.research.manifest import MODES, Manifest


class Session:
    def __init__(self, manifest: Manifest):
        self.manifest = manifest
        self.config = manifest.config
        self.settings = self.config.evolution
        root = Random(self.settings.seed)
        init, self.selection, self.mutation = (Random(root.getrandbits(128)) for _ in range(3))
        self.cohort = [
            Candidate(i, Chromosome.sample(self.config, init))
            for i in range(self.settings.population)
        ]
        self.champion: Candidate | None = None
        self.best = -1.0
        self.history: list[dict] = []
        self.rows: list[dict] = []
        self.phase = "train"
        self.index = 0
        self.tick = 0
        self.engine: Engine | None = self.start_trial()

    @property
    def seeds(self) -> tuple[int, ...]:
        return {
            "train": self.settings.train_seeds,
            "validation": self.manifest.validation,
            "test": self.settings.test_seeds,
        }[self.phase]

    def trial(self) -> tuple[Candidate, str, int]:
        pos, offset = divmod(self.index, len(self.seeds))
        if self.phase == "train":
            return self.cohort[pos], "neural", self.seeds[offset]
        assert self.champion is not None
        return self.champion, MODES[pos], self.seeds[offset]

    def start_trial(self) -> Engine:
        candidate, mode, seed = self.trial()
        config, network = inherited(self.config, candidate.genome)
        scenario = replace(
            config,
            seed=seed,
            initial_population=1,
            controller=replace(config.controller, mode=mode),
        )
        return Engine(scenario, network if mode == "neural" else None)

    def step(self) -> None:
        engine = self.engine
        if engine is None:
            raise ValueError("Run already finished")
        for event in self.manifest.inputs:
            if event.tick == engine.ticks:
                world = engine.world
                obj = world.objects[len(world.objects) - self.config.initial_food + event.food]
                world._regrowing = deque((t, o) for t, o in world._regrowing if o is not obj)
                obj.available = event.available
        engine.step()
        self.tick += 1
        if engine.creatures and engine.ticks < self.settings.ticks:
            return
        candidate, mode, _ = self.trial()
        self.rows.append(
            {
                "phase": self.phase,
                "generation": len(self.history),
                "candidate": candidate.id,
                "mode": mode,
                "outcome": asdict(outcome(engine)),
            }
        )
        self.index += 1
        count = len(self.cohort) if self.phase == "train" else len(MODES)
        if self.index == count * len(self.seeds):
            if self.phase == "train":
                self.finish()
            else:
                self.phase = "test" if self.phase == "validation" else "complete"
            self.index = 0
        self.engine = None if self.phase == "complete" else self.start_trial()

    def finish(self) -> None:
        n = len(self.seeds)
        rows = self.rows[-self.index :]
        scores = {
            c.id: summarize([Outcome(**r["outcome"]) for r in rows[i * n : (i + 1) * n]])
            for i, c in enumerate(self.cohort)
        }
        summary, self.cohort, leader = finish_generation(
            self.config, len(self.history), self.cohort, scores, self.selection, self.mutation
        )
        self.history.append(summary)
        if summary["best"] > self.best:
            self.champion = leader
            self.best = summary["best"]
        if len(self.history) == self.settings.generations:
            self.phase = "validation"
