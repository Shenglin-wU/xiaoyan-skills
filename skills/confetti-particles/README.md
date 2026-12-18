# 彩帶與星光粒子特效（confetti-particles）

在影片的一格畫面（numpy RGB 陣列）上畫出彩帶噴發或星光閃爍，同一時間點永遠畫出同一個樣子。

## 它能做什麼

- `confetti`：兩門「彩帶砲」從畫面左下、右下角往上往內噴，彩帶翻轉、飄落、慢慢淡出，約 2.2 秒。
- `sparkle`：從指定位置向四周散開的四角星光，一閃一閃後淡出，約 0.9 秒。
- 粒子的運動模型移植自瀏覽器套件 canvas-confetti；這裡把每一格的速度總和改成公式直接算出，
  所以任何一格都能從爆發開始的時間直接算，不必一格一格模擬，同一個 `seed` 與時間點永遠畫出同一張圖
  （剪輯重算、預覽跳格都不會變）。
- 大小依畫面高度等比例縮放（原本以瀏覽器約 900 px 高為準）。

## 適合用在哪裡

- 用 Python 剪片或產生短影音時，在慶祝、揭曉、得獎的瞬間疊一層彩帶或星光。
- 任何以 numpy 陣列處理影格的流程（OpenCV、PyAV、moviepy 自訂影格函式等）。

## 安裝

```bash
pip install -r requirements.txt   # numpy、Pillow
```

## 快速開始

```python
import numpy as np
from confetti_particles import draw

frame = np.zeros((720, 1280, 3), np.uint8)           # 一格 RGB 畫面
out = draw(frame, "confetti", 0.5, seed=1)           # 爆發後 0.5 秒的樣子
```

執行範例（會在本資料夾的 `out/` 寫出幾張 PNG）：

```bash
python example.py
```

## API 說明

### `draw(img, kind, elapsed, *, seed=0, origin=(0.5, 0.35))`

- `img`：`(高, 寬, 3)` 的 `uint8` RGB 陣列，不會被修改。
- `kind`：`"confetti"` 或 `"sparkle"`（`KINDS`）。
- `elapsed`：距離爆發開始幾秒。
- `seed`：同一個 seed 畫出同一組粒子；換 seed 就換一組。
- `origin`：星光的中心，畫面寬高的比例（0～1）；彩帶固定從兩個下角噴出，不看這個值。
- 回傳：畫上粒子的新陣列。爆發開始前（`elapsed < 0`）、結束後（`elapsed >= SECONDS[kind]`）
  或沒有任何粒子落在畫面上時，原樣回傳同一個 `img` 物件。

```python
draw(frame, "sparkle", 0.2, origin=(0.25, 0.5)).shape   # (720, 1280, 3)
draw(frame, "confetti", 5.0) is frame                    # True，早已結束
```

### `burst_frames(kind, width, height, *, fps=30.0, background=None, seed=0, origin=(0.5, 0.35))`

一次產生整段爆發的每一格，回傳 RGB 陣列的 list（每格各自獨立的副本）。

- `background`：`None`（黑底）、`(r, g, b)` 顏色，或 `(height, width, 3)` 的陣列。
- 格數為 `ceil(SECONDS[kind] * fps)`。
- 未知的 `kind`、非正數的尺寸或 fps、尺寸不符的背景會拋出 `ValueError`。

```python
frames = burst_frames("confetti", 640, 360, fps=30)   # 66 格
```

### 常數

- `KINDS = ("confetti", "sparkle")`
- `SECONDS = {"confetti": 2.2, "sparkle": 0.9}`：每種爆發持續的秒數。

## 限制與注意事項

- 只畫在 RGB 影格上，不輸出透明圖層；要疊在別的東西上請先準備好背景格。
- 每格以 Pillow 畫多邊形再混色，1080p 一格約數十毫秒，適合短片段，不適合即時遊戲。
- 彩帶噴發的位置固定在兩個下角；要別的位置需自行修改 `_burst`。
- `draw` 遇到 `KINDS` 以外的名稱會照星光的方式畫（持續 1.5 秒），`burst_frames` 則直接拒絕。

## 執行測試

```bash
# 在 repo 根目錄
python -m pytest skills/confetti-particles
# 或在本資料夾內
python -m pytest
```

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。

粒子模型移植自 **canvas-confetti**（Kiril Vatev，https://github.com/catdad/canvas-confetti ，
`src/confetti.js`），以 ISC 授權釋出；原授權聲明保留在 `confetti_particles/particles.py` 檔頭，全文如下：

```
Copyright (c) 2020, Kiril Vatev

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## English summary

Confetti and sparkle bursts drawn onto numpy RGB video frames. The particle model is a
port of canvas-confetti (Kiril Vatev, ISC licence) with the per-tick velocity sum taken
in closed form, so any frame is computed directly from the burst's start time and the
same `seed` + time always gives the same picture. `draw(img, kind, elapsed, seed=,
origin=)` returns the frame with the burst; `burst_frames(kind, width, height, fps=,
background=)` returns every frame of one burst. Requires numpy and Pillow. Run
`python example.py` to write sample PNG frames to `out/`.
