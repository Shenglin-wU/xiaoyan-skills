"""Make every effect, place a few on a 4-second track and save it as a WAV you can play."""

import tempfile
from pathlib import Path

import numpy as np

from video_sound_fx import KINDS, RATE, budget, make, mix_into, recordings, spaced, write_wav

for kind in KINDS:
    x = make(kind, seed=1)
    source = "recording (Kenney CC0)" if recordings(kind) else "synthesised"
    print(f"{kind:7s} {x.shape[1] / RATE:5.2f} s  peak {np.abs(x).max():.2f}  {source}")

events = spaced([(0.5, "whoosh"), (0.55, "pop"), (1.5, "pop"), (2.2, "ding"), (3.2, "impact")])
events = budget(events, total=4.0, per=1.0)
track = np.zeros((2, RATE * 4), dtype=np.float32)
print(f"placed {mix_into(track, track.shape[1], events)} effects: {events}")
out = Path(tempfile.gettempdir()) / "video_sound_fx_demo.wav"
write_wav(out, track)
print(f"saved {out}")
