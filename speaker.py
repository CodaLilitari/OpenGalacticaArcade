"""Local film audio and two original, non-musical cockpit effects."""

from __future__ import annotations

from array import array
from math import exp, sin, tau
from random import Random

import av
import pygame as pg

from deck import FPS, local_file

RATE = 48000


def effect(impact: bool):
    """Short filtered noise burst or a downward sweep. Generated in memory."""
    data = array("h")
    rng = Random(84)
    state = 0.0
    for i in range(round(RATE * (0.36 if impact else 0.11))):
        t = i / RATE
        if impact:
            state += (0.14 - 0.28 * t) * (rng.uniform(-1, 1) - state)
            amplitude = (state * 1.8 + 0.23 * sin(tau * t * (89 - 98 * t))) * exp(-10 * t)
        else:
            amplitude = 0.32 * sin(tau * t * (1560 - 5850 * t)) * exp(-34 * t)
        value = round(12500 * min(1, i / 60) * amplitude)
        data.extend((value, value))
    return pg.mixer.Sound(buffer=data)


class FilmAudio:
    """Read a short play window at a time. No intermediate audio files."""

    def __init__(self, transfer, milliseconds):
        self.file = local_file(transfer.path)
        self.stream = self.file.streams.audio[0]
        self.origin = transfer.video_start + milliseconds / 1000
        self.offset = transfer.first - 1
        self.first = self.end = 0
        self.data = b""

    def _read(self, begin, end):
        a = self.stream
        seek = max(0, int((begin / RATE - 0.08) / a.time_base))
        self.file.seek(seek, stream=a)
        resample = av.AudioResampler(format="s16", layout="stereo", rate=RATE)
        out = bytearray(max(0, end - begin) * 4)
        for packet in self.file.decode(a):
            for frame in resample.resample(packet):
                if frame.pts is None:
                    continue
                at = round(frame.pts * frame.time_base * RATE)
                stop = at + frame.samples
                lo, hi = max(begin, at), min(end, stop)
                if lo < hi:
                    out[(lo - begin) * 4 : (hi - begin) * 4] = memoryview(frame.planes[0])[
                        (lo - at) * 4 : (hi - at) * 4
                    ]
                if stop >= end:
                    return out
        return out

    def chunk(self, d: int, count: int):
        def sample(n):
            return round((self.origin + (n + self.offset) / FPS) * RATE)

        begin, end = sample(d), sample(d + count)
        if begin < self.first or end > self.end:
            self.first, self.end = begin, end + RATE * 3
            self.data = self._read(self.first, self.end)
        return self.data[(begin - self.first) * 4 : (end - self.first) * 4]

    def close(self):
        self.file.close()


class Speaker:
    def __init__(self, transfer, milliseconds):
        pg.mixer.init(frequency=RATE, size=-16, channels=2, buffer=512, allowedchanges=0)
        self.fx = {"beam": effect(False), "impact": effect(True)}
        self.film = FilmAudio(transfer, milliseconds) if transfer.audio else None
        self.voice = pg.mixer.Channel(0)
        self.voice.set_volume(0.72)
        self.now = self.playing = None

    def fire(self, event):
        pg.mixer.Channel(1 if event == "beam" else 2).play(self.fx[event])

    @staticmethod
    def cue(picture):
        # Launch is continuous. The planet recording interleaves eight
        # independent ten-picture takes. Stay in the currently chosen take.
        if picture is None:
            return None
        if 13164 <= picture < 13442:
            return 13164 + ((picture - 13164) // 10) * 10
        if 13621 <= picture <= 20820:
            return 13621 + ((picture - 13621) // 10) * 10
        return None

    def sync(self, picture):
        if self.film is None:
            return
        cue = self.cue(picture)
        if cue is None:
            if self.now is not None:
                self.voice.stop()
                self.now = self.playing = None
            return
        if self.now == cue:
            return
        end = min(cue + 10, 13442) if cue < 13621 else cue + 10
        # A hit can change takes halfway through a strip.
        # The trigger can replace a take before a queued clip would start.
        # Keep exactly one owned clip and follow the displayed picture.
        buf = pg.mixer.Sound(buffer=bytes(self.film.chunk(picture, end - picture)))
        self.voice.play(buf)
        self.playing = buf
        self.now = cue

    def pause(self, paused):
        if paused:
            pg.mixer.pause()
        else:
            pg.mixer.unpause()

    def close(self):
        pg.mixer.quit()
        if self.film:
            self.film.close()
