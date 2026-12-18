# Background noise removal (audio-denoise)

[中文](README.md) | **English**

Uses "spectral gating" to turn down steady background noise under a voice (air conditioner, fan, traffic, the hiss of a phone's microphone) while leaving the voice alone. When there is no steady noise to learn from, it refuses and says why. numpy only.

## What it does

1. **First it listens to what the noise sounds like.** The recording is cut into pieces of 0.1 seconds; the quietest tenth (the pauses between speech) is taken as "the room alone", and the noise level at each frequency is computed from it (the noise profile).
2. **It only turns down places where the noise is on its own.** At each moment and each frequency, if the sound is only a little louder than the noise it is turned down; where the voice clearly rises above the noise it is left alone. The gate opens instantly (the start of a word is not swallowed) and closes slowly (about 35 ms, so the end of a word is not cut off), and it has a floor: a little room sound is kept, because dead silence between words sounds strange and also causes watery-sounding artefacts.
3. **If it cannot do the job, it does nothing and says why:**
   - `no_quiet_parts`: music or voices change from start to end, and there is no quiet stretch holding only steady noise (forcing it would swallow the sound you want to keep as well).
   - `clean`: the recording is already clean.
   - `silent`: there is almost no sound.
   - `too_short`: under 3 seconds, too short to hear the noise.
4. **Afterwards it measures the result for you:** how many dB the quiet parts (the pauses) were lowered, and how many dB the voice (the loud parts) changed.

## Where to use it

- Talking-head videos, interviews, podcasts and voice memos recorded on a phone with an air conditioner or fan in the background.
- The back end of a "noise reduction" button in a video editing program.
- Pre-processing before speech recognition (when the background noise is steady).

## Install

```bash
pip install -r requirements.txt
```

Only `numpy>=1.24` is needed. Copy the `audio_denoise/` folder into your project and import it.

## Quick start

```python
import numpy as np
from audio_denoise import reduce_noise

# sound: (channels, samples) or one-dimensional mono, float, range -1 to 1, sample rate 48 kHz
got = reduce_noise(sound, 48000)
if got["ok"]:
    clean = got["sound"]
    print("停頓處壓低了", got["measured"]["reduced_db"], "dB")
else:
    print("沒有降噪：", got["message"])   # reason in Chinese; English in got["message_en"]
```

Glosses: 「停頓處壓低了」 = "the pauses were lowered by"; 「沒有降噪：」 = "no noise reduction done:".

Run `python example.py` to see a "voice + white noise" signal turned down by about 13 dB with the voice almost unchanged, and an example of a steady tone being refused.

## API

### `reduce_noise(sound, rate=48000, *, strong=False, in_place=False) -> dict`

Does it all in one call: learns the noise from `sound` itself, then turns it down. Returns:

```python
{
  "ok": True,                 # False means refused
  "reason": "",               # when refused: "no_quiet_parts" / "clean" / "silent" / "too_short"
  "message": "",              # the reason for refusing (Traditional Chinese)
  "message_en": "",           # the reason for refusing (English)
  "sound": ndarray,           # the processed sound; unchanged when refused (a copy by default)
  "measured": {"floor_before_db": -30.5, "floor_after_db": -44.1, "reduced_db": 13.6,
               "voice_change_db": -0.4, "strong": False},
  "profile": Profile,         # the noise profile that was learned
}
```

- `strong=True`: turns the noise down further (floor -22 dB; the default is -14 dB).
- `in_place=True`: writes straight into the array passed in (only works when it is already float32; any other type is first converted into a new array).

### `profile_from(chunks, rate=48000) -> Profile | None`

Listens to a recording and learns its noise profile. `chunks` is an iterable of `(channels, n)` float arrays (you can pass the whole thing at once as `[sound]`, or stream it in pieces; at most the first 10 minutes are listened to). Returns `None` for less than 3 seconds.

`Profile` fields: `noise` (the noise level at each frequency, 513 values), `floor_db` (the level of the quiet parts), `loud_db` (the level of the loud parts), `seconds` (how many seconds were listened to), `reason` (why it cannot be used; an empty string means it can), `varies` (how much the quiet stretches vary - the smaller, the more it is like steady noise), `usable` (a property).

### `apply(sound, start, end, profile, rate=48000, strong=False, cancelled=None, level=1.0) -> dict | None`

Turns down the noise in `sound[:, start:end]`, **rewriting it in place** (float32; a numpy memmap also works, which suits very long files). The returned dict is the same as `measured` above; returns `None` when the section is too short, `profile` is not usable, or `cancelled()` returns True.

- `level`: the volume factor this sound is actually played at (for example, if it was multiplied by 0.5 in the mix, the noise is quieter too; pass 0.5 so the profile matches).
- `cancelled`: an optional function; when it returns True partway through a long file, processing stops.

### `levels(sound, rate=48000) -> (float, float)`

In units of 0.1 seconds, returns (the average level in dB of the quietest tenth, the average level in dB of the loudest tenth).

Example: `levels(sound, 48000)` → `(-30.5, -14.0)`

### Constants

- `STRENGTHS`: `{"normal": (over-subtraction factor, floor), "strong": (...)}`.
- `REASONS` / `REASONS_EN`: Chinese / English descriptions of the refusal reasons.

## Limits and caveats

- Only **steady** noise is handled. Sounds that change - wind, passing cars, other people talking, background music - are not handled (they are judged `no_quiet_parts` and refused).
- The recording needs pauses (gaps between speech) to learn the noise from; a recording of non-stop talking with no pauses cannot be learned from.
- With several channels, one gain is computed from the average of the channels and applied to every channel (left and right are never treated differently).
- The noise profile is learned from the first 10 minutes only; if the surroundings change later (moving to another room), it is not learned again.
- This is not AI noise reduction (there is no neural-network model); its effect under heavy noise is limited, and it keeps a little background noise to avoid artefacts.
- The parameters (FFT 1024, hop 256) are tuned for 48 kHz; other sample rates work, but the time resolution changes with them.

## Running the tests

```bash
python -m pytest skills/audio-denoise     # from the repository root
python -m pytest                          # inside the skills/audio-denoise folder
```

The tests use synthetic signals (intermittent voice-like tones + white noise) whose answers are known: the pauses must drop by 8 dB or more and the voice must change by less than 2 dB. They also test the refusals (a steady tone, a changing background, too short, too clean, silence).

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence. It was written from the textbook spectral-gating method and uses no code from other projects.
