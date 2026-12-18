"""Sound effects: pop / ding / tick / impact play CC0 recordings (Kenney), whoosh / swish /
riser are synthesised, a recording that cannot be read falls back to the formula; spacing,
the per-film budget and mixing into a track."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest

from video_sound_fx import (
    KINDS,
    RATE,
    SECONDS_PER_EFFECT,
    budget,
    make,
    mix_into,
    recordings,
    seconds_of,
    spaced,
    write_wav,
)
from video_sound_fx import sound_fx as fx


def _has_av() -> bool:
    try:
        import av  # noqa: F401

        return True
    except Exception:  # noqa: BLE001
        return False


needs_av = pytest.mark.skipif(not _has_av(), reason="PyAV not installed: recordings cannot be decoded")


@needs_av
def test_recorded_kinds_play_a_recording_each_a_little_different():
    for kind in ("pop", "ding", "tick", "impact"):
        assert recordings(kind), kind
        a, b = make(kind, seed=1), make(kind, seed=2)
        assert a.shape[0] == 2 and a.dtype == np.float32 and 0.5 < float(np.abs(a).max()) <= 0.81
        assert a.shape != b.shape or not np.allclose(a, b)


def test_transitions_stay_synthesised():
    for kind in ("whoosh", "swish", "riser"):
        assert not recordings(kind)
        assert make(kind, seed=3).shape[1] == int(seconds_of(kind) * RATE)


def test_an_unreadable_recording_falls_back(monkeypatch, tmp_path):
    broken = tmp_path / "pop_broken.ogg"
    broken.write_bytes(b"not audio")
    monkeypatch.setattr(fx, "_recordings", lambda kind: [broken])
    fx._DECODED.pop(str(broken), None)
    out = make("pop", seed=5)
    assert out.shape[1] == int(0.09 * RATE)                   # the synthesised pop


def test_every_synthesised_version_works_without_recordings(monkeypatch):
    monkeypatch.setattr(fx, "_recordings", lambda kind: [])
    for kind in ("pop", "ding", "tick", "impact"):
        x = make(kind, seed=7)
        assert x.shape == (2, int(seconds_of(kind) * RATE)), kind
        assert 0 < float(np.abs(x).max()) <= 0.95, kind


def test_the_licence_and_credits_ship_with_them():
    folder = Path(fx.__file__).resolve().parent / "sfx"
    assert "CC0" in (folder / "Kenney-License.txt").read_text(encoding="utf-8")
    assert "Kenney" in (folder / "README.md").read_text(encoding="utf-8")
    assert len(list(folder.glob("*.ogg"))) == 15


def test_every_sound_effect_is_made_here_and_never_clips():
    for kind in KINDS:
        x = make(kind, seed=7)
        assert x.shape[0] == 2 and x.shape[1] > 100, kind
        assert float(np.abs(x).max()) <= 0.95, kind
    whoosh = make("whoosh", seed=1)[0]
    third = len(whoosh) // 3

    def centroid(seg):
        spec = np.abs(np.fft.rfft(seg))
        freqs = np.fft.rfftfreq(len(seg), 1 / RATE)
        return float((spec * freqs).sum() / spec.sum())

    assert centroid(whoosh[-third:]) > centroid(whoosh[:third])      # it sweeps upward
    assert not np.array_equal(make("pop", seed=1), make("pop", seed=2))   # never identical


def test_a_length_can_be_asked_for_and_unknown_kinds_are_refused():
    assert make("whoosh", seed=1, seconds=1.0).shape[1] == RATE
    with pytest.raises(ValueError):
        make("explosion")
    assert seconds_of("explosion") == 0.3


def test_sounds_too_close_together_collapse_and_land_in_the_track():
    events = spaced([(1.0, "pop"), (1.1, "pop"), (2.0, "ding")])
    assert events == [(1.0, "pop"), (2.0, "ding")]
    track = np.zeros((2, RATE * 3), dtype=np.float32)
    assert mix_into(track, track.shape[1], events) == 2
    assert np.abs(track[:, int(1.0 * RATE):int(1.1 * RATE)]).max() > 0.1


def test_mixing_skips_unknown_kinds_and_effects_past_the_end():
    track = np.zeros((2, RATE * 2), dtype=np.float32)
    assert mix_into(track, track.shape[1], [(0.5, "explosion"), (5.0, "pop")]) == 0
    assert not track.any()
    # A swell (whoosh) starts before its moment so that it peaks on it.
    mix_into(track, track.shape[1], [(1.0, "whoosh")])
    first = int(np.flatnonzero(np.abs(track).sum(axis=0))[0])
    assert abs(first - (RATE - int(int(seconds_of("whoosh") * RATE) * 0.55))) <= 5   # the envelope starts at 0


def test_sound_effects_are_few():
    events = [(t * 0.7, k) for t, k in enumerate(["pop", "whoosh", "pop", "impact", "tick", "pop", "swish"] * 4)]
    kept = budget(events, 30.0)
    assert len(kept) == 3 and kept == sorted(kept)
    assert {k for _t, k in kept} <= {"impact", "whoosh", "riser"}
    assert budget(events[:1], 30.0) == events[:1]
    assert len(budget(events, 100.0, per=SECONDS_PER_EFFECT)) == 10


def test_an_effect_is_saved_as_a_wav(tmp_path):
    path = tmp_path / "whoosh.wav"
    write_wav(path, make("whoosh", seed=2))
    with wave.open(str(path), "rb") as w:
        assert w.getnchannels() == 2 and w.getframerate() == RATE and w.getsampwidth() == 2
        assert w.getnframes() == int(seconds_of("whoosh") * RATE)
