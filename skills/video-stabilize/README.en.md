# Video stabilization (video-stabilize)

[中文](README.md) | **English**

Steadies shaky hand-held video with OpenCV: it tracks feature points, uses RANSAC to work out how the camera moved, smooths that path, and does a trial run before cropping, so it only touches the picture when the result really is steadier.

## What it does

1. **Works out how the camera moved.** On a small greyscale copy of each frame, it follows corner points from one frame to the next with Lucas-Kanade optical flow, and uses RANSAC to find the move most of the points agree on (a shift plus a small rotation about the centre of the frame). People walking past the camera are a minority and get "outvoted" by the background.
2. **Separates out the hand shake.** The per-frame moves add up to the camera's path. Smoothing that path gives the route a steady hand would have taken; the difference is the shake. Deliberate camera moves such as a pan or walking forward are part of the smoothed path, so they are kept. The smoothing width is chosen automatically for each stretch of video.
3. **Moves the picture back.** Each frame is moved the opposite way by that difference, and the picture is enlarged slightly (one factor for the whole video, at most 1.12x) so the black edges that slide in are never visible.
4. **Doesn't act when it shouldn't:**
   - Footage that is already steady (tripod, gimbal, a slow pan): left completely untouched.
   - The method can't help (a frame full of moving people, big camera swings): it first does a trial run on the small copy, and if the shake would drop by less than a quarter it keeps the original picture instead of cropping away 12% of the frame for nothing.
   - The video contains a cut (a big jump between two frames): a new path starts from there.
5. **Reports what it measured:** the shake before correction and after the trial run, and the enlargement factor.

## Where to use it

- Talking-head videos, event footage and vlogs shot hand-held on a phone.
- The "stabilize" feature of an automatic video editor.
- When you only want to know "does this video shake?": `shake_of()` gives you a single number.

## Install

```bash
pip install -r requirements.txt
```

