# Video sound effects (video-sound-fx)

[中文](README.md) | **English**

Seven sound effects commonly used in video editing: whoosh, swish and riser are synthesised on the fly with numpy; pop, ding, tick and impact play bundled CC0 recordings. It also comes with tools to place them on an audio track, keep them from crowding together, and cap the number of effects per video.

## What it does

- `make(kind)`: produces a 48 kHz stereo sound effect (`(2, n)` float32). Each use with a different seed (for example, using the moment in time as the seed) sounds slightly different, so the same sound is never repeated like a machine gun.
  - whoosh / swish / riser: white noise through a band-pass filter whose centre frequency moves, plus an envelope, so it sounds like something sweeping past or coming closer; whoosh and swish pan from side to side.
  - pop / ding / tick / impact: picks one of the 15 bundled Kenney CC0 recordings and shifts its pitch up or down by a random ±5% each time. When a recording cannot be read (for example, PyAV is not installed), a synthesised version is used instead, with no error.
- `mix_into()`: adds a list of `(seconds, kind)` effects to a video's audio track; whoosh / swish / riser start early so the loudest point of the sound lands exactly on that moment.
- `spaced()`: of effects that are too close together (within 0.25 seconds by default), only the first is kept.
- `budget()`: at most one effect per 10 seconds of video (at least two), keeping the weightier kinds first (impact > riser > whoosh > ding > swish > pop > tick). Basis: in an analysis of 100 high-view short videos, half used no sound effects at all, and those that did used a median of only two; an effect on every transition and every subtitle line sounds noisy.
- `write_wav()`: saves a 16-bit WAV with the standard library.

## Where to use it

- Automatic editing programs: a whoosh on a transition, a pop when a picture or text card appears, an impact on the opening title, a tick as each list item appears.
- Presentations, animations and game prototypes that need simple sound effects without hunting through a sound library.

## Install

```bash
pip install -r requirements.txt
```

- `numpy>=1.24`: required.
- `av>=12.0` (PyAV): used to decode the bundled .ogg recordings. **Optional**: without it, pop / ding / tick / impact use synthesised versions.

Copy the whole `video_sound_fx/` folder (including the `sfx/` subfolder) into your project and import it.

## Quick start

```python
import numpy as np
from video_sound_fx import RATE, make, mix_into, spaced, budget, write_wav

track = np.zeros((2, RATE * 10), dtype=np.float32)        # a 10-second video audio track (stereo)
events = [(1.0, "whoosh"), (1.1, "pop"), (3.0, "ding"), (8.0, "impact")]
events = budget(spaced(events), total=10.0)               # drop those too close together, cap the number
mix_into(track, track.shape[1], events)                   # added straight into track
write_wav("demo.wav", track)
```

Running `python example.py` lists each effect's length and source and saves a demo WAV in the system's temporary folder.

## API

### `make(kind, seed=0, seconds=None) -> numpy.ndarray`

Produces one sound effect and returns `(2, n)` float32 stereo at sample rate `RATE` (48000).

- `kind`: `"whoosh"`, `"swish"`, `"riser"`, `"pop"`, `"ding"`, `"impact"`, `"tick"` (that is, `KINDS`); any other value raises `ValueError`.
- `seed`: the same seed gives the same sound; different seeds give slightly different sounds.
- `seconds`: only applies to whoosh / swish / riser, setting the length. Passing `seconds` for pop / ding / tick / impact only makes them use the synthesised version (the length is still the fixed `seconds_of(kind)`); it does not change the length.

Example: `make("whoosh", seed=1).shape` → `(2, 21600)` (0.45 seconds)

### `mix_into(sound, n_samples, events, gain=0.55) -> int`

Adds `events` (`[(seconds, kind), ...]`) to `sound` (`(2, n)`, **rewritten in place**) and returns how many were actually placed. Unknown kinds and events past the end of the track are skipped. Each effect's seed is taken from its moment in time.

Example: `mix_into(track, track.shape[1], [(1.0, "pop"), (2.0, "ding")])` → `2`

### `spaced(events, gap=0.25) -> list`

Sorts by time and skips any event closer than `gap` seconds to the one before it.

Example: `spaced([(1.0, "pop"), (1.1, "pop"), (2.0, "ding")])` → `[(1.0, "pop"), (2.0, "ding")]`

### `budget(events, total, per=10.0) -> list`

A video of `total` seconds keeps at most `round(total / per)` effects (at least 2), weightier kinds first; the result is sorted by time.

Example: a 30-second video with 28 effects → 3 kept (kinds like impact and whoosh first).

### `seconds_of(kind) -> float`

The length of the synthesised version in seconds. Unknown kinds return 0.3.

### `recordings(kind) -> list[Path]`

The paths of the bundled recordings for this kind; an empty list for whoosh / swish / riser.

### `write_wav(path, sound, rate=RATE) -> None`

Saves a `(channels, n)` (or one-dimensional) float sound as a 16-bit WAV; anything beyond ±1 is clipped.

### Constants

`RATE = 48000`, `KINDS`, `SECONDS_PER_EFFECT = 10.0`.

## Limits and caveats

- The synthesised effects are simple signal processing, not a realistic sound library; for specific sounds (breaking glass, applause), find other material.
- 48 kHz stereo only; resample yourself for other sample rates.
- `mix_into` only adds; it does not duck the voice or limit the result. The mixed track may go above 1.0, so deal with that before output (for example with loudness normalisation from the audio-loudness skill).
- Decoded recordings stay in an in-memory cache (15 short files, very small).

## Running the tests

```bash
python -m pytest skills/video-sound-fx     # from the repository root
python -m pytest                           # inside the skills/video-sound-fx folder
```

Without PyAV installed, the one test that needs to decode the recordings is skipped automatically; the rest run as usual.

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence. The synthesised effects are our own code.

**Third-party material (THIRD-PARTY):** the 15 .ogg recordings in `video_sound_fx/sfx/` were made by Kenney (www.kenney.nl), taken from the two asset packs *Interface Sounds 1.0* and *Impact Sounds*, and released under Creative Commons Zero (CC0 1.0, public domain): http://creativecommons.org/publicdomain/zero/1.0/ . The original licence text is kept in `sfx/Kenney-License.txt`, and the original file name of each file is listed in `sfx/README.md`. CC0 does not require attribution; it is given here anyway as thanks.
