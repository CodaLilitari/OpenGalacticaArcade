"""Flight Test cockpit mixer. Cabinet audio stays on the original board."""

from __future__ import annotations

import struct
import wave
from array import array
from math import exp, pi, sin, tau, tanh
from random import Random

import pygame as pg

from assets import HERE, profile
from landing import VOICES

RATE = 48000
BANK = HERE / "effects"
FLYBYS = ("pass", "escape", "turbo")
CLOCK = RATE // 4  # render at 12 kHz for the bandwidth of a small speaker


def _shot(right):
    """Two slightly different, stepped noise sweeps with a bright discharge."""
    rng = Random(33 if right else 32)
    tick = phase = noise = low = 0.0
    for i in range(round(CLOCK * 0.617)):
        t = i / CLOCK
        # The pulse falls through a series of dividers. The noise outlives it.
        step = int(t * 110)
        frequency = (27800 if right else 30300) / (16 + step * 3)
        phase += frequency / CLOCK
        tick += (frequency * 3.7 + 130) / CLOCK
        if tick >= 1:
            tick -= 1
            noise = rng.uniform(-1, 1)
        low += 0.15 * (noise - low)
        pulse = tanh(2.5 * sin(tau * phase))
        yield (
            pulse * 0.76 * exp(-15 * t)
            + (noise - low) * exp(-8.5 * t)
            + 0.43 * rng.uniform(-1, 1) * exp(-60 * t)
        )


def _blast():
    """A sharp crack followed by two slower, independent noise bands."""
    rng = Random(42)
    bass = mid = grit = 0.0
    for i in range(round(CLOCK * 0.734)):
        t = i / CLOCK
        a = rng.uniform(-1, 1)
        bass += 0.061 * (a - bass)
        mid += 0.30 * (a - mid)
        if i % (2 + int(23 * t)) == 0:
            grit = rng.uniform(-1, 1)
        hit = a * exp(-35 * t) + (mid - bass) * exp(-9 * t)
        roar = (grit * 0.58 + bass * 4.5) * exp(-5.2 * t)
        # A second swell under the first crack, then a sputtering low tail.
        echo = max(0, 1 - abs(t - 0.21) / 0.135)
        shudder = sin(tau * t * (29 - 15 * t))
        body = 0.54 * sin(tau * (138 - 112 * t) * t) * exp(-13 * t)
        yield tanh(1.5 * (hit + body + roar * (0.96 + echo * 0.72 + 0.26 * shudder)))


def _jet(kind):
    """A continuous drive, a closing fighter, a receding one or a boost."""
    duration = {"drive": 3.0, "pass": 1.62, "escape": 0.61, "turbo": 0.95}[kind]
    count = round(CLOCK * duration)
    rng = Random(kind)
    rumble = hiss = phase = 0.0
    for i in range(count):
        t = i / CLOCK
        u = i / count
        air = rng.uniform(-1, 1)
        rumble += 0.074 * (air - rumble)
        hiss += 0.49 * (air - hiss)
        if kind == "drive":
            # Whole cycles at the loop point, with the air noise eased over the join.
            cycle = sin(tau * 3 * u)
            body = sin(tau * 258 * u + 1.6 * cycle) + 0.53 * sin(tau * 393 * u)
            buzz = tanh(2 * sin(tau * 520 * u + 1.3 * sin(tau * 4 * u)))
            edge = min(1.0, t * 32, (duration - t) * 32)
            yield 0.27 * body + 0.16 * buzz + edge * (rumble * (1.22 + 0.23 * cycle) + 0.11 * hiss)
            continue
        if kind == "pass":
            speed = 455 + 98 * u - 262 / (1 + exp(17 * (0.48 - u)))
            envelope = sin(u * pi) ** 1.1
        elif kind == "escape":
            speed = 99 + 215 * exp(-4.3 * t)
            envelope = min(1, t * 14) * (1 - u) ** 1.3
        else:
            speed = 205 + 897 * (1 - exp(-3.8 * t)) - 441 * u * u
            envelope = min(1, 8 * t) * (1 - u * u) ** 1.3
        phase += round(speed / 8) * 8 / CLOCK
        turbine = sin(tau * phase) + 0.42 * sin(2.015 * tau * phase)
        if kind == "turbo":
            turbine += 0.62 * sin(tau * (phase * 1.41 + 0.08 * sin(42 * t)))
        yield envelope * (0.42 * turbine + 1.9 * rumble + 0.42 * hiss)


