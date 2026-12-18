"""Spectral-gating noise reduction in numpy that refuses when there is no steady noise to learn."""

from .denoise import (
    REASONS,
    REASONS_EN,
    STRENGTHS,
    Profile,
    apply,
    levels,
    profile_from,
    reduce_noise,
)

__all__ = [
    "REASONS",
    "REASONS_EN",
    "STRENGTHS",
    "Profile",
    "apply",
    "levels",
    "profile_from",
    "reduce_noise",
]
