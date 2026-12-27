import json
from pathlib import Path

from neuroevolve.__main__ import main
from neuroevolve.simulation.ecosystem import Ecosystem
from neuroevolve.simulation.scenarios import load
from neuroevolve.visualization.renderer import SIZE, Renderer, fit, pg


def test_ecology_report_and_renderer(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    preset = Path("configs/phase6-mixed.toml")
    path = tmp_path / "out.json"
    main(["--ecosystem", str(preset), "--headless", "--ticks", "120", "--output", str(path)])
    saved = json.loads(path.read_text())
    engine = Ecosystem(*load(preset))
    pg.display.init()
    pg.font.init()
    try:
        view = Renderer(pg.display.set_mode(SIZE))
        camera = fit(engine)
        for _ in range(120):
            engine.step()
        for index in (None, engine.creatures[0].id):
            view.draw(engine, camera, index, True, 1, 60)
            pg.display.flip()
    finally:
        pg.display.quit()
        pg.font.quit()
    current = json.loads(json.dumps(engine.report()))
    for row in (saved, current):
        row.pop("ticks_per_second")
        assert row["population"] == row["initial_population"] + row["births"] - sum(
            row["deaths"].values()
        )
        assert abs(row["energy_residual"]) < 1e-8
    assert current == saved
    assert len({id(c.brain) for c in engine.creatures}) == len(engine.creatures)
