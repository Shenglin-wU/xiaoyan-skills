"""Blur the faces in a picture with Windows' own face detector.

Usage:  python example.py photo.jpg [out.jpg]
Without a picture it shows the mosaic on a made-up array and runs the detector on a
plain picture (no face, so nothing is covered).
"""

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from face_blur import available, blur_faces_in_image, pixelate

if len(sys.argv) > 1:
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_name(src.stem + "_blurred" + src.suffix)
    print(blur_faces_in_image(src, out))
    sys.exit()

img = np.random.default_rng(0).integers(0, 255, (200, 200, 3)).astype(np.uint8)
before = img.copy()
pixelate(img, (60, 60, 80, 80))
print("mosaic changed", int((img != before).any(axis=2).sum()), "of", 200 * 200, "pixels")

print("Windows face detector here:", available())
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "sky.png"
    Image.new("RGB", (640, 360), (90, 140, 200)).save(src)
    print(blur_faces_in_image(src, Path(tmp) / "sky_blurred.png"))
