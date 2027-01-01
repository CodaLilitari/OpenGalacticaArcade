"""Original landing effects for Flight Test. The movie supplies the timing cues."""

from math import exp, pi, sin, tau, tanh
from random import Random


def _approach(rate):
    # Two beating motor windings under the air rush. Whole cycles at the join.
    rng = Random(81)
    low = mid = 0.0
    # Run the noise filter for a short lead-in. Crossfade it across the
    # loop boundary at equal power so the air never cuts out.
    seam = rate // 12
    start = []
    for i in range(-seam, 3 * rate):
        u = i / (3 * rate)
        noise = rng.uniform(-1, 1)
        low += 0.064 * (noise - low)
        mid += 0.38 * (noise - mid)
        wobble = sin(tau * 5 * u) + 0.27 * sin(tau * 11 * u)
        rotor = 0.34 * tanh(1.7 * sin(tau * 229 * u + wobble))
        turbine = 0.18 * sin(tau * 451 * u) + 0.08 * sin(tau * 933 * u + 2 * wobble)
        air = (1.27 * low + 0.23 * mid) * (0.9 + 0.18 * wobble)
        if i < 0:
            start.append(air)
            continue
        j = i + seam - 3 * rate
        if j >= 0:
            angle = (pi / 2) * j / seam
            air = air * sin(pi / 2 - angle) + start[j] * sin(angle)
        yield rotor + turbine + air


def _gate(rate):
    # One rising detector sweep. A shorter contact click cuts through the motor.
    rng = Random(82)
    phase = 0.0
    for i in range(round(rate * 0.235)):
        t = i / rate
        phase += (18200 / max(12, 26 - int(164 * t))) / rate
        pulse = tanh(2.5 * sin(tau * phase))
        click = rng.uniform(-1, 1) * exp(-90 * t)
        yield (0.77 * pulse + 0.20 * sin(tau * 2.01 * phase)) * exp(-10 * t) + click


def _warning(rate, *, abort=False):
    # A rough descending buzz for a lost ring, repeated lower on a failed approach.
    phase = 0.0
    for i in range(round(rate * (0.92 if abort else 0.34))):
        t = i / rate
        p = t % 0.32 if abort else t
        frequency = 460 - int(50 * p) * 16 - int(t / 0.32) * 64
        phase += frequency / rate
        wave = tanh(3.5 * sin(tau * phase)) + 0.44 * sin(pi * phase)
        yield wave * exp(-5 * p) * min(1, p * 200, max(0, 0.29 - p) * 18)


def _brake(rate):
    # The bay takes the load. Step down the divider and bleed air as it winds down.
    rng = Random(83)
    phase = low = mid = 0.0
    for i in range(round(rate * 1.52)):
        t = i / rate
        phase += (66 + 18500 / (47 + int(t * 72) ** 1.62)) / rate
        noise = rng.uniform(-1, 1)
        low += 0.05 * (noise - low)
        mid += 0.28 * (noise - mid)
        motor = 0.44 * sin(tau * phase) + 0.19 * sin(tau * 2.04 * phase)
        vent = (mid - low) * max(0, 1 - abs(t - 0.53) / 0.41)
        yield min(1, 7 * t) * (motor + 2.6 * low) * exp(-1.85 * t) + 0.55 * vent


def _latch(rate):
    # Two metal catches and the short pneumatic release behind them.
    rng = Random(84)
    bass = mid = 0.0
    for i in range(round(rate * 1.08)):
        t = i / rate
        noise = rng.uniform(-1, 1)
        bass += 0.094 * (noise - bass)
        mid += 0.43 * (noise - mid)
        strike = 0.0
        for delay, gain, pitch in ((0, 1.0, 141), (0.143, 0.81, 107)):
            u = t - delay
            if u >= 0:
                metal = 0.31 * sin(tau * 6.21 * pitch * u) + 0.13 * sin(tau * 9.18 * pitch * u)
                thump = sin(tau * u * (pitch - 157 * u))
                strike += gain * ((noise + metal) * exp(-45 * u) + (thump + 3 * bass) * exp(-16 * u))
        hiss = min(1, max(0, (t - 0.17) * 18)) * exp(-4.2 * max(0, t - 0.23))
        yield tanh(1.08 * strike) + 0.68 * (mid - bass) * hiss


def _roll(rate):
    # On the longer final shot the Viper comes nearly up to the lens.
    rng = Random(85)
    phase = low = mid = 0.0
    for i in range(round(rate * 2.24)):
        t = i / rate
        pass_by = 1 / (1 + exp(16 * (1.69 - t)))
        phase += round((272 + 72 * t - 232 * pass_by) / 5) * 5 / rate
        noise = rng.uniform(-1, 1)
        low += 0.084 * (noise - low)
        mid += 0.4 * (noise - mid)
        ground = low * (2.25 + 0.3 * sin(tau * t * 17)) + 0.49 * mid
        whine = sin(tau * phase) + 0.31 * sin(tau * 2.06 * phase)
        yield (0.39 * whine + ground) * (0.08 + 0.92 / (1 + (3.6 * (t - 1.71)) ** 2))


# Voice, peak allowance. The approach is the only repeating sound.
VOICES = {
    "approach": (_approach, 0.068),
    "gate": (_gate, 0.101),
    "skip": (_warning, 0.091),
    "abort": (lambda rate: _warning(rate, abort=True), 0.12),
    "brake": (_brake, 0.166),
    "latch": (_latch, 0.21),
    "roll": (_roll, 0.185),
}
