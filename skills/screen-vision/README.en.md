# Let a vision model find where to click on a screenshot (screen-vision)

[中文](README.md) | **English**

Give a screenshot to any AI model that understands pictures, ask it "where do I click to do this", and turn the model's answer into a real point on the screen. This package **only looks and calculates; it never clicks anything**.

## What it does

### The whole flow

```
screenshot ──► numbered boxes ──► ask the model ──► read the answer ──► pick a target ──► screen point
               (marks_for,         (your ask         into targets        (select_target)   (screen_point)
                draw_marks)         function)        (observe)
```

1. **Screenshot**: take it yourself, or use the included `capture_window(hwnd)` / `capture_screen()`. Note where it came from at the same time (where the screenshot's top-left corner is on the screen, how big a region was captured, how big the picture itself is).
2. **Numbered boxes (Set-of-Mark)**: if you already know which buttons, links and input boxes are on the screen (for example from Windows' accessibility interface UI Automation, or from a web page's DOM), `marks_for` turns their screen coordinates into screenshot pixels, and `draw_marks` draws red boxes numbered 1, 2, 3… on the screenshot.
3. **Ask the model**: `observe` hands the (numbered) screenshot and the question to **your own** `ask(prompt_text, png_bytes) -> answer_text` function. Any vision model works: Gemini, OpenAI, Claude, a model you host yourself.
4. **Read the answer**: the model answers in JSON. With numbered boxes, the model only has to say "number 3", and the package uses that control's **own box** directly instead of relying on the model's guess at coordinates; for a target with no box, the model answers on a 0-1000 scale and the package turns that into screenshot pixels. When the answer to the numbered question cannot be read, the plain question (no boxes) is asked once more automatically.
5. **Pick a target**: `select_target` leaves out ads, Shorts, dead results, invisible or low-confidence targets, and targets you already tried without success, and picks the best one; if a click had no effect, call `RejectedTargets.reject(id)` and pick the next.
6. **Screen point**: `screen_point(target, capture)` works out the absolute screen point of the target's centre (including the screenshot's position, any scaling, and the negative coordinates of a monitor left of the primary one). Whether and how to click is up to you.

### Other features

- **Reading the model's JSON**: text around the answer, broken JSON or missing fields never make the program fail; an unreadable answer means "no targets".
- **Windows DPI handling**: `prepare_process()` makes window positions and screenshots use the same pixels on 125% / 150% scaled screens; there are also small helpers to convert between physical pixels and logical coordinates. The package imports on other systems too, and these functions honestly report "not Windows".
- **Error classification**: when a model call fails, it is classified as invalid key, allowance used up, too many requests, empty answer, or connection problem, with a one-line message in Chinese.
- **Is the page still loading**: `is_loading` asks the model whether the main content is still showing grey skeleton placeholders; `capture_until_ready` waits until it has loaded before judging (with a limit on the number of waits).
- **Optional Gemini helper**: `gemini_ask(api_key, model)` calls Google Gemini's REST API using only Python's built-in urllib, with no Google package to install.

## Where to use it

- Your own computer-use AI agent, for the "look at the picture and find the button" step.
- Automated testing: finding buttons on screens without stable element selectors (Canvas, games, remote desktops, old programs).
- Anywhere you already have part of the UI information and want a vision model to fill in the rest: with numbered boxes, the click lands on the control's own box, which is more accurate than letting the model guess coordinates.

## Install

```bash
pip install -r requirements.txt
```

