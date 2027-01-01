"""Exercise the pilot controls and both film address conventions without game media."""

import hashlib
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import assets
import deck
from engine import Flight, controls


def rig():
    # Blank arrays live only in these tests, below the launcher checks.
    return Flight({"bsg_6b.bin": bytes(16384), "136026.125": bytes(8192)})


def steer(distance):
    return (distance > 4.5) - (distance < -4.5)


def fly(course, *, ground=False, fire=True, dock=True, machine=None, observe=None):
    """Read the previous tick and send digital steering and trigger commands."""
    if machine is None:
        machine = rig()
    g = machine.game
    machine.tick(controls())
    machine.tick(controls(fire=True, **{("one", "two", "three", "four")[course]: True}))
    x, y = 352, 240
    hot = 0
    for tick in range(22500):
        if g.mode == "record":
            return machine, hot
        target = g.target
        if g.k in ("nav", "nav2"):
            x, y = 352, 352 if ground else 124
        elif g.k == "bay" and not dock:
            x, y = 55, 55
        elif g.k in ("bay", "escort") and g.lockx is not None:
            x, y = g.lockx, g.locky
        elif target is not None:
            x, y = target.x, target.y
        shoot = fire and target is not None and not target.early
        machine.tick(controls(x=steer(x - g.x), y=steer(y - g.y), fire=shoot))
        picture = machine.picture()
        if observe:
            observe(picture)
        if picture is not None:
            first, width, _ = deck.window(picture)
            assert first <= picture < first + width
            area, age, slot = machine.film.decode(picture)
            if area in (2611, 13621):
                assert age == max(0, g.f - 2)
                expected = g.slot
                if g.k == "space":
                    # The take changes at displayed picture 750, two ticks
                    # of the picture counter behind the current cue.
                    expected = machine.film.at(32, 8, age, 0, ground, False)[2]
                assert slot in (expected, expected + 1), (g.k, age, slot, expected)
                hot += slot == expected + 1
    raise AssertionError(f"Stuck in {g.mode} / {g.k}")


