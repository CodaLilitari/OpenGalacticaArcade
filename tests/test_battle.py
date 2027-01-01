"""Desktop sound checks. No audio device, game image or recording needed."""

import hashlib
import unittest
import wave
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import battle
from test_flight import fly, rig


class BattleTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        p = patch.object(battle, "profile", return_value=self.root)
        p.start()
        self.addCleanup(p.stop)

    def mixer(self):
        fake = Mock()
        fake.get_num_channels.return_value = 8
        fake.Channel.side_effect = lambda n: Mock(name=str(n))
        fake.Sound.side_effect = lambda buffer: object()
        with patch.object(battle.pg, "mixer", fake):
            m = battle.Battle()
        fake.set_num_channels.assert_called_once_with(13)
        self.assertEqual([call.args[0] for call in fake.Channel.call_args_list], list(range(1, 13)))
        return m

    def test_synthesis(self):
        shots = []
        for name in ("port", "starboard", "impact", "drive", *battle.FLYBYS, *battle.VOICES):
            wave_data = battle.synth(name)
            self.assertEqual(wave_data[::2], wave_data[1::2])
            self.assertTrue(1000 < max(map(abs, wave_data)) < 10000)
            self.assertLess(abs(wave_data[0] - wave_data[-1]), 50)
            if name in ("port", "starboard", "impact"):
                fields = len(wave_data) / (2 * battle.RATE) * (60000 / 1001)
                self.assertEqual(round(fields), 44 if name == "impact" else 37)
                if name != "impact":
                    shots.append(wave_data)
        self.assertNotEqual(*shots)

    def test_local_samples_are_optional_and_bounded(self):
        clip = self.root / "flybys/pass.wav"
        clip.parent.mkdir()
        self.assertIsNone(battle._personal("pass"))
        clip.write_bytes(b"not a WAV")
        self.assertIsNone(battle._personal("pass"))
        for channels, rate, level, valid in (
            (2, 48000, 1400, True),
            (2, 44100, 1400, False),
            (1, 48000, 1400, False),
            (2, 48000, 15000, False),
            (2, 48000, 0, False),
        ):
            with wave.open(str(clip), "wb") as out:
                out.setparams((channels, 2, rate, 0, "NONE", "PCM"))
                out.writeframes(array("h", [level, -level]) * 6000)
            self.assertEqual(battle._personal("pass") is not None, valid)
        self.assertIsNone(battle._personal("port"))

    def test_packaged_mix_and_substitution_order(self):
        expected = {
            "pass": "67b73c396ce7bcc6a45d1984e76d13eaa30b028b717765015b8397a53c65eea2",
            "escape": "14d32e069c355b7181a85847967f8713d2d9afcd76e800250e32fa3464e637ce",
            "turbo": "a372ca6ca9c257be03fd3d401c24621aec4f0789227f8532a34c170617c156e0",
        }
        for name in battle.FLYBYS:
            path = battle.BANK / (name + ".wav")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected[name])
            self.assertIsNotNone(battle._read(path))
        with patch.object(battle, "_read", wraps=battle._read) as reader:
            self.mixer()
            self.assertEqual([c.args[0] for c in reader.call_args_list], [
                folder / (name + ".wav")
                for name in battle.FLYBYS
                for folder in (self.root / "flybys", battle.BANK)
            ])
        with patch.object(battle, "_personal", return_value=array("h", [10, 10] * 6000)), \
                patch.object(battle, "_read") as reader:
            self.mixer()
            reader.assert_not_called()
        with patch.object(battle, "BANK", self.root), patch.object(battle, "synth", wraps=battle.synth) as synth:
            self.mixer()
            for name in battle.FLYBYS:
                synth.assert_any_call(name)

    def test_approaches_in_a_complete_flight(self):
        m = self.mixer()
        f = rig()
        g = f.game
        seen = []
        play = m._play

        def log(channel, x=0.0, sound=None):
            seen.append((sound or channel, g.k, g.wave, g.f, f.picture()))
            play(channel, x, sound)

        m._play = log
        fly(2, ground=True, machine=f, observe=lambda _: m.tick(g))
        names = [item[0] for item in seen]
        self.assertEqual((g.score, g.gates, g.secured), (141250, 19, 3))
        self.assertEqual(m.channels["approach"].play.call_count, 4)
        self.assertEqual(names.count("gate"), 19)
        self.assertEqual(names.count("skip"), 0)
        self.assertEqual([n for n, k, *_ in seen if k == "escort"], ["gate"] * 4)
        self.assertEqual([row[1:4] for row in seen if row[0] == "brake"], [
            ("bay", wave, 585) for wave in range(3)
        ])
        self.assertEqual([row[-1] for row in seen if row[0] == "latch"], [13061] * 3)
        self.assertEqual([row for row in seen if row[0] == "roll"], [("roll", "dock", 2, 32, 13083)])
        self.assertIsNone(m.phase)

    def test_misses_and_failed_docking(self):
        m = self.mixer()
        f = rig()
        g = f.game
        fly(0, dock=False, machine=f, observe=lambda _: m.tick(g))
        self.assertEqual(g.reason, "DOCKING FAILED")
        for _ in range(3):
            m.tick(g)
        self.assertEqual([c.args[0] for c in m.channels["gate"].play.call_args_list],
                         [m.sounds["skip"]] * 4 + [m.sounds["abort"]])
        for name in ("brake", "latch", "roll"):
            m.channels[name].play.assert_not_called()
        m.tick(SimpleNamespace(mode="menu"))
        self.assertEqual(m.channels["gate"].stop.call_count, 2)
        self.assertFalse(m.warning)

    def test_recovery_boost_and_retained_gate_results(self):
        m = self.mixer()
        g = SimpleNamespace(mode="flight", area=8251, k="bay", cover=False, f=228,
                            docked=False, results={1: False, 2: None}, lockx=350,
                            chances=0, misses=0, boosts=0)
        m.tick(g)
        g.boosts += 1
        g.results.update({2: True, 3: True, 4: True, 5: False, 6: None})
        for _ in range(12):
            m.tick(g)
        self.assertEqual([c.args[0] for c in m.channels["gate"].play.call_args_list],
                         [m.sounds["skip"]] + [m.sounds["gate"]] * 3 + [m.sounds["skip"]])
        m.channels["turbo"].play.assert_called_once()
        g.docked = True
        m.tick(g)
        m.tick(g)
        m.channels["brake"].play.assert_called_once()
        m.channels["approach"].fadeout.assert_called_once()
        m.channels["latch"].play.assert_not_called()

    def test_flight_keeps_impact_on_the_first_hit_picture(self):
        m = self.mixer()
        f = rig()
        g = f.game
        hits, passes = [], []
        f.reel.effects = m.fire

        def listen(picture):
            m.tick(g)
            shots = m.channels["impact"].play.call_count
            if shots > len(hits):
                area, frame, slot = f.film.decode(picture)
                self.assertEqual((area, frame, slot), (g.area, g.lock.first, g.slot + 1))
                hits.append(area)
            if m.channels["pass"].play.call_count > len(passes):
                self.assertEqual(g.area, 2611)
                self.assertFalse(g.cover)
                sound = "sky" if g.slot == 1 else "pass"
                m.channels["pass"].play.assert_called_with(m.sounds[sound])
                passes.append(g.slot)

        fly(2, ground=True, machine=f, observe=listen)
        self.assertEqual((g.score, len(hits), hits.count(2611)), (141250, 48, 26))
        self.assertEqual(len(passes), 26)
        self.assertEqual(set(passes), {1, 3})
        m.channels["escape"].play.assert_not_called()
        self.assertFalse(m.active)
        for channel in m.channels.values():
            channel.stop.assert_called_once()

    def test_unarmed_passes_and_reset(self):
        m = self.mixer()
        f = rig()
        f.reel.effects = m.fire
        misses = []

        def listen(picture):
            m.tick(f.game)
            if m.channels["escape"].play.call_count > len(misses):
                self.assertEqual(f.game.area, 2611)
                misses.append(f.game.misses)

        fly(0, fire=False, machine=f, observe=listen)
        self.assertTrue(misses)
        self.assertEqual(misses, list(range(1, len(misses) + 1)))
        m.channels["impact"].play.assert_not_called()
        self.assertEqual((m.passes, m.escapes, m.boosts), (0, 0, 0))

    def test_boost_and_loop_only_in_space(self):
        m = self.mixer()
        game = SimpleNamespace(mode="flight", cover=False, area=13621, target=None,
                               chances=0, misses=0, boosts=1)
        m.tick(game)
        m.channels["turbo"].play.assert_not_called()
        m.channels["drive"].play.assert_not_called()
        game.area = 2611
        m.tick(game)
        m.channels["turbo"].play.assert_not_called()
        game.boosts += 1
        for _ in range(3):
            m.tick(game)
        m.channels["turbo"].play.assert_called_once()
        m.channels["drive"].play.assert_called_once()
        game.cover = True
        m.tick(game)
        for name in ("drive", "pass", "turbo", "escape"):
            m.channels[name].fadeout.assert_called_once()
        game.mode = "menu"
        m.tick(game)
        m.tick(game)
        for channel in m.channels.values():
            channel.stop.assert_called_once()

    def test_guns_pan_without_hard_mutes(self):
        m = self.mixer()
        m.fire("beam")
        m.fire("beam")
        r = m.channels["starboard"].set_volume.call_args.args
        l = m.channels["port"].set_volume.call_args.args
        self.assertLess(r[0], r[1])
        self.assertGreater(r[0], 0)
        self.assertEqual(r, l[::-1])


if __name__ == "__main__":
    unittest.main()
