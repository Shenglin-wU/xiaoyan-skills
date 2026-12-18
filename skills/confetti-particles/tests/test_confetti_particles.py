from __future__ import annotations

import numpy as np
import pytest

from confetti_particles import KINDS, SECONDS, burst_frames, draw


def _frame(h=180, w=320, value=40):
    return np.full((h, w, 3), value, np.uint8)


@pytest.mark.parametrize("kind", KINDS)
def test_a_burst_changes_the_frame_while_it_shows(kind):
    img = _frame()
    out = draw(img, kind, 0.3, seed=1)
    assert out.shape == img.shape and out.dtype == np.uint8
    assert out is not img
    assert np.abs(out.astype(int) - img).sum() > 0
    assert (img == 40).all()                     # the input frame is left alone


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_before_or_after_the_burst(kind):
    img = _frame()
    assert draw(img, kind, -0.1) is img
    assert draw(img, kind, SECONDS[kind]) is img
    assert draw(img, kind, SECONDS[kind] + 5) is img


@pytest.mark.parametrize("kind", KINDS)
def test_the_same_moment_always_looks_the_same(kind):
    img = _frame()
    a = draw(img, kind, 0.5, seed=9)
    b = draw(img, kind, 0.5, seed=9)
    assert np.array_equal(a, b)
    c = draw(img, kind, 0.5, seed=10)
    assert not np.array_equal(a, c)


def test_confetti_flies_up_from_the_bottom_corners_then_falls():
    img = np.zeros((360, 640, 3), np.uint8)
    early = draw(img, "confetti", 0.05, seed=2)
    ys, xs = np.nonzero(early.sum(axis=2))
    assert ys.size and ys.mean() > 360 * 0.6          # starts near the bottom
    assert (xs < 640 * 0.3).any() and (xs > 640 * 0.7).any()   # both cannons


def test_sparkle_is_centred_on_its_origin():
    img = np.zeros((300, 400, 3), np.uint8)
    out = draw(img, "sparkle", 0.1, seed=4, origin=(0.25, 0.5))
    ys, xs = np.nonzero(out.sum(axis=2))
    assert ys.size
    assert abs(xs.mean() - 100) < 60 and abs(ys.mean() - 150) < 60


def test_the_burst_fades_out():
    img = np.zeros((180, 320, 3), np.uint8)
    early = draw(img, "confetti", 0.2, seed=3).astype(int).sum()
    late = draw(img, "confetti", 2.1, seed=3)
    late_sum = 0 if late is img else late.astype(int).sum()
    assert late_sum < early


@pytest.mark.parametrize("kind", KINDS)
def test_burst_frames_covers_the_whole_burst(kind):
    frames = burst_frames(kind, 160, 90, fps=10, background=(10, 20, 30), seed=5)
    assert len(frames) == int(np.ceil(SECONDS[kind] * 10))
    for f in frames:
        assert f.shape == (90, 160, 3) and f.dtype == np.uint8
    # Frames are independent copies.
    frames[0][...] = 0
    assert frames[1].any()


def test_burst_frames_takes_an_array_background():
    bg = np.full((50, 80, 3), 200, np.uint8)
    frames = burst_frames("sparkle", 80, 50, fps=5, background=bg)
    assert all(f.shape == bg.shape for f in frames)
    assert (bg == 200).all()


def test_burst_frames_refuses_bad_arguments():
    with pytest.raises(ValueError):
        burst_frames("fireworks", 10, 10)
    with pytest.raises(ValueError):
        burst_frames("confetti", 0, 10)
    with pytest.raises(ValueError):
        burst_frames("confetti", 10, 10, background=np.zeros((5, 5, 3), np.uint8))
