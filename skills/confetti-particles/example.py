"""Draw a confetti burst and a sparkle burst and save a few frames as PNG in out/."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from confetti_particles import SECONDS, burst_frames, draw

OUT = Path(__file__).resolve().parent / "out"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    width, height = 640, 360
    # A dark blue gradient as the "video frame".
    rows = np.linspace(20, 70, height, dtype=np.float32)[:, None]
    frame = np.zeros((height, width, 3), np.uint8)
    frame[..., 0] = (rows * 0.4).astype(np.uint8)
    frame[..., 1] = (rows * 0.5).astype(np.uint8)
    frame[..., 2] = rows.astype(np.uint8)

    saved = []
    for t in (0.1, 0.4, 0.8, 1.4, 2.0):
        img = draw(frame, "confetti", t, seed=7)
        path = OUT / f"confetti_{int(t * 1000):04d}ms.png"
        Image.fromarray(img).save(path)
        saved.append(path.name)

    frames = burst_frames("sparkle", width, height, fps=10, background=frame, seed=3, origin=(0.5, 0.4))
    for i, img in enumerate(frames):
        path = OUT / f"sparkle_{i:02d}.png"
        Image.fromarray(img).save(path)
        saved.append(path.name)

    print(f"confetti lasts {SECONDS['confetti']} s, sparkle {SECONDS['sparkle']} s")
    print(f"saved {len(saved)} frames to {OUT}:")
    for name in saved:
        print("  ", name)


if __name__ == "__main__":
    main()
