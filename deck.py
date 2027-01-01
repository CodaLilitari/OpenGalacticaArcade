"""A bounded two-strip reader for an original, interleaved local recording."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from statistics import median

import av

from assets import FIRST, LAST, SetupError

FPS = Fraction(30000, 1001)
FORMATS = {".mp4": "mov", ".mov": "mov", ".m4v": "mov", ".mkv": "matroska"}
CUTS = (2611, 8251, 13051, 13621)


def local_file(path: Path):
    if not path.is_file() or path.suffix.lower() not in FORMATS:
        raise SetupError("Choose the complete local MP4, MOV, M4V or MKV recording.")
    return av.open(
        str(path), format=FORMATS[path.suffix.lower()], options={"protocol_whitelist": "file"}
    )


class Source:
    """Seek on display timestamps. Container frame counts can include padding."""

    def __init__(self, path: Path):
        self.file = local_file(path)
        try:
            streams = self.file.streams.video
            if not streams:
                raise SetupError("The selected file has no video track.")
            stream = self.stream = streams[0]
            rate = stream.average_rate or stream.guessed_rate
            if not rate or abs(float(rate - FPS)) > 0.006:
                raise SetupError(
                    "The recording must contain progressive 30000/1001 frames per second."
                )
            if stream.width > 4096 or stream.height > 2160:
                raise SetupError("Use the original or a 2x transfer, up to 4096 by 2160.")
            stream.thread_count = 3
            stream.thread_type = "AUTO"
            self.start = stream.start_time or 0
            self.unit = stream.time_base * FPS
            self.reader = None
            self.head = -1
        except Exception:
            self.file.close()
            raise

    def get(self, index: int):
        if index < 0:
            raise SetupError("The supplied frame offset precedes the recording.")
        if self.reader is None or index <= self.head or index > self.head + 180:
            target = self.start + int(index / self.unit)
            self.file.seek(target, stream=self.stream, backward=True)
            self.reader = self.file.decode(self.stream)
        for v in self.reader:
            if v.pts is None:
                raise SetupError("The recording needs a timestamp on each picture.")
            stamp = (v.pts - self.start) * self.unit
            self.head = round(stamp)
            if self.head == index:
                if abs(stamp - index) > 0.12:
                    raise SetupError("Use a constant frame rate transfer without dropped pictures.")
                return v
            if self.head > index:
                raise SetupError(
                    f"Missing frame {index}. Check for a cut or a frame rate conversion."
                )
        raise SetupError(f"End of video before frame {index}. Supply the full disc transfer.")

    def close(self):
        self.reader = None
        self.file.close()


def luma(frame):
    scaled = frame.reformat(width=64, height=48, format="gray", interpolation="AREA")
    plane = scaled.planes[0]
    raw = bytes(plane)
    return b"".join(raw[y * plane.line_size + 3 : y * plane.line_size + 61] for y in range(3, 45))


def locate(source: Source, first: int | None) -> int:
    """Find a common displacement of independent cuts, not a periodic strip seam."""
    radius = 6 if first is None else 2
    guess = FIRST if first is None else first
    if not 0 <= guess <= 3000:
        raise SetupError("Choose a first frame from 0 to 3000, counted from zero.")
    shifts = []
    for cue in CUTS:
        start = cue + guess - 1 - radius
        prev = luma(source.get(start - 1))
        diffs = []
        for j in range(start, start + 2 * radius + 1):
            now = luma(source.get(j))
            diffs.append(sum(abs(x - y) for x, y in zip(now, prev)) / len(now))
            prev = now
        peak = max(diffs)
        if peak > 1 and peak > 1.4 * median(diffs):
            shifts.append(guess + diffs.index(peak) - radius)
    matches = [n for n in set(shifts) if shifts.count(n) >= 3]
    if not matches or (first is not None and matches[0] != first):
        hint = (
            f" The cuts suggest --first {matches[0]}."
            if matches
            else " Check that the film is still interleaved and set --first to the frame for picture 1."
        )
        raise SetupError("The expected disc cuts do not line up." + hint)
    start = matches[0]
    if start < 0:
        raise SetupError("The beginning of the recording is missing.")
    source.get(LAST + start - 1)
    return start


@dataclass(frozen=True)
class Transfer:
    path: Path
    first: int
    width: int
    height: int
    video_start: float
    audio: bool

    @property
    def description(self):
        track = "audio present" if self.audio else "silent"
        return f"{self.width} by {self.height}, picture 1 at frame {self.first}, {track}"


def inspect(path: Path, first: int | None = None) -> Transfer:
    source = Source(path)
    try:
        start = locate(source, first)
        v = source.stream
        return Transfer(
            path,
            start,
            v.width,
            v.height,
            float(source.start * v.time_base),
            bool(source.file.streams.audio),
        )
    finally:
        source.close()


def window(d: int):
    """Return first picture, count, next first. Keep both versions of a shot."""
    for start, stop, span, stride in (
        (2611, 8251, 30, 120),
        (8251, 13051, 10, 80),
        (13621, 20821, 10, 80),
    ):
        if start <= d < stop:
            width = span if start == 8251 else 2 * span
            first = d - (d - start) % width
            nxt = first + stride
            return first, width, nxt if nxt < stop else None
    if 13051 <= d < 13621:
        first = d - (d - 13051) % 20
        return first, min(20, 13621 - first), first + 20 if first + 20 < 13621 else None
    raise SetupError(f"No playable strip at disc picture {d}.")


class Deck:
    """One decoder, one current strip and at most one speculative read."""

    def __init__(self, transfer: Transfer):
        self.delta = transfer.first - 1
        self.source = Source(transfer.path)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="picture")
        self.current = self.prepared = self.pending = None
        self.pictures = ()

    def _read(self, first, width):
        return tuple(self.source.get(i + self.delta) for i in range(first, first + width))

    def prepare(self, picture):
        first, width, _ = window(picture)
        if first not in (self.prepared, self.current):
            if self.pending:
                self.pending.cancel()
            self.pending = self.pool.submit(self._read, first, width)
            self.prepared = first

    def frame(self, picture):
        first, _, nxt = window(picture)
        if first != self.current:
            self.prepare(picture)
            self.pictures = ()
            self.pictures = self.pending.result()
            self.pending = self.prepared = None
            self.current = first
            if nxt is not None:
                self.prepare(nxt)
        return self.pictures[picture - first]

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.source.close()
        self.pictures = ()
        self.pending = None
