# 印刷用圖片清晰化（image-enhance）

**中文** | [English](README.en.md)

把模糊、太小的海報、DM、照片、插畫處理到可以印刷：真的補出像素（不是只改 DPI 標記），存成 300 DPI，並可直接指定要印幾公分。**不用生成式 AI**，文字不會被改寫。

## 它能做什麼

- 四種處理方式：
  - `poster`（海報、DM、簡報等有字的圖）：只把變軟的邊緣重新拉陡，結果永遠落在周圍最暗與最亮的像素之間，不會產生白邊，也不會畫出新的筆畫——字還是原來的字。生成式 AI 放大器會「猜」筆畫，曾經把「全台」放大成「金台」、「2026」變成「2020」，所以文字圖一律不交給 AI。
  - `photo`（照片）：每次放大兩倍、逐步放大到目標尺寸（不會出現鋸齒），再依尺寸銳化；去背的 PNG 會保留透明度，並把透明處底下殘留的彩色雜訊清掉（否則放大後會在頭髮邊緣滲出彩色毛邊）。
  - `illustration`（插畫）：分塊做非局部平均（non-local means）去雜訊，量測過顏色只變約 0.5%、線條相似度約 0.97——斑點消失，形狀不變。
  - `auto`：交給一個「讀字函式」判斷：讀得到 4 個字以上當海報，否則當照片。
- 去模糊的強度依圖片本來有多糊自動調整（`blur_score`）：已經很清楚的低解析度圖（例如 AI 產生的海報）硬銳化只會讓字周圍出現波紋，所以幾乎不加。
- 尺寸可以用倍率、長邊像素，或「要印的長邊幾公分」指定；只放大不縮小。
- 存檔：文字、線稿、去背圖存 PNG（JPG 會在筆畫周圍起波紋、也存不了透明），一般照片存高品質 JPG；都標記 300 DPI。
- **原圖不動**：成品另存新檔，同名檔案已存在時自動改用 `_1`、`_2`…，絕不覆寫。
- 印刷尺寸檢查（`print_check`）：這張圖印這麼大夠不夠清楚？依觀看距離算需要的 DPI（手拿的 A3 以內要 300 DPI；大型帆布從大約三倍尺寸的距離看，需要的 DPI 低很多）。
- 轉向量（`vectorize`，需要 vtracer）：把色塊分明的插畫描成可以無限放大的 SVG，並補上 `viewBox`，Illustrator、Canva 與印刷軟體才能縮放。

## 適合用在哪裡

- 客戶給的海報、DM 太小太糊，要送印前先補到 300 DPI。
- 網路下載或手機拍的照片要印成 A4、A3 或大圖輸出。
- AI 生成的插畫有斑點、要整理乾淨再印。
- 店家 Logo 轉成向量檔。

## 安裝

```bash
pip install -r requirements.txt
```

需要 `numpy`、`Pillow`、`opencv-python`；`vectorize` 另外需要 `vtracer`（沒裝時只有轉向量不能用，會說明原因）。把 `image_enhance/` 資料夾放進你的專案即可匯入。

## 快速開始

```python
from image_enhance import enhance_file, print_check

print(print_check((600, 250), 20.0))     # 印 20 公分寬夠不夠？
# {'actual_dpi': 76, 'needed_dpi': 300, 'enough': False, 'scale_needed': 3.94, ...}

r = enhance_file("海報.jpg", kind="poster", print_cm=20)
print(r["path"], r["new_width"], r["new_height"], r["print_cm"], r["dpi"])
# 海報_clear_2362x984.png 2362 984 (20.0, 8.3) 300
```

`kind="auto"` 需要一個讀字函式，例如本 repo 的 [windows-ocr](../windows-ocr) 技能：

```python
from windows_ocr import read_lines
r = enhance_file("不知道是什麼.jpg", kind="auto", print_cm=30, read_text=read_lines)
print(r["kind"], r["chosen_by"])         # poster text_found
```

也可以執行 `python example.py`（畫一張模糊的小海報，放大到可印 20 公分），或 `python example.py 你的圖.jpg`（成品存在原圖旁邊）。

## API 說明

### `enhance_file(src, dst=None, *, kind="auto", scale=None, long_edge=None, print_cm=None, strength=0.6, denoise=3, dpi=300, read_text=None) -> dict`

處理一張圖並另存新檔。大小三選一：`scale`（倍率）、`long_edge`（長邊像素）、`print_cm`（要印的長邊公分數，依 `dpi` 換算）。沒給 `dst` 時存在原圖旁邊，檔名為 `<原檔名>_clear_<寬>x<高>.png/.jpg`（插畫為 `_tidy_`）。回傳：

```python
{"width": 600, "height": 250, "new_width": 2362, "new_height": 984, "transparent": False,
 "kind": "poster", "scale": 3.937, "sharpness_before": 0.69, "deblur": 0.7,
 "sharpness_after": 0.95, "path": "...", "dpi": 300, "print_cm": (20.0, 8.3)}
```

照片去背時多一個 `edge_cleaned: True`；插畫回傳 `colour_change_pct`（顏色平均變化百分比）、`edge_correlation`（線條相似度）、`denoise`；`auto` 時多一個 `chosen_by`（`text_found`、`no_text`、`text_not_readable`、`no_text_reader`）。

