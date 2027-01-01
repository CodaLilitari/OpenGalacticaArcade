"""Desktop host. Fixed-rate input, a resizable tube and local film playback."""

from __future__ import annotations

import os
from time import perf_counter

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg

from deck import FPS, Deck
from engine import Flight, controls
from monitor import Monitor
from speaker import Speaker

STEP = float(1 / (2 * FPS))


class Pilot:
    def __init__(self, mouse):
        self.mouse = mouse
        self.joy = None
        if pg.joystick.get_count():
            self.connect(0)
        self.grab(True)

    def grab(self, active):
        pg.event.set_grab(self.mouse and active)
        pg.mouse.set_visible(not self.mouse or not active)
        pg.mouse.get_rel()

    def connect(self, index):
        if self.joy is None:
            try:
                self.joy = pg.joystick.Joystick(index)
            except pg.error:
                self.joy = None

    def remove(self, identifier):
        if self.joy and self.joy.get_instance_id() == identifier:
            self.joy = None

    def read(self, pressed, clicks):
        state = pg.key.get_pressed()
        buttons = pg.mouse.get_pressed()
        joy = self.joy

        def down(*codes):
            return any(state[n] or n in pressed for n in codes)

        def axis(i):
            if joy is None or joy.get_numaxes() <= i:
                return 0
            a = joy.get_axis(i)
            return (1 if a > 0 else -1) * max(0.0, min(1.0, (abs(a) - 0.18) / 0.82))

        def pad(i):
            return bool(joy and i < joy.get_numbuttons() and joy.get_button(i))

        x, y = axis(0), axis(1)
        if joy and joy.get_numhats():
            hx, hy = joy.get_hat(0)
            x, y = hx or x, -hy or y
        if down(pg.K_LEFT, pg.K_a):
            x = -1
        if down(pg.K_RIGHT, pg.K_d):
            x = 1
        if down(pg.K_UP, pg.K_w):
            y = -1
        if down(pg.K_DOWN, pg.K_s):
            y = 1
        dx, dy = pg.mouse.get_rel() if self.mouse else (0, 0)
        return controls(
            x=x,
            y=y,
            dx=dx,
            dy=dy,
            mouse=self.mouse,
            fire=down(pg.K_SPACE, pg.K_LCTRL, pg.K_RCTRL)
            or pad(0)
            or (self.mouse and (1 in clicks or buttons[0])),
            boost=down(pg.K_x) or pad(1) or (self.mouse and (3 in clicks or buttons[2])),
            ok=down(pg.K_RETURN, pg.K_KP_ENTER) or pad(7),
            reset=down(pg.K_r),
            help=down(pg.K_h) or pad(2),
            slow=down(pg.K_LSHIFT, pg.K_RSHIFT),
            one=down(pg.K_1),
            two=down(pg.K_2),
            three=down(pg.K_3),
            four=down(pg.K_4),
        )


def anticipate(game, deck):
    """Move the virtual head during a covered interval."""
    if game.mode == "boot" or game.k == "test":
        deck.prepare(13164)
    elif game.k in ("nav", "nav2"):
        deck.prepare(2671 if game.low else 2611)
    elif game.k == "orbit":
        deck.prepare(13641 if game.low else 13621)
    elif game.k in ("align", "arrival", "turnin"):
        rolling = game.wave == 1 or (game.wave == 2 and game.k != "turnin")
        deck.prepare(
            8251
            + (20 if game.low else 0)
            + (0 if rolling else 40)
            + (0 if game.wave == 1 or game.k == "turnin" else 15 * 80)
        )
    elif game.k == "test2":
        deck.prepare(2611 + 26 * 120 + (60 if game.low else 0))


def play(transfer, chips, options):
    pg.display.init()
    pg.joystick.init()
    speaker = deck = None
    try:
        pg.display.set_caption("OpenGalacticaArcade   /   Flight Test")
        width, height = pg.display.get_desktop_sizes()[0]
        scale = max(120, min(320, (width - 24) // 4, (height - 96) // 3))

        def window(full):
            return pg.display.set_mode(
                (0, 0) if full else (scale * 4, scale * 3), pg.FULLSCREEN if full else pg.RESIZABLE
            )

        full = options.fullscreen
        tube = window(full)
        if not options.quiet:
            try:
                speaker = Speaker(transfer, options.audio_ms)
            except pg.error as ex:
                print(f"Audio device unavailable. Flying in silence. {ex}")
        pilot = Pilot(options.mouse)
        deck = Deck(transfer)
        engine = Flight(chips, speaker.fire if speaker else None)
        display = Monitor(tube, engine.signs)
        draw = engine.bind(display)
        g = engine.game
        clock = pg.time.Clock()
        buttons, clicks = set(), set()
        paused = False
        last = perf_counter()
        budget = STEP
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return 0
                if event.type == pg.JOYDEVICEADDED:
                    pilot.connect(event.device_index)
                if event.type == pg.JOYDEVICEREMOVED:
                    pilot.remove(event.instance_id)
                if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
                    return 0
                if event.type == pg.KEYDOWN and event.key == pg.K_F11:
                    full = not full
                    display.window = window(full)
                    display.size = None
                    pilot.grab(not paused)
                    continue
                lost = event.type == pg.WINDOWFOCUSLOST and g.mode in ("boot", "flight")
                if lost or (event.type == pg.KEYDOWN and event.key == pg.K_p):
                    paused = True if lost else not paused
                    pilot.grab(not paused)
                    buttons.clear()
                    clicks.clear()
                    if speaker:
                        speaker.pause(paused)
                    continue
                if not paused and event.type == pg.KEYDOWN:
                    buttons.add(event.key)
                if not paused and event.type == pg.MOUSEBUTTONDOWN:
                    clicks.add(event.button)
            now = perf_counter()
            # Never jump over a complete firing window after a slow seek.
            budget = min(3 * STEP, budget + now - last)
            last = now
            if budget < STEP and not paused:
                clock.tick(240)
                continue
            if paused:
                budget = 0
            while budget >= STEP:
                engine.tick(pilot.read(buttons, clicks))
                if speaker:
                    speaker.battle.tick(g)
                buttons.clear()
                clicks.clear()
                budget -= STEP
            display.fit()
            picture = engine.picture()
            if picture is None:
                if g.mode in ("boot", "flight"):
                    anticipate(g, deck)
                frame = None
            else:
                frame = deck.frame(picture)
            display.paint_film(frame, picture)
            if speaker and not paused:
                speaker.sync(picture)
            draw()
            if paused:
                display.paused()
            pg.display.flip()
            clock.tick(25 if paused else 240)
    finally:
        if speaker:
            speaker.close()
        if deck:
            deck.close()
        pg.quit()
