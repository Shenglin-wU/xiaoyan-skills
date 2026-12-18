# Confetti and sparkle particle effects (confetti-particles)

[中文](README.md) | **English**

Draws a confetti burst or twinkling sparkles onto a video frame (a numpy RGB array). The same moment in time always draws exactly the same picture.

## What it does

- `confetti`: two "confetti cannons" fire upward and inward from the bottom-left and bottom-right corners of the frame; the confetti flips, drifts down and slowly fades out, over about 2.2 seconds.
- `sparkle`: four-pointed stars that spread out in every direction from a given point, twinkle and fade out, over about 0.9 seconds.
- The particle motion model is ported from the browser library canvas-confetti. Here the per-frame sum of velocities is computed directly by a formula,
  so any frame can be computed straight from the time since the burst started, with no frame-by-frame simulation, and the same `seed` and time always draw the same picture
  (re-rendering an edit or skipping around in a preview never changes it).
- Sizes scale in proportion to the frame height (the original was tuned for a browser window about 900 px tall).

## Where to use it

- When editing video or generating short-form clips in Python, to overlay confetti or sparkles at a moment of celebration, a reveal or an award.
- Any pipeline that handles frames as numpy arrays (OpenCV, PyAV, a custom moviepy frame function, and so on).

## Install

```bash
pip install -r requirements.txt   # numpy, Pillow
```

## Quick start

```python
import numpy as np
from confetti_particles import draw

frame = np.zeros((720, 1280, 3), np.uint8)           # one RGB frame
out = draw(frame, "confetti", 0.5, seed=1)           # how it looks 0.5 s after the burst
```

Run the example (writes a few PNGs to `out/` in this folder):

```bash
python example.py
```

## API

### `draw(img, kind, elapsed, *, seed=0, origin=(0.5, 0.35))`

- `img`: a `(height, width, 3)` `uint8` RGB array; it is not modified.
- `kind`: `"confetti"` or `"sparkle"` (`KINDS`).
- `elapsed`: seconds since the burst started.
- `seed`: the same seed draws the same set of particles; a different seed gives a different set.
- `origin`: the centre of the sparkles, as fractions (0 to 1) of the frame width and height; confetti always fires from the two bottom corners and ignores this value.
- Returns: a new array with the particles drawn on. Before the burst starts (`elapsed < 0`), after it ends (`elapsed >= SECONDS[kind]`),
  or when no particle lands on the frame, the very same `img` object is returned unchanged.

```python
draw(frame, "sparkle", 0.2, origin=(0.25, 0.5)).shape   # (720, 1280, 3)
draw(frame, "confetti", 5.0) is frame                    # True, it ended long ago
```

### `burst_frames(kind, width, height, *, fps=30.0, background=None, seed=0, origin=(0.5, 0.35))`

Produces every frame of a whole burst in one go and returns a list of RGB arrays (each frame its own independent copy).

- `background`: `None` (black), an `(r, g, b)` colour, or a `(height, width, 3)` array.
- The number of frames is `ceil(SECONDS[kind] * fps)`.
- An unknown `kind`, a non-positive size or fps, or a background of the wrong size raises `ValueError`.

```python
frames = burst_frames("confetti", 640, 360, fps=30)   # 66 frames
```

### Constants

- `KINDS = ("confetti", "sparkle")`
- `SECONDS = {"confetti": 2.2, "sparkle": 0.9}`: how many seconds each kind of burst lasts.

## Limits and caveats

- It only draws onto RGB frames and does not output a transparent layer; to overlay it on something else, prepare the background frame first.
- Each frame is drawn as Pillow polygons and then blended; one 1080p frame takes some tens of milliseconds, which suits short clips but not real-time games.
- The confetti always fires from the two bottom corners; for other positions, change `_burst` yourself.
- `draw` draws any name outside `KINDS` the way it draws sparkles (lasting 1.5 seconds), whereas `burst_frames` refuses it outright.

## Running the tests

```bash
# from the repo root
python -m pytest skills/confetti-particles
# or inside this folder
python -m pytest
```

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence.

The particle model is ported from **canvas-confetti** (Kiril Vatev, https://github.com/catdad/canvas-confetti ,
`src/confetti.js`), released under the ISC licence. The original licence notice is kept at the top of `confetti_particles/particles.py`; the full text is:

```
Copyright (c) 2020, Kiril Vatev

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```
