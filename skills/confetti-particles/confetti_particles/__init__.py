"""Confetti and sparkle bursts on numpy RGB frames (canvas-confetti's model, ISC)."""

from .particles import KINDS, SECONDS, burst_frames, draw

__all__ = ["KINDS", "SECONDS", "draw", "burst_frames"]
