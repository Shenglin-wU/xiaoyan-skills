"""Synthetic footage with a known answer: a textured scene filmed through a window that is
jerked a few pixels every frame (the hand) while it pans slowly (the camera move that must
stay)."""
from __future__ import annotations

from pathlib import Path

import av
import cv2
import numpy as np

FPS = 25
SIZE = (640, 360)


def codec() -> str:
    return "libx264" if "libx264" in av.codecs_available else "mpeg4"


def scene(seed: int = 3):
    """A picture with plenty to hold on to: blocks, rings and a little grain."""
    rng = np.random.default_rng(seed)
    img = np.full((560, 900, 3), 90, np.uint8)
    for _ in range(140):
        x, y = int(rng.integers(0, 880)), int(rng.integers(0, 540))
        colour = tuple(int(v) for v in rng.integers(30, 230, 3))
        if rng.random() < 0.5:
            cv2.rectangle(img, (x, y), (x + int(rng.integers(12, 60)), y + int(rng.integers(12, 60))), colour, -1)
        else:
            cv2.circle(img, (x, y), int(rng.integers(6, 28)), colour, 2)
    return img


def film(path: Path, seconds: float, *, shake: float, pan: float = 0.0, sound: bool = True) -> Path:
    """`shake` pixels of jerk a frame, `pan` pixels of steady travel a frame."""
    rng = np.random.default_rng(11)
    picture = scene()
    box = av.open(str(path), "w")
    video = box.add_stream(codec(), rate=FPS)
    video.width, video.height = SIZE
    video.pix_fmt = "yuv420p"
    if codec() == "libx264":
        video.options = {"crf": "18"}
    else:
        video.bit_rate = 8_000_000
    audio = box.add_stream("aac", rate=48000, layout="stereo") if sound else None
    for i in range(int(seconds * FPS)):
        jx, jy = (rng.normal(0, shake, 2) if shake else (0.0, 0.0))
        x, y = int(round(100 + pan * i + jx)), int(round(100 + jy))
        frame = av.VideoFrame.from_ndarray(np.ascontiguousarray(picture[y:y + SIZE[1], x:x + SIZE[0]]),
                                           format="rgb24").reformat(format="yuv420p")
        frame.pts = i
        for packet in video.encode(frame):
            box.mux(packet)
    if audio is not None:
        total = int(seconds * 48000)
        t = np.arange(total, dtype=np.float32) / 48000
        wave = (0.2 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        for s in range(0, total - 1024, 1024):
            piece = wave[s:s + 1024]
            chunk = av.AudioFrame.from_ndarray(np.stack([piece, piece]), format="fltp", layout="stereo")
            chunk.sample_rate, chunk.pts = 48000, s
            for packet in audio.encode(chunk):
                box.mux(packet)
    for stream in [video] + ([audio] if audio is not None else []):
        for packet in stream.encode():
            box.mux(packet)
    box.close()
    return path
