# Windows built-in text recognition (windows-ocr)

[中文](README.md) | **English**

Reads the text in a picture with the OCR engine built into Windows 10/11 (Windows.Media.Ocr). It is called through PowerShell: no OCR package to install, no model to download, and the picture is never uploaded anywhere.

## What it does

- `read(path)`: reads every line of text in a picture and tells you which recognition language was actually used (Traditional Chinese, zh-Hant-TW, first by default; if that is not installed, the user's own languages).
- The picture is enlarged 2x before recognition, so small text reads better; a very large picture (over 40 megapixels once enlarged) is read at its own size.
- Windows OCR puts a space between every two Chinese characters (「你 的 帳 號」); the spaces between Chinese characters are taken out, while spaces between English words and numbers stay (`join_cjk`).
- `compare(before, after)`: how alike two readings are, which lines differ, and each changed line paired with the most similar line on the other side - handy for checking "did the words change after the picture was processed".
- `has_text(lines)`: whether a picture holds enough words to count as a text picture (poster, flyer, slide).
- When nothing can be read it says why honestly: not Windows, not a picture, no OCR language installed, timed out, failed to run. Off Windows the functions never raise and never pretend to have read a picture "with no text".

## Where to use it

- Pulling the text out of posters, flyers and screenshots, entirely on the computer.
- Checking text after a picture was sharpened, compressed or converted: read it before and after, and let `compare` find the words that were damaged.
- Telling in an automated flow whether a picture is a "text picture" or a photo.

## Install

```bash
pip install -r requirements.txt
```

Only `Pillow>=10.0` is needed (to check the file is a picture and get its size). The recognition itself is Windows' own feature and needs:

- Windows 10 or 11 with PowerShell (built in).
- At least one OCR language installed. For Traditional Chinese: "Settings → Time & Language → Language", add "Chinese (Taiwan)"; Windows usually installs its optical character recognition feature with it.

Copy the `windows_ocr/` folder into your project and import it.

## Quick start

```python
from windows_ocr import read, compare

result = read("poster.png")
if result["ok"]:
    print(result["language"])   # e.g. zh-Hant-TW
    print(result["lines"])      # ['歲末特賣全面八折', ...]
else:
    print("not read:", result["reason"])

print(compare(["報名截止12月3巧日"], ["報名截止12月31日"])["pairs"])
# [('報名截止12月3巧日', '報名截止12月31日')]
```

You can also run `python example.py` for a demonstration (it draws a small poster and reads it back).

## API

### `available() -> bool`

`True` on Windows. Whether an OCR language is really installed is only known when `read` is called (the reason is then `no_ocr_language`).

### `read(path, *, language="zh-Hant-TW", timeout=90.0) -> dict`

Reads one picture. On success:

```python
{"ok": True, "lines": ["歲末特賣全面八折", "Open daily 2026"], "language": "zh-Hant-TW"}
```

An empty `lines` list means the engine ran but found no text. On failure:

```python
{"ok": False, "reason": "not_windows", "lines": None}
```

`reason` is one of: `not_windows`, `not_an_image`, `no_ocr_language`, `timeout`, `ocr_failed`. The `language` parameter names the recognition language wanted (BCP-47, e.g. `"en-US"`, `"ja-JP"`); when that language is not installed the user's own languages are used instead, and the language actually used is returned in `language`.

### `read_lines(path, *, language="zh-Hant-TW", timeout=90.0) -> list[str] | None`

The same, returning only the lines of text; `None` when nothing could be read.

### `join_cjk(line) -> str`

Removes the whitespace between two Chinese (full-width) characters. Example: `join_cjk("烤 25 分 鐘")` → `"烤 25 分鐘"`.

### `parse_output(data) -> list[str]`

Turns the JSON the PowerShell script writes into lines of text (handling PowerShell unwrapping a one-element list into a string, a null result, and so on). Usually not called directly.

### `compare(before, after) -> dict`

```python
{"chars_before": 10, "chars_after": 10, "similarity": 0.9,
 "lines_changed": ["報名截止12月3巧日"], "lines_new": ["報名截止12月31日"],
 "pairs": [("報名截止12月3巧日", "報名截止12月31日")]}
```

`similarity` is the overall likeness from 0 to 1 (whitespace ignored); `lines_changed` are lines of `before` not found in `after`, `lines_new` the other way round; `pairs` puts each changed line beside the most similar line of `after`. Each list holds at most 5 items.

### `has_text(lines, *, min_chars=4) -> bool`

At least `min_chars` characters once whitespace is removed. `None` or an empty list gives `False`.

## Limits and notes

- Recognition works only on Windows 10/11; elsewhere you get `not_windows`.
- This is Windows' built-in recognition and is less accurate than dedicated OCR services: blurred, very small, handwritten, decorative or vertical text is easily misread or missed. When English is read with the Traditional Chinese language, similar-looking letters are sometimes read as other symbols (for example `il` read as `Ⅱ`).
- Only lines of text are returned - no position or confidence per character.
- Every call starts a PowerShell, which takes about one to a few seconds; large batches of pictures are slow.
- Recognition languages are installed separately in Windows; with no OCR language at all the answer is always `no_ocr_language`.
- Differences from the original code:
  - The original returned only the lines or `None`; this adds `read()`, which says why nothing was read and which language was used, and lets you choose the recognition language.
  - The original PowerShell script left a 0-byte temporary file behind; it is now deleted after recognition, and cleanup also happens on errors.

## Running the tests

From the repository root or inside this folder:

```bash
python -m pytest skills/windows-ocr     # from the repository root
python -m pytest                        # inside skills/windows-ocr
```

The pure-logic tests run on any system; the real recognition test ("draw a Chinese and English poster and read it back") runs only on Windows with a Chinese OCR language installed, and is skipped otherwise.

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. The original module is `app/media/ocr.py`. Recognition uses Windows' own Windows.Media.Ocr API; this repository neither contains nor distributes any recognition model.
