# Spoken sentence cleanup (spoken-cleanup)

[中文](README.md) | **English**

Turns a Chinese sentence from speech recognition into what the speaker actually meant: it removes hesitation sounds such as 「嗯、呃、那個」 ("um, uh, that…") and applies the corrections the speaker made out loud (「三點，不對，四點」 "three o'clock, no, four o'clock" → 「四點」 "four o'clock").

## What it does

- **Removes hesitation sounds**: 「嗯 那個 幫我查一下明天台北天氣」 → 「幫我查一下明天台北天氣」 ("um, that… check tomorrow's weather in Taipei for me" → "check tomorrow's weather in Taipei for me"). It removes only 「嗯／呃／欸／um／uh」 standing on their own, and 「那個／就是／然後／這個」 ("that / I mean / then / this") at the start of a sentence followed by a pause; the 「那個」 in 「那個檔案打開」 ("open that file") is kept.
- **Applies the speaker's own corrections** (rules only, no AI model):
  - A time, date or quantity is replaced where it stood, and every other word is kept: 「提醒我下週三開會，不對，下週五」 → 「提醒我下週五開會」 ("remind me about the meeting next Wednesday, no, next Friday" → "remind me about the meeting next Friday"); 「下午三點，不對，四點」 ("3 pm, no, four o'clock") is still the afternoon; 「三月五號…，不對，六號」 ("March 5th…, no, the 6th") is still March.
  - Starting over: 「打開 Excel，啊不對，打開 Word」 → 「打開 Word」 ("open Excel, oh no, open Word" → "open Word").
  - It also recognises a correction with no pause: 「明天三點不對四點提醒我開會」 ("tomorrow three no four o'clock remind me about the meeting").
- **Guard**: the result may only contain characters the speaker said, and no character may appear more times than in the original sentence; otherwise the original sentence is returned unchanged.
- **No guessing**: corrections the rules cannot place with confidence (「提醒我明天開會，不對，算了」 "remind me about the meeting tomorrow, no, never mind"; 「三加五，不對，四加五」 "three plus five, no, four plus five") are left as they are, and `has_open_correction` reports them, so the caller can hand the whole sentence to a model or a person.
- **Chinese numerals**: `to_int("二十五")` → 25 (zero to ninety-nine; half-width and full-width Arabic digits are also accepted).

Python standard library only.

## Where to use it

- Voice assistants and dictation tools: tidy up the recognised text before it reaches fixed rules (reminder parsing, command routing).
- Pre-processing for customer-service or meeting transcripts.
- Anywhere a spoken "got it wrong, then corrected it" sentence has to become a clean command.

## Install

Copy the `spoken_cleanup/` folder into your project. There are no dependencies (`requirements.txt` is empty).

## Quick start

```python
import spoken_cleanup as sc

sc.tidy("嗯，明天三點，呃，不對，四點叫我起床")      # '明天四點叫我起床'
sc.clean("幫我訂三張票，不對，五張")                  # '幫我訂五張票'
sc.has_open_correction("提醒我明天開會，不對，算了")   # True (the rules cannot place it; the sentence is left as is)
```

Glosses: "um, tomorrow at three, uh, no, wake me at four" → "wake me at four tomorrow"; "book three tickets for me, no, five" → "book five tickets for me"; "remind me about the meeting tomorrow, no, never mind".

Run the example: `python example.py`

## API

- `tidy(text: str) -> str`
  Runs `strip_fillers` and then `clean`; this is the one to use in most cases. Example: `tidy("嗯，明天三點，呃，不對，四點叫我起床")` → `'明天四點叫我起床'`.
- `clean(text: str) -> str`
  Applies the speaker's own corrections. A sentence the rules cannot place, or one that is not a correction at all, is returned unchanged (only leading and trailing whitespace is removed). Example: `clean("明天下午三點提醒我開會，啊不是，是後天")` → `'後天下午三點提醒我開會'` ("remind me about the meeting tomorrow at 3 pm, oh no, the day after tomorrow" → "remind me about the meeting the day after tomorrow at 3 pm").
- `has_open_correction(text: str) -> bool`
  Returns `True` when the speaker corrected something but the rules cannot place it. In that case the original sentence should not be executed as a command; hand it to a model or a person who can understand the whole sentence. Example: `has_open_correction("三加五，不對，四加五")` → `True`.
- `strip_fillers(text: str) -> str` (`strip` in the module `spoken_cleanup.fillers`)
  Removes hesitation sounds. A sentence that is nothing but a hesitation sound is returned unchanged (`"嗯"` → `"嗯"`); line breaks in multi-line text are kept.
- `to_int(text: str) -> int | None` (module `spoken_cleanup.zh_numbers`)
  `"十"` → 10, `"二十五"` → 25, `"兩"` → 2, `"８"` → 8; `"幾"` ("a few"), `"半"` ("half"), `"十幾"` ("ten-something") → `None`.

## Limits and caveats

- The following are **deliberately left alone** and returned unchanged:
  - Text after a colon, inside quotation marks, multi-line text, and anything over 400 characters (treated as "material" to translate, send or paste, not as something said to the assistant).
  - 「不對，我是說高雄」 ("no, I mean Kaohsiung") with nothing before it in the sentence (that answers the previous sentence; it does not correct this one).
  - Phrases that only look like corrections, such as 「應該是」 ("should be"), 「不對勁」 ("something's off"), 「不對吧」 ("that's not right, is it?"), 「是三點不是四點」 ("it's three, not four").
- A word is replaced only when the original sentence holds **exactly one** word of that kind (one date, one time, one quantity in the same unit); with two or more, it is left to `has_open_correction`.
- A bare Chinese numeral (as opposed to Arabic digits) is never replaced as a quantity, because 「一下」 ("a moment"), 「一樣」 ("the same") and 「百分之」 ("percent") all contain Chinese numerals.
- `to_int` only goes up to ninety-nine; it does not handle hundreds, thousands or ten-thousands (百, 千, 萬).
- The rules are written for Chinese (Taiwanese usage); corrections in other languages are not handled.

## Running the tests

From the repository root:

```
python -m pytest skills/spoken-cleanup
```

Or inside this folder: `python -m pytest`

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence.

The idea of "rules first, and a guarantee that the result contains only characters the speaker said" comes from an article about the open-source dictation tool Umless (Apache-2.0); this skill does not use any of Umless's code.
