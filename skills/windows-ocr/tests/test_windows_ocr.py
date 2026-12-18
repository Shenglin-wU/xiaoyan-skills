"""Windows OCR: the pure parts always; one real read of a drawn picture on Windows."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

import windows_ocr
from windows_ocr import compare, has_text, join_cjk, parse_output, read, read_lines


# ── pure parts ──────────────────────────────────────────────────────────────

def test_spaces_between_chinese_characters_are_taken_out():
    assert join_cjk("你 的 帳 號 暫 時 受 到 限 制") == "你的帳號暫時受到限制"
    assert join_cjk("以 「 王 小 明 」 身 分") == "以「王小明」身分"
    assert join_cjk("NT$ 350 / # 5521") == "NT$ 350 / # 5521"         # Latin spaces stay
    assert join_cjk("烤 25 分 鐘") == "烤 25 分鐘"                     # only between two characters
    assert join_cjk(None) == ""


def test_the_script_output_is_read_however_powershell_shaped_it():
    assert parse_output({"lines": ["全 台 特 賣", "", "  ", "Hello world"]}) == ["全台特賣", "Hello world"]
    assert parse_output({"lines": "單 獨 一 行"}) == ["單獨一行"]      # one line arrives unwrapped
    assert parse_output({"lines": None}) == []
    assert parse_output({}) == []
    assert parse_output("not a dict") == []


def test_text_read_before_and_after_is_compared_line_by_line():
    same = compare(["全台 2026 歲末特賣"], ["全 台 2026 歲 末 特 賣"])
    assert same["similarity"] == 1.0 and not same["pairs"] and not same["lines_changed"]
    blurred = compare(["報名截止12月3巧日"], ["報名截止12月31日", "全台"])
    assert blurred["pairs"] == [("報名截止12月3巧日", "報名截止12月31日")]
    assert blurred["lines_new"] == ["報名截止12月31日", "全台"]
    assert compare([], [])["similarity"] == 1.0


def test_enough_words_to_call_it_a_text_picture():
    assert has_text(["歲末特賣"])
    assert not has_text(["a"])
    assert not has_text(None)
    assert not has_text([])
    assert has_text(["ab"], min_chars=2)


def test_off_windows_it_says_so_and_never_raises(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from windows_ocr import ocr

    monkeypatch.setattr(ocr, "os", SimpleNamespace(name="posix"))
    assert not windows_ocr.available()
    assert read(tmp_path / "missing.png") == {"ok": False, "reason": "not_windows", "lines": None}
    assert read_lines(tmp_path / "missing.png") is None


@pytest.mark.skipif(os.name != "nt", reason="the image check runs before PowerShell only on Windows")
def test_a_file_that_is_not_a_picture_is_said_to_be_one(tmp_path):
    bad = tmp_path / "note.png"
    bad.write_text("not a picture", encoding="utf-8")
    assert read(bad) == {"ok": False, "reason": "not_an_image", "lines": None}


# ── a real read (Windows with an OCR language only) ─────────────────────────

def _cjk_font():
    for name in ("msjh.ttc", "msjhbd.ttc", "mingliu.ttc", "kaiu.ttf", "msyh.ttc", "simsun.ttc"):
        path = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / name
        if path.exists():
            return path
    return None


@pytest.mark.skipif(os.name != "nt", reason="Windows OCR exists only on Windows")
def test_drawn_chinese_and_english_text_is_read_back(tmp_path):
    font_path = _cjk_font()
    if font_path is None:
        pytest.skip("no Chinese font on this computer")
    font = ImageFont.truetype(str(font_path), 44)
    img = Image.new("RGB", (900, 260), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 40), "歲末特賣全面八折", font=font, fill="black")
    d.text((40, 150), "Open daily 2026", font=font, fill="black")
    pic = tmp_path / "poster.png"
    img.save(pic)

    result = read(pic)
    if not result["ok"] and result["reason"] == "no_ocr_language":
        pytest.skip("no Windows OCR language pack is installed")
    assert result["ok"], result
    text = "".join(result["lines"]).replace(" ", "")
    if not result["language"].lower().startswith("zh"):
        pytest.skip(f"only a non-Chinese OCR language is installed ({result['language']})")
    assert "特賣" in text and "八折" in text
    assert "Open" in text and "2026" in text
    assert pic.exists()                                     # the picture itself is left alone
