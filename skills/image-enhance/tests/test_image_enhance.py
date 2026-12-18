"""Pictures for print: the methods on their own, then whole files on synthetic pictures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

import image_enhance as ie


# ── synthetic pictures ──────────────────────────────────────────────────────

def _poster(path: Path) -> Path:
    """A poster that went through a low-res export: shrunk, blurred, saved as JPG."""
    img = Image.new("RGB", (1200, 500), "white")
    d = ImageDraw.Draw(img)
    for i in range(6):
        d.rectangle((60 + i * 180, 80, 60 + i * 180 + 120, 120), fill="black")      # bars like strokes
        d.rectangle((60 + i * 180, 260, 80 + i * 180, 420), fill=(20, 40, 120))
    small = img.resize((600, 250), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    small.save(path, quality=80)
    return path


def _cutout(path: Path) -> Path:
    rgba = np.zeros((300, 240, 4), np.uint8)
    rgba[..., :3] = np.random.default_rng(1).integers(0, 255, (300, 240, 3))    # junk under alpha 0
    yy, xx = np.mgrid[:300, :240]
    inside = ((yy - 150) / 120) ** 2 + ((xx - 120) / 90) ** 2 < 1
    rgba[inside, :3] = (200, 160, 120)
    rgba[inside, 3] = 255
    Image.fromarray(rgba, "RGBA").save(path)
    return path


def _illustration(path: Path) -> Path:
    img = Image.new("RGB", (400, 400), (250, 230, 200))
    d = ImageDraw.Draw(img)
    d.ellipse((80, 80, 320, 320), fill=(240, 120, 60), outline=(40, 30, 30), width=6)
    d.rectangle((150, 170, 250, 230), fill=(60, 140, 220))
    arr = np.asarray(img).astype(np.int16)
    noisy = arr + np.random.default_rng(2).integers(-12, 12, arr.shape)      # blotchy noise
    Image.fromarray(noisy.clip(0, 255).astype(np.uint8)).save(path)
    return path


def _photo(path: Path, size=(400, 300)) -> Path:
    w, h = size
    yy, xx = np.mgrid[:h, :w]
    arr = np.dstack([(xx * 255 / w), (yy * 255 / h), ((xx + yy) % 64) * 4]).astype(np.uint8)
    Image.fromarray(arr).filter(ImageFilter.GaussianBlur(1.0)).save(path, quality=90)
    return path


def _dpi(path: Path) -> int:
    with Image.open(path) as im:
        return round(im.info["dpi"][0])


# ── the methods ─────────────────────────────────────────────────────────────

def test_crisp_steepens_edges_without_a_halo():
    """No overshoot: every pixel stays between its neighbourhood's darkest and lightest."""
    edge = np.tile(np.array([0, 0, 0, 40, 128, 215, 255, 255, 255], np.float32), (5, 1))
    out = ie.crisp(edge, 0.6)
    assert out.min() >= 0 and out.max() <= 255
    assert out[2, 3] < 40 and out[2, 5] > 215                          # pushed apart: steeper
    flat = np.full((6, 6), 120, np.float32)
    assert np.allclose(ie.crisp(flat, 0.6), flat)                     # flat colour untouched


def test_unblurring_follows_how_blurred_the_picture_is():
    assert ie.deblur_dose(0.92) == 0.0                                # already sharp: leave it
    assert ie.deblur_dose(0.38) == 1.0                                # heavily blurred: full dose
    assert 0 < ie.deblur_dose(0.75) < 1


def test_a_sharp_picture_scores_sharper_than_a_blurred_one():
    rng = np.random.default_rng(4)
    sharp = Image.fromarray(rng.integers(0, 255, (200, 200, 3)).astype(np.uint8))
    blurred = sharp.filter(ImageFilter.GaussianBlur(2.0))
    assert ie.blur_score(sharp) > ie.blur_score(blurred)


def test_the_size_asked_for():
    assert ie.target_scale((1000, 500), scale=2) == 2
    assert ie.target_scale((1000, 500), long_edge=3000) == 3
    # A3's long side, 42 cm, at 300 DPI is 4961 px.
    assert round(ie.target_scale((1000, 500), print_cm=42) * 1000) == 4961
    assert ie.target_scale((4000, 3000), scale=0.5) == 1.0           # never shrinks
    assert ie.printable_cm((2480, 3508)) == (21.0, 29.7)             # A4 at 300 DPI


def test_enough_to_print():
    a4 = ie.print_check((2480, 3508), 21.0, 29.7)
    assert a4["enough"] and a4["needed_dpi"] == 300
    small = ie.print_check((800, 1131), 21.0, 29.7)
    assert not small["enough"] and small["scale_needed"] > 3
    # A 3-metre banner seen from 10 m needs far fewer dots per inch.
    assert ie.print_check((3000, 1000), 300, distance_m=10)["needed_dpi"] < 60
    assert ie.dpi_for_distance(1.0) > ie.dpi_for_distance(5.0)


def test_an_svg_gets_a_viewbox(tmp_path):
    svg = tmp_path / "a.svg"
    svg.write_text('<svg width="400" height="300" xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>',
                   encoding="utf-8")
    ie.add_viewbox(svg, 400, 300)
    text = svg.read_text(encoding="utf-8")
    assert 'viewBox="0 0 400 300"' in text and 'width="400"' not in text
    ie.add_viewbox(svg, 400, 300)                                      # a second time changes nothing
    assert svg.read_text(encoding="utf-8").count("viewBox") == 1


