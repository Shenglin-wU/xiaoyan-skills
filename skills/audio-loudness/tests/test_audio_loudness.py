"""Integrated loudness per BS.1770, checked against EBU Tech 3341's calibration cases,
and normalising to -14 LUFS."""

from __future__ import annotations

import numpy as np
import pytest

from audio_loudness import (
    CEILING,
    MAX_BOOST_DB,
    TARGET_LUFS,
    block_powers,
    integrated_lufs,
    measure,
    normalise,
)

RATE = 48_000


def _sine(db: float, seconds: float, hz: float = 1000.0):
    t = np.arange(int(RATE * seconds)) / RATE
    return np.vstack([10 ** (db / 20) * np.sin(2 * np.pi * hz * t)] * 2).astype("float32")


@pytest.mark.parametrize("db", [-23.0, -33.0])
def test_ebu_3341_stereo_sine_reads_its_level(db):
    s = _sine(db, 20)
    assert abs(integrated_lufs(s, s.shape[1], RATE) - db) <= 0.1


def test_the_relative_gate_leaves_out_the_quiet_parts():
    s = np.concatenate([_sine(-36, 10), _sine(-23, 60), _sine(-36, 10)], axis=1)
    assert abs(integrated_lufs(s, s.shape[1], RATE) - (-23.0)) <= 0.1


def test_k_weighting_discounts_rumble():
    s = _sine(-23, 10, hz=30)
    assert integrated_lufs(s, s.shape[1], RATE) < -28


def test_silence_reads_none():
    s = np.zeros((2, RATE * 3), dtype="float32")
    assert integrated_lufs(s, s.shape[1], RATE) is None
    assert integrated_lufs(s[:, :0], 0, RATE) is None


def test_block_powers_are_400ms_blocks_every_100ms():
    s = _sine(-23, 5)
    powers = block_powers(s, s.shape[1], RATE)
    assert len(powers) == 50 - 4 + 1                    # 50 steps of 100 ms, blocks of 4
    assert np.allclose(powers, powers[0], rtol=1e-3)    # a steady tone has steady blocks


def test_measure_takes_mono_or_channels():
    s = _sine(-23, 10)
    assert abs(measure(s, RATE) - (-23.0)) <= 0.1
    # One channel of the same tone carries half the power: 3 dB lower.
    assert abs(measure(s[0], RATE) - (-26.0)) <= 0.15


def test_a_quiet_mix_is_brought_up_and_never_clipped():
    rng = np.random.default_rng(1)
    s = (rng.standard_normal((2, RATE * 30)) * 0.03).astype("float32")
    s[:, RATE * 10:RATE * 10 + 200] = 0.5                       # a sudden loud knock
    r = normalise(s, s.shape[1], RATE)
    assert r["changed"] and abs(r["after"] - TARGET_LUFS) <= 0.6
    assert float(np.abs(s).max()) <= CEILING + 1e-6


def test_a_loud_mix_is_turned_down_to_another_target():
    s = _sine(-8.0, 10)
    r = normalise(s, s.shape[1], RATE, target=-23.0)
    assert r["changed"] and r["gain_db"] < 0 and abs(r["after"] - (-23.0)) <= 0.2


def test_silence_and_a_mix_already_at_level_are_left_alone():
    quiet = np.zeros((2, RATE * 5), dtype="float32")
    assert normalise(quiet, quiet.shape[1], RATE)["changed"] is False
    s = _sine(-14.0, 10)
    before = s.copy()
    assert normalise(s, s.shape[1], RATE)["changed"] is False
    assert np.array_equal(s, before)


def test_a_near_silent_mix_is_not_blown_up():
    s = _sine(-60, 10)
    r = normalise(s, s.shape[1], RATE)
    assert r["gain_db"] == MAX_BOOST_DB
