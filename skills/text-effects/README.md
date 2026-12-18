# 字體特效（text-effects）

把文字本身畫成綜藝字、霓虹、漸層、立體、貼紙、柔光、白字黑邊等效果，不靠字後面的底色塊，壓在任何畫面上都看得清楚。

## 它能做什麼

- 七種字效（`LOOKS`），全部由同一組字形輪廓疊出來：位移做出立體深度、模糊做出光暈、垂直漸層做出填色：

| 名稱 | 中文 | 樣子 |
|---|---|---|
| `variety` | 綜藝字 | 粗白外框＋深色立體陰影＋內描邊 |
| `neon` | 霓虹發光字 | 主色光暈兩層＋亮色細邊 |
| `gradient` | 漸層字 | 上亮下深的漸層填色＋深色邊＋柔和投影 |
| `extrude` | 立體字 | 往右下堆疊的實心側面 |
| `sticker` | 貼紙字 | 粗白邊＋投影，白字會自動換成鮮豔主色 |
| `glow` | 柔光字 | 柔和的深色光暈，平淡畫面也讀得到 |
| `outline` | 白字黑邊 | 最常見的字幕樣式（深色字則改白邊） |

- 「閃光」（gleam）：任何字效都能加一道斜向的光掃過字面，`shine` 從 0 到 `SHINE_STEPS-1` 逐步由左往右。
- `render_text`：給文字、字型、大小、字效，回傳透明背景的 RGBA 圖；會自動在 Windows / macOS / Linux 找一個能顯示中文的字型。
- `choose`：依影片內容（類型、節奏、氣氛、畫面亮度）挑標題與字幕各用哪種字效。
- `compose`：底層函式，讓你用自己的排版（逐字上色、打字機效果、逐字跳動）套用字效。

## 適合用在哪裡

- 短影音字幕、片頭大標題、封面標題。
- 任何需要「字直接壓在照片上還要清楚」的圖片產生程式（海報、縮圖、迷因圖）。

## 安裝

```bash
pip install -r requirements.txt   # numpy、Pillow
```

中文字需要電腦上有中文字型：Windows 內建「微軟正黑體」（msjh.ttc / msjhbd.ttc）；
macOS 內建蘋方（PingFang）；Linux 請安裝 Noto Sans CJK（例如 `apt install fonts-noto-cjk`）。
也可以用環境變數 `TEXT_EFFECTS_FONT` 指定字型檔，或直接把路徑傳給 `render_text`。

## 快速開始

```python
from text_effects import render_text

img = render_text("今晚夜市真的超好吃", size=96, look="variety", tone="#ff4fa0")
img.save("title.png")                         # 透明背景的 PNG

photo.alpha_composite(img, (40, 600))         # 疊到一張 RGBA 照片上
```

執行範例（在本資料夾的 `out/` 寫出每種字效、疊在花俏背景上的樣子、以及閃光掃過的幾個步驟）：

```bash
python example.py
```

## API 說明

### `render_text(text, font_path=None, size=96, look="variety", *, fill=(255,255,255), tone=(255,79,160), shine=-1, align="center", line_gap=None, font_index=0, trim=True)`

- `text`：一行或多行文字（行與行之間用 `"\n"`）。
- `font_path`：字型檔路徑（.ttf / .otf / .ttc）；`None` 時用 `find_cjk_font(bold=True)` 找，
  再找不到就用 Pillow 內建字型（只有英數字）。
- `size`：字的大小（像素），至少 4。
- `look`：`LOOKS` 之一，其他名稱拋出 `ValueError`。
- `fill`：字的顏色；`tone`：主色，外框、立體深度、光暈都由它調出來。兩者可用 `"#rrggbb"`、
  `"#rrggbbaa"`、`(r, g, b)` 或 `(r, g, b, a)`。
- `shine`：閃光位置，`0`～`SHINE_STEPS-1`，`-1` 表示不加。
- `align`：多行時 `"left"`、`"center"`、`"right"`。
- `line_gap`：行距（像素），預設字高的四分之一。
- `font_index`：.ttc 字型集裡的第幾個字型。
- `trim`：`True` 時裁掉四周空白（留 2 px）；`False` 時保留給外框、深度、光暈的完整邊界。
- 回傳：`PIL.Image`，模式 `RGBA`。

```python
img = render_text("限時特價", look="neon", tone=(0, 200, 255), size=80)
img.size    # 例如 (419, 181)，依字型而定
```

### `find_cjk_font(bold=False)`

