"""Screenshot pixels -> absolute screen coordinates.

A vision model answers in the coordinate space of the picture it was given. To click,
that point must be turned back into a screen point: where the captured region starts on
the screen, and the scale between the region and the picture (a picture may be shrunk
before it is sent, or taken at another DPI).

    capture = {"origin": (left, top), "size": (w, h), "image_size": (iw, ih)}

Pure; works the same on any OS.
"""

from __future__ import annotations

from typing import Any, Optional


def map_point(img_x: float, img_y: float, *, capture_origin: tuple = (0, 0),
              capture_size: Optional[tuple] = None,
              image_size: Optional[tuple] = None) -> tuple[int, int]:
    """A pixel (img_x, img_y) of the captured picture -> an absolute screen point.

    capture_origin : (left, top) screen coordinates of the captured region's top-left.
    capture_size   : (w, h) of the captured region in SCREEN pixels.
    image_size     : (w, h) of the picture in pixels (differs when it was scaled).
    Without both sizes the scale is 1."""
    ox, oy = capture_origin
    sx = sy = 1.0
    if capture_size and image_size and image_size[0] and image_size[1]:
        sx = capture_size[0] / image_size[0]
        sy = capture_size[1] / image_size[1]
    return int(round(ox + img_x * sx)), int(round(oy + img_y * sy))


def bounds_center(bounds) -> Optional[tuple]:
    """Centre of [x1, y1, x2, y2], or None."""
    if not (isinstance(bounds, (list, tuple)) and len(bounds) == 4):
        return None
    x1, y1, x2, y2 = bounds
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def target_to_screen(target: dict[str, Any], *, capture_origin: tuple = (0, 0),
                     capture_size: Optional[tuple] = None,
                     image_size: Optional[tuple] = None) -> Optional[tuple]:
    """Centre of a target's bounds (or its "center"), as an absolute screen point."""
    c = bounds_center(target.get("bounds")) or target.get("center")
    if not c:
        return None
    return map_point(c[0], c[1], capture_origin=capture_origin,
                     capture_size=capture_size, image_size=image_size)


def _args(capture: Optional[dict]) -> dict:
    cap = capture or {}
    return {
        "capture_origin": tuple(cap.get("origin", (0, 0))),
        "capture_size": tuple(cap["size"]) if cap.get("size") else None,
        "image_size": tuple(cap["image_size"]) if cap.get("image_size") else None,
    }


def screen_point(target_or_point, capture: Optional[dict] = None) -> Optional[tuple]:
    """A target (dict with bounds) or a point [x, y] in the picture -> a screen point,
    using a capture dict {origin, size, image_size}. No capture = the picture IS the
    screen (identity)."""
    if isinstance(target_or_point, dict):
        return target_to_screen(target_or_point, **_args(capture))
    pt = target_or_point
    if not pt or len(pt) < 2:
        return None
    return map_point(pt[0], pt[1], **_args(capture))
