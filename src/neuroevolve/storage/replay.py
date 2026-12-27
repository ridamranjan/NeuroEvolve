from sqlite3 import Connection
from time import perf_counter

from neuroevolve.research.manifest import digest, encode
from neuroevolve.storage.checkpoints import restore, snapshot
from neuroevolve.storage.database import load_manifest


def replay(db: Connection, run: str) -> dict:
    m = load_manifest(db, run)
    points = db.execute("SELECT tick,state,checksum FROM points WHERE run=? ORDER BY tick", (run,))
    first = points.fetchone()
    if first is None or first[0] != 0:
        raise ValueError("Missing initial checkpoint")
    s = restore(m, first[1], first[2])
    start = perf_counter()
    count = 1
    if s.tick != 0:
        raise ValueError("Incorrect replay origin")
    previous = 0
    for tick, blob, expected in points:
        if tick - previous > m.interval:
            raise ValueError("Missing verification point")
        previous = tick
        while s.tick < tick:
            s.step()
        if digest(snapshot(s)) != expected:
            raise ValueError(f"Replay mismatch for {run} at tick {tick}")
        if blob is not None:
            restore(m, blob, expected)
        count += 1
    status = db.execute("SELECT status FROM runs WHERE id=?", (run,)).fetchone()[0]
    if status == "complete" and s.engine is not None:
        raise ValueError("Incomplete replay")
    stored = db.execute(
        "SELECT generation,summary FROM generations WHERE run=? ORDER BY generation", (run,)
    )
    if stored.fetchall() != [(g["generation"], encode(g).decode()) for g in s.history]:
        raise ValueError("Generation records differ from replay")
    trials = db.execute("SELECT phase,candidate,mode,seed,outcome FROM trials WHERE run=?", (run,))
    if set(trials) != {
        (r["phase"], r["candidate"], r["mode"], r["outcome"]["seed"], encode(r["outcome"]).decode())
        for r in s.rows
    }:
        raise ValueError("Trial records differ from replay")
    return {
        "run": run,
        "ticks": s.tick,
        "points": count,
        "ticks_per_second": s.tick / (perf_counter() - start),
    }