class FlightTest(unittest.TestCase):
    def test_courses_and_impact_strips(self):
        for course, hits, rings, docks, score in (
            (0, 19, 5, 1, 48250),
            (1, 36, 10, 2, 95750),
            (2, 48, 19, 3, 141250),
            (3, 48, 19, 3, 133750),
        ):
            with self.subTest(course=course):
                machine, hot = fly(course, ground=course == 2)
                g = machine.game
                self.assertTrue(g.won)
                self.assertEqual(g.reason, "MISSION COMPLETE")
                self.assertEqual((g.hits, g.misses, g.gates, g.secured), (hits, 0, rings, docks))
                self.assertEqual(g.score, score)
                self.assertGreater(hot, 0)
                self.assertEqual(g.routeBonus, 7500 if course == 2 else 0)

    def test_failure_modes_and_initials(self):
        idle, hot = fly(0, fire=False)
        self.assertEqual(idle.game.reason, "FUEL EXHAUSTED")
        self.assertEqual(hot, 0)
        f, _ = fly(0, dock=False)
        g = f.game
        self.assertEqual(g.reason, "DOCKING FAILED")
        self.assertEqual(g.secured, 0)
        score = g.score
        self.assertGreater(score, 0)

        def press(**keys):
            f.tick(controls(**keys))
            f.tick(controls())

        for _ in range(50):
            f.tick(controls())
        press(boost=True)
        press(fire=True)
        press(boost=True)
        self.assertEqual(g.initials, "")
        press(fire=True)
        press(x=1)
        press(fire=True)
        press(x=1)
        press(fire=True)
        self.assertEqual(g.names[0], "ABC")
        for _ in range(50):
            f.tick(controls())
        press(ok=True)
        self.assertEqual((g.mode, g.best[0], g.names[0]), ("menu", score, "ABC"))
        self.assertEqual(g.best[1], 0)
        self.assertEqual(g.score, 0)

    def test_hold_trigger_and_reset(self):
        f = rig()
        for _ in range(4):
            f.tick(controls(fire=True))
        self.assertEqual(f.game.mode, "menu")
        f.tick(controls())
        f.tick(controls(three=True, ok=True))
        self.assertEqual(f.game.course, 2)
        for _ in range(150):
            f.tick(controls())
        self.assertEqual(f.game.mode, "flight")
        for _ in range(44):
            f.tick(controls(reset=True))
        self.assertEqual(f.game.mode, "flight")
        f.tick(controls(reset=True))
        self.assertEqual(f.game.mode, "menu")
        self.assertIsNone(f.picture())

    def test_film_slots(self):
        film = rig().film
        for area, end, size, n in (
            (2611, 8251, 30, 4),
            (8251, 13051, 10, 8),
            (13621, 20821, 10, 8),
        ):
            for picture in range(area, end):
                base, age, slot = film.decode(picture)
                self.assertEqual(base, area)
                self.assertTrue(1 <= slot <= n)
                offset = (age // size * n + slot - 1) * size + age % size
                self.assertEqual(area + offset, picture)
        self.assertEqual(film.decode(13051), (0, 0, 0))
        self.assertEqual(deck.window(13620), (13611, 10, None))
        self.assertEqual(deck.window(2611), (2611, 60, 2731))
        self.assertEqual(deck.window(13621), (13621, 20, 13701))
        for picture in (0, 2610, 20821):
            with self.assertRaises(assets.SetupError):
                deck.window(picture)

    def test_director_compensates_only_at_seams(self):
        f = rig()
        for time in (0, 28, 29, 30, 749, 750):
            expected = f.film.at(32, 8, time + (time % 30 == 29), 0, False, False)[3]
            self.assertEqual(f.reel.direct(32, 8, time, 0), expected)


@unittest.skipUnless(
    os.getenv("OGA_TEST_VIDEO") and os.getenv("OGA_TEST_ROMS"),
    "optional complete flight with a local recording and chips",
)
class RecordingTest(unittest.TestCase):
    def test_local_transfer(self):
        chips = assets.read_chips(Path(os.environ["OGA_TEST_ROMS"]).resolve())
        first = os.getenv("OGA_TEST_FIRST")
        source = deck.inspect(
            Path(os.environ["OGA_TEST_VIDEO"]).resolve(), int(first) if first else None
        )
        player = deck.Deck(source)
        self.addCleanup(player.close)
        machine = Flight(chips)
        self.assertGreater(machine.signs["A"].count("2"), 0)
        last = None
        count = 0

        def observe(picture):
            nonlocal last, count
            if picture is not None and picture != last:
                frame = player.frame(picture)
                timestamp = (frame.pts - player.source.start) * player.source.unit
                self.assertEqual(round(timestamp), picture + source.first - 1)
                self.assertEqual((frame.width, frame.height), (source.width, source.height))
                count += 1
            last = picture

        pilot, _ = fly(2, ground=True, machine=machine, observe=observe)
        self.assertTrue(pilot.game.won)
        self.assertEqual(pilot.game.score, 141250)
        self.assertGreater(count, 8000)


class InputTest(unittest.TestCase):
    def test_dim_neutral_bars(self):
        """The first two steps above video black should survive display conversion."""
        import av

        from monitor import display_frame

        levels = (16, 17, 18, 19, 20, 21, 22, 23, 32, 48, 64, 80, 112, 156, 200, 235)
        frame = av.VideoFrame(640, 32, "yuv420p")
        frame.colorspace = 1  # BT.709
        frame.color_range = 1  # video range
        y, u, v = frame.planes
        bars = b"".join(bytes([level]) * 40 for level in levels)
        y.update(bars.ljust(y.line_size, b"\x10") * frame.height)
        for plane in (u, v):
            plane.update(b"\x80" * plane.buffer_size)
        for width in (640, 832, 1280):
            with self.subTest(width=width):
                view = display_frame(frame, width, width // 20)
                pixels = bytes(view.planes[0])
                row = (view.height // 2) * view.planes[0].line_size
                values = []
                for i, level in enumerate(levels):
                    at = row + 4 * ((2 * i + 1) * width // 32)
                    b, g, r, alpha = pixels[at : at + 4]
                    self.assertEqual(alpha, 255)
                    if level <= 18:
                        self.assertEqual((r, g, b), (level - 16,) * 3)
                    target = round((level - 16) * 255 / 219)
                    for channel in (b, g, r):
                        self.assertLessEqual(abs(channel - target), 1)
                    values.append(g)
                self.assertTrue(all(a < b for a, b in zip(values, values[1:])), values)

    def test_archive_validation(self):
        def identity(data):
            return len(data), hashlib.sha1(data, usedforsecurity=False).hexdigest()

        table = {"first": identity(b"A"), "shared": identity(b"B")}
        with TemporaryDirectory() as tmp, patch.object(assets, "CHIPS", table):
            folder = Path(tmp)
            with self.assertRaises(assets.SetupError):
                assets.read_chips(folder)
            with ZipFile(folder / "bsgalac.zip", "w") as z:
                z.writestr("first", b"A")
            for bad in (b"X", b"AX"):
                with ZipFile(folder / "firefox.zip", "w") as z:
                    z.writestr("shared", bad)
                with self.assertRaises(assets.SetupError):
                    assets.read_chips(folder)
            with ZipFile(folder / "firefox.zip", "w") as z:
                z.writestr("shared", b"B")
            data = assets.read_chips(folder)
            self.assertEqual(data, {"first": b"A", "shared": b"B"})
            with ZipFile(folder / "bsgalac.zip", "a") as z:
                z.writestr("shared", b"B")
            (folder / "firefox.zip").unlink()
            self.assertEqual(assets.read_chips(folder), data)
            self.assertEqual([p.name for p in folder.iterdir()], ["bsgalac.zip"])

    def test_missing_or_truncated_chd(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "bsgalac.chd"
            with self.assertRaises(assets.SetupError):
                assets.check_disc(file)
            file.write_bytes(b"MComprHD" + bytes(114))
            with self.assertRaises(assets.SetupError):
                assets.check_disc(file)

    def test_cut_agreement(self):
        class Source:
            def __init__(self, offsets):
                self.cuts = [d + offset - 1 for d, offset in zip(deck.CUTS, offsets)]

            def get(self, k):
                return [10 * sum(k >= cut for cut in self.cuts)]

        with patch.object(deck, "luma", lambda v: v):
            self.assertEqual(deck.locate(Source([4, 4, 4, 2]), None), 4)
            self.assertEqual(deck.locate(Source([0, 0, 0, 0]), 0), 0)
            with self.assertRaises(assets.SetupError):
                deck.locate(Source([1, 1, 2, 2]), None)
            with self.assertRaises(assets.SetupError):
                deck.locate(Source([3, 3, 3, 3]), 2)


if __name__ == "__main__":
    unittest.main()
