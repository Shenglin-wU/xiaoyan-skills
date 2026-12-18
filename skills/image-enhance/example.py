"""Make a small, blurred poster big and clear enough to print 20 cm wide at 300 DPI.

Usage:  python example.py [picture]   (without a picture a blurred poster is drawn)
"""

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from image_enhance import enhance_file, print_check

with tempfile.TemporaryDirectory() as tmp:
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
    else:
        src = Path(tmp) / "poster.jpg"
        img = Image.new("RGB", (1200, 500), "white")
        d = ImageDraw.Draw(img)
        for i in range(6):
            d.rectangle((60 + i * 180, 80, 180 + i * 180, 120), fill="black")
        img.resize((600, 250), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8)).save(src, quality=80)

    with Image.open(src) as im:
        size = im.size
    print("before:", size, print_check(size, 20.0))

    result = enhance_file(src, kind="poster", print_cm=20)
    print("after:", result["new_width"], "x", result["new_height"],
          f"sharpness {result['sharpness_before']} -> {result['sharpness_after']},",
          f"prints {result['print_cm'][0]} x {result['print_cm'][1]} cm at {result['dpi']} DPI")
    print("saved as", Path(result["path"]).name, "(the original is untouched)")
