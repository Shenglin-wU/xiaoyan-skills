"""Steadying on synthetic footage whose answer is known: a jerky hand over a slow pan.
Every result is read back from the written film."""
from __future__ import annotations

import sys
from pathlib import Path

import av
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _footage  # noqa: E402

from video_stabilize import (  # noqa: E402
    MAX_ZOOM,
    MIN_GAIN,
    STEADY_BELOW,
    FileSteady,
    Motion,
    Steady,
    correction,
    for_file,
    measure,
    merged,
    shake_of,
    stabilize_file,
    steady_frame,
    trial,
    warp_yuv,
)
from video_stabilize import stabilize as stab  # noqa: E402


@pytest.fixture(scope="module")
def footage(tmp_path_factory):
    folder = tmp_path_factory.mktemp("footage")
    return {
        "shaky": _footage.film(folder / "shaky.mp4", 4, shake=4.0, pan=1.0),
        "still": _footage.film(folder / "still.mp4", 3, shake=0.0, pan=1.0, sound=False),
    }


@pytest.fixture(scope="module")
def steadied(footage, tmp_path_factory):
    out = tmp_path_factory.mktemp("out") / "steadied.mp4"
    return stabilize_file(footage["shaky"], out), out


def test_the_shake_is_measured_and_a_pan_is_not_shake(footage):
    m = measure(footage["shaky"])
    assert isinstance(m, Motion) and len(m.times) == 4 * _footage.FPS
    assert (m.width, m.height) == _footage.SIZE
    shaky = correction(m)
    still = correction(measure(footage["still"]))
    assert isinstance(shaky, Steady) and not shaky.steady_already and shaky.shake > 4 * STEADY_BELOW
    assert 1.0 < shaky.zoom <= MAX_ZOOM and shaky.moved
    assert still.steady_already and not still.moved      # a steady pan is a camera move, left alone
    assert shake_of(footage["shaky"]) == pytest.approx(shaky.shake)


def test_hand_held_footage_comes_out_steady(footage, steadied):
    got, out = steadied
    assert got["ok"] and got["changed"] and got["written"] and got["reason"] == ""
    assert got["steadied"] == 1 and got["after"] < got["before"] and got["zoom"] > 1.0
    before, after = shake_of(footage["shaky"]), shake_of(out)
    assert after < before * 0.35, (before, after)         # read off the written film
    # The pan is still there: the film travels as far as the footage did.
    assert abs(sum(measure(out).dx)) > 0.6 * 1.0 * 4 * _footage.FPS
    # Nothing slid in from the edge: the corners of a frame are picture, not black.
    with av.open(str(out)) as box:
        frames = [f.to_ndarray(format="gray") for f in box.decode(video=0)]
    assert len(frames) == 4 * _footage.FPS
    corners = np.array([[f[2, 2], f[2, -3], f[-3, 2], f[-3, -3]] for f in frames[10:]])
    assert (corners > 20).mean() > 0.97


def test_the_sound_is_copied_across(steadied):
    _got, out = steadied
    with av.open(str(out)) as box:
        assert any(s.type == "audio" for s in box.streams)
        assert sum(1 for _ in box.decode(audio=0)) > 50


def test_steady_footage_is_copied_as_it_is(footage, tmp_path):
    out = tmp_path / "still_out.mp4"
    got = stabilize_file(footage["still"], out)
    assert got["ok"] and not got["changed"] and got["reason"] == "already_steady"
    assert out.read_bytes() == footage["still"].read_bytes()


def test_footage_the_method_cannot_help_is_kept_whole(footage, tmp_path, monkeypatch):
    """A frame full of people moving: the trial shows hardly any gain, so nothing is cropped."""
    monkeypatch.setattr(stab, "trial", lambda path, steady, start, end, cancelled=None: 0.9)
    real = stab.correction

    def known_shake(motion, fps=30.0):
        out = real(motion, fps)
        if not out.steady_already:
            out.shake = 1.0                       # the trial above leaves 90% of it
        return out

    monkeypatch.setattr(stab, "correction", known_shake)
    found = for_file(footage["shaky"], [(0.0, 4.0)])
    assert isinstance(found, FileSteady) and not found.active
    assert found.report()["no_gain"] == 1 and found.matrix(1.0) is None
    out = tmp_path / "kept.mp4"
    got = stabilize_file(footage["shaky"], out)
    assert got["ok"] and not got["changed"] and got["reason"] == "no_gain"
    assert MIN_GAIN == 0.25


