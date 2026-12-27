"""Interactive driver. Only event handling and the fixed-step loop issue engine commands."""

import math
import os
from dataclasses import fields

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame as pg

from neuroevolve.core.engine import Engine
from neuroevolve.visualization.camera import Camera

VIEW = (900, 560)
SIZE = (1180, 660)
BIOMES = (("Forest", "#214b40"), ("Grassland", "#506637"), ("Desert", "#92683f"))
COLORS = {"food": "#bdff76", "water": "#63ceff", "rock": "#a59d99"}
TERRAIN = {
    **{name.lower(): color for name, color in BIOMES},
    "wetland": "#326a70",
    "tundra": "#8fa9b5",
    "mountain": "#685e72",
    "river": "#17528c",
    "cliff": "#342f3a",
    "rock": "#45474a",
}
ROLES = {"herbivore": "#d8ff91", "carnivore": "#ff856e", "carcass": "#bc768e"}
INK = "#edf6f3"
MUTED = "#adc3c4"
ACCENT = "#67ebc1"


def fit(engine: Engine) -> Camera:
    return Camera.fit(engine.config.world_width, engine.config.world_height, VIEW)


def pick(engine: Engine, camera: Camera, point: tuple[int, int]) -> int | None:
    nearest = math.inf
    selected = None
    for creature in engine.creatures:
        distance = math.dist(point, camera.project(creature.x, creature.y))
        if distance <= max(9, creature.genome.radius * camera.scale) and distance < nearest:
            nearest = distance
            selected = creature.id
    return selected