錯誤（找不到檔案、不是圖片、類型不對、`strength` 不在 0～1、成品會蓋掉原圖、放大後超過 2 億像素）會拋出 `EnhanceError`，訊息是繁體中文、說明該怎麼做。

### `enhance(path, *, kind="poster", scale=1.0, strength=0.6, denoise=3, read_text=None) -> (PIL.Image, dict)`

只處理不存檔，回傳成品圖片與說明。`strength` 是清晰度（建議 0.6；超過 0.8 文字邊緣會出現白邊），`denoise` 是插畫去雜訊強度（1～12）。

### `choose_kind(path, read_text=None) -> (kind, why)`

`auto` 的判斷：`read_text(path)` 回傳文字行（或讀不到時回傳 `None`）。讀到 4 個字以上 → `("poster", "text_found")`；沒有讀字函式時一律當照片，並在原因裡說明，不會亂猜。

### `save(img, target, *, kind, dpi=300) -> Path`

存檔並標記 DPI。只有 RGB 圖存成 `.jpg/.jpeg` 時才存 JPG（品質 97、不做色度抽樣），其他一律存 PNG（副檔名會改成 `.png`）。

### `target_scale(size, *, scale=None, long_edge=None, print_cm=None, dpi=300) -> float`

換算放大倍率，最小為 1。例：`target_scale((1000, 500), print_cm=42)` → `4.961`（A3 長邊 42 公分，300 DPI 為 4961 像素）。

### `print_check(size, width_cm, height_cm=None, distance_m=None) -> dict`

```python
{"width_cm": 21.0, "height_cm": 29.7, "actual_dpi": 300, "needed_dpi": 300, "enough": True,
 "distance_m": 0.89, "pixels_needed": (2480, 3508), "scale_needed": 1.0}
```

沒給高度時依圖片比例計算；沒給觀看距離時，長邊 50 公分以內視為手拿（300 DPI），更大的作品以長邊三倍距離估算。

### 其他函式

- `printable_cm(size, dpi=300)`：這個像素數在指定 DPI 下可以印幾公分。
- `dpi_for_distance(distance_m)`：從這個距離看需要多少 DPI（人眼約可分辨 1 角分，取兩倍餘裕）。
- `vectorize(path, out, *, colors=8, speckle=4, corner=90, segment=6.0)`：描成 SVG，回傳路徑數、檔案大小，以及 `photo_like`（看起來像照片時為 `True`：照片描成向量會變成一圈圈色塊，先提醒）。
- `add_viewbox(path, w, h)`、`photo_likeness(img)`、`blur_score(img)`、`deblur_dose(score)`、`crisp(arr, strength)`、`clean_edge(rgb, alpha)`、`enlarge(img, w, h)`、`change_report(before, after)`、`load(path)`：上面各步驟的組成，可以單獨使用。

### 常數

- `DPI = 300`、`KINDS = ("poster", "photo", "illustration")`、`AUTO = "auto"`、`IMAGE_SUFFIXES`（支援的副檔名）。

## 限制與注意事項

- 這不是 AI 超解析：補出來的像素是平滑放大加上邊緣處理，**不會憑空長出原圖沒有的細節**。太糊、太小的原圖放大後仍然看得出糊，只是不再有鋸齒和明顯的軟邊。
- 有字的圖不保證完全不變：處理只讓邊緣變陡、不重畫筆畫，但原圖已經糊到看不清的字，處理後也一樣看不清。需要確認時，可在處理前後各用 OCR 讀一次再比對（例如 windows-ocr 技能的 `compare`）。
- `auto` 必須另外給讀字函式；本技能本身不做文字辨識。
- 不做 AI 修臉、AI 放大（例如 GFPGAN、Real-ESRGAN），也不做色彩管理、CMYK 轉換或出血設定；送印前請依印刷廠的規格另外處理。
- 轉向量只適合色塊分明的插畫與 Logo；照片描成向量會變成一圈圈色塊。
- 很大的圖處理時記憶體用量高（插畫去雜訊已分塊處理）；放大後超過 2 億像素會被拒絕。
- 與原始碼的差異：
  - 原本 `auto` 的判斷寫在呼叫端並綁定 Windows OCR；這裡改成 `choose_kind` 與 `read_text` 參數，可以接任何讀字方式。
  - 新增 `enhance_file`，把「算尺寸、處理、另存新檔、不覆寫」包成一步；原本這部分在呼叫端。
  - `vtracer` 改成選用：沒安裝時只有 `vectorize` 不能用，並說明原因。
  - 原本處理完會用 OCR 比對前後文字並寫進回覆；這裡沒有帶過來（見上一點，可自行搭配）。

## 執行測試

在 repo 根目錄或本資料夾內：

```bash
python -m pytest skills/image-enhance     # 從 repo 根目錄
python -m pytest                          # 在 skills/image-enhance 資料夾內
```

測試用程式畫出的海報、照片、去背圖與插畫，確認：輸出真的是 300 DPI、像素尺寸符合要印的公分數、原圖一個位元組都沒變、去背邊緣的雜訊被清掉、插畫顏色幾乎不變、檔案不會被覆寫。轉向量的測試需要 vtracer，沒裝會略過。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/media/image_enhance.py`。執行時依賴的 numpy、Pillow、opencv-python、vtracer 各依其授權，由使用者自行安裝。
