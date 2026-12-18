"""Write a short transition as PNG frames in out/, plus the middle frame of every transition."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from gl_transitions_numpy import KINDS, render, transition_frames

OUT = Path(__file__).resolve().parent / "out"


def _pictures(h: int = 270, w: int = 480):
    """Two made-up pictures: a warm gradient and a blue checkerboard."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.zeros((h, w, 3), np.uint8)
    a[..., 0] = (200 + 55 * xx / w).astype(np.uint8)
    a[..., 1] = (60 + 140 * yy / h).astype(np.uint8)
    a[..., 2] = 40
    checker = ((xx // 30 + yy // 30) % 2).astype(bool)
    b = np.zeros((h, w, 3), np.uint8)
    b[checker] = (30, 90, 220)
    b[~checker] = (230, 240, 255)
    return a, b


def main() -> None:
    OUT.mkdir(exist_ok=True)
    a, b = _pictures()
    frames = transition_frames("directional_warp", a, b, frames=12)
    for i, frame in enumerate(frames):
        Image.fromarray(frame).save(OUT / f"directional_warp_{i:02d}.png")
    for kind in KINDS:
        Image.fromarray(render(kind, a, b, 0.5)).save(OUT / f"middle_{kind}.png")
    print(f"saved {len(frames)} frames of directional_warp and the middle frame of "
          f"{len(KINDS)} transitions to {OUT}")
    print("transitions:", ", ".join(KINDS))


if __name__ == "__main__":
    main()
