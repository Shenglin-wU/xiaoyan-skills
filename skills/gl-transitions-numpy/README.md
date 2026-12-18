# GL 轉場特效 numpy 版（gl-transitions-numpy）

把 gl-transitions 的十種 GLSL 轉場改寫成 numpy + OpenCV，不需要 GPU，直接對兩張 RGB 影格算出中間畫面。

## 它能做什麼

給兩張同樣大小的畫面 `a`、`b` 和進度 `p`（0～1），算出「從 `a` 換到 `b`」第 `p` 刻的畫面。
十種轉場：

| 名稱 | 效果 | 原作者（gl-transitions 原檔） |
|---|---|---|
| `directional_warp` | 斜向推進、邊緣扭曲 | pschroen（directionalwarp.glsl） |
| `zoom_through` | 衝進前一張畫面再淡入下一張 | 0gust1（SimpleZoom.glsl） |
| `cross_zoom` | 橫越畫面的放射狀縮放模糊 | rectalogic，gre 移植（CrossZoom.glsl，源自 glfx.js zoomblur） |
| `rgb_glitch` | 紅綠藍錯位的故障感 | Gunnar Roth，參考 natewave（GlitchMemories.glsl） |
| `swirl` | 漩渦捲入 | Sergey Kosarevsky，gre 移植（Swirl.glsl） |
| `ripple` | 水波紋 | gre（ripple.glsl） |
| `dreamy` | 夢幻波動 | mikolalysenko（Dreamy.glsl） |
| `burn` | 暖色曝光燒過 | gre（burn.glsl） |
| `pixelize` | 馬賽克 | gre，參考 benraziel（pixelize.glsl） |
| `blinds` | 百葉窗 | gre（windowslice.glsl） |

原本 GLSL 是對每個像素的座標 `uv` 計算；這裡一次對整張畫面的 `uv` 網格做同樣的數學，
再用 `cv2.remap` 取樣（邊緣像 GL 貼圖一樣延伸）。

## 適合用在哪裡

- 用 Python 剪片、做投影片影片、產生短影音時，在兩個鏡頭之間加轉場。
- 沒有 GPU、不想裝 OpenGL 的環境（伺服器、CI）。

## 安裝

```bash
pip install -r requirements.txt   # numpy、opencv-python-headless、Pillow（範例存圖用）
```

沒有 OpenCV 也能跑：會改用最近像素取樣，結果較粗但正確。

## 快速開始

```python
import numpy as np
from gl_transitions_numpy import render, transition_frames

a = np.zeros((360, 640, 3), np.uint8); a[..., 0] = 220   # 紅
b = np.zeros((360, 640, 3), np.uint8); b[..., 2] = 220   # 藍
mid = render("swirl", a, b, 0.5)                          # 漩渦轉到一半
frames = transition_frames("burn", a, b, frames=24)       # 24 格，首格是 a，末格是 b
```

執行範例（在本資料夾的 `out/` 寫出一段轉場的每一格，以及每種轉場的中間格）：

```bash
python example.py
```

## API 說明

### `render(kind, a, b, p)`

- `kind`：`KINDS` 之一。
- `a`、`b`：同樣大小的 `(高, 寬, 3)` `uint8` RGB 陣列。
- `p`：進度，超出 0～1 會被夾回 0～1；`p=0` 約等於 `a`，`p=1` 約等於 `b`。
- 回傳：新的 `(高, 寬, 3)` `uint8` 陣列。
- 不認得的 `kind` 直接回傳 `b`（等於硬切）。

```python
render("pixelize", a, b, 0.3).shape   # (360, 640, 3)
```

### `transition_frames(kind, a, b, frames=30)`

回傳 `frames` 張畫面的 list（至少 2 張），第一張進度 0、最後一張進度 1，中間等分。
不認得的 `kind` 或兩張畫面大小不同時拋出 `ValueError`。

### 常數

- `KINDS`：十種轉場的名稱。
- `SOFT = ("dreamy", "burn", "ripple")`：較柔和的幾種，配柔和的音效比「咻」聲適合。

## 限制與注意事項

- 進度 `p` 是線性的；想要緩入緩出，請自己先把時間套上 easing 再傳入。
- 每種轉場的參數（方向、格數、強度）固定為 gl-transitions 的預設值，沒有開放調整。
- `cross_zoom` 為了速度以一半解析度計算再放大（模糊本身會蓋過細節）。
- 1080p 一格約數十到一百多毫秒（依轉場而定），適合離線算影片，不適合即時播放。
- 只處理 RGB 三通道，不處理透明度。

## 執行測試

```bash
# 在 repo 根目錄
python -m pytest skills/gl-transitions-numpy
# 或在本資料夾內
python -m pytest
```

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。

十種轉場移植自 **gl-transitions**（https://github.com/gl-transitions/gl-transitions ），
各轉場的原作者見上表，皆以 MIT 授權釋出；授權聲明保留在 `gl_transitions_numpy/gl_transitions.py` 檔頭，全文如下：

```
MIT License
Copyright (c) 2017-present gl-transitions contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in the
Software without restriction, including without limitation the rights to use,
copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the
Software, and to permit persons to whom the Software is furnished to do so, subject
to the following conditions: The above copyright notice and this permission notice
shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.
```

## English summary

Ten transitions from gl-transitions (MIT; each transition's original author is listed in
the table above and in the module header) ported from GLSL to numpy, sampling the two
pictures with `cv2.remap` (nearest-pixel fallback without OpenCV). `render(kind, a, b, p)`
returns frame `p` (0..1) of the way from RGB picture `a` to `b`;
`transition_frames(kind, a, b, frames)` returns a whole sequence. Kinds:
directional_warp, zoom_through, cross_zoom, rgb_glitch, swirl, ripple, dreamy, burn,
pixelize, blinds. Run `python example.py` to write sample PNG frames to `out/`.
