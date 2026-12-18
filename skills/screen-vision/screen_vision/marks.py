"""Controls you already know (from accessibility, a DOM, a UI tree) -> numbered mark boxes.

Controls come in SCREEN coordinates; marks must be in the SCREENSHOT's pixels. The
capture geometry says how the two relate:

    capture = {"origin": (left, top),      # screen point of the screenshot's top-left
               "size": (w, h),             # the captured region in screen pixels
               "image_size": (iw, ih)}     # the screenshot's own size in pixels
"""

from __future__ import annotations

from typing import Iterable

# Kinds of control worth a number: things a person clicks or types into.
MARKABLE = {"button", "link", "edit", "list", "listbox", "combobox", "checkbox", "radio",
            "menuitem", "tab", "tabitem", "image", "listitem", "treeitem", "hyperlink",
            "splitbutton"}
MIN_SIDE = 8        # a box smaller than this (in screenshot pixels) gets no number
MAX_MARKS = 60


def marks_for(controls: Iterable[dict], capture: dict, *, limit: int = MAX_MARKS,
              roles: Iterable[str] = MARKABLE) -> list[dict]:
    """The clickable controls as boxes in screenshot pixels, ready for draw_marks / observe.

    controls : [{"role": "button", "name": "搜尋", "bounds": [x1, y1, x2, y2],
                 "visible": True}, ...] with bounds in screen coordinates.
    capture  : the capture geometry (see the module docstring).

    Kept: a role in `roles` (any case), visible, at least MIN_SIDE pixels each way after
    clipping to the picture. Sorted top to bottom (rows of 20 px), then left to right, and
    cut to `limit`. Returns [] when the geometry is unusable."""
    try:
        (ox, oy), (w, h), (iw, ih) = capture["origin"], capture["size"], capture["image_size"]
        sx, sy = iw / float(w), ih / float(h)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return []
    wanted = {str(r).lower() for r in roles}
    out = []
    for e in controls or []:
        if not isinstance(e, dict):
            continue
        b = e.get("bounds")
        if not b or len(b) != 4 or not e.get("visible", True):
            continue
        if str(e.get("role") or "").lower() not in wanted:
            continue
        try:
            x1, y1 = (b[0] - ox) * sx, (b[1] - oy) * sy
            x2, y2 = (b[2] - ox) * sx, (b[3] - oy) * sy
        except TypeError:
            continue
        x1, y1, x2, y2 = max(0, x1), max(0, y1), min(iw - 1, x2), min(ih - 1, y2)
        if x2 - x1 < MIN_SIDE or y2 - y1 < MIN_SIDE:
            continue
        out.append({"bounds": [int(x1), int(y1), int(x2), int(y2)],
                    "name": str(e.get("name") or ""), "role": str(e.get("role") or "")})
    out.sort(key=lambda m: (m["bounds"][1] // 20, m["bounds"][0]))
    return out[:limit]
