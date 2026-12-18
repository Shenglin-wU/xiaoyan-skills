from __future__ import annotations

import sys

import numpy as np
import pytest

from gl_transitions_numpy import KINDS, SOFT, render, transition_frames


def _pictures(h=72, w=128):
    a = np.zeros((h, w, 3), np.uint8)
    a[..., 0] = 220
    b = np.zeros((h, w, 3), np.uint8)
    b[..., 2] = 220
    return a, b


# Ported from the 小言 AI test suite.
@pytest.mark.parametrize("kind", KINDS)
def test_every_ported_transition_goes_from_one_picture_to_the_other(kind):
    a, b = _pictures()
    first = render(kind, a, b, 0.0)
    between = [render(kind, a, b, p) for p in (0.3, 0.5, 0.85)]
    last = render(kind, a, b, 1.0)
    for frame in [first, last] + between:
        assert frame.shape == a.shape and frame.dtype == np.uint8
    assert np.abs(first.astype(int) - a).mean() < 12
    assert np.abs(last.astype(int) - b).mean() < 12
    # Somewhere between, the picture is neither one nor the other (zoom_through
    # dives into the first picture before it mixes, so one moment is enough).
    assert any(np.abs(m.astype(int) - a).mean() > 5 and np.abs(m.astype(int) - b).mean() > 5 for m in between)


@pytest.mark.parametrize("kind", KINDS)
def test_odd_sizes_and_textured_pictures_render(kind):
    rng = np.random.default_rng(0)
    a = rng.integers(0, 256, (51, 77, 3), dtype=np.uint8)
    b = rng.integers(0, 256, (51, 77, 3), dtype=np.uint8)
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        out = render(kind, a, b, p)
        assert out.shape == a.shape and out.dtype == np.uint8
        assert 0 <= int(out.min()) and int(out.max()) <= 255


def test_progress_outside_zero_to_one_is_clamped():
    a, b = _pictures()
    assert np.array_equal(render("dreamy", a, b, -3.0), render("dreamy", a, b, 0.0))
    assert np.array_equal(render("dreamy", a, b, 7.0), render("dreamy", a, b, 1.0))


def test_an_unknown_kind_shows_the_second_picture():
    a, b = _pictures()
    assert np.array_equal(render("no_such_transition", a, b, 0.2), b)


def test_the_soft_ones_are_transitions():
    assert set(SOFT) <= set(KINDS)
    assert len(KINDS) == 10 and len(set(KINDS)) == 10


@pytest.mark.parametrize("kind", ["swirl", "pixelize", "ripple"])
def test_without_opencv_the_nearest_pixel_is_used(monkeypatch, kind):
    a, b = _pictures()
    monkeypatch.setitem(sys.modules, "cv2", None)          # import cv2 now fails
    first = render(kind, a, b, 0.0)
    last = render(kind, a, b, 1.0)
    mid = render(kind, a, b, 0.5)
    assert np.abs(first.astype(int) - a).mean() < 12
    assert np.abs(last.astype(int) - b).mean() < 12
    assert mid.shape == a.shape and mid.dtype == np.uint8


def test_cross_zoom_without_opencv_keeps_the_size(monkeypatch):
    a, b = _pictures(71, 129)                                 # odd: the half-size path pads back
    monkeypatch.setitem(sys.modules, "cv2", None)
    out = render("cross_zoom", a, b, 0.5)
    assert out.shape == a.shape


def test_transition_frames_starts_on_a_and_ends_on_b():
    a, b = _pictures()
    frames = transition_frames("burn", a, b, frames=8)
    assert len(frames) == 8
    assert np.abs(frames[0].astype(int) - a).mean() < 12
    assert np.abs(frames[-1].astype(int) - b).mean() < 12
    assert len(transition_frames("burn", a, b, frames=1)) == 2


def test_transition_frames_refuses_bad_input():
    a, b = _pictures()
    with pytest.raises(ValueError):
        transition_frames("nope", a, b)
    with pytest.raises(ValueError):
        transition_frames("burn", a, b[:10])
