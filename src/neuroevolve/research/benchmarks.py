"""Measure checkpoint I/O in a temporary database using a saved run manifest."""

import json
import sys
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from neuroevolve.storage.database import connect, load_manifest, resume, save


def measure(path: Path) -> dict:
    with closing(connect(path)) as source:
        run = source.execute("SELECT id FROM runs ORDER BY rowid LIMIT 1").fetchone()[0]
        m = load_manifest(source, run)
        retained = source.execute("SELECT sum(length(state)) FROM points").fetchone()[0]
        observations = source.execute("SELECT sum(length(outcome)) FROM trials").fetchone()[0]
        summaries = source.execute("SELECT sum(length(summary)) FROM generations").fetchone()[0]
    writes = []
    reads = []
    sizes = []
    with (
        TemporaryDirectory(dir=path.parent) as folder,
        closing(connect(Path(folder) / "sample.db", [m])) as db,
    ):
        session = resume(db, m)
        for _ in range(413):
            session.step()
        for _ in range(5):
            session.step()
            start = perf_counter()
            save(db, session, "paused")
            writes.append(1000 * (perf_counter() - start))
            start = perf_counter()
            session = resume(db, m)
            reads.append(1000 * (perf_counter() - start))
            sizes.append(
                db.execute(
                    "SELECT length(state) FROM points ORDER BY tick DESC LIMIT 1"
                ).fetchone()[0]
            )
    return {
        "checkpoint_bytes": median(sizes),
        "save_ms": median(writes),
        "restore_ms": median(reads),
        "database_bytes": path.stat().st_size,
        "checkpoint_total": retained,
        "observations_and_summaries_bytes": observations + summaries,
    }


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1]))))
