"""Release candidate regression and input contract."""

import json
from pathlib import Path

import pytest

from neuroevolve.__main__ import main
from neuroevolve.simulation.climate_cli import example
from neuroevolve.simulation.social import Society, preset
from neuroevolve.storage.climate import resume
from neuroevolve.visualization import renderer


@pytest.mark.parametrize(
    "args",
    [
        ["--ticks", "0"],
        ["--resume", "missing.bin"],
        ["--unknown"],
        ["--output", "x", "--checkpoint", "x"],
    ],
)
def test_demo_errors(args: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        main(["demo", *args])
    assert error.value.code == 2


def test_demo_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    main(["demo", "--headless", "--output", "example.json"])
    report = json.loads(Path("example.json").read_bytes())
    assert report["ticks"] == 120 and report["initial_population"] == 32
    assert len(report["footprints"]) == 3 and report["interactions"]
    with pytest.raises(SystemExit):
        main(["demo", "--headless", "--output", "example.json"])


def test_reference_and_resume(tmp_path: Path) -> None:
    checkpoint = tmp_path / "demo.bin"
    output = tmp_path / "report.json"
    main(["demo", "--headless", "--reference", "--ticks", "35", "--checkpoint", str(checkpoint)])
    restored = resume(checkpoint)
    optimized = Society(*preset(example()))
    reference = Society(*preset(example()))
    reference.reference_queries = True
    for tick in range(70):
        optimized.step()
        reference.step()
        assert optimized.decisions == reference.decisions
        assert optimized.memory == reference.memory
        assert optimized.messages == reference.messages
        if tick >= 35:
            restored.step()
            assert restored.decisions == optimized.decisions
    assert optimized.history == reference.history == restored.history
    main(
        [
            "demo",
            "--resume",
            str(checkpoint),
            "--headless",
            "--ticks",
            "35",
            "--output",
            str(output),
        ]
    )
    report = json.loads(output.read_bytes())
    assert report["ticks"] == 70
    assert report["interactions"] == json.loads(json.dumps(optimized.history))


def test_demo_controls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pg = renderer.pg

    def key(k: int) -> object:
        return pg.event.Event(pg.KEYDOWN, key=k)

    frames = iter(
        [
            [key(pg.K_SPACE), key(pg.K_n), key(pg.K_EQUALS), pg.event.Event(pg.MOUSEWHEEL, y=1)],
            [key(pg.K_r), key(pg.K_HOME), key(pg.K_MINUS)],
            [key(pg.K_n)],
            [key(pg.K_ESCAPE)],
        ]
    )
    seen = []
    original = renderer.Renderer.draw

    def draw(
        self: renderer.Renderer,
        e: Society,
        camera: renderer.Camera,
        selected: int | None,
        paused: bool,
        speed: float,
        fps: float,
    ) -> None:
        seen.append((e.ticks, paused, speed, camera.scale, len(e.history)))
        original(self, e, camera, selected, paused, speed, fps)

    monkeypatch.setattr(pg.event, "get", lambda: next(frames))
    monkeypatch.setattr(renderer.Renderer, "draw", draw)
    main(["demo"])
    assert [r[:3] for r in seen] == [(1, True, 2), (0, True, 1), (1, True, 1)]
    assert seen[0][3] > seen[1][3] and seen[1][4] == 0


def test_experiment_cli_metadata(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    from importlib.metadata import version

    from neuroevolve.research.provenance import SOFTWARE

    assert version("neuroevolve") == SOFTWARE["neuroevolve"]
    args = [
        "experiment",
        "batch",
        str(tmp_path / "db"),
        "--manifest",
        "experiments/phase5-fixed.toml",
        "--stop-after",
        "1",
    ]
    main(args)
    capsys.readouterr()
    main(["experiment", "inspect", args[2]])
    records = [json.loads(r) for r in capsys.readouterr().out.splitlines()]
    assert records[0]["origin"] == SOFTWARE and records[0]["status"] == "paused"
    with pytest.raises(SystemExit, match="2"):
        main(["experiment", "replay", args[2], "--unverified"])
