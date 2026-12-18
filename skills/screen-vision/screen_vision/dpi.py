"""Windows DPI helpers.

Windows scales coordinates by the monitor's DPI. A process that is not "DPI aware" gets
scaled (logical) numbers from some calls (a window's rectangle, the cursor) while
screenshots and UI Automation are in physical pixels. At 100 % the two are equal; at
125 % / 150 % they differ, and a point worked out in one space lands in the wrong place
in the other. Make the process per-monitor DPI aware BEFORE anything reads the screen.

Every Windows call is guarded: on another OS the functions answer honestly (False /
None / 96) and the package still imports.
"""

from __future__ import annotations

import sys
from typing import Any, Optional

STANDARD_DPI = 96.0
PER_MONITOR = 2          # PROCESS_PER_MONITOR_DPI_AWARE


def process_dpi_aware() -> bool:
    """Ask Windows to make this process per-monitor DPI aware. Safe to call repeatedly;
    False off Windows. Note: it changes the whole process; call it once at start."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(PER_MONITOR)
            return True
        except Exception:  # noqa: BLE001 - older Windows
            ctypes.windll.user32.SetProcessDPIAware()
            return True
    except Exception:  # noqa: BLE001
        return False


def awareness() -> Optional[int]:
    """This process's DPI awareness as Windows reports it: 0 unaware, 1 system,
    2 per monitor; None when it cannot be read (not Windows, an old Windows)."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        value = ctypes.c_int(-1)
        if ctypes.windll.shcore.GetProcessDpiAwareness(None, ctypes.byref(value)) != 0:
            return None
        return int(value.value) if value.value in (0, 1, 2) else None
    except Exception:  # noqa: BLE001
        return None


def prepare_process() -> dict[str, Any]:
    """Make the process per-monitor DPI aware (if it is not) and say what Windows reports.

    Returns {before, after, ok}; ok only when Windows says per monitor afterwards.
    Off Windows: {"before": None, "after": None, "ok": True, "skipped": "not_windows"}."""
    if sys.platform != "win32":
        return {"before": None, "after": None, "ok": True, "skipped": "not_windows"}
    before = awareness()
    if before != PER_MONITOR:
        process_dpi_aware()
    after = awareness()
    return {"before": before, "after": after, "ok": after == PER_MONITOR}


def dpi_for_window(hwnd) -> int:
    """The DPI of the monitor the window is on (96 when it cannot be read)."""
    if sys.platform != "win32":
        return 96
    try:
        import ctypes
        from ctypes import wintypes

        u = ctypes.windll.user32
        u.GetDpiForWindow.argtypes = [wintypes.HWND]
        u.GetDpiForWindow.restype = wintypes.UINT
        d = int(u.GetDpiForWindow(wintypes.HWND(int(hwnd))))
        return d or 96
    except Exception:  # noqa: BLE001
        return 96


def scale_factor(dpi: int) -> float:
    """DPI -> scale (96 -> 1.0, 120 -> 1.25, 144 -> 1.5)."""
    return (dpi or 96) / STANDARD_DPI


def to_physical(x: float, y: float, dpi: int) -> tuple[int, int]:
    """Logical (scaled) coordinates -> physical pixels."""
    s = scale_factor(dpi)
    return int(round(x * s)), int(round(y * s))


def to_logical(x: float, y: float, dpi: int) -> tuple[int, int]:
    """Physical pixels -> logical (scaled) coordinates."""
    s = scale_factor(dpi) or 1.0
    return int(round(x / s)), int(round(y / s))
