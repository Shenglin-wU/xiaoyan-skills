"""Optional: take a screenshot with Pillow's ImageGrab, with the geometry the coordinate
mapper needs.

    cap = capture_window(hwnd)      # Windows only
    cap = capture_screen()          # Windows / macOS (Pillow ImageGrab)
    -> {"ok": True, "image": PIL.Image, "png": bytes,
        "origin": (left, top), "size": (w, h), "image_size": (iw, ih)}
    or {"ok": False, "reason": "..."}

Both make the process per-monitor DPI aware first on Windows (see dpi.py), so the
window's rectangle and the picture are in the same pixels. This only READS the screen.
"""

from __future__ import annotations

import io
import sys
from typing import Any

from . import dpi


def _result(img, origin: tuple, size: tuple) -> dict[str, Any]:
    out = io.BytesIO()
    img.save(out, format="PNG")
    return {"ok": True, "image": img, "png": out.getvalue(), "origin": tuple(origin),
            "size": tuple(size), "image_size": img.size}


def capture_screen(all_screens: bool = True) -> dict[str, Any]:
    """The whole desktop (every monitor when all_screens, Windows only) or the primary
    screen. origin is the virtual screen's top-left, which can be negative when a monitor
    sits left of or above the primary one."""
    try:
        from PIL import ImageGrab
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": f"no_imagegrab:{type(e).__name__}"}
    try:
        dpi.prepare_process()
        origin = (0, 0)
        if sys.platform == "win32" and all_screens:
            import ctypes

            u = ctypes.windll.user32
            origin = (u.GetSystemMetrics(76), u.GetSystemMetrics(77))  # SM_X/YVIRTUALSCREEN
            img = ImageGrab.grab(all_screens=True)
        else:
            img = ImageGrab.grab()
        return _result(img, origin, img.size)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": f"capture_failed:{type(e).__name__}"}


def window_rect(hwnd) -> tuple | None:
    """(left, top, right, bottom) of a window in physical screen pixels, or None."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        dpi.prepare_process()
        rect = wintypes.RECT()
        u = ctypes.windll.user32
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.GetWindowRect.restype = wintypes.BOOL
        if not u.GetWindowRect(wintypes.HWND(int(hwnd)), ctypes.byref(rect)):
            return None
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:  # noqa: BLE001
        return None


def capture_window(hwnd) -> dict[str, Any]:
    """Only one window's rectangle (Windows). What covers the window on screen is in the
    picture too: bring the window to the front yourself first if that matters."""
    if sys.platform != "win32":
        return {"ok": False, "reason": "not_windows"}
    rect = window_rect(hwnd)
    if not rect:
        return {"ok": False, "reason": "no_window_rect"}
    left, top, right, bottom = rect
    if right - left <= 0 or bottom - top <= 0:
        return {"ok": False, "reason": "bad_window_rect"}
    try:
        from PIL import ImageGrab

        img = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
        return _result(img, (left, top), (right - left, bottom - top))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": f"capture_failed:{type(e).__name__}"}
