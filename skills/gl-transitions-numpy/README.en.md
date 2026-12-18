# GL transitions in numpy (gl-transitions-numpy)

[中文](README.md) | **English**

Ten GLSL transitions from gl-transitions rewritten in numpy + OpenCV. No GPU needed: it computes the in-between picture directly from two RGB frames.

## What it does

Given two pictures `a` and `b` of the same size and a progress value `p` (0 to 1), it computes the picture at moment `p` of the change "from `a` to `b`".
Ten transitions:

| Name | Effect | Original author (gl-transitions source file) |
|---|---|---|
| `directional_warp` | diagonal push with warped edges | pschroen (directionalwarp.glsl) |
| `zoom_through` | rush into the first picture, then fade into the next | 0gust1 (SimpleZoom.glsl) |
| `cross_zoom` | radial zoom blur sweeping across the frame | rectalogic, ported by gre (CrossZoom.glsl, from glfx.js zoomblur) |
| `rgb_glitch` | red/green/blue misalignment glitch | Gunnar Roth, after natewave (GlitchMemories.glsl) |
| `swirl` | swirls into a vortex | Sergey Kosarevsky, ported by gre (Swirl.glsl) |
| `ripple` | water ripples | gre (ripple.glsl) |
| `dreamy` | dreamy wave | mikolalysenko (Dreamy.glsl) |
| `burn` | warm burn-through exposure | gre (burn.glsl) |
| `pixelize` | mosaic | gre, after benraziel (pixelize.glsl) |
| `blinds` | window blinds | gre (windowslice.glsl) |

The original GLSL computes each pixel from its coordinate `uv`; here the same maths is done once on the `uv` grid of the whole picture,
which is then sampled with `cv2.remap` (edges extend the way a GL texture's do).

## Where to use it

- Adding a transition between two shots when editing video, making slideshow videos or generating short-form clips in Python.
- Environments with no GPU where you don't want to install OpenGL (servers, CI).

## Install

```bash
pip install -r requirements.txt   # numpy, opencv-python-headless, Pillow (for saving images in the example)
```

It also runs without OpenCV: it falls back to nearest-pixel sampling, which is coarser but correct.

## Quick start

```python
import numpy as np
from gl_transitions_numpy import render, transition_frames

a = np.zeros((360, 640, 3), np.uint8); a[..., 0] = 220   # red
b = np.zeros((360, 640, 3), np.uint8); b[..., 2] = 220   # blue
mid = render("swirl", a, b, 0.5)                          # halfway through the swirl
frames = transition_frames("burn", a, b, frames=24)       # 24 frames, the first is a, the last is b
```

Run the example (writes every frame of one transition, plus the middle frame of each transition, to `out/` in this folder):

```bash
python example.py
```

## API

### `render(kind, a, b, p)`

- `kind`: one of `KINDS`.
- `a`, `b`: `(height, width, 3)` `uint8` RGB arrays of the same size.
- `p`: progress; values outside 0 to 1 are clamped to 0 to 1. `p=0` is roughly `a`, `p=1` roughly `b`.
- Returns: a new `(height, width, 3)` `uint8` array.
- An unknown `kind` simply returns `b` (the same as a hard cut).

```python
render("pixelize", a, b, 0.3).shape   # (360, 640, 3)
```

### `transition_frames(kind, a, b, frames=30)`

Returns a list of `frames` pictures (at least 2): the first at progress 0, the last at progress 1, evenly spaced in between.
Raises `ValueError` for an unknown `kind` or when the two pictures differ in size.

### Constants

- `KINDS`: the names of the ten transitions.
- `SOFT = ("dreamy", "burn", "ripple")`: the gentler ones, which suit a soft sound effect better than a "whoosh".

## Limits and caveats

- The progress `p` is linear; for ease-in / ease-out, apply easing to the time yourself before passing it in.
- Each transition's parameters (direction, cell count, strength) are fixed at the gl-transitions defaults and are not exposed.
- For speed, `cross_zoom` is computed at half resolution and scaled up (the blur hides the detail anyway).
- One 1080p frame takes from tens of milliseconds to a little over a hundred (depending on the transition): fine for rendering video offline, not for real-time playback.
- Only the three RGB channels are handled; transparency is not.

## Running the tests

```bash
# from the repo root
python -m pytest skills/gl-transitions-numpy
# or inside this folder
python -m pytest
```

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence.

The ten transitions are ported from **gl-transitions** (https://github.com/gl-transitions/gl-transitions ).
The original author of each transition is listed in the table above; all are released under the MIT licence. The licence notice is kept at the top of `gl_transitions_numpy/gl_transitions.py`; the full text is:

```
MIT License
Copyright (c) 2017-present gl-transitions contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in the
Software without restriction, including without limitation the rights to use,
copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the
Software, and to permit persons to whom the Software is furnished to do so, subject
to the following conditions: The above copyright notice and this permission notice
shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.
```
