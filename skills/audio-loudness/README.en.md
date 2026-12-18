# Audio loudness measurement and normalisation (audio-loudness)

[中文](README.md) | **English**

Measures the integrated loudness (LUFS) of a piece of sound according to ITU-R BS.1770-4 / EBU R128, and brings a whole mix to a chosen loudness, using numpy only.

## What it does

- Measures integrated loudness (LUFS): K-weighting filter (high shelf + high-pass), 400 ms blocks every 100 ms, a -70 LUFS absolute gate, and a relative gate 10 LU below the ungated loudness - all as the standard specifies.
- Brings the whole sound to a target loudness (default -14 LUFS, roughly the level YouTube, Instagram and Facebook play videos at).
- When turning the sound up, peaks above -1 dBFS are rounded back with a "soft knee" instead of being hard-clipped into flat-topped distortion.
- Near-silent sound is boosted by at most 15 dB, so the noise floor is not blown up into hiss; sound already close to the target (within 0.5 dB) is left alone.
- No scipy needed: the filtering is done in the frequency domain, 30 seconds at a time.

## Where to use it

- Editing programs that even out the volume before exporting a video, so one clip is not much quieter or louder than another.
- Checking the volume of podcasts, narration and voice messages.
- Anywhere you need a number for "how loud is this sound" (for example, to tell whether a recording is too quiet).

## Install

```bash
pip install -r requirements.txt
```

Only `numpy>=1.24` is needed. Copy the `audio_loudness/` folder into your project and import it.

## Quick start

```python
import numpy as np
from audio_loudness import measure, normalise

RATE = 48_000
t = np.arange(RATE * 10) / RATE
sound = np.vstack([0.05 * np.sin(2 * np.pi * 1000 * t)] * 2).astype("float32")  # (channels, samples)

print(measure(sound, RATE))                       # about -26.0 LUFS
report = normalise(sound, sound.shape[1], RATE)   # rewrites sound in place
print(report)  # {'before': -26.0, 'after': -14.0, 'gain_db': 12.0, 'changed': True}
```

You can also run `python example.py` to see a demonstration.

## API

Sound is always a numpy array shaped `(channels, samples)`, with values from -1 to 1 (float32 preferred).

### `measure(sound, rate=48000) -> float | None`

The integrated loudness of the whole sound. `sound` may be `(channels, n)` or a one-dimensional mono array. Returns `None` when all of it is below the -70 LUFS gate.

Example: `measure(sound, 48000)` → `-23.0`

### `integrated_lufs(sound, n_samples, rate) -> float | None`

The same, but you give the number of samples `n_samples` yourself (only the first `n_samples` samples are measured; useful for measuring part of a very large array or a memmap). `sound` must be two-dimensional.

Example: `integrated_lufs(s, s.shape[1], 48000)` → `-23.0`

### `block_powers(sound, n_samples, rate) -> numpy.ndarray`

The K-weighted mean square (summed over channels) of 400 ms blocks, one block every 100 ms. Useful for plotting loudness over time, or for computing short-term loudness yourself. To convert to LUFS: `-0.691 + 10 * log10(power)`.

Example: a 5-second steady tone → an array of length 47, all values about the same.

### `normalise(sound, n_samples, rate, *, target=-14.0) -> dict`

Brings the whole sound to `target` LUFS, **rewriting `sound` in place** (so the array must be writable). Returns:

```python
{"before": -25.6, "after": -14.0, "gain_db": 11.6, "changed": True}
```

- Complete silence: `{"before": None, "after": None, "gain_db": 0.0, "changed": False}`
- Already within ±0.5 dB of the target: `changed` is `False` and no sample is touched.
- The boost is at most `MAX_BOOST_DB` (15 dB), so for very quiet sound `after` may still fall short of the target.

### Constants

- `TARGET_LUFS = -14.0`: the default target loudness.
- `CEILING`: -1 dBFS (about 0.891), the limit the soft knee rounds peaks down to.
- `MAX_BOOST_DB = 15.0`: the largest boost in dB.
- `MIN_CHANGE_DB = 0.5`: a difference smaller than this is not adjusted.

## Limits and caveats

- Only "integrated loudness" is implemented; short-term loudness, momentary loudness and loudness range (LRA) are not. You can compute them yourself from `block_powers` if needed.
- Peaks are judged on sample values, not true peak (which needs oversampling); a rounded-off peak does not exceed -1 dBFS at the sample points.
- Channel weights: every channel has a weight of 1 (which is what the standard specifies for left and right); the 1.41 weight of the surround channels in 5.1 is not implemented.
- Loudness is always computed over the whole sound and is not adjusted section by section (this is not an automatic gain control or compressor).
- `normalise` rewrites the array passed in; `copy()` it first if you need to keep the original.

## Running the tests

From the repository root or inside this folder:

```bash
python -m pytest skills/audio-loudness     # from the repository root
python -m pytest                           # inside the skills/audio-loudness folder
```

The tests use the EBU Tech 3341 calibration signals (1 kHz stereo sine waves at -23 / -33 dBFS) to confirm the measurement error is within 0.1 LU.

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence. The algorithm is our own implementation of the public standards ITU-R BS.1770-4 and EBU R128; the K-weighting filter coefficients are the standard's own values (the same ones pyloudnorm and libebur128 use), and no code was copied from either project.
