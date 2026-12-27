"""Run directly after building a wheel. Requires the offline wheel directory."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

VISUAL = """
from pathlib import Path
import sys
import pygame as pg
from neuroevolve.__main__ import main
from neuroevolve.simulation.climate_cli import example
assert Path(sys.prefix) in example().parents
assert Path(sys.prefix) in Path(sys.modules["neuroevolve"].__file__).parents
frames = iter([[pg.event.Event(pg.KEYDOWN,key=pg.K_n)], [], [pg.event.Event(pg.QUIT)]])
pg.event.get = lambda: next(frames)
main(["demo"])
"""


def verify() -> None:
    root = Path("data/phase-10").resolve()
    (wheel,) = (root / "dist").glob("neuroevolve-*.whl")
    from neuroevolve.research.provenance import SOFTWARE

    with ZipFile(wheel) as archive:
        assets = {"phase6-mixed.toml", "phase9-demo.toml", "phase9-weather.toml", "RELEASE.md"}
        expected = {f"neuroevolve-0.1.0.data/data/share/neuroevolve/{n}" for n in assets}
        assert expected.issubset(archive.namelist())
        for name in archive.namelist():
            if name in expected:
                continue
            assert not {"data", "docs", "tests", ".git", "__pycache__"} & set(Path(name).parts)
            assert (
                name.startswith("neuroevolve/") and name.endswith(".py")
            ) or ".dist-info/" in name
        assert any(n.endswith("/LICENSE.md") for n in archive.namelist())
    env = {
        **os.environ,
        "PIP_NO_INDEX": "1",
        "SDL_VIDEODRIVER": "dummy",
        "PYGAME_HIDE_SUPPORT_PROMPT": "1",
        "PYTHONNOUSERSITE": "1",
    }
    env.pop("PYTHONPATH", None)
    with TemporaryDirectory(prefix="neuroevolve-rc-") as tmp:
        cwd = Path(tmp).resolve()
        assert not cwd.is_relative_to(Path.cwd())

        def run(*args: Path | str) -> str:
            return subprocess.check_output(args, cwd=cwd, env=env, text=True)

        run(sys.executable, "-I", "-m", "venv", "env")
        scripts = cwd / "env" / ("Scripts" if os.name == "nt" else "bin")
        suffix = ".exe" if os.name == "nt" else ""
        python = scripts / ("python" + suffix)
        cli = scripts / ("neuroevolve" + suffix)
        run(
            python,
            "-I",
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            root / "wheels",
            wheel,
        )
        run(python, "-I", "-m", "pip", "check")
        env["PATH"] = str(scripts)
        metadata = json.loads(
            run(
                python,
                "-I",
                "-c",
                "import json; from neuroevolve.research.provenance import execution; "
                "print(json.dumps(execution()))",
            )
        )
        assert metadata["revision"] is None and metadata["dirty"] is None
        for key in ("neuroevolve", "source", "protocol", "python"):
            assert metadata["software"][key] == SOFTWARE[key]
        assert json.loads(run(python, "-I", "-c", VISUAL))["ticks"] == 1
        run(cli, "demo", "--headless", "--ticks", "35", "--checkpoint", "state.bin")
        run(
            cli,
            "demo",
            "--headless",
            "--resume",
            "state.bin",
            "--ticks",
            "45",
            "--output",
            "run.json",
        )
        run(cli, "demo", "--reference", "--headless", "--ticks", "80", "--output", "ref.json")

        def report(name: str) -> dict:
            result = json.loads((cwd / name).read_bytes())
            for timing in ("weather_seconds", "ticks_per_second"):
                result.pop(timing)
            return result

        assert report("run.json") == report("ref.json")
        run(cli, "social", "pair", "--ticks", "20", "--seeds", "49", "50", "--output", "pair.json")
        pair = json.loads((cwd / "pair.json").read_bytes())
        assert len(pair["runs"]) == 2 and len(pair["runs"][0]) == 6
        (cwd / "tiny.toml").write_text(
            "[simulation]\ninitial_population=1\n[evolution]\nticks=4\ngenerations=2\n"
        )
        (cwd / "plan.toml").write_text(
            '[experiment]\nversion=1\nconfig="tiny.toml"\nseeds=[42]\nvalidation=[20]\ninterval=10\n'
        )
        run(cli, "experiment", "batch", "test.db", "--manifest", "plan.toml", "--stop-after", "5")
        run(cli, "experiment", "resume", "test.db")
        run(cli, "experiment", "replay", "test.db")
        run(cli, "experiment", "report", "test.db", "--output", "verified.md")
        assert "VERIFIED" in (cwd / "verified.md").read_text(encoding="utf8")
        print("Isolated wheel, SDL demo, checkpoint, reference and paired report passed.")


if __name__ == "__main__":
    verify()
