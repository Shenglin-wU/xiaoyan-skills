"""Demo: the whole flow - screenshot, numbered marks, the model's answer, the target and
the screen point - with a stand-in model, so it runs offline and costs nothing.

Nothing is clicked. To use a real model, replace `fake_model` with your own
ask(prompt, png_bytes) -> str, or with screen_vision.gemini_ask(api_key, model).
"""

import io
import json
import sys

# Chinese output on a Windows console that is not set to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PIL import Image, ImageDraw

from screen_vision import draw_marks, marks_for, observe, screen_point, select_target

# 1. A "screenshot" of a window whose top-left corner is at screen point (200, 100).
shot = Image.new("RGB", (800, 600), "white")
d = ImageDraw.Draw(shot)
for box in ([20, 20, 140, 60], [640, 20, 760, 60], [640, 520, 760, 570]):
    d.rectangle(box, outline="black")
capture = {"origin": (200, 100), "size": (800, 600), "image_size": (800, 600)}

# 2. Controls you already know (from accessibility / a DOM), in SCREEN coordinates.
controls = [
    {"role": "button", "name": "搜尋", "bounds": [220, 120, 340, 160]},
    {"role": "button", "name": "設定", "bounds": [840, 120, 960, 160]},
    {"role": "button", "name": "登出", "bounds": [840, 620, 960, 670]},
]
marks = marks_for(controls, capture)
print("marks (screenshot pixels):", marks)


# 3. The vision model. A real one looks at the numbered picture; this one always says 2.
def fake_model(prompt: str, png: bytes) -> str:
    return json.dumps({"page_type": "settings_page", "clickable_targets": [
        {"mark": 2, "label": "齒輪圖示", "role": "button", "confidence": 0.92}]})


obs = observe(shot, fake_model, marks=marks, goal="打開設定")
print("reason:", obs["reason"], " targets:", obs["clickable_targets"])

# 4. Pick a target and turn it into a screen point. Clicking it is up to you.
target = select_target(obs["clickable_targets"])
print("target:", target["label"], target["bounds"], "-> screen point", screen_point(target, capture))

# The numbered picture the model was shown (PNG bytes; save it to look at it yourself).
buf = io.BytesIO()
shot.save(buf, format="PNG")
marked = draw_marks(buf.getvalue(), marks)
print("marked picture:", len(marked), "bytes of PNG")