def _pcm(samples, peak, loop=False):
    """Band-limit and interpolate to native stereo. Keep room for other channels."""
    data = array("h")
    last = len(samples) - 1
    scale = peak * 32767 / max(abs(x) for x in samples)
    state = 0.0
    if loop:
        for x in samples[-12:]:
            state += 0.81 * (x * scale - state)
    prev = state
    for i, value in enumerate(samples):
        fade = 1 if loop else min(1, i / 18, (last - i) / 240)
        state += 0.81 * (value * scale * fade - state)
        for k in (1, 2, 3, 4):
            v = round(prev + (state - prev) * k * 0.25)
            data.extend((v, v))
        prev = state
    return data


def synth(name):
    if name in VOICES:
        render, level = VOICES[name]
        return _pcm(list(render(CLOCK)), level, name == "approach")
    if name in ("port", "starboard"):
        return _pcm(list(_shot(name == "starboard")), 0.205)
    if name == "impact":
        return _pcm(list(_blast()), 0.255)
    level = {"drive": 0.047, "pass": 0.115, "escape": 0.115, "turbo": 0.125}
    return _pcm(list(_jet(name)), level[name], name == "drive")


def _sky_pass(data):
    """The higher route has a quicker, brighter turbine. Share the same voice."""
    out = array("h")
    # Play nine frames in the time of eight. Preserve both stereo channels.
    for p in range(0, (len(data) // 2 - 1) * 8, 9):
        i, f = divmod(p, 8)
        for j in (2 * i, 2 * i + 1):
            out.append((data[j] * (8 - f) + data[j + 2] * f) // 8)
    return out


def _personal(name):
    """An optional local engine effect, strictly bounded. Never require a sound pack."""
    if name in FLYBYS:
        return _read(profile() / "flybys" / (name + ".wav"))


def _read(path):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > RATE * 8 + 4096:
            return None
        with wave.open(str(path), "rb") as src:
            if (src.getframerate(), src.getsampwidth(), src.getnchannels()) != (RATE, 2, 2):
                return None
            size = src.getnframes()
            if not RATE // 10 <= size <= RATE * 2:
                return None
            samples = array("h", src.readframes(size))
            if len(samples) != size * 2 or not 1 <= max(map(abs, samples)) <= 5500:
                return None
            return samples
    except (OSError, EOFError, ValueError, struct.error, wave.Error):
        return None


class Battle:
    """Channel zero belongs to the film. Live effects own separate channels."""

    def __init__(self):
        names = ("port", "starboard", "impact", "drive", *FLYBYS, *VOICES)
        channels = [name for name in names if name not in ("skip", "abort")]
        self.sounds = {}
        self.channels = {}
        if pg.mixer.get_num_channels() < len(channels) + 1:
            pg.mixer.set_num_channels(len(channels) + 1)
        for i, name in enumerate(channels, 1):
            self.channels[name] = pg.mixer.Channel(i)
        for name in names:
            data = _personal(name)
            if data is None and name in FLYBYS:
                data = _read(BANK / (name + ".wav"))
            if data is None:
                data = synth(name)
            self.sounds[name] = pg.mixer.Sound(buffer=data)
            if name == "pass":
                self.sounds["sky"] = pg.mixer.Sound(buffer=_sky_pass(data))
        self.phase = None
        self.warning = False
        self.active = self.right = False
        self.pan = 0.0
        self.passes = self.escapes = self.boosts = 0
        self.flying = False

    def _pan(self, name, x):
        # Anchor both speakers. A hard pan loses the cue on a single speaker.
        self.channels[name].set_volume(1 - max(0, x), 1 + min(0, x))

    def _play(self, name, x=0.0, sound=None):
        self.channels[name].play(self.sounds[sound or name])
        self._pan(name, x)

    def fire(self, event):
        if event == "beam":
            self.right = not self.right
            self._play("starboard" if self.right else "port", 0.29 if self.right else -0.29)
        elif event == "impact":
            if self.active:
                self.channels["pass"].fadeout(55)
            self._play("impact", self.pan * 0.55 if self.active else 0.0)

    def _landing(self, game):
        # Results are latched by the pilot code. Each picture runs for two ticks.
        phase = getattr(game, "k", None)
        approach = phase in ("bay", "escort") and game.area == 8251 and not game.cover
        if approach:
            if self.phase != phase:
                self.ring = 1
                self.braking = False
                self.channels["approach"].play(self.sounds["approach"], loops=-1, fade_ms=210)
            if not self.braking:
                # The bay fills the windscreen in the last hundred pictures.
                level = 0.65 + 0.35 * min(1, max(0, (game.f - 425) / 124))
                self.channels["approach"].set_volume(level, level)
            result = game.results[self.ring]
            if result is not None:
                pan = max(-0.38, min(0.38, (game.lockx - 352) / 760))
                self._play("gate", pan, "gate" if result else "skip")
                self.ring += 1
            if game.boosts != self.boosts:
                self._play("turbo")
            if phase == "bay" and game.docked and not self.braking:
                self.channels["approach"].fadeout(450)
                self._play("brake")
                self.braking = True
        elif phase == "dock" and game.docked:
            if self.phase != phase:
                self.latched = self.rolling = False
            # First green DOCKING COMPLETE picture on the transfer is 13,061.
            if game.f >= 10 and not self.latched:
                self._play("latch")
                self.latched = True
            # Intermediate stops cut away at picture 59. Only the last one
            # shows the Viper coming right past the camera.
            if game.secured == game.total and game.f >= 32:
                if not self.rolling:
                    self._play("roll", -0.17)
                    self.rolling = True
                self._pan("roll", min(0.5, (game.f - 62) / 77))
        else:
            if self.phase in ("bay", "escort"):
                self.channels["approach"].fadeout(170)
                self.channels["turbo"].fadeout(90)
            phase = None
        self.phase = phase

    def tick(self, game):
        """Follow the game clock, including ticks between two rendered pictures."""
        if self.warning and game.mode != "record":
            self.channels["gate"].stop()
            self.warning = False
        if game.mode != "flight":
            if self.flying:
                for channel in self.channels.values():
                    channel.stop()
                if self.phase == "bay" and game.mode == "record" and game.reason == "DOCKING FAILED":
                    # A missed fifth ring and the debrief can share one tick.
                    self._play("gate", sound="abort")
                    self.warning = True
                self.phase = None
                self.active = self.flying = self.right = False
                self.pan = 0.0
                self.passes = self.escapes = self.boosts = 0
            return
        self.flying = True
        self._landing(game)
        battle = game.area == 2611 and not game.cover
        if battle and not self.active:
            self.channels["drive"].play(self.sounds["drive"], loops=-1, fade_ms=125)
        elif self.active and not battle:
            for name in ("drive", "pass", "escape", "turbo"):
                self.channels[name].fadeout(90)
            self.pan = 0.0
        self.active = battle
        if battle:
            target = game.target
            if target is not None and not target.early:
                self.pan = max(-0.68, min(0.68, (target.x - 352) / 465))
            if game.chances != self.passes:
                self._play("pass", self.pan, "sky" if game.slot == 1 else "pass")
            elif target is not None and not target.early:
                self._pan("pass", self.pan)
            if game.misses != self.escapes:
                self.channels["pass"].fadeout(95)
                self._play("escape", self.pan)
            if game.boosts != self.boosts:
                self._play("turbo")
        self.passes, self.escapes, self.boosts = game.chances, game.misses, game.boosts