def test_the_trial_reads_the_corrected_picture(footage):
    found = for_file(footage["shaky"], [(0.0, 4.0)])
    assert found.active
    left = trial(footage["shaky"], found, 0.0, 4.0)
    assert left is not None and left < correction(measure(footage["shaky"])).shake * 0.5


def test_unreadable_files_are_said(tmp_path):
    bad = tmp_path / "not_a_video.mp4"
    bad.write_bytes(b"hello")
    assert measure(bad) is None and shake_of(bad) is None and for_file(bad, [(0, 1)]) is None
    got = stabilize_file(bad, tmp_path / "out.mp4")
    assert not got["ok"] and got["reason"] == "unreadable" and not (tmp_path / "out.mp4").exists()
    with pytest.raises(ValueError):
        stabilize_file(bad, bad)


def test_a_stop_leaves_nothing_behind(footage, tmp_path):
    out = tmp_path / "stopped.mp4"
    got = stabilize_file(footage["shaky"], out, cancelled=lambda: True)
    assert not got["ok"] and got["reason"] == "cancelled" and not out.exists()
    assert not list(tmp_path.glob("*.partial*"))


def test_the_reading_is_kept_in_cache_dir_only_when_asked(footage, tmp_path):
    stab._MEMO.clear()
    measure(footage["still"])
    assert not list(tmp_path.iterdir())
    stab._MEMO.clear()
    first = measure(footage["still"], cache_dir=tmp_path)
    kept = list(tmp_path.glob("*.json"))
    assert len(kept) == 1
    stab._MEMO.clear()
    again = measure(footage["still"], cache_dir=tmp_path)          # read back from disk
    assert again.width == first.width and np.allclose(again.dx, first.dx, atol=1e-3)


def test_stretches_that_nearly_touch_are_joined():
    assert merged([(5, 8), (0, 2), (3, 4), (20, 21), (21, 19)]) == [(0.0, 8.0), (20.0, 21.0)]


def test_warp_yuv_moves_all_three_planes(footage):
    h, w = 64, 96
    arr = np.zeros((h * 3 // 2, w), np.uint8)
    flat = arr.reshape(-1)
    flat[:w * h] = np.tile(np.arange(w, dtype=np.uint8), h)
    flat[w * h:] = 128
    same = arr.copy()
    identity = np.array([[1.0, 0, 0], [0, 1.0, 0]])
    assert np.array_equal(warp_yuv(arr.copy(), h, identity), same)
    assert np.array_equal(warp_yuv(arr.copy(), h, None), same)
    shifted = warp_yuv(arr.copy(), h, np.array([[1.0, 0, 4], [0, 1.0, 0]]))
    y = shifted.reshape(-1)[:w * h].reshape(h, w)
    assert y[10, 20] == 16                                   # the column four to the left
    odd = np.zeros((99, 65), np.uint8)
    assert warp_yuv(odd, 65, identity) is odd                # odd sizes are left alone


def test_steady_frame_keeps_the_frames_time(footage):
    with av.open(str(footage["still"])) as box:
        frame = next(box.decode(video=0))
        moved = steady_frame(frame, np.array([[1.05, 0, -16], [0, 1.05, -9]]))
        kept = steady_frame(frame, None)
    assert moved.pts == frame.pts and moved.format.name == "yuv420p"
    assert (moved.width, moved.height) == (frame.width, frame.height)
    assert np.array_equal(kept.to_ndarray(format="yuv420p"), frame.to_ndarray(format="yuv420p"))