def test_auto_reads_the_text_to_choose(tmp_path):
    pic = _poster(tmp_path / "p.jpg")
    assert ie.choose_kind(pic, lambda p: ["歲末特賣", "全面八折"]) == ("poster", "text_found")
    assert ie.choose_kind(pic, lambda p: ["a"]) == ("photo", "no_text")
    assert ie.choose_kind(pic, lambda p: None) == ("photo", "text_not_readable")
    assert ie.choose_kind(pic, None) == ("photo", "no_text_reader")

    def broken(_p):
        raise RuntimeError("reader failed")

    assert ie.choose_kind(pic, broken) == ("photo", "text_not_readable")


def test_wrong_input_is_said_in_words(tmp_path):
    bad = tmp_path / "not_a_picture.png"
    bad.write_text("hello", encoding="utf-8")
    with pytest.raises(ie.EnhanceError):
        ie.load(bad)
    pic = _photo(tmp_path / "ok.jpg")
    with pytest.raises(ie.EnhanceError):
        ie.enhance(pic, kind="cartoon")
    with pytest.raises(ie.EnhanceError):
        ie.enhance(pic, kind="poster", strength=1.5)
    with pytest.raises(ie.EnhanceError):
        ie.enhance_file(tmp_path / "missing.png")


# ── whole files ─────────────────────────────────────────────────────────────

def test_a_poster_is_enlarged_to_real_pixels_at_300_dpi(tmp_path):
    src = _poster(tmp_path / "poster.jpg")
    original = src.read_bytes()
    r = ie.enhance_file(src, kind="auto", scale=2, read_text=lambda p: ["歲末特賣全面八折"])
    assert r["kind"] == "poster" and r["chosen_by"] == "text_found"
    out = Path(r["path"])
    assert out.suffix == ".png" and out.parent == src.parent and out != src
    with Image.open(out) as im:
        assert im.size == (1200, 500)                                  # real pixels, not a label
    assert _dpi(out) == 300 and r["dpi"] == 300
    assert r["print_cm"] == ie.printable_cm((1200, 500))
    assert src.read_bytes() == original                                # the original is untouched


def test_the_print_size_in_cm_decides_the_pixels(tmp_path):
    src = _photo(tmp_path / "photo.jpg", size=(400, 300))
    original = src.read_bytes()
    r = ie.enhance_file(src, kind="photo", print_cm=15)
    out = Path(r["path"])
    long_edge = round(15 / 2.54 * 300)                                 # 1772 px
    with Image.open(out) as im:
        assert max(im.size) == long_edge and im.size == (long_edge, round(300 * long_edge / 400))
    assert out.suffix == ".jpg" and _dpi(out) == 300
    assert r["print_cm"][0] == pytest.approx(15.0, abs=0.1)
    assert src.read_bytes() == original


def test_a_cutout_photo_keeps_its_transparency_and_loses_the_junk(tmp_path):
    src = _cutout(tmp_path / "cutout.png")
    r = ie.enhance_file(src, kind="photo", print_cm=10)
    assert r["edge_cleaned"]
    out = Image.open(r["path"])
    assert out.mode == "RGBA" and max(out.size) == round(10 / 2.54 * 300)
    arr = np.asarray(out).astype(np.int32)
    edge = arr[(arr[..., 3] > 0) & (arr[..., 3] < 200)]
    # Under the soft edge the colour comes from the shape, not the random junk.
    assert edge.size and np.abs(edge[:, :3].mean(0) - (200, 160, 120)).max() < 40


def test_an_illustration_is_cleaned_without_changing_colours(tmp_path):
    src = _illustration(tmp_path / "drawing.png")
    r = ie.enhance_file(src, kind="illustration", denoise=5)
    assert r["colour_change_pct"] < 3 and r["edge_correlation"] > 0.8
    assert Path(r["path"]).name.startswith("drawing_tidy_400x400")


def test_nothing_is_ever_overwritten(tmp_path):
    src = _photo(tmp_path / "photo.jpg")
    first = ie.enhance_file(src, kind="photo", scale=1)
    second = ie.enhance_file(src, kind="photo", scale=1)
    assert first["path"] != second["path"] and Path(second["path"]).stem.endswith("_1")
    with pytest.raises(ie.EnhanceError):
        ie.enhance_file(src, src, kind="photo")
    png = _cutout(tmp_path / "cut.png")
    with pytest.raises(ie.EnhanceError):                               # a .jpg name for a cut-out is a .png
        ie.enhance_file(png, tmp_path / "cut.jpg", kind="photo")


def test_an_illustration_becomes_a_scalable_vector(tmp_path):
    pytest.importorskip("vtracer")
    src = _illustration(tmp_path / "logo.png")
    r = ie.vectorize(src, tmp_path / "logo.svg", colors=6, speckle=8)
    svg = Path(r["path"]).read_text(encoding="utf-8")
    assert 'viewBox="0 0 400 400"' in svg and svg.count("<path") > 3
    assert r["paths"] > 3
