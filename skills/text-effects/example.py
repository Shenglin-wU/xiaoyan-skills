"""Render every letter effect to out/<look>.png, the same over a picture, and a gleam sweep."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from text_effects import LOOKS, SHINE_STEPS, ZH, find_cjk_font, render_text

OUT = Path(__file__).resolve().parent / "out"


def _backdrop(w: int, h: int) -> Image.Image:
    """A busy made-up picture to show the words read without a box behind them."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = np.zeros((h, w, 3), np.uint8)
    rgb[..., 0] = (120 + 100 * np.sin(xx / 37.0)).clip(0, 255)
    rgb[..., 1] = (110 + 90 * np.cos(yy / 23.0 + xx / 61.0)).clip(0, 255)
    rgb[..., 2] = (150 + 80 * np.sin((xx + yy) / 29.0)).clip(0, 255)
    return Image.fromarray(rgb).convert("RGBA")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    font = find_cjk_font(bold=True)
    text = "今晚夜市真的超好吃" if font else "Night market!"
    print("font:", font or "(none found: Pillow's default Latin font)")
    for look in LOOKS:
        im = render_text(text, font, size=88, look=look, tone="#ff4fa0")
        im.save(OUT / f"{look}.png")
        canvas = _backdrop(im.width + 80, im.height + 80)
        canvas.alpha_composite(im, (40, 40))
        canvas.convert("RGB").save(OUT / f"{look}_on_picture.png")
        print(f"  {look:9s} {ZH[look]}  {im.size[0]}x{im.size[1]}")
    for step in range(0, SHINE_STEPS, 3):
        im = render_text(text, font, size=88, look="variety", tone="#ffcc00", shine=step)
        im.save(OUT / f"gleam_{step:02d}.png")
    print(f"saved to {OUT}")


if __name__ == "__main__":
    main()
