"""Screenshot -> clickable targets, with any vision model the caller brings.

    observe(image, ask, marks=None, goal="")

`ask(prompt_text, png_bytes) -> str` is the caller's own function that sends the
picture and the question to a vision model and returns its text answer. This module
draws the numbered marks, builds the question, reads the JSON answer and gives every
target a box in the screenshot's own pixels. It never clicks anything.
"""

from __future__ import annotations

import io
import json
import re
from typing import Any, Callable, Optional, Union

from . import prompts
from .errors import classify_vision_error

Ask = Callable[[str, bytes], Optional[str]]
ImageLike = Union[str, bytes, bytearray, "Any"]  # a path, PNG/JPEG bytes, or a PIL image

MAX_MARKS = 60      # more numbers than this crowd the picture
MIN_MARKS = 3       # with fewer, the plain look is used

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


# ---- pictures ---------------------------------------------------------------------------

def _png_bytes(image: ImageLike) -> bytes:
    """The screenshot as PNG bytes (a path, raw PNG/JPEG bytes or a PIL image)."""
    from PIL import Image

    if isinstance(image, (bytes, bytearray)):
        data = bytes(image)
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return data
        with Image.open(io.BytesIO(data)) as im:
            return _encode(im)
    if isinstance(image, str):
        with open(image, "rb") as f:
            return _png_bytes(f.read())
    if hasattr(image, "save"):
        return _encode(image)
    raise TypeError("image must be a file path, image bytes or a PIL image")


def _encode(im) -> bytes:
    out = io.BytesIO()
    (im if im.mode in ("RGB", "RGBA", "L") else im.convert("RGB")).save(out, format="PNG")
    return out.getvalue()


def image_size(data: bytes) -> Optional[tuple]:
    """(width, height) of the picture, or None when it cannot be read."""
    try:
        from PIL import Image

        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:  # noqa: BLE001
        return None


