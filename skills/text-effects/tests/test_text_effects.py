from __future__ import annotations

import numpy as np
import pytest
from PIL import Image, ImageDraw

from text_effects import (LOOKS, SHINE_STEPS, ZH, body_fill, choose, compose, find_cjk_font, pop_colour,
                          render_text, vivid)
from text_effects import text_fx

FONT = find_cjk_font(bold=True)
TEXT = "今晚夜市真的超好吃" if FONT else "Night market tonight"


# --- ported from the 小言 AI test suite -------------------------------------------------

def test_a_rim_has_no_holes_for_the_shadow_to_show_through():
    im = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, 50, 50), fill=(255, 255, 255, 255))
    d.rectangle((25, 25, 35, 35), fill=(0, 0, 0, 0))          # a counter inside a character
    solid = text_fx._solid(im)
    assert solid.getpixel((30, 30))[3] == 255
    assert solid.getpixel((2, 2))[3] == 0                     # outside stays clear


@pytest.mark.parametrize("look", LOOKS)
def test_each_letter_effect_draws_the_words_without_a_box(look):
    im = render_text(TEXT, FONT, size=64, look=look)
    alpha = np.asarray(im.getchannel("A"))
    rows, cols = np.nonzero(alpha > 40)
    t, b, l, r = rows.min(), rows.max(), cols.min(), cols.max()
    assert r - l > 200 and b > t
    # No band behind the words: some of the ink box between the letters stays clear
    # (a box or accent block leaves under 2% of it clear).
    assert (alpha[t:b, l:r] < 40).mean() > 0.05


def test_the_letter_effect_is_chosen_from_the_footage():
    party = {choose("montage", "high", "cheerful", 120, k)[1] for k in range(12)}
    night = {choose("montage", "high", "cheerful", 30, k)[1] for k in range(12)}
    calm = {choose("scenic", "low", "calm", 130, k)[1] for k in range(12)}
    assert party <= {"sticker", "variety", "gradient", "extrude"} and len(party) >= 3
    assert night <= {"neon", "sticker", "variety"} and calm <= {"outline", "glow", "gradient"}
    title, sub = choose("talking_head", "high", "", 120, 5)
    assert title != sub


def test_the_letter_depth_is_a_clean_colour():
    olive = (150, 140, 60)
    r, g, b = vivid(olive)
    assert r > g and r > b                                  # moved off the muddy yellow-green


def test_a_gleam_crosses_the_letters():
    a = np.asarray(render_text(TEXT, FONT, size=64, look="variety", tone="#ff4fa0", trim=False))
    b = np.asarray(render_text(TEXT, FONT, size=64, look="variety", tone="#ff4fa0", shine=5, trim=False))
    assert a.shape == b.shape
    assert np.abs(a.astype(int) - b.astype(int)).mean() > 0.05


# --- this package -------------------------------------------------------------------------

@pytest.mark.parametrize("look", LOOKS)
def test_every_look_renders_an_rgba_band(look):
    im = render_text("AB 12", FONT, size=40, look=look)
    assert im.mode == "RGBA" and im.width > 40 and im.height > 20
    assert im.getchannel("A").getbbox() is not None
    assert look in ZH


@pytest.mark.parametrize("step", [0, SHINE_STEPS // 2, SHINE_STEPS - 1])
def test_every_gleam_step_renders(step):
    im = render_text("AB", FONT, size=40, look="sticker", shine=step)
    assert im.getchannel("A").getbbox() is not None


def test_several_lines_are_taller_than_one():
    one = render_text("AB", FONT, size=40, look="outline")
    two = render_text("AB\nCD", FONT, size=40, look="outline")
    assert two.height > one.height * 1.5
    for align in ("left", "center", "right"):
        assert render_text("A\nlonger line", FONT, size=30, look="glow", align=align).width > 0


def test_untrimmed_band_keeps_room_for_the_depth():
    trimmed = render_text("AB", FONT, size=40, look="extrude")
    full = render_text("AB", FONT, size=40, look="extrude", trim=False)
    assert full.width >= trimmed.width and full.height >= trimmed.height


def test_colours_are_read_in_any_usual_form():
    a = np.asarray(render_text("AB", FONT, size=40, look="outline", fill="#ffcc00"))
    b = np.asarray(render_text("AB", FONT, size=40, look="outline", fill=(255, 204, 0)))
    assert np.array_equal(a, b)
    with pytest.raises(ValueError):
        render_text("AB", FONT, look="outline", fill="yellowish")
    with pytest.raises(ValueError):
        render_text("AB", FONT, look="outline", fill=(300, 0, 0))


def test_bad_arguments_are_refused():
    with pytest.raises(ValueError):
        render_text("AB", FONT, look="sparkly")
    with pytest.raises(ValueError):
        render_text("AB", FONT, look="glow", align="middle")
    with pytest.raises(ValueError):
        render_text("AB", FONT, size=2, look="glow")


def test_white_sticker_letters_take_a_colour_inside_their_white_rim():
    fill = body_fill("sticker", (255, 255, 255, 255), (40, 120, 255))
    assert fill[:3] != (255, 255, 255) and fill[3] == 255
    assert body_fill("neon", (255, 255, 255, 255), (40, 120, 255)) == (255, 255, 255, 255)


def test_lit_words_stand_apart_from_the_accent():
    assert pop_colour((255, 200, 40)) == (255, 92, 64)        # yellow accent: warm red
    assert pop_colour((40, 120, 255)) == (255, 226, 60)


def test_vivid_turns_grey_into_a_strong_colour():
    r, g, b = vivid((128, 128, 128))
    assert max(r, g, b) - min(r, g, b) > 100


def test_compose_takes_any_paint_callable():
    font_px = 30

    def paint(d, colour, stroke_w, stroke_c, dx=0, dy=0):
        d.rectangle((20 + dx, 20 + dy, 80 + dx, 50 + dy), fill=colour or (255, 255, 255, 255),
                    outline=stroke_c, width=stroke_w)

    for look in LOOKS:
        out = compose(paint, (120, 90), look, (255, 255, 255, 255), (255, 255, 255, 255), (255, 80, 160), font_px)
        assert out.size == (120, 90) and out.mode == "RGBA"
        assert out.getpixel((50, 35))[3] > 200                # the shape itself is drawn


def test_find_cjk_font_honours_the_environment(monkeypatch, tmp_path):
    fake = tmp_path / "my_font.ttf"
    fake.write_bytes(b"not really a font")
    monkeypatch.setenv("TEXT_EFFECTS_FONT", str(fake))
    assert find_cjk_font() == str(fake)
    monkeypatch.setenv("TEXT_EFFECTS_FONT", str(tmp_path / "missing.ttf"))
    found = find_cjk_font()
    assert found is None or found != str(tmp_path / "missing.ttf")


def test_without_a_font_file_the_default_font_is_used(monkeypatch):
    from text_effects import render as render_module

    monkeypatch.setattr(render_module, "find_cjk_font", lambda bold=False: None)
    im = render_module.render_text("Hello", None, size=32, look="outline")
    assert im.getchannel("A").getbbox() is not None
