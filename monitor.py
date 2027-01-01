"""A 4:3 display with a 704 by 480 virtual aperture."""

from __future__ import annotations

from functools import lru_cache

import pygame as pg
from av.video.reformatter import Interpolation


def display_frame(frame, width, height):
    """Convert a film frame to four-byte BGRA for the SDL surface."""
    options = {"src_colorspace": "ITU709"} if frame.colorspace == 1 else {}
    # The fast YUV path can keep green at zero for video levels 16 to 18.
    # Use full chroma interpolation and round the conversion.
    return frame.reformat(
        width=width,
        height=height,
        format="bgra",
        interpolation=(
            Interpolation.BICUBIC | Interpolation.FULL_CHR_H_INT | Interpolation.ACCURATE_RND
        ),
        **options,
    )


@lru_cache(maxsize=96)
def color(argb):
    return ((argb >> 16) & 255, (argb >> 8) & 255, argb & 255, argb >> 24)


@lru_cache(maxsize=48)
def pane(width, height, argb):
    layer = pg.Surface((width, height), pg.SRCALPHA)
    layer.fill(color(argb))
    return layer


class Monitor:
    def __init__(self, window, signs):
        self.window = window
        self.signs = signs
        # Own the glyph cache on this monitor. A display change invalidates it.
        self.glyph = lru_cache(maxsize=512)(self._glyph)
        self.picture = None
        self.background = None
        self.size = None
        self.fit()

    def fit(self):
        if self.window.get_size() == self.size:
            return
        self.size = w, h = self.window.get_size()
        unit = max(1, min(w // 4, h // 3))
        rect = pg.Rect(0, 0, 4 * unit, 3 * unit)
        rect.center = w // 2, h // 2
        self.window.fill((0, 0, 0))
        self.viewport = rect
        self.screen = self.window.subsurface(rect)
        self.sx, self.sy = rect.w / 704, rect.h / 480
        self.picture = None
        self.background = None
        self.glyph.cache_clear()
        pane.cache_clear()

    def paint_film(self, frame, picture):
        if picture is None:
            self.picture = None
            self.screen.fill((0, 0, 0))
            return
        if self.picture != picture:
            f = display_frame(frame, self.viewport.w, self.viewport.h)
            plane = f.planes[0]
            raw = pg.image.frombuffer(plane, (plane.line_size // 4, f.height), "BGRA")
            # Copy before the decoder can release the AVFrame. The fourth
            # channel here is always opaque.
            self.background = raw.subsurface((0, 0, f.width, f.height)).convert()
            self.picture = picture
        self.screen.blit(self.background, (0, 0))

    def box(self, screen, x, y, x1, y1, border, fill):
        a, b = round(x * self.sx), round(y * self.sy)
        width = max(1, round(x1 * self.sx) - a)
        height = max(1, round(y1 * self.sy) - b)
        if fill >> 24 == 255:
            self.screen.fill(color(fill), (a, b, width, height))
        else:
            self.screen.blit(pane(width, height, fill), (a, b))

    def line(self, screen, x, y, x1, y1, argb):
        pg.draw.line(
            self.screen,
            color(argb),
            (round(x * self.sx), round(y * self.sy)),
            (round(x1 * self.sx), round(y1 * self.sy)),
            max(1, round(self.sy * 0.76)),
        )

    def _glyph(self, letter, w, h, argb):
        tile = pg.Surface((16, 24), pg.SRCALPHA)
        threshold = "2" if h >= 22 else "1"
        ink = color(argb)
        for n, pen in enumerate(self.signs[letter]):
            if pen >= threshold:
                tile.set_at((n % 16, n // 16), ink)
        return pg.transform.scale(tile, (max(1, round(w * self.sx)), max(1, round(h * self.sy))))

    def letter(self, ch, x, y, w, h, argb):
        self.screen.blit(self.glyph(ch, w, h, argb), (round(x * self.sx), round(y * self.sy)))

    def paused(self):
        self.box(None, 0, 211, 704, 269, 0, 0xE4000000)
        for i, ch in enumerate("PAUSED"):
            self.letter(ch, 262 + 30 * i, 228, 30, 24, 0xFFFFA820)
