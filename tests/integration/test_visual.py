"""Run a real frame through SDL's dummy display without opening a window."""

from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine
from neuroevolve.visualization import renderer
from neuroevolve.visualization.renderer import pg


def test_visual_step_matches_headless(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    config = SimulationConfig(initial_population=10)
    visual, headless = Engine(config), Engine(config)
    camera = renderer.fit(visual)
    creature = visual.creatures[0]
    point = camera.project(creature.x, creature.y)
    assert renderer.pick(visual, camera, point) == creature.id
    events = iter(
        [
            [
                pg.event.Event(pg.KEYDOWN, key=pg.K_n),
                pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=point),
            ],
            [],
            [pg.event.Event(pg.QUIT)],
        ]
    )
    monkeypatch.setattr(pg.event, "get", lambda: next(events))
    renderer.run(visual)
    headless.step()
    assert visual.ticks == 1
    assert visual.creatures == headless.creatures
    assert visual.world.objects == headless.world.objects
    assert visual.world.rng.getstate() == headless.world.rng.getstate()
    for _ in range(10):
        visual.step()
        headless.step()
    assert visual.creatures == headless.creatures