Needs `numpy`, `opencv-python` (tracking and moving the picture) and `av` (PyAV, reading and writing video). Output uses libx264 by default (built into PyAV's official wheels); when it is missing, mpeg4 is used instead.

## Quick start

```python
from video_stabilize import stabilize_file, shake_of

report = stabilize_file("shaky.mp4", "steady.mp4")
print(report["changed"], report["reason"], report["zoom"])
print(shake_of("shaky.mp4"), shake_of("steady.mp4"))
```

Running `python example.py` generates a 4-second shaky clip by itself (a slow pan plus hand shake), stabilizes it and prints the shake before and after (typically reduced by 90% or more).

## API

### `stabilize_file(src, dst, *, cache_dir=None, codec=None, crf=18, keep_audio=True, cancelled=None) -> dict`

Stabilizes the whole video `src` and writes it to `dst` (which must be a different file). The audio is copied as is, without re-encoding. Returns:

```python
{"ok": True, "changed": True, "written": True, "reason": "", "output": "steady.mp4",
 "pieces": 1, "steadied": 1, "already_steady": 0, "no_gain": 0, "frames": 100,
 "before": 0.01823, "after": 0.00105, "zoom": 1.05}
```

- `changed=False`: the footage was already steady (`reason="already_steady"`) or the method couldn't help (`reason="no_gain"`); `dst` is a byte-for-byte copy of the original.
- `ok=False`: `reason` is `"unreadable"` (the video could not be read), `"odd_size"` (width or height is odd) or `"cancelled"` (`cancelled()` returned True; no half-written file is left behind).
- `before` / `after`: the amount of shake (the mean change in the per-frame move, as a fraction of the long side; `after` is the trial-run value).
- `cache_dir`: a folder for analysis results (keyed by file path, size and modification time) so the same video doesn't have to be analysed again next time. Defaults to `None`, which leaves nothing on disk.
- `codec`: `"libx264"` (default, quality controlled by `crf`) or any other encoder PyAV supports.

### `shake_of(path, start=0.0, end=None, *, cache_dir=None) -> float | None`

How much this video (or a stretch of it, in seconds) shakes. Returns `None` if it can't be read. Anything below `STEADY_BELOW` (0.00025) counts as already steady.

Example: `shake_of("shaky.mp4")` → `0.0182`

### `measure(path, start=0.0, end=None, *, cancelled=None, cache_dir=None) -> Motion | None`

Measures the camera move frame by frame. `Motion` fields: `times` (each frame's time in seconds), `dx`, `dy` (original pixels), `da` (radians), `cuts` (frame indices of cuts), `width`, `height`.

### `correction(motion, fps=30.0) -> Steady`

Computes each frame's correction from a `Motion`. `Steady` fields: `cx`, `cy`, `ca` (the shift and rotation to apply to each frame), `shake`, `zoom`, `steady_already`, `after`, `no_gain`; properties `moved` (whether this stretch is to be moved) and `span` (start and end in seconds).

### `for_file(path, ranges, *, cancelled=None, cache_dir=None) -> FileSteady | None`

The corrections for the stretches of a video you will use (`ranges` is `[(start_s, end_s), ...]`; stretches close together are merged), already filtered by the trial run. `FileSteady`:

- `matrix(t)`: the 2x3 affine matrix (in original pixel coordinates) to apply to the frame at second `t`, or `None` when no correction is needed.
- `report()`: the measured numbers (the same fields as `stabilize_file` above).
- `active`: whether any stretch is to be moved.
- `zoom`: the enlargement factor for the whole video.

### `trial(path, steady, start, end, *, cancelled=None) -> float | None`

Applies the correction to the small copy and measures again, returning the shake that remains. `for_file` uses it internally to decide whether to keep a correction.

### `warp_yuv(arr, height, matrix) -> ndarray`

Applies the move to one yuv420p frame (`arr` has shape `(height*3/2, width)` and is modified in place): the Y plane is moved by the matrix, the U and V planes by half the distance. Returns the input unchanged when the width or height is odd, `matrix` is `None`, or OpenCV is not available.

### `steady_frame(frame, matrix) -> av.VideoFrame`

Converts a frame decoded by PyAV to yuv420p and applies the move, keeping the original timestamp. Call it frame by frame when you write your own editing pipeline: `steady_frame(frame, steady.matrix(t))`.

### `merged(ranges) -> list`

Merges time stretches less than 2 seconds apart. Example: `merged([(0, 2), (3, 4), (20, 21)])` → `[(0.0, 4.0), (20.0, 21.0)]`

### Constants

`STEADY_BELOW` (the threshold for "already steady"), `MAX_ZOOM` (1.12, the most it will crop), `MIN_GAIN` (0.25, the minimum share of shake the trial run must remove).

## Limits and caveats

- Only shifts and small rotations about the centre are corrected; rolling-shutter wobble ("jello") and zoom shake are not handled.
- The picture is enlarged at most 1.12x; when the shake needs more room than that, the excess is left in (black edges are never allowed to slide into the frame).
- The video's rotation metadata (the rotate tag on portrait phone video) is not handled; the output frames are oriented exactly as they decode.
- Output is always yuv420p, and the width and height must be even.
- When the picture has almost no texture (a white wall), no movement can be read and nothing is corrected.
- Analysis runs on a 640-pixel thumbnail and takes about 3 seconds per 12 seconds of 720p video (depending on the computer); writing the output re-encodes the whole video.
- There is a small in-process cache (at most 64 stretches, keyed by path, file size and modification time).

## Running the tests

```bash
python -m pytest skills/video-stabilize     # from the repo root
python -m pytest                            # inside the skills/video-stabilize folder
```

The tests use `tests/_footage.py` to generate synthetic video (a textured picture, a random shake of a few pixels each frame, and a slow pan at the same time) with a known answer: after stabilizing, the shake must be below 35% of the original, the pan must be kept, no black edge may appear in the corners, and the audio must be copied over. They also cover footage that is already steady, footage the method can't help, unreadable files and cancelling partway through. About 7 seconds.

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. It was written from textbook methods (Lucas-Kanade optical flow, RANSAC estimation, path smoothing) and uses no code from other projects. The original analysis cache lived in Xiaoyan's own folder; here it is the optional `cache_dir` parameter instead (no caching by default). `stabilize_file` / `steady_frame` are a standalone version distilled from the way Xiaoyan's editor applies the correction frame by frame.