def draw_marks(data: bytes, marks: list[dict]) -> Optional[bytes]:
    """The screenshot with each mark's box outlined in red and numbered 1..n (PNG bytes).

    Each mark is {"bounds": [x1, y1, x2, y2]} in screenshot pixels. None when the picture
    cannot be read (the caller then uses the plain look)."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        with Image.open(io.BytesIO(data)) as im:
            img = im.convert("RGB")
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arialbd.ttf", 14)
        except OSError:
            font = ImageFont.load_default()
        for n, m in enumerate(marks, 1):
            x1, y1, x2, y2 = [int(v) for v in m["bounds"]]
            draw.rectangle([x1, y1, x2, y2], outline=(230, 30, 30), width=2)
            label = str(n)
            tw = int(draw.textlength(label, font=font)) + 6
            draw.rectangle([x1, y1, x1 + tw, y1 + 16], fill=(255, 255, 255), outline=(230, 30, 30))
            draw.text((x1 + 3, y1 + 1), label, fill=(200, 0, 0), font=font)
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
    except Exception:  # noqa: BLE001 - no marks means the plain look, never a failure
        return None


# ---- coordinates -------------------------------------------------------------------------

def to_pixels(box, size: tuple) -> list:
    """A box (or point) on the 0-1000 scale the prompt asks for -> screenshot pixels.

    Vision models often answer on their own 0-1000 scale even when asked for pixels, so
    the prompt asks for 0-1000 outright and this turns it into the picture's own pixels.
    Values are clamped to 0-1000. A box holding something that is not a number is
    returned unchanged."""
    w, h = size
    out = []
    for i, v in enumerate(box):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return list(box)
        out.append(int(round(max(0.0, min(1000.0, v)) * (w if i % 2 == 0 else h) / 1000.0)))
    return out


def _numeric_box(b) -> Optional[list]:
    if not (isinstance(b, (list, tuple)) and len(b) == 4):
        return None
    try:
        return [float(v) for v in b]
    except (TypeError, ValueError):
        return None


# ---- reading the answer ------------------------------------------------------------------

def _empty() -> dict[str, Any]:
    return {"page_type": "unknown", "clickable_targets": [], "player_state": {}}


def _player_state(data: dict) -> dict[str, bool]:
    ps = data.get("player_state") or {}
    if not isinstance(ps, dict):
        ps = {}
    return {"visible": bool(ps.get("visible", False)), "playing": bool(ps.get("playing", False))}


def _json_in(text: str) -> Optional[dict]:
    m = _JSON_RE.search(text or "")
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def parse_answer(text: str) -> dict[str, Any]:
    """Read the JSON the model returned (text around it is ignored).

    Returns {page_type, clickable_targets, player_state}; every target is
    {id, label, role, bounds, confidence, is_ad, visible}. bounds stays as the model
    wrote it (0-1000 when it followed the prompt) or None when it is not four numbers.
    Unreadable text gives page_type "unknown" and no targets."""
    data = _json_in(text)
    if data is None:
        return _empty()
    targets = []
    for i, t in enumerate(data.get("clickable_targets") or []):
        if not isinstance(t, dict):
            continue
        try:
            confidence = float(t.get("confidence", 0.0) or 0.0)
        except (TypeError, ValueError):
            confidence = 0.0
        targets.append({
            "id": str(t.get("id") or f"visual:{i:03d}"),
            "label": str(t.get("label", "")),
            "role": str(t.get("role", "")),
            "bounds": _numeric_box(t.get("bounds")),
            "confidence": confidence,
            "is_ad": bool(t.get("is_ad", False)),
            "visible": bool(t.get("visible", True)),
        })
    return {"page_type": str(data.get("page_type", "unknown")),
            "clickable_targets": targets, "player_state": _player_state(data)}


def marked_targets(text: str, marks: list[dict], size: Optional[tuple]) -> Optional[dict]:
    """The model's answer on a marked screenshot -> targets.

    A target answered by mark number gets that mark's own box (exact, from the caller's
    data); a target answered with 0-1000 bounds is turned into pixels; a mark number that
    does not exist is dropped. None when the answer is unusable (no JSON, no target)."""
    data = _json_in(text)
    if data is None:
        return None
    targets = []
    for i, t in enumerate(data.get("clickable_targets") or []):
        if not isinstance(t, dict):
            continue
        mark = t.get("mark")
        try:
            mark = int(mark) if mark is not None else None
        except (TypeError, ValueError):
            mark = None
        box = _numeric_box(t.get("bounds"))
        if mark is not None and 1 <= mark <= len(marks):
            bounds = [int(v) for v in marks[mark - 1]["bounds"]]
            label = str(t.get("label") or marks[mark - 1].get("name") or "")
            ident = f"mark:{mark:03d}"
            used_mark = True
        elif box is not None and size:
            bounds, label, ident = to_pixels(box, size), str(t.get("label", "")), f"visual:{i:03d}"
            used_mark = False
        else:
            continue
        try:
            confidence = float(t.get("confidence", 0.0) or 0.0)
        except (TypeError, ValueError):
            confidence = 0.0
        targets.append({"id": ident, "label": label, "role": str(t.get("role", "")),
                        "bounds": bounds, "confidence": confidence,
                        "is_ad": bool(t.get("is_ad", False)), "visible": True,
                        "marked": used_mark})
    if not targets:
        return None
    return {"page_type": str(data.get("page_type", "unknown")), "clickable_targets": targets,
            "player_state": _player_state(data), "marks_used": len(marks)}


# ---- the look -------------------------------------------------------------------------------

def _call(ask: Ask, prompt: str, png: bytes) -> tuple[Optional[str], Optional[dict]]:
    try:
        return ask(prompt, png), None
    except Exception as e:  # noqa: BLE001 - a failed call is reported, never raised
        return None, classify_vision_error(e)


def observe(image: ImageLike, ask: Ask, marks: Optional[list[dict]] = None,
            goal: str = "") -> dict[str, Any]:
    """Look at a screenshot and return clickable targets in the screenshot's pixels.

    image : a file path, PNG/JPEG bytes or a PIL image.
    ask   : ask(prompt_text, png_bytes) -> str, the caller's vision model.
    marks : optional known controls, [{"bounds": [x1,y1,x2,y2], "name": "..."}] in
            screenshot pixels (see marks_for). With MIN_MARKS or more, the picture goes
            out with numbered boxes and the model answers by number; when that answer is
            unusable, the plain look is asked once more.
    goal  : what the user wants to do, in words.

    Returns {available, reason, page_type, clickable_targets, player_state[, marks_used]
    [, error]}. reason is "ok_marked", "ok", "vision_call_failed" or "no_screenshot:...".
    """
    try:
        data = _png_bytes(image)
    except Exception as e:  # noqa: BLE001
        return {"available": False, "reason": f"no_screenshot:{type(e).__name__}",
                "page_type": "unknown", "clickable_targets": [], "player_state": {}}
    goal_text = goal or "操作這個畫面"
    size = image_size(data)
    marks = [m for m in (marks or []) if isinstance(m, dict) and _numeric_box(m.get("bounds"))]
    marks = marks[:MAX_MARKS]
    error = None
    if len(marks) >= MIN_MARKS:
        marked = draw_marks(data, marks)
        if marked:
            text, error = _call(ask, prompts.MARKED_PROMPT.format(goal=goal_text), marked)
            parsed = marked_targets(text or "", marks, size)
            if parsed:
                parsed.update({"available": True, "reason": "ok_marked"})
                return parsed
    text, plain_error = _call(ask, prompts.PROMPT.format(goal=goal_text), data)
    if not text:
        out = {"available": False, "reason": "vision_call_failed", "page_type": "unknown",
               "clickable_targets": [], "player_state": {}}
        if plain_error or error:
            out["error"] = plain_error or error
        return out
    parsed = parse_answer(text)
    if size:
        for t in parsed["clickable_targets"]:
            if t.get("bounds"):
                t["bounds"] = to_pixels(t["bounds"], size)
    parsed.update({"available": True, "reason": "ok"})
    return parsed


def is_loading(image: ImageLike, ask: Ask) -> bool:
    """A cheap yes/no look: is the main content still a loading / skeleton screen?

    False on ANY failure: waiting for a page must only ever delay a look, never block it."""
    try:
        data = _json_in(ask(prompts.LOADING_PROMPT, _png_bytes(image)) or "")
        return bool(data and data.get("loading"))
    except Exception:  # noqa: BLE001
        return False


def capture_until_ready(capture_fn: Callable[[], Any], loading_fn: Callable[[Any], bool], *,
                        max_waits: int = 2, wait_fn: Optional[Callable[[], None]] = None):
    """Capture, and while the frame is still loading, wait and capture again (at most
    `max_waits` times). Returns the last capture (best effort if still loading).

    capture_fn() -> any capture; loading_fn(capture) -> bool; wait_fn() waits (default
    1.2 s). A capture that is None or falsy is returned at once."""
    import time

    wait_fn = wait_fn or (lambda: time.sleep(1.2))
    cap = capture_fn()
    waits = 0
    while cap and waits < max_waits and loading_fn(cap):
        wait_fn()
        cap = capture_fn()
        waits += 1
    return cap
