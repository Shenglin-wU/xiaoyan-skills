"""Render a line (or lines) of text in one of the letter effects, as an RGBA picture.

This is the small, self-contained layout that `text_fx.compose` needs: it lays the
lines out with Pillow, hands `compose` a `paint` callable that draws them in place, and
returns the finished band. It finds a CJK font on Windows / macOS / Linux, or takes a
font file you give it.
"""

from __future__ import annotations

import glob
import os
from pathlib import Path
from typing import Optional, Sequence, Union

from . import text_fx

Colour = Union[str, Sequence[int]]

FONT_ENV = "TEXT_EFFECTS_FONT"


def _windows_fonts(bold: bool) -> list[str]:
    folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    names = ["msjh.ttc", "msjhbd.ttc", "msyh.ttc", "msyhbd.ttc", "mingliu.ttc", "simsun.ttc"]
    if bold:
        names = ["msjhbd.ttc", "msyhbd.ttc"] + names
    return [str(folder / n) for n in names]


_MAC_FONTS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]

_LINUX_FONTS = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]

_LINUX_GLOBS = [
    "/usr/share/fonts/**/NotoSansCJK*.tt[cf]",
    "/usr/share/fonts/**/NotoSans*TC*.[ot]tf",
    "/usr/share/fonts/**/NotoSansCJK*.otf",
    os.path.expanduser("~/.local/share/fonts/**/NotoSans*CJK*.*"),
    os.path.expanduser("~/.fonts/**/NotoSans*CJK*.*"),
]


def find_cjk_font(bold: bool = False) -> Optional[str]:
    """A font file on this computer that draws Chinese, or None.

    Looks at the TEXT_EFFECTS_FONT environment variable first, then Microsoft JhengHei
    (msjh.ttc) and friends on Windows, PingFang / Heiti on macOS, Noto Sans CJK or
    WenQuanYi on Linux. `bold` prefers a bold face where one is known."""
    env = os.environ.get(FONT_ENV, "").strip()
    if env and Path(env).is_file():
        return env
    if os.name == "nt":
        candidates = _windows_fonts(bold)
    else:
        candidates = list(_MAC_FONTS) + (list(reversed(_LINUX_FONTS[:2])) if bold else []) + _LINUX_FONTS
    for path in candidates:
        if Path(path).is_file():
            return path
    if os.name != "nt":
        for pattern in _LINUX_GLOBS:
            hits = sorted(glob.glob(pattern, recursive=True))
            if bold:
                hits.sort(key=lambda p: "Bold" not in p)
            if hits:
                return hits[0]
    return None


def _colour(value: Colour) -> tuple:
    """(r, g, b, a) from '#rrggbb', '#rrggbbaa', (r, g, b) or (r, g, b, a)."""
    if isinstance(value, str):
        s = value.strip().lstrip("#")
        if len(s) not in (6, 8) or any(c not in "0123456789abcdefABCDEF" for c in s):
            raise ValueError(f"not a colour: {value!r}")
        parts = [int(s[i:i + 2], 16) for i in range(0, len(s), 2)]
    else:
        parts = [int(c) for c in value]
        if len(parts) not in (3, 4) or any(not 0 <= c <= 255 for c in parts):
            raise ValueError(f"not a colour: {value!r}")
    if len(parts) == 3:
        parts.append(255)
    return tuple(parts)


def _font(font_path: Optional[str], size: int, index: int):
    from PIL import ImageFont

    path = font_path or find_cjk_font(bold=True)
    if path:
        return ImageFont.truetype(str(path), size, index=index)
    try:
        return ImageFont.load_default(size=size)      # Pillow >= 10.1; Latin only
    except TypeError:
        return ImageFont.load_default()


def render_text(text: str, font_path: Optional[str] = None, size: int = 96, look: str = "variety", *,
                fill: Colour = (255, 255, 255), tone: Colour = (255, 79, 160), shine: int = -1,
                align: str = "center", line_gap: Optional[int] = None, font_index: int = 0,
                trim: bool = True):
    """`text` drawn in letter effect `look`, as an RGBA PIL image on a transparent band.

    text       one or more lines ("\\n" between lines)
    font_path  a .ttf / .otf / .ttc file; None finds a CJK font (see find_cjk_font)
    size       type size in pixels
    look       one of LOOKS: variety, neon, gradient, extrude, sticker, glow, outline
    fill       the letters' colour; tone the accent the rim / depth / glow is made from
    shine      0..SHINE_STEPS-1 lays a slanted gleam across the letters (-1: none)
    align      "left", "center" or "right" for several lines
    trim       crop the result to what was drawn (a 2 px margin kept)
    """
    from PIL import Image, ImageDraw

    if look not in text_fx.LOOKS:
        raise ValueError(f"unknown look {look!r}; choose one of {text_fx.LOOKS}")
    if align not in ("left", "center", "right"):
        raise ValueError("align must be left, center or right")
    size = int(size)
    if size < 4:
        raise ValueError("size must be at least 4 pixels")
    lines = str(text).split("\n")
    font = _font(font_path, size, font_index)
    measure = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widths = [measure.textlength(line, font=font) for line in lines]
    px = size
    gap = int(size * 0.25) if line_gap is None else int(line_gap)
    block = len(lines) * px + (len(lines) - 1) * gap
    # Room round the words for the rim, the 3D depth and the glow.
    side, top, bottom = int(px * 1.0), int(px * 0.9), int(px * 1.4)
    width = int(max(widths) if widths else 0) + 2 * side
    height = top + block + bottom
    fg = _colour(fill)
    accent = _colour(tone)[:3]
    fg = text_fx.body_fill(look, fg, accent)

    def x_of(w: float) -> float:
        if align == "left":
            return side
        if align == "right":
            return width - side - w
        return (width - w) / 2

    def paint(d, colour, stroke_w, stroke_c, dx=0, dy=0):
        yy = top + dy
        for line, w in zip(lines, widths):
            d.text((x_of(w) + dx, yy), line, font=font, fill=colour or fg,
                   stroke_width=stroke_w, stroke_fill=stroke_c)
            yy += px + gap

    out = text_fx.compose(paint, (width, height), look, fg, fg, accent, px, int(shine))
    if trim:
        box = out.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
        if box:
            l, t, r, b = box
            out = out.crop((max(0, l - 2), max(0, t - 2), min(width, r + 2), min(height, b + 2)))
    return out
