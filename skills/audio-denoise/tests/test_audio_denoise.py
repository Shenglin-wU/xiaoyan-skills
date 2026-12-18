"""Spectral gating on synthetic sound with a known answer: a voice-like tone in bursts
over white noise (the room). The pauses must fall, the voice must stay; sound with no
steady noise to learn from is refused and left untouched."""

from __future__ import annotations

import numpy as np
import pytest

from audio_denoise import (
    REASONS,
    REASONS_EN,
    STRENGTHS,
    Profile,
    apply,
    levels,
    profile_from,
    reduce_noise,
)

RATE = 48_000


def _voice_over_noise(seconds: float = 6.0, noise: float = 0.03, seed: int = 11):
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * RATE), dtype=np.float32) / RATE
    talking = (np.sin(2 * np.pi * 0.7 * t) > 0.1).astype(np.float32)
    wave = 0.25 * talking * (np.sin(2 * np.pi * 190 * t) + 0.5 * np.sin(2 * np.pi * 380 * t)
                             + 0.3 * np.sin(2 * np.pi * 1300 * t))
    wave = (wave + noise * rng.standard_normal(len(t))).astype(np.float32)
    return np.stack([wave, wave])


def _steady_tone(seconds: float = 6.0):
    t = np.arange(int(seconds * RATE), dtype=np.float32) / RATE
    wave = (0.2 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    return np.stack([wave, wave])


@pytest.fixture(scope="module")
def noisy():
    return _voice_over_noise()


def test_the_noise_is_learnt_from_the_pauses(noisy):
    p = profile_from([noisy], RATE)
    assert isinstance(p, Profile) and p.usable and p.reason == ""
    assert p.loud_db - p.floor_db > 12
    assert p.noise.shape == (1024 // 2 + 1,)
    assert abs(p.seconds - 6.0) < 0.01


def test_chunks_are_listened_to_as_one_recording(noisy):
    whole = profile_from([noisy], RATE)
    pieces = profile_from([noisy[:, a:a + 4800] for a in range(0, noisy.shape[1], 4800)], RATE)
    assert abs(whole.floor_db - pieces.floor_db) < 0.5


def test_the_room_is_turned_down_and_the_voice_is_not(noisy):
    sound = noisy.copy()
    p = profile_from([sound], RATE)
    floor_a, loud_a = levels(sound, RATE)
    got = apply(sound, 0, sound.shape[1], p, RATE)
    floor_b, loud_b = levels(sound, RATE)
    assert got["reduced_db"] >= 8.0 and abs(got["voice_change_db"]) < 2.0
    assert (loud_b - floor_b) - (loud_a - floor_a) >= 8.0
    assert got["strong"] is False


def test_strong_takes_more_away(noisy):
    p = profile_from([noisy], RATE)
    normal, strong = noisy.copy(), noisy.copy()
    a = apply(normal, 0, normal.shape[1], p, RATE)
    b = apply(strong, 0, strong.shape[1], p, RATE, strong=True)
    assert b["reduced_db"] > a["reduced_db"] + 2.0 and b["strong"] is True
    assert set(STRENGTHS) == {"normal", "strong"}


def test_only_the_stretch_asked_for_is_touched(noisy):
    sound = noisy.copy()
    p = profile_from([sound], RATE)
    apply(sound, 0, 3 * RATE, p, RATE)
    assert np.array_equal(sound[:, 3 * RATE:], noisy[:, 3 * RATE:])
    assert not np.array_equal(sound[:, :3 * RATE], noisy[:, :3 * RATE])


def test_apply_says_none_when_it_cannot_work(noisy):
    p = profile_from([noisy], RATE)
    sound = noisy.copy()
    assert apply(sound, 0, 100, p, RATE) is None                    # too short a stretch
    assert apply(sound, 0, sound.shape[1], None, RATE) is None
    assert apply(sound, 0, sound.shape[1], p, RATE, cancelled=lambda: True) is None


def test_one_call_cleans_and_leaves_the_input_alone(noisy):
    got = reduce_noise(noisy, RATE)
    assert got["ok"] and got["reason"] == "" and got["measured"]["reduced_db"] >= 8.0
    assert got["sound"].shape == noisy.shape and got["sound"] is not noisy
    assert not np.array_equal(got["sound"], noisy)
    mono = reduce_noise(noisy[0], RATE)
    assert mono["ok"] and mono["sound"].ndim == 1


def test_in_place_writes_into_the_given_array(noisy):
    sound = noisy.copy()
    got = reduce_noise(sound, RATE, in_place=True)
    assert got["ok"] and got["sound"] is sound
    assert not np.array_equal(sound, noisy)


def test_sound_with_no_quiet_parts_is_refused_and_untouched():
    tone = _steady_tone()
    got = reduce_noise(tone, RATE)
    assert not got["ok"] and got["reason"] == "no_quiet_parts"
    assert "安靜片段" in got["message"] and got["message_en"]
    assert np.array_equal(got["sound"], tone)


def test_music_like_quiet_parts_are_not_a_steady_noise():
    """Quiet parts that keep changing (other voices further off) are not a room."""
    rng = np.random.default_rng(5)
    sound = _voice_over_noise(noise=0.0)
    t = np.arange(sound.shape[1], dtype=np.float32) / RATE
    wobble = 0.02 * np.sin(2 * np.pi * (300 + 200 * np.sin(2 * np.pi * 3 * t)) * t)
    wobble *= (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 1.3 * t)))
    sound = (sound + wobble + 0.0005 * rng.standard_normal(sound.shape[1])).astype(np.float32)
    got = reduce_noise(sound, RATE)
    assert not got["ok"] and got["reason"] == "no_quiet_parts"


def test_too_short_clean_and_silent_are_said():
    assert reduce_noise(_voice_over_noise(seconds=2.0), RATE)["reason"] == "too_short"
    clean = _voice_over_noise(noise=0.0)
    clean += 1e-5 * np.random.default_rng(1).standard_normal(clean.shape).astype(np.float32)
    assert reduce_noise(clean, RATE)["reason"] == "clean"
    assert reduce_noise(np.zeros((2, RATE * 5), np.float32), RATE)["reason"] == "silent"
    assert set(REASONS) == set(REASONS_EN) == {"no_quiet_parts", "too_short", "clean", "silent"}


def test_levels_of_a_known_signal():
    floor, loud = levels(_voice_over_noise(), RATE)
    assert -40 < floor < -25 and loud > -15
