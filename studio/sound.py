"""Original score and cue synthesizer. No samples, external voices or background loops."""

import wave

import numpy as np

from .common import brand

RATE = 48000


def score(spec, dest):
    b = brand(spec["brand"])
    duration = sum(sc["seconds"] for sc in spec["scenes"])
    arr = np.zeros((round(duration * RATE), 2))

    def note(start, pitch, duration, level, pan=0, attack=0.02, bright=0.24):
        p = round(start * RATE)
        n = min(len(arr) - p, round(duration * RATE))
        if n <= 0:
            return
        t = np.arange(n) / RATE
        envelope = (
            np.minimum(1, t / attack)
            * np.exp(-t / duration * 3.6)
            * np.minimum(1, (duration - t) * 10)
        )
        ph = 2 * np.pi * pitch * t
        sig = (
            level
            * (
                np.sin(ph)
                + bright * np.sin(ph * 2.003)
                + bright * 0.35 * np.sin(ph * 3.99)
            )
            * envelope
        )
        arr[p : p + n, 0] += sig * (1 - pan * 0.36)
        arr[p : p + n, 1] += sig * (1 + pan * 0.36)

    scale = b["music"]
    beat = 60 / b["tempo"]
    tune = [0, 4, 2, 3, 5, 4, 2, 6, 0, 2, 5, 6, 4, 5, 2, 1]
    turn = (int(spec["episode"]) - 1) % len(tune)
    tune = tune[turn * 3 % 16 :] + tune[: turn * 3 % 16]
    beat = 60 / (b["tempo"] + [0, -8, 7, -3][turn % 4])
    for j in range(int(duration / beat) + 1):
        t = j * beat
        if j % 4 == 0:
            for k in [0, 1, 3]:
                note(
                    t,
                    scale[(k + [0, 1, 2, 0][(j // 4) % 4])] / 2,
                    beat * 7,
                    0.082,
                    (-0.45 if k == 0 else 0.4),
                    0.34,
                    0.14,
                )
        if j % 8 != 7:
            note(
                t,
                scale[tune[j % 16]],
                beat * 2.6,
                0.095,
                (-1) ** j * 0.44,
                0.006,
            )
            note(
                t + 0.31, scale[tune[j % 16]], beat * 1.6, 0.023, (-1) ** (j + 1) * 0.8
            )
        note(t, scale[0] * 0.5, beat * 0.8, 0.12, 0, 0.009, 0.18)
        note(t + beat * 0.52, scale[(j + 3) % 7] * 2, 0.145, 0.035, 0.13, 0.005, 0.4)
    start = 0
    for sc in spec["scenes"]:
        cue = sc.get("sound")
        if cue in ("bell", "tick", "chime", "switch"):
            for i, f in enumerate(
                {
                    "tick": [880],
                    "chime": [587.33, 880, 1174.66],
                    "bell": [523.25, 783.99],
                    "switch": [130.81, 659.25],
                }[cue]
            ):
                note(
                    start + (1.17 if cue == "switch" else 0.03) + i * 0.127,
                    f,
                    0.19 if cue == "tick" else 2.5,
                    0.066,
                    0,
                    0.007,
                )
        start += sc["seconds"]
    arr[:2400] *= np.linspace(0, 1, 2400)[:, None]
    arr[-38400:] *= np.linspace(1, 0, 38400)[:, None]
    with wave.open(str(dest), "wb") as f:
        f.setframerate(RATE)
        f.setsampwidth(2)
        f.setnchannels(2)
        f.writeframes((np.clip(arr, -1, 1) * 28000).astype("<i2").tobytes())
