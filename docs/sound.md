# Flight Test sound bench

The first blue ring gives you a sound check. Hold the sight inside it. A short rising sweep means you earned 500 points. Let the next ring go by and you’ll hear a rougher, descending signal. You can still make it home with three rings.

Desktop plays the pilot’s transfer at launch and over the planet. It generates the other cues as you fly. Cabinet uses the emulated board and the disc. Changing Desktop sounds leaves the game image, recording and Cabinet mode alone.

## What the pilot hears

| Event | Desktop sound |
| --- | --- |
| Fire | Alternating left and right noise sweeps. Each lasts about 37 display updates. |
| Raider in range | The engine follows the target across the speakers. The high route plays the pass 9/8 as fast. |
| Hit or miss | The first picture of the hit take cuts the pass short with a blast. An escaping Raider trails off instead. |
| Turbo | A rising engine burst when a boost takes effect in space or on approach. |
| Approach | The low motor swells as the mouth of the bay grows. The four escort rings give the same feedback as the five landing rings. |
| Dock secured | The drive winds down. Two catches close as the green **DOCKING COMPLETE** appears. Only the longer final shot has the close pass along the deck. |
| Docking failed | A three-part warning replaces the last missed-ring sound if both fall on the same tick. |

[The cabinet tests](sources.md#space-battle-audio) supplied the gun and hit durations. [The mixer](../battle.py) and [landing generators](../landing.py) supply the new sounds. The generators use stepped oscillators and filtered noise at 12 kHz, then interpolate to 48 kHz stereo. No Atari samples are in these effects.

## Recut the three engine sounds

Everything needed to hear the release mix is in the player. To try another engine, supply a dry recording you can use, at least 7.55 seconds long, in 48 kHz, signed 16-bit stereo PCM WAV. The optional steps below use a separate Python environment outside the checkout. Run from the project root in PowerShell with Python 3.13.

```powershell
python -m venv ..\flight-sound
..\flight-sound\Scripts\python -m pip install -r tools\sound-requirements.txt
..\flight-sound\Scripts\python -B tools\flybys.py ..\engine.wav ..\my-flybys
```

[The recipe](../tools/flybys.py) writes three WAVs to a new folder. It refuses to overwrite an earlier mix. It averages left and right, reads each segment at a variable rate, filters each layer and blends it with the synthesized motor. The table gives cut points in seconds and passbands in Hz.

| Output | Source cuts and filters | Duration |
| --- | --- | --- |
| `pass.wav` | 0.035–2.00 at 92–3150, 1.65–4.64 at 395–3400, 4.33–6.78 at 130–1600 | 1.62 s |
| `escape.wav` | 4.53–5.58 at 125–2650, 0.57–1.40 at 135–2270 | 0.61 s |
| `turbo.wav` | 4.45–7.55 at 138–2510, 0.04–1.63 at 109–2090 | 0.95 s |

Each blend goes through soft saturation, a final 70–4050 Hz filter and short fades. The script gives the exact curves, gains and peak limits and prints the resulting SHA-256 values.

To audition one or more files, put them in `flybys` under the [player profile](../README.md) and restart Desktop. On Windows that folder is normally `%LOCALAPPDATA%\OpenGalacticaArcade\flybys`. If you set `OGA_HOME`, use its `flybys` subfolder. Keep personal recordings outside this repository. Move an override out again to hear the bundled effect.

The mixer tries each filename independently. It checks the profile first, then [the three supplied edits](../effects), then synthesizes a replacement. Custom files must use the same PCM format, last 0.1 to 2 seconds and peak between 1 and 5,500 on a 16-bit scale. This leaves headroom for simultaneous gunfire.

## Where the effects came from

The three edited cues use one new spacecraft-engine sound made for Flight Test with [Suno Sounds](https://help.suno.com/en/articles/10625537) and the project’s synthesizer. The source was the second take of *Flight Test — Close Pass*, generated from a text description and downloaded under the Premier plan. The [Suno terms](https://suno.com/terms) describe paid outputs and downloads.

The raw take stays outside the repository. Its SHA-256 is `a94c044bcbea7ca9c2a87172a78a4cc34e66cfa333a9c7aeab14da9d090cc7b3`. Rebuilding from that take on Windows produced the three [published hashes](../tests/test_battle.py) byte for byte. A different source will sound different. The sound test checks the finished edits without needing the original take.
