"""Regenerate tables and a fitness plot from SQLite observations only."""

import json
from math import sqrt
from pathlib import Path
from sqlite3 import Connection
from statistics import mean, stdev

from neuroevolve.research.manifest import MODES


def paired(values: list[float]) -> tuple[float | None, float | None]:
    """Mean within-run difference and its standard error across independent runs."""
    return (
        mean(values) if values else None,
        stdev(values) / sqrt(len(values)) if len(values) > 1 else None,
    )


def report(db: Connection, path: Path) -> None:
    if path.suffix.lower() != ".md":
        raise ValueError("Expected a Markdown output path")
    lines = [
        "# Controller comparison",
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
            values.append(scores["neural"][key] - scores[mode][key])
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
    path.parent.mkdir(parents=True, exist_ok=True)
    if curves:
        path.with_suffix(".svg").write_text(plot(curves), encoding="utf8")
        lines += ["", f"![Best training fitness]({path.stem}.svg)"]
    path.write_text("\n".join(lines) + "\n", encoding="utf8")


def plot(curves: list[tuple[int, list[float]]]) -> str:
    height = 330 + 24 * len(curves)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" font-size="14" fill="#20374a">',
        '<text x="65" y="25">Best training fitness by generation</text>',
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
