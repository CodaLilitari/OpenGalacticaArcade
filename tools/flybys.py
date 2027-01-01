"""Mix three short engine cues from one locally supplied, isolated flyby.

Use a fresh output directory. This optional workbench never reads a game image,
downloads audio, replaces an existing sound or edits the player's profile.
"""

import argparse
import hashlib
import os
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from battle import FLYBYS, RATE, synth  # noqa: E402


def source(path):
    # Only the first 7.55 seconds contribute. Include the last interpolation point.
    end = round(7.55 * RATE)
    with wave.open(str(path), "rb") as f:
        if (f.getframerate(), f.getsampwidth(), f.getnchannels()) != (RATE, 2, 2):
            raise ValueError("Use 48 kHz 16-bit stereo PCM WAV.")
        frames = f.readframes(end + 1)
    if len(frames) < end * 4:
        raise ValueError("Supply at least 7.55 seconds of uncut audio.")
    return np.frombuffer(frames, dtype="<i2").reshape(-1, 2).mean(axis=1) / 32768


def band(x, low, high):
    sos = signal.butter(3, [low, high], btype="bandpass", fs=RATE, output="sos")
    return signal.sosfilt(sos, x)


def unity(x):
    peak = np.max(np.abs(x))
    if peak == 0:
        raise ValueError("An engine cut is silent. Check the source or change its cut points.")
    return x / peak


def mix(name, audio):
    motor = unity(np.array(synth(name)).reshape(-1, 2)[:, 0].astype(float))
    t = np.linspace(0, 1, len(motor))

    def cut(begin, end, low, high, curve=1):
        seconds = begin + (end - begin) * t ** curve
        samples = np.interp(seconds * RATE, np.arange(len(audio)), audio)
        return unity(band(samples, low, high))

    def env(*points):
        x, y = zip(*points)
        return np.interp(t, x, y)

    if name == "pass":
        rush = cut(0.035, 2.00, 92, 3150)
        whine = cut(1.65, 4.64, 395, 3400, 0.82)
        flutter = cut(4.33, 6.78, 130, 1600)
        x = (
            0.55 * rush * env((0, 0), (0.26, 0.75), (0.46, 1), (0.78, 0.36), (1, 0))
            + 0.63 * whine * env((0, 0), (0.25, 0.84), (0.49, 1), (0.85, 0.35), (1, 0))
            + 0.39 * flutter * env((0, 0), (0.33, 0.48), (0.78, 0.85), (1, 0))
            + 0.65 * motor
        )
        peak = 4720
    elif name == "escape":
        slip = cut(4.53, 5.58, 125, 2650, 0.75)
        thump = cut(0.57, 1.40, 135, 2270)
        x = 0.43 * motor + (0.73 * slip + 0.73 * thump) * env((0, 0), (0.19, 1), (0.45, 0.74), (1, 0))
        peak = 3860
    elif name == "turbo":
        boost = cut(4.45, 7.55, 138, 2510, 0.84)
        doppler = cut(0.04, 1.63, 109, 2090)
        x = 0.61 * motor + (0.46 * boost + 0.62 * doppler) * env(
            (0, 0), (0.2, 0.70), (0.69, 1), (0.95, 0.46), (1, 0)
        )
        peak = 4850
    else:
        raise ValueError(f"Unknown effect {name}")

    # Saturate, narrow the speaker bandwidth, then shape both ends.
    x = band(np.tanh(x * 1.75), 70, 4050)
    x = unity(x) * env((0, 0), (0.01, 1), (0.94, 1), (1, 0))
    mono = np.rint(peak * unity(x)).astype("<i2")
    return np.column_stack((mono, mono)).tobytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="48 kHz 16-bit stereo PCM WAV, 7.55 seconds or longer")
    ap.add_argument("output", type=Path, help="new folder for three WAV files")
    args = ap.parse_args()
    try:
        audio = source(args.input)
        sounds = {name: mix(name, audio) for name in FLYBYS}
        args.output.mkdir(parents=True, exist_ok=False)
        for name, frames in sounds.items():
            path = args.output / (name + ".wav")
            with path.open("xb") as file, wave.open(file, "wb") as out:
                out.setparams((2, 2, RATE, 0, "NONE", "PCM"))
                out.writeframes(frames)
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
    except FileExistsError:
        ap.error("Choose a new output folder. Existing files are left alone.")
    except (EOFError, OSError, ValueError, wave.Error) as error:
        ap.error(str(error) or "Invalid WAV input.")


if __name__ == "__main__":
    main()
