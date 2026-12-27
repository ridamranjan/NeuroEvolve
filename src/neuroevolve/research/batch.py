import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from neuroevolve.research.analysis import report
from neuroevolve.research.manifest import expand
from neuroevolve.storage.database import batch, connect
from neuroevolve.storage.replay import replay


def command(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="neuroevolve experiment")
    parser.add_argument("action", choices=("batch", "resume", "replay", "report", "inspect"))
    parser.add_argument("database", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument(
        "--stop-after", type=int, help="Pause after this many additional engine ticks"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--unverified", action="store_true", help="Validate without replay (report only)"
    )
    args = parser.parse_args(argv)
    if args.unverified and args.action != "report":
        parser.error("--unverified requires report")
    if (args.action == "batch") != (args.manifest is not None):
        parser.error("Supply --manifest only for batch")
    if (args.action == "report") != (args.output is not None):
        parser.error("Supply --output only for report")
    if args.stop_after is not None and args.action not in ("batch", "resume"):
        parser.error("Only batch and resume support --stop-after")
    try:
        manifests = expand(args.manifest) if args.manifest else None
        with closing(
            connect(
                args.database, manifests, readonly=args.action in ("report", "replay", "inspect")
            )
        ) as db:
            if args.action == "inspect":
                from neuroevolve.research.provenance import SOFTWARE
                from neuroevolve.storage.database import load_manifest

                for run, status in db.execute("SELECT id,status FROM runs ORDER BY rowid"):
                    manifest = load_manifest(db, run, execute=False)
                    mismatch = None
                    try:
                        manifest.compatible()
                    except ValueError as exc:
                        mismatch = str(exc)
                    print(
                        json.dumps(
                            {
                                "run": run,
                                "status": status,
                                "current": SOFTWARE,
                                "origin": dict(manifest.origin),
                                "incompatible": mismatch,
                                "schema": db.execute("PRAGMA user_version").fetchone()[0],
                            }
                        )
                    )
            elif args.action == "report":
                report(db, args.output, unverified=args.unverified)
            elif args.action == "replay":
                for run, status in db.execute("SELECT id,status FROM runs ORDER BY rowid"):
                    if status in ("pending", "failed"):
                        print(json.dumps({"run": run, "skipped": status}))
                    else:
                        print(json.dumps(replay(db, run)))
            else:
                failures = batch(db, args.stop_after)
                print(json.dumps(db.execute("SELECT id,status,error FROM runs").fetchall()))
                if failures:
                    parser.error(str(failures))
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        sqlite3.Error,
        OSError,
        OverflowError,
    ) as exc:
        parser.error(str(exc))
