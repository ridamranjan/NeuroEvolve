"""Regenerate tables and a fitness plot from SQLite observations only."""

import json
import os
from math import isfinite, sqrt
from pathlib import Path
from sqlite3 import Connection
from statistics import mean, stdev
from tempfile import TemporaryDirectory

from neuroevolve.research.manifest import MODES
from neuroevolve.research.provenance import execution
from neuroevolve.research.validation import validate
from neuroevolve.storage.database import load_manifest
from neuroevolve.storage.replay import replay


def paired(values: list[float]) -> tuple[float | None, float | None]:
    """Mean within-run difference and its standard error across independent runs."""
    return (
        mean(values) if values else None,
        stdev(values) / sqrt(len(values)) if len(values) > 1 else None,
    )


REPORT_FORMAT = 2


def publish(path: Path, markdown: str, svg: str | None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    chart = path.with_suffix(".svg")
    with TemporaryDirectory(dir=path.parent) as directory:
        stage = Path(directory)
        (stage / "new.md").write_text(markdown, encoding="utf8")
        if svg is not None:
            (stage / "new.svg").write_text(svg, encoding="utf8")
        # Replace the chart first. If Markdown fails, return the prior chart.
        old = stage / "old.svg"
        if chart.exists() and (svg is not None or path.exists()):
            if not chart.is_file():
                raise ValueError("Chart destination must be a file")
            os.replace(chart, old)
        try:
            if svg is not None:
                os.replace(stage / "new.svg", chart)
            os.replace(stage / "new.md", path)
        except OSError:
            if old.exists():
                os.replace(old, chart)
            elif svg is not None:
                chart.unlink(missing_ok=True)
            raise


def report(db: Connection, path: Path, *, unverified: bool = False) -> None:
    own = not db.in_transaction
    if own:
        db.execute("BEGIN")
    try:
        render(db, path, unverified)
    finally:
        if own:
            db.rollback()


def render(db: Connection, path: Path, unverified: bool) -> None:
    if path.suffix.lower() != ".md":
        raise ValueError("Expected a Markdown output path")
    source = db.execute("PRAGMA database_list").fetchone()[2]
    if source and Path(source).resolve() in {path.resolve(), path.with_suffix(".svg").resolve()}:
        raise ValueError("Report cannot replace database")
    inventory = db.execute("SELECT id,status FROM runs ORDER BY rowid").fetchall()
    included = sum(status == "complete" for _, status in inventory)
    label = "UNVERIFIED" if unverified else "VERIFIED" if included else "STATUS"
    if included < len(inventory):
        label += " (partial)"
    method = (
        "Structural and numeric checks only"
        if unverified
        else "Deterministic replay of completed runs"
    )
    header = [
        f"# Controller comparison - {label}",
        "",
        f"Report format {REPORT_FORMAT}. {method}. Included {included}/{len(inventory)} runs.",
        "Replay checks internal consistency and cannot establish authorship.",
        "Missing or partial timings and unavailable standard errors are marked n/a.",
        "",
        "## Provenance",
        "",
        f"Verifier `{json.dumps(execution(), sort_keys=True)}`",
        "",
    ]
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='executions'").fetchone():
        for action, evidence in db.execute("SELECT action,evidence FROM executions ORDER BY id"):
            header.append(f"- {action} `{evidence}`")
    for run, status in inventory:
        try:
            m = load_manifest(db, run, execute=False)
            origin = dict(m.origin)
            origin.setdefault("source", "unknown (legacy)")
            header.append(f"- `{run}` {status}, origin `{json.dumps(origin, sort_keys=True)}`")
            if status == "complete":
                if unverified:
                    validate(db, m)
                else:
                    replay(db, run)
        except (TypeError, ValueError, KeyError, ArithmeticError, IndexError) as exc:
            raise ValueError(f"Run {run}: {exc}") from exc
    lines = [
        *header,
        "",
        "## Training",
        "",
        "| Seed | Generation | Best | Median | Diversity | Evaluations | Seconds | Trials/s |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    comparisons = [
        "",
        "## Held-out trials",
        "",
        "| Seed | Controller | Survival (s) | Efficiency | Fitness |",
        "| --- | --- | --- | --- | --- |",
    ]
    growth = []
    missing = []
    # Early version 1 databases recorded outcomes before timing was added.
    has_timing = db.execute("SELECT 1 FROM sqlite_master WHERE name='durations'").fetchone()
    diffs = {
        (mode, metric): []
        for mode in MODES[1:]
        for metric in ("survival_seconds", "fitness", "efficiency")
    }
    curves = []
    for run, manifest, status, error in db.execute("SELECT * FROM runs ORDER BY rowid"):
        settings = json.loads(manifest)["evolution"]
        seed = settings["seed"]
        if status != "complete":
            missing.append(f"- Seed {seed} — {status} {error or ''}")
            continue
        generations = [
            json.loads(row[0])
            for row in db.execute(
                "SELECT summary FROM generations WHERE run=? ORDER BY generation", (run,)
            )
        ]
        scores = {}
        by_map = {}
        for mode in MODES:
            rows = [
                json.loads(row[0])
                for row in db.execute(
                    "SELECT outcome FROM trials WHERE run=? AND phase='test' AND mode=? "
                    "ORDER BY seed",
                    (run, mode),
                )
            ]
            if [r["seed"] for r in rows] != sorted(settings["test_seeds"]):
                break
            by_map[mode] = rows
            scores[mode] = {
                k: mean(r[k] for r in rows) for k in ("survival_seconds", "efficiency", "fitness")
            }
        if len(scores) != 3 or len(generations) != settings["generations"]:
            missing.append(f"- Seed {seed} — incomplete observations")
            continue
        curves.append((seed, [g["best"] for g in generations]))
        durations = {}
        if has_timing:
            durations.update(
                db.execute("SELECT generation,seconds FROM durations WHERE run=?", (run,))
            )
        for g in generations:
            if "species" in g:
                sizes = ", ".join(
                    f"{r['id']} ({r['size']}, {r['age']}, {r['quota']})" for r in g["species"]
                )
                growth.append(
                    f"| {seed} | {g['generation']} | {g['hidden']:.2f} | "
                    f"{g['enabled']:.2f} | {sizes} |"
                )
            seconds = durations.get(g["generation"])
            if seconds is not None and (not isfinite(seconds) or seconds < 0):
                raise ValueError(f"Run {run}: invalid timing")
            timing = f"{seconds:.3f} | {g['evaluations'] / seconds:.2f}" if seconds else "n/a | n/a"
            diversity = format(g["diversity"], ".5f") if "diversity" in g else "n/a"
            lines.append(
                f"| {seed} | {g['generation']} | {g['best']:.5f} | {g['median']:.5f} | "
                f"{diversity} | {g['evaluations']} | {timing} |"
            )
        for mode, row in scores.items():
            comparisons.append(
                f"| {seed} | {mode} | {row['survival_seconds']:.2f} | "
                f"{row['efficiency']:.4f} | {row['fitness']:.4f} |"
            )
        for (mode, key), values in diffs.items():
            values.append(
                mean(a[key] - b[key] for a, b in zip(by_map["neural"], by_map[mode], strict=True))
            )
    if growth:
        lines += [
            "",
            "## Topology",
            "",
            "| Seed | Generation | Mean hidden | Mean enabled | Species ID (size, age, quota) |",
            "| --- | --- | --- | --- | --- |",
            *growth,
        ]
    lines += comparisons + [
        "",
        "## Paired differences",
        "",
        "Neural minus baseline, averaged within each run first.",
        "",
        "| Baseline | Metric | Independent runs | Mean difference | Standard error |",
        "| --- | --- | --- | --- | --- |",
    ]
    for (mode, key), values in diffs.items():
        avg, se = paired(values)
        cells = ["n/a" if v is None else f"{v:.5f}" for v in (avg, se)]
        lines.append(f"| {mode} | {key} | {len(values)} | {cells[0]} | {cells[1]} |")
    lines += ["", "## Excluded runs", "", *(missing or ["None"])]
    svg = None
    if curves:
        svg = plot(curves, label)
        lines += ["", f"![Best training fitness]({path.stem}.svg)"]
    else:
        lines = [*header, "", "## Excluded runs", "", *missing]
    publish(path, "\n".join(lines) + "\n", svg)


def plot(curves: list[tuple[int, list[float]]], label: str) -> str:
    height = 330 + 24 * len(curves)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" font-size="14" fill="#20374a">',
        f'<text x="65" y="25">{label} - Best training fitness by generation</text>',
    ]
    peak = max(1.0, max(max(ys) for _, ys in curves))
    for i in range(5):
        y = 270 - i * 55
        svg.append(
            f'<path d="M65 {y} H670" stroke="#dce4eb"/>'
            f'<text x="6" y="{y + 4}">{peak * i / 4:.2f}</text>'
        )
    n = len(curves[0][1])
    for j in range(0, n, max(1, (n + 14) // 15)):
        svg.append(f'<text x="{65 + 600 * j / max(1, n - 1)}" y="295">{j}</text>')
    for i, (seed, ys) in enumerate(curves):
        color = ("#00796b", "#ca5800", "#4a52ae", "#8d347e")[i % 4]
        points = [
            f"{65 + 600 * j / max(1, n - 1)},{270 - 220 * v / peak}" for j, v in enumerate(ys)
        ]
        coords = " ".join(points)
        svg.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="3" fill="none"/>')
        for point in points:
            x, y = point.split(",")
            svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        svg.append(f'<text x="65" y="{325 + i * 24}" fill="{color}">Seed {seed}</text>')
    return "".join(svg) + "</g></svg>"
