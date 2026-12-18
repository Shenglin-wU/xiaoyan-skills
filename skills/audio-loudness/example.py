"""Measure a quiet test tone and bring it to -14 LUFS (the level most video platforms play at)."""

import numpy as np

from audio_loudness import CEILING, measure, normalise

RATE = 48_000
t = np.arange(RATE * 10) / RATE
# A stereo 1 kHz tone at -26 dBFS with a sharp click in the middle.
sound = np.vstack([10 ** (-26 / 20) * np.sin(2 * np.pi * 1000 * t)] * 2).astype("float32")
sound[:, RATE * 5:RATE * 5 + 100] = 0.6

print(f"before: {measure(sound, RATE):.1f} LUFS, peak {np.abs(sound).max():.2f}")
report = normalise(sound, sound.shape[1], RATE, target=-14.0)
print(f"gain applied: {report['gain_db']} dB -> after: {report['after']} LUFS")
print(f"peak now {np.abs(sound).max():.3f} (ceiling {CEILING:.3f}, -1 dBFS): the click was rounded off, not clipped")