回傳一個能顯示中文的字型檔路徑字串，找不到時回傳 `None`。
順序：環境變數 `TEXT_EFFECTS_FONT` → Windows 的 msjh / msyh / 細明體 / 新宋體 →
macOS 的 PingFang / 黑體 / Hiragino → Linux 的 Noto Sans CJK / 文泉驛。`bold=True` 時優先粗體。

```python
find_cjk_font()          # 'C:\\Windows\\Fonts\\msjh.ttc'
find_cjk_font(bold=True) # 'C:\\Windows\\Fonts\\msjhbd.ttc'
```

### `compose(paint, size, look, fill, hot, tone, px, shine=-1)`

底層函式。`paint(draw, colour, stroke_width, stroke_colour, dx, dy)` 由你提供，負責把文字畫到
`draw`（`PIL.ImageDraw`）上的位置：`colour` 為 `None` 時用字本身的顏色（`fill`，或你要強調的字用 `hot`），
給了顏色時就把整段文字的「剪影」畫成該顏色並加上 `stroke_width` 的描邊，`dx`、`dy` 為位移。
`size` 是畫布 `(寬, 高)`，`px` 是字的大小（用來決定外框粗細、深度、光暈大小）。
回傳 `size` 大小的 RGBA 圖。這讓你保有自己的排版（逐字顏色、打字機逐字出現、逐字跳動）。

### `choose(kind, energy, mood, luma, key_seed)`

依影片內容挑 `(標題字效, 字幕字效)`：

- `kind`：影片類型，例如 `"montage"`、`"talking_head"`、`"narrated"`、`"scenic"`、`"screen"`。
- `energy`：`"high"`、`"low"`、`"calm"` 等。
- `mood`：`"cheerful"`、`"calm"`、`"tech"`、`"warm"` 等。
- `luma`：字幕區平均亮度 0～255；低於 60 視為暗畫面，偏向霓虹或光暈。
- `key_seed`：整數，同一支影片用同一個值，結果固定；換值就在合適的幾種之間換。

```python
choose("montage", "high", "cheerful", 120, 3)   # ('sticker', 'extrude')
```

### `vivid(tone)`、`pop_colour(tone)`、`body_fill(look, fill, tone)`

- `vivid`：把主色調成鮮豔、適合當立體深度與外框的顏色（黃色、橄欖色會改成橘紅，避免看起來髒）。
- `pop_colour`：要強調的字用的顏色，與主色區隔（主色是黃色時給暖紅，否則給黃色）。
- `body_fill`：貼紙字是白色時改成鮮豔主色（白字配白邊會看不見），其他字效照原色。

### 常數

- `LOOKS`：七種字效名稱。
- `ZH`：每種字效的中文說明。
- `SHINE_STEPS = 12`：閃光掃過分幾步。

## 限制與注意事項

- 不處理 emoji：一般中文字型沒有 emoji，會畫成方框；原專案另有以 Windows「Segoe UI Emoji」畫 emoji 的模組，
  因只限 Windows 而沒有一起移植。
- 沒有自動換行，請自己用 `"\n"` 斷行。
- 找不到中文字型時改用 Pillow 內建字型，中文會變成方框；請安裝字型或傳入 `font_path`。
- `glow` 的光暈是深色，放在透明背景上看起來像陰影，疊到照片上才看得出效果。
- 每次呼叫會畫多層剪影並做高斯模糊，大字（200 px 以上）的長句一張約 0.1～0.5 秒。

## 執行測試

```bash
# 在 repo 根目錄
python -m pytest skills/text-effects
# 或在本資料夾內
python -m pytest
```

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。字效程式為原創，沒有移植第三方程式碼。
`choose` 的比重參考小言 AI 對 100 支高流量短影音字幕樣式的觀察（白字黑邊最多，其次是彩色描邊與綜藝字）。
範例使用的字型由你的作業系統提供，不隨本技能散布，授權依各字型而定。

## English summary

Letter effects drawn on the glyphs themselves, no box behind the words: variety-show
(double outline + 3D drop), neon, gradient, extrude, sticker, glow and outline, plus a
gleam that sweeps across the letters. Every look is built from stacked silhouettes of
the text (offsets for depth, blur for glow, a vertical gradient for the fill).
`render_text(text, font_path=None, size=96, look="variety", ...)` returns a transparent
RGBA PIL image and finds a CJK font on Windows (Microsoft JhengHei), macOS (PingFang) or
Linux (Noto Sans CJK), or uses the `TEXT_EFFECTS_FONT` environment variable.
`compose(paint, ...)` is the lower-level API for your own layout; `choose(...)` picks a
title and subtitle look from what a video shows. Requires numpy and Pillow. Emoji are not
drawn. Run `python example.py` to write sample PNGs to `out/`.
