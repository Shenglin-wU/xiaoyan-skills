"""Face mosaic: drawing and box handling always; the detector stood in for the file
paths; one real run of Windows' detector on Windows only."""

from __future__ import annotations

import os
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

import face_blur
from face_blur import faces, grown_box, parse_frames, pixelate, scale_boxes


def _noisy(h=200, w=200, seed=1):
    img = np.full((h, w, 3), 128, np.uint8)
    img[60:140, 60:140] = np.random.default_rng(seed).integers(0, 255, (80, 80, 3))
    return img


# ── pure parts ──────────────────────────────────────────────────────────────

def test_the_mosaic_covers_the_box_and_nothing_else():
    img = _noisy()
    before = img.copy()
    pixelate(img, (70, 70, 60, 60))
    assert not np.array_equal(img[70:130, 70:130], before[70:130, 70:130])
    assert np.array_equal(img[:20], before[:20])                       # outside the box untouched
    assert np.array_equal(img[:, 190:], before[:, 190:])
    # Inside, the picture is now made of flat blocks: far fewer distinct colours.
    inside = img[75:125, 75:125].reshape(-1, 3)
    assert len(np.unique(inside, axis=0)) < len(np.unique(before[75:125, 75:125].reshape(-1, 3), axis=0)) / 10


def test_the_covered_area_is_widened_and_clipped_to_the_picture():
    assert grown_box((100, 100, 50, 50), (400, 400)) == (85, 82, 165, 165)
    x0, y0, x1, y1 = grown_box((0, 0, 50, 50), (60, 60))
    assert (x0, y0) == (0, 0) and x1 <= 60 and y1 <= 60
    assert grown_box((198, 198, 2, 2), (200, 200)) is None              # almost all outside
    img = _noisy()
    before = img.copy()
    pixelate(img, (199, 199, 1, 1))                                     # too small: left alone
    assert np.array_equal(img, before)


def test_boxes_found_on_a_shrunk_picture_are_scaled_back():
    assert scale_boxes([(10, 20, 30, 40)], 2.0) == [(20, 40, 60, 80)]
    assert scale_boxes([], 3.0) == []


def test_the_detectors_answer_is_read_however_powershell_shaped_it():
    # two pictures: one with two faces, one with none
    assert parse_frames({"frames": [[[1, 2, 3, 4], [5, 6, 7, 8]], []]}, 2) == [[(1, 2, 3, 4), (5, 6, 7, 8)], []]
    # one picture, one face: PowerShell unwrapped both lists
    assert parse_frames({"frames": [1, 2, 3, 4]}, 1) == [[(1, 2, 3, 4)]]
    # a picture whose only face arrives unwrapped
    assert parse_frames({"frames": [[1, 2, 3, 4], []]}, 2) == [[(1, 2, 3, 4)], []]
    # one picture, no face
    assert parse_frames({"frames": [[]]}, 1) == [[]]
    # a broken answer is never "no faces"
    assert parse_frames({"frames": [[]]}, 3) is None
    assert parse_frames("nonsense", 1) is None


def test_off_windows_it_says_so_and_writes_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(faces, "os", SimpleNamespace(name="posix"))
    assert not face_blur.available()
    assert face_blur.detect([Image.new("RGB", (10, 10))]) is None
    src = tmp_path / "a.png"
    Image.fromarray(_noisy()).save(src)
    out = tmp_path / "out.png"
    assert face_blur.blur_faces_in_image(src, out) == {"ok": False, "reason": "not_windows"}
    assert not out.exists()


def test_a_picture_is_never_written_over_itself(tmp_path):
    src = tmp_path / "a.png"
    Image.fromarray(_noisy()).save(src)
    data = src.read_bytes()
    assert face_blur.blur_faces_in_image(src, src)["reason"] == "same_file"
    assert src.read_bytes() == data


# ── a picture, with the detector stood in ───────────────────────────────────

def test_a_wide_picture_is_looked_at_smaller_and_covered_at_full_size(monkeypatch, tmp_path):
    seen = {}

    def fake_detect(pictures, **_k):
        seen["width"] = pictures[0].width
        return [[(100, 100, 50, 50)]]                    # in the shrunk picture's pixels

    monkeypatch.setattr(faces, "available", lambda: True)
    monkeypatch.setattr(faces, "detect", fake_detect)
    arr = np.random.default_rng(3).integers(0, 255, (600, 1920, 3)).astype(np.uint8)
    src = tmp_path / "group.png"
    Image.fromarray(arr).save(src)
    original = src.read_bytes()
    out = tmp_path / "group_blurred.png"
    r = face_blur.blur_faces_in_image(src, out)
    assert r["ok"] and r["faces"] == 1 and r["boxes"] == [(200, 200, 100, 100)]
    assert seen["width"] == face_blur.DETECT_WIDTH
    got = np.asarray(Image.open(out))
    assert got.shape == arr.shape
    assert not np.array_equal(got[210:290, 210:290], arr[210:290, 210:290])   # the face is covered
    assert np.array_equal(got[:, 1000:], arr[:, 1000:])                        # the rest is not
    assert src.read_bytes() == original                                         # the original is untouched


