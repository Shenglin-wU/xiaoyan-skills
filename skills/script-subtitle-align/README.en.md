# Script-to-subtitle alignment (script-subtitle-align)

[中文](README.md) | **English**

For a video that has a written script, the subtitles use the correct words from the script and the timing from what speech recognition heard. Names, numbers and technical terms the recogniser got wrong are replaced with the way the script writes them.

## What it does

It aligns the "script" with the "word-by-word speech recognition result (the start and end time of each word)" token by token:

- **Tokens that match**: the script's text, the heard time.
- **Misheard stretches** (a stretch of the script lined up against a different stretch of what was heard): the script's text, with the time of the stretch that was heard. This is the correction. Example: heard 「王經裡」 and 「燒錄」 (wrong homophone / wrong word), the subtitle shows the script's 「王經理」 (Manager Wang) and 「備份」 (back up).
- **A few tokens the recogniser dropped** (3 or fewer): timed between the token before and the token after.
- **Whole passages the speaker skipped**: no subtitle (words that were not said should not appear).
- **Things said that are not in the script** (an ad-lib, a retake): subtitled as heard, and also listed in `unscripted`.
- **The same line said twice** (a retake, or a highlight played at the start of the video): both use the script's text and are listed in `repeated`.
- **An English word is one unit**: script `ChatGPT`, heard as `Chat` `GTP`, the subtitle is still `ChatGPT`.
- **The script's punctuation follows the token before it**, so subtitles can break where the script's sentences end; `segments` is already split at sentence ends (。！？；).
- **A script that isn't this talk is refused**: when the script and what was heard have too little in common, it returns `{}` rather than forcing a match. It still recognises a video that uses only a small part of a long script.
- The script can be pasted as text, or given as the path to a `.txt` / `.md` / `.docx` / `.pdf` file.

## Where to use it

- Automatic subtitles for videos read from a script: voice-overs, tutorials, property tours, recorded press releases.
- When you already have word timings from Whisper, a cloud speech service or a similar tool, and want the subtitles in the correct spelling.

## Install

Just put the `script_subtitle_align/` folder into your project. The core uses only the Python standard library; everything below is optional:

```
pip install opencc-python-reimplemented   # treat Simplified and Traditional characters as the same when matching
pip install python-docx                   # read .docx scripts
pip install pypdf                         # read .pdf scripts
```

Without OpenCC, tokens are matched exactly as they are (if the recognition result is in Simplified Chinese and the script in Traditional, they won't match, so installing it is recommended). Without python-docx / pypdf, `problem()` reports `"needs_package"`.

## Quick start

```python
import script_subtitle_align as sa

script = "大家好，我是王經理。今天教大家怎麼備份手機照片！"
heard = "大家好我是王經裡今天教大家怎麼燒錄手機照片"
words = [(i * 0.22, i * 0.22 + 0.2, ch) for i, ch in enumerate(heard)]   # (start s, end s, text)

r = sa.align(words, script)
r["segments"]
# [(0.0, 1.74, '大家好，我是王經理。'), (1.76, 4.6, '今天教大家怎麼備份手機照片！')]
```

(The script reads "Hi everyone, I'm Manager Wang. Today I'll show you how to back up your phone photos!"; what was heard has 經理 misheard as 經裡 and 備份 as 燒錄, and the segments come out in the script's words.)

Run the example: `python example.py`

## API

- `align(words, script: str) -> dict`
  `words`: the speech recognition result, each item `(start, end, text)` (seconds, seconds, word; a word's time is shared out evenly among its characters). `script`: the script text, or the path to a script file. Returns:
  - `words`: `[(start, end, text)]` in the script's text, with punctuation attached after the token;
  - `segments`: `[(start, end, text)]`, one sentence each, split at the script's sentence ends;
  - `matched`: the share of the script that was heard (0–1); `heard`: the share of what was heard that can be found in the script;
  - `unscripted`: `[(start, end, text)]`, things said that are not in the script (two tokens or more);
  - `repeated`: `[(start, end, heard text)]`, stretches said a second time that have been replaced with the script's text.
  Returns `{}` when the script and what was heard don't look like the same talk (less than 30% of the script matched, and less than 50% of what was heard found in the script).
- `as_written(heard_text: str, script: str) -> str`
  Rewrites one heard line in the way the script writes it; if it isn't in the script (or has fewer than 4 characters or words) it is returned unchanged. Example: `as_written("中山路這間三房,開架1380萬,每坪28萬", "…中山路這間三房，開價一千三百八十萬，每坪二十八萬。…")` → `'中山路這間三房，開價一千三百八十萬，每坪二十八萬'` (a property listing: the misheard 開架 "open shelf" becomes the script's 開價 "asking price", and the digits become the script's written-out numbers).
- `read_script(script: str) -> str`
  The script itself: pasted text is returned as is; a single line ending in `.txt`/`.md`/`.docx`/`.pdf` is read as a file (text files are tried as UTF-8, cp950 and UTF-16). Returns `""` if it can't be read.
- `problem(script: str) -> str`
  Why a script can't be used: `"not_found"` (the file doesn't exist), `"unsupported"` (for example `.doc`), `"needs_package"` (python-docx / pypdf not installed), `"empty"` (no content); `""` when it can be used. A path that doesn't exist is never taken as script text.
- `to_traditional(text: str) -> str`
  Converts Simplified Chinese to Taiwan Traditional (`s2tw`) when OpenCC is available; otherwise returns the text unchanged.

## Limits and caveats

- It does **no speech recognition** itself; you need to get per-character (or per-word) timings from another tool first.
- Matching is a sequence comparison per character (Chinese) / per word (English and digits) using `difflib`. When the script and what was actually said differ a lot (heavy rewording, improvised casual speech), results get worse and whole passages may be judged "not in the script" and subtitled as heard.
- Chinese numerals and Arabic digits are not matched against each other (the script's 「一千三百八十萬」 against a heard 「1380萬」 lines up only through the surrounding text, and is replaced as a whole as a "mishearing").
- It does not handle subtitle line length, line breaks, styling or SRT output; `segments` is per sentence, so cut it into lengths that fit the screen yourself.
- `.doc`, `.rtf`, `.odt` and similar formats are not supported.

## Running the tests

From the project root:

```
python -m pytest skills/script-subtitle-align
```

Or inside this folder: `python -m pytest` (without OpenCC or python-docx, some tests check the no-package behaviour instead or are skipped)

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. Optional packages: the Python version of OpenCC (opencc-python-reimplemented, Apache-2.0), python-docx (MIT), pypdf (BSD); this skill contains none of their code.
