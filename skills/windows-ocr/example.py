"""Draw a small poster, read its text back with Windows' OCR, and compare two readings."""

import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from windows_ocr import available, compare, read

font_file = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "msjh.ttc"
font = ImageFont.truetype(str(font_file), 44) if font_file.exists() else ImageFont.load_default()

with tempfile.TemporaryDirectory() as tmp:
    pic = Path(tmp) / "poster.png"
    img = Image.new("RGB", (900, 260), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 40), "歲末特賣全面八折", font=font, fill="black")
    d.text((40, 150), "Open daily 2026", font=font, fill="black")
    img.save(pic)

    print("Windows OCR here:", available())
    result = read(pic)
    if result["ok"]:
        print("language:", result["language"])
        for line in result["lines"]:
            print("  ", line)
    else:
        print("not read:", result["reason"])

# Comparing what was read before and after processing a picture:
print(compare(["報名截止12月3巧日"], ["報名截止12月31日"]))