def test_a_cut_out_keeps_its_transparency(monkeypatch, tmp_path):
    monkeypatch.setattr(faces, "available", lambda: True)
    monkeypatch.setattr(faces, "detect", lambda pictures, **k: [[(60, 60, 60, 60)]])
    rgba = np.zeros((200, 200, 4), np.uint8)
    rgba[..., :3] = _noisy()
    rgba[40:160, 40:160, 3] = 255
    src = tmp_path / "cut.png"
    Image.fromarray(rgba, "RGBA").save(src)
    out = tmp_path / "cut_blurred.png"
    assert face_blur.blur_faces_in_image(src, out)["ok"]
    got = np.asarray(Image.open(out))
    assert got.shape[2] == 4 and np.array_equal(got[..., 3], rgba[..., 3])


def test_no_detector_means_no_picture_and_a_reason(monkeypatch, tmp_path):
    monkeypatch.setattr(faces, "available", lambda: True)
    monkeypatch.setattr(faces, "detect", lambda pictures, **k: None)
    src = tmp_path / "a.png"
    Image.fromarray(_noisy()).save(src)
    out = tmp_path / "out.png"
    assert face_blur.blur_faces_in_image(src, out) == {"ok": False, "reason": "no_detector"}
    assert not out.exists()


def test_a_file_that_is_not_a_picture_is_said_to_be_one(monkeypatch, tmp_path):
    monkeypatch.setattr(faces, "available", lambda: True)
    bad = tmp_path / "x.png"
    bad.write_text("not a picture", encoding="utf-8")
    assert face_blur.blur_faces_in_image(bad, tmp_path / "o.png")["reason"] == "not_an_image"


# ── a film, with the detector stood in ──────────────────────────────────────

def _film(path, frames=10, fps=10, w=160, h=120):
    av = pytest.importorskip("av")
    rng = np.random.default_rng(5)
    with av.open(str(path), "w") as out:
        st = out.add_stream("libx264", rate=fps)
        st.width, st.height, st.pix_fmt = w, h, "yuv420p"
        for _ in range(frames):
            img = np.full((h, w, 3), 90, np.uint8)
            img[30:70, 40:80] = rng.integers(0, 255, (40, 40, 3))
            for p in st.encode(av.VideoFrame.from_ndarray(img, format="rgb24")):
                out.mux(p)
        for p in st.encode():
            out.mux(p)
    return path


def _frames(path):
    import av

    with av.open(str(path)) as box:
        return [f.to_ndarray(format="rgb24") for f in box.decode(video=0)]


def test_a_film_is_sampled_and_every_frame_covered(monkeypatch, tmp_path):
    src = _film(tmp_path / "clip.mp4")
    calls = {}

    def fake_detect(pictures, **_k):
        calls["n"] = len(pictures)
        return [[(45, 35, 30, 30)] for _ in pictures]

    monkeypatch.setattr(faces, "detect", fake_detect)
    out = tmp_path / "clip_blurred.mp4"
    r = face_blur.blur_faces(src, out)
    assert r == {"ok": True, "samples": 5, "with_faces": 5, "faces": 1}   # every 0.2 s at 10 fps
    assert calls["n"] == 5
    before, after = _frames(src), _frames(out)
    assert len(after) == len(before)
    for a, b in zip(before, after):
        # the noisy square is flattened into blocks: far less detail than before
        assert b[38:62, 48:72].std() < a[38:62, 48:72].std() * 0.8


def test_a_film_without_a_detector_is_copied_and_says_so(monkeypatch, tmp_path):
    src = _film(tmp_path / "clip.mp4")
    monkeypatch.setattr(faces, "detect", lambda pictures, **k: None)
    out = tmp_path / "copy.mp4"
    r = face_blur.blur_faces(src, out)
    assert r["ok"] is False and r["reason"] in ("no_detector", "not_windows") and r["samples"] == 5
    assert out.read_bytes() == src.read_bytes()


# ── Windows' own detector ───────────────────────────────────────────────────

@pytest.mark.skipif(os.name != "nt", reason="Windows' face detector exists only on Windows")
def test_windows_detector_runs_and_finds_no_face_in_a_plain_picture(tmp_path):
    found = face_blur.detect([Image.new("RGB", (640, 360), (90, 140, 200)),
                              Image.fromarray(_noisy())])
    if found is None:
        pytest.skip("Windows' face detector could not be run here (e.g. a Windows N edition)")
    assert found == [[], []]
    src = tmp_path / "sky.png"
    Image.new("RGB", (640, 360), (90, 140, 200)).save(src)
    r = face_blur.blur_faces_in_image(src, tmp_path / "sky_out.png")
    assert r["ok"] and r["faces"] == 0 and (tmp_path / "sky_out.png").exists()