Only `Pillow>=10` is needed (Python 3.10 or later). Copy the `screen_vision/` folder into your project and import it. `capture_window` works on Windows only; `capture_screen` works on Windows and macOS (a limit of Pillow's ImageGrab).

## Quick start

```python
import json
from screen_vision import marks_for, observe, select_target, screen_point

# 1. Screenshot: a window whose top-left corner is at screen point (200, 100), captured at full size 800x600
#    shot may be a file path, PNG/JPEG bytes or a PIL image
shot = "screenshot.png"
capture = {"origin": (200, 100), "size": (800, 600), "image_size": (800, 600)}

# 2. Controls you already know (screen coordinates) -> numbered boxes on the screenshot
controls = [
    {"role": "button", "name": "Search", "bounds": [220, 120, 340, 160]},
    {"role": "button", "name": "Settings", "bounds": [840, 120, 960, 160]},
    {"role": "button", "name": "Sign out", "bounds": [840, 620, 960, 670]},
]
marks = marks_for(controls, capture)

# 3. Your vision model: takes the prompt text and a PNG, returns the model's text answer
def my_model(prompt: str, png: bytes) -> str:
    ...  # call the model you use; here we pretend it answered "number 2"
    return json.dumps({"clickable_targets": [{"mark": 2, "label": "gear icon", "confidence": 0.92}]})

obs = observe(shot, my_model, marks=marks, goal="open the settings")

# 4. Pick a target and turn it into a screen point (clicking is up to you)
target = select_target(obs["clickable_targets"])
print(target["bounds"], screen_point(target, capture))   # [640, 20, 760, 60] (900, 140)
```

With Gemini (bring your own key, pay your own usage):

```python
from screen_vision import capture_window, gemini_ask, observe

cap = capture_window(hwnd)                         # Windows: capture this window only
ask = gemini_ask(api_key="your key", model="a vision model your account can use")
obs = observe(cap["png"], ask, goal="press Save")
```

Run the example (offline, with a stand-in model): `python example.py`

## API

Coordinate rules: `bounds` is always `[x1, y1, x2, y2]`; what `observe` returns is in **screenshot pixels**, and only `screen_point` turns it into **screen coordinates**. The format of the position information `capture`:

```python
{"origin": (left, top),        # screen coordinates of the screenshot's top-left (may be negative on another monitor)
 "size": (width, height),      # the captured region, in screen pixels
 "image_size": (width, height)} # the picture's own pixels (differs from size if it was shrunk)
```

### `observe(image, ask, marks=None, goal="") -> dict`

- `image`: a file path, PNG/JPEG bytes or a PIL image (always converted to PNG before it goes to the model).
- `ask`: `ask(prompt_text, png_bytes) -> str`, your model. It may raise; the exception becomes an error reason.
- `marks`: `[{"bounds": [...], "name": "..."}]` (screenshot pixels); numbered boxes are drawn only with at least 3 (`MIN_MARKS`), at most 60 (`MAX_MARKS`).
- `goal`: what is to be done, in one sentence.
- Returns:

```python
{"available": True, "reason": "ok_marked",          # or "ok" (the plain question, no boxes)
 "page_type": "settings_page",
 "clickable_targets": [{"id": "mark:002", "label": "gear icon", "role": "button",
                        "bounds": [640, 20, 760, 60], "confidence": 0.92,
                        "is_ad": False, "visible": True, "marked": True}],
 "player_state": {"visible": False, "playing": False},
 "marks_used": 3}                                    # only when boxes were drawn
```

On failure `available` is `False`, and `reason` is `vision_call_failed` (the model returned nothing or failed; the `error` field holds `{"reason", "message"}`) or `no_screenshot:...` (the picture could not be read). `marked` is `True` when the box is the control's own, `False` when it is the model's estimate.

### `marks_for(controls, capture, *, limit=60, roles=MARKABLE) -> list[dict]`

Turns known controls (screen coordinates, `{"role", "name", "bounds", "visible"}`) into numbered boxes in screenshot pixels. Only operable kinds are kept (button, link, edit, checkbox, tab, listitem…, case-insensitive), visible, and at least 8 pixels on each side after clipping to the picture; sorted top to bottom (rows of 20 pixels), then left to right. Returns `[]` when the position information is unusable.

Example: `marks_for([{"role": "button", "name": "Post", "bounds": [1100, 700, 1200, 740]}], {"origin": (1000, 500), "size": (800, 600), "image_size": (400, 300)})` → `[{"bounds": [50, 100, 100, 120], "name": "Post", "role": "button"}]`

### `draw_marks(png_bytes, marks) -> bytes | None`

Draws red boxes and red-on-white numbers on the screenshot and returns PNG bytes; `None` when the picture cannot be read.

### `parse_answer(text) -> dict`, `marked_targets(text, marks, size) -> dict | None`

Read the model's answer (used inside `observe`; usable on their own if you build your own flow). `parse_answer` keeps the model's 0-1000 coordinates and turns coordinates that are not 4 numbers into `None`; `marked_targets` replaces a number with the control's box, drops numbers that do not exist, and returns `None` when nothing can be read.

### `to_pixels(box, size) -> list`

0-1000 coordinates to picture pixels (values outside are clamped to 0-1000). Example: `to_pixels([400, 500, 600, 620], (1696, 1026))` → `[678, 513, 1018, 636]`

### `select_target(targets, *, prefer_roles=None, rejected_ids=None, exclude_shorts=True, min_confidence=0.5, experience=None)`, `rank(...)`

`rank` returns the usable targets in order (best first); `select_target` returns the first one or `None` (**it never guesses**). Left out: ads (`is_ad`, or a role of ad/sponsored…), `is_dead` / `unplayable`, `visible` set to `False`, confidence below `min_confidence`, Shorts (can be switched off), anything in `rejected_ids`. `prefer_roles` gives roles in order of preference; `experience(target) -> -1..1` is an optional learned weight (targets that failed before rank lower).

### `RejectedTargets`, `click_point(target)`

`RejectedTargets().reject(id)` remembers targets that failed during this task; pass `.ids` as `rejected_ids`. `click_point` returns the centre of the box (screenshot pixels).

### `screen_point(target_or_point, capture=None) -> (x, y) | None`, `map_point(...)`, `target_to_screen(...)`

Turn a target (the centre of its box) or a point `[x, y]` from screenshot pixels into screen coordinates. Without position information the screenshot is taken to be the whole screen. Example: `screen_point({"bounds": [10, 10, 30, 30]}, {"origin": (100, 100), "size": (800, 600), "image_size": (800, 600)})` → `(120, 120)`

### DPI: `prepare_process()`, `awareness()`, `process_dpi_aware()`, `dpi_for_window(hwnd)`, `scale_factor(dpi)`, `to_physical(x, y, dpi)`, `to_logical(x, y, dpi)`

`prepare_process()` puts the whole program into "per-monitor DPI" mode and reports `{"before", "after", "ok"}`; call it once at the start of your program, before anything reads the screen. `scale_factor(144)` → `1.5`; `to_physical(100, 200, 120)` → `(125, 250)`. On other systems they return `False` / `None` / `96`.

### Screenshots (optional): `capture_window(hwnd)`, `capture_screen(all_screens=True)`, `window_rect(hwnd)`

Take a screenshot with Pillow's ImageGrab and return `{"ok": True, "image", "png", "origin", "size", "image_size"}`, or `{"ok": False, "reason": "..."}` on failure. They call `prepare_process()` first. They only read the screen and never move or click a window; anything covering the window is captured too.

### `gemini_ask(api_key, model, *, timeout=30.0, retries=1, ssl_context=None)` (optional)

Returns an `ask` you can pass to `observe`. The key goes in the `x-goog-api-key` header, never in the URL. Passing server errors (5xx) and "empty answer" are retried `retries` times; a bad key or too many requests (4xx) is not retried and raises (which `observe` turns into an error reason).

### Others

- `is_loading(image, ask) -> bool`: is the main content still loading? Any failure returns `False` (waiting may only delay a judgement, never block the flow).
- `capture_until_ready(capture_fn, loading_fn, *, max_waits=2, wait_fn=None)`: if it is still loading, wait and capture again, at most `max_waits` times.
- `classify_vision_error(exc) -> {"reason", "message"}`: `insufficient_balance`, `invalid_key`, `quota`, `empty_vision_response`, `vision_sdk_or_transport_error`.
- `PROMPT`, `MARKED_PROMPT`, `LOADING_PROMPT`: the Chinese prompts sent to the model (the first two need `.format(goal=...)`).

## Limits and caveats

- **The model can be wrong.** It may point at the wrong button, take an ad for a result, or misjudge coordinates. After clicking, always look at the screen again to confirm that what you wanted really happened; if there was no effect, `reject` it and try the next.
- **This package never clicks and never types.** It only gives you a point; the actual click (and checking beforehand that the point is in the right window and not covered) is your program's job.
- Numbered boxes are the most accurate: the click is on the control's own box. Without boxes, the position is the model's estimate on a 0-1000 scale, which may be a little off for small buttons.
- When you use `gemini_ask` or any cloud model, **the screenshot is sent to that service**. Do not ask about screens holding passwords, verification codes or personal data; get your own key and pay your own usage. Model names change; check Google's documentation.
- The prompts are in Traditional Chinese and ask the model to answer with JSON only; most vision models do, but the format is not guaranteed every time (an unreadable answer gives no targets).
- On Windows, without `prepare_process()` first, window positions and screenshots may be in two different sets of pixels at 125% / 150% scaling, and the computed point will be off.
- Multi-monitor capture with a negative origin in `capture_screen` is handled on Windows only.
- Differences from the original code:
  - The original `observe` read a file path and called Gemini itself; here the caller supplies `ask`, so any model can be used, and Gemini becomes the optional `gemini_ask`.
  - The original `marks_for` read controls straight from Windows UI Automation; here you pass in the list of controls (from any source).
  - Fields and rules that only applied to Xiaoyan's own situation (the own_profile judgement for social pages, the rule against sending social screens to a model, tracing) were not carried over; "exclude Shorts" was also removed from the prompt (`select_target` can still exclude Shorts).
  - `parse_answer` turns coordinates that are not 4 numbers into `None` (the original kept them as they were), and treats a broken confidence value as 0.
  - When a model call fails, the original only kept the reason in a module-level variable; here it is put straight into the returned `error` field.

## Running the tests

```bash
python -m pytest skills/screen-vision     # from the repository root
python -m pytest                          # inside the skills/screen-vision folder
```

The tests use a fake model function and fake network answers; they do not go online, call any AI service, or operate the mouse or keyboard.

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence. The original modules are `app/browser/vision_observer.py`, `app/browser/vision/prompts.py`, `app/browser/vision/errors.py`, `app/browser/page_visual_observer.py` (`marks_for`), `app/browser/visual_element_locator.py`, `app/desktop/dpi_scaling.py` and `app/desktop/screen_coordinate_mapper.py`. Drawing numbered boxes on the screenshot and having the model answer with a number follows the idea of Microsoft's Set-of-Mark (SoM, MIT licence); none of its code was copied.