class Renderer:
    def __init__(self, screen: pg.Surface):
        self.screen = screen
        self.font = pg.font.Font(None, 21)
        self.title = pg.font.Font(None, 28)

    def text(self, x: int, y: int, value: str, color: str = INK, large: bool = False) -> None:
        font = self.title if large else self.font
        self.screen.blit(font.render(value, True, color), (x, y))

    def draw(
        self,
        engine: Engine,
        camera: Camera,
        selected: int | None,
        paused: bool,
        speed: float,
        fps: float,
    ) -> None:
        screen = self.screen
        screen.fill("#101920")
        screen.set_clip((0, 0, *VIEW))
        width, height = engine.config.world_width, engine.config.world_height
        ecology = hasattr(engine, "eco")
        weather = getattr(engine, "weather", None)
        if ecology:
            world = engine.world
            for (i, j), biome in world.tiles.items():
                terrain = world.barriers.get((i, j), biome)
                x, y = camera.project(i * world.dx, j * world.dy)
                right, bottom = camera.project((i + 1) * world.dx, (j + 1) * world.dy)
                pg.draw.rect(screen, TERRAIN[terrain], (x, y, right - x, bottom - y))
                if weather and weather.tick >= 0:
                    v = weather.local[i, j]
                    for inset, (level, color) in enumerate(
                        ((v.drought, "#ffc957"), (v.flood, "#47ceff"), (v.fire, "#ff5435"))
                    ):
                        if level:
                            rect = pg.Rect(x, y, right - x, bottom - y).inflate(
                                -6 * inset, -6 * inset
                            )
                            pg.draw.rect(screen, color, rect, 1 + round(2 * level))
                if world.tiles.get((i - 1, j)) != biome:
                    pg.draw.line(screen, "#b0c9bd", (x, y), (x, bottom))
                if world.tiles.get((i, j - 1)) != biome:
                    pg.draw.line(screen, "#b0c9bd", (x, y), (right, y))
            for body in engine.carcasses.values():
                pg.draw.circle(
                    screen,
                    ROLES["carcass"],
                    camera.project(body.x, body.y),
                    max(3, round(4 * camera.scale)),
                )
        else:
            for i, (_, color) in enumerate(BIOMES):
                x, y = camera.project(i * width / 3, 0)
                right, bottom = camera.project((i + 1) * width / 3, height)
                pg.draw.rect(screen, color, (x, y, right - x, bottom - y))

        for obj in engine.world.objects:
            if ecology and obj.kind == "rock":
                continue
            if obj.available:
                pg.draw.circle(
                    screen,
                    COLORS[obj.kind],
                    camera.project(obj.x, obj.y),
                    max(2, round(obj.radius * camera.scale)),
                )

        inspected = None
        for c in engine.creatures:
            x, y = camera.project(c.x, c.y)
            r = max(3, round(c.genome.radius * camera.scale))
            if c.id == selected:
                inspected = c
                pg.draw.circle(screen, "#ffdc72", (x, y), r + 5, 2)
            pg.draw.circle(screen, "#172327", (x, y), r + 1)
            pg.draw.circle(screen, ROLES[c.role] if ecology else INK, (x, y), r)
            tip = (x + math.cos(c.heading) * (r + 3), y + math.sin(c.heading) * (r + 3))
            pg.draw.line(screen, "#172327", (x, y), tip, 2)
        if weather and weather.tick >= 0:
            from neuroevolve.world.weather import SEASONS

            day, season, light, _ = weather.calendar(weather.tick)
            events = "  ".join(
                f"{weather.settings.events[i].kind} {level:.0%}"
                for i, level in weather.active.items()
            )
            pg.draw.rect(screen, "#192930", (0, 0, 900, 28))
            self.text(12, 5, f"Day {day + 1}   {SEASONS[season]}   Light {light:.0%}    {events}")
        screen.set_clip(None)

        pg.draw.rect(screen, "#192930", (900, 0, 280, SIZE[1]))
        self.text(920, 18, "NeuroEvolve", ACCENT, True)
        status = "Paused" if paused else "Running"
        self.text(920, 50, f"{status}   {speed:g}x    Tick {engine.ticks}")
        m = engine.metrics
        self.text(920, 78, f"Alive {len(engine.creatures)}     Deaths {m.deaths}")
        self.text(920, 102, f"Meals {m.food}     Drinks {m.water}")
        self.text(920, 126, f"{fps:.0f} FPS    {m.ticks_per_second:.0f} ticks/s (compute)", MUTED)
        pg.draw.line(screen, "#395057", (920, 160), (1160, 160))
        if ecology:
            count = sum(c.role == "herbivore" for c in engine.creatures)
            self.text(
                920,
                142,
                f"Herb {count}   Carn {len(engine.creatures) - count}   Births {engine.log.births}",
                ACCENT,
            )
        if inspected is None:
            hint = "Click a creature to inspect" if selected is None else "Creature has died"
            self.text(920, 182, hint, ACCENT)
            if ecology:
                for i, (name, color) in enumerate({**TERRAIN, **ROLES}.items()):
                    pg.draw.circle(screen, color, (930, 235 + i * 27), 7)
                    self.text(950, 228 + i * 27, name.capitalize())
        else:
            c = inspected
            self.text(920, 179, f"Creature #{c.id}     {c.age:.1f} s", ACCENT, True)
            self.text(920, 211, f"Energy {c.energy:.1f}    Water {c.hydration:.1f}")
            self.text(920, 236, f"Health {c.health:.1f}")
            if ecology:
                biome = engine.world.tiles[engine.world.cell(c.x, c.y)]
                self.text(1040, 236, biome.capitalize(), MUTED)
                self.text(
                    920, 258, f"{c.role.capitalize()}   Born {c.born}   Line {c.lineage}", ACCENT
                )
                self.text(920, 279, "Parents   " + (" + ".join(map(str, c.parents)) or "Founder"))
                entries = [
                    (f.name, getattr(group, f.name))
                    for group in (c.genome, c.traits)
                    for f in fields(group)
                ]
                for i, (name, value) in enumerate(entries):
                    self.text(920, 303 + i * 16, name.replace("_", " ").capitalize(), MUTED)
                    self.text(1100, 303 + i * 16, f"{value:.4g}")
            else:
                self.text(920, 273, "GENOME", ACCENT)
                for i, field in enumerate(fields(c.genome)):
                    self.text(920, 300 + i * 22, field.name.replace("_", " ").capitalize(), MUTED)
                    self.text(1100, 300 + i * 22, f"{getattr(c.genome, field.name):.4g}")

        if inspected is not None and inspected.id in engine.decisions:
            if getattr(engine, "social", None) and engine.social.enabled:
                uid = inspected.id
                memory = " ".join(f"{x:+.2f}" for x in engine.memory[uid]) or "off"
                packet = engine.messages.get(uid)
                token = packet[1] if packet else "silent"
                pg.draw.rect(screen, "#192930", (0, 480, 900, 80))
                self.text(12, 484, f"Memory   {memory}     Outgoing   {token}", ACCENT)
                for line, event in enumerate(engine.latest(uid)):
                    detail = f"Tick {event['tick']}   {event['kind']}   #{event['sender']}"
                    if event["receiver"] is not None:
                        detail += f" to #{event['receiver']}"
                    if "token" in event:
                        detail += f"   token {event['token']}"
                    if "cost" in event:
                        detail += f"   cost {event['cost']:.3f}"
                    self.text(12, 507 + line * 17, detail)
            trace = engine.decisions[inspected.id]
            v = trace.inputs
            mode = engine.config.controller.mode
            label = "Neural (untrained)" if mode == "neural" else mode.capitalize()
            if ecology and mode == "neural":
                label = "Neural"
            if engine.custom_controller and mode == "neural":
                label = "Neural (loaded)"
            self.text(18, 568, label + "  /  Inputs", ACCENT)
            self.text(18, 590, f"Energy {v.energy:.2f}   Water {v.hydration:.2f}")
            self.text(18, 612, f"Health {v.health:.2f}   Blocked {int(v.blocked)}")
            if weather:
                self.text(18, 635, f"Local rain {v.rain:.0%}   Warming {v.warming:.0%}", MUTED)
            else:
                self.text(18, 635, "Click empty space for controls", MUTED)
            self.text(276, 568, "Target     Range     Angle / pi", ACCENT)
            for i, kind in enumerate(("food", "water", "rock")):
                seen, distance, angle = v[4 + 3 * i : 7 + 3 * i]
                y = 590 + i * 22
                self.text(276, y, kind.capitalize())
                self.text(355, y, f"{distance:.2f}" if seen else "Absent", MUTED)
                if seen:
                    self.text(443, y, f"{angle:+.2f}")
            if trace.executed.rest:
                state = "Resting"
            elif trace.executed.throttle > 1e-8:
                state = "Moving"
            elif trace.requested.throttle:
                state = "Blocked"
            else:
                state = "Turning" if trace.executed.turn else "Idle"
            self.text(536, 568, state, ACCENT)
            for i, name in enumerate(("Turn", "Move", "Eat", "Drink", "Rest")):
                self.text(638 + i * 51, 568, name, ACCENT)
            for y, name, action in (
                (596, "Requested", trace.requested),
                (622, "Executed", trace.executed),
            ):
                self.text(536, y, name, MUTED)
                for i, value in enumerate(action):
                    self.text(638 + i * 51, y, str(int(value)) if i in (2, 3) else f"{value:.2f}")
            return

        legend = (*ROLES.items(), *COLORS.items()) if ecology else (*BIOMES, *COLORS.items())
        for i, (name, color) in enumerate(legend):
            x = 24 + i * 144
            pg.draw.circle(screen, color, (x, 583), 7)
            self.text(x + 15, 576, name.capitalize())
        self.text(
            18,
            603,
            "Space   Pause / resume         N   Step         +/-   Speed         "
            "R   Reset seed         Esc   Quit",
        )
        self.text(
            18,
            630,
            "Left click   Inspect         Right drag   Pan         Wheel   Zoom"
            "         Home   Fit world",
            MUTED,
        )


def run(engine: Engine) -> None:
    try:
        pg.display.init()
        pg.font.init()
        pg.display.set_caption("NeuroEvolve")
        renderer = Renderer(pg.display.set_mode(SIZE))
        clock = pg.time.Clock()
        camera = fit(engine)
        selected = None
        paused = False
        speed = 1.0
        pending = 0.0
        while True:
            elapsed = clock.tick(60) / 1000
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                if event.type == pg.KEYDOWN:
                    match event.key:
                        case pg.K_ESCAPE:
                            return
                        case pg.K_SPACE:
                            paused = not paused
                        case pg.K_n:
                            paused = True
                            engine.step()
                        case pg.K_r:
                            engine.reset()
                            selected = None
                            pending = elapsed = 0.0
                        case pg.K_HOME:
                            camera = fit(engine)
                        case pg.K_EQUALS | pg.K_PLUS | pg.K_KP_PLUS:
                            speed = min(8, speed * 2)
                        case pg.K_MINUS | pg.K_KP_MINUS:
                            speed = max(0.25, speed / 2)
                elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    if pg.Rect(0, 0, *VIEW).collidepoint(event.pos):
                        selected = pick(engine, camera, event.pos)
                elif event.type == pg.MOUSEMOTION and event.buttons[2]:
                    camera.left += event.rel[0]
                    camera.top += event.rel[1]
                elif event.type == pg.MOUSEWHEEL:
                    ratio = camera.scale / fit(engine).scale
                    target = max(0.25, min(16, ratio * 1.2**event.y))
                    camera.zoom(pg.mouse.get_pos(), target / ratio)

            if not paused:
                pending += elapsed * engine.config.tick_rate * speed
                # Slow down under load instead of accumulating unbounded catch-up work.
                steps = min(int(pending), 12)
                pending %= 1
                for _ in range(steps):
                    engine.step()
            renderer.draw(engine, camera, selected, paused, speed, clock.get_fps())
            pg.display.flip()
    except pg.error as exc:
        raise RuntimeError(f"Pygame display error: {exc}") from exc
    finally:
        pg.display.quit()
        pg.font.quit()
