# 人臉馬賽克（face-blur）

**中文** | [English](README.en.md)

用 Windows 10/11 內建的人臉偵測（Windows.Media.FaceAnalysis.FaceDetector）找出圖片或影片裡的臉，蓋上馬賽克。透過 PowerShell 呼叫，不用下載模型，圖片和影片也不會上傳到任何地方。

## 它能做什麼

- `blur_faces_in_image(src, dst)`：一張圖片的人臉蓋上馬賽克，另存成新檔，原圖不動。很寬的圖片先縮到 960 像素寬再偵測（小臉需要足夠的像素，但太大會很慢），找到的位置再換算回原圖。去背的 PNG 會保留透明度。
- `blur_faces(src, dst)`：一支影片的人臉蓋上馬賽克（輸出 H.264），聲音原樣複製。每 0.2 秒取一格偵測；兩次取樣之間的畫面同時蓋上前後兩次找到的臉，而且框框放大一些，臉在兩次取樣之間移動也蓋得住。
- 所有取樣一次交給偵測器（只啟動一次 PowerShell）。
- 馬賽克範圍比臉框再大 30%，往上多一點蓋住額頭與頭髮；方塊大約是覆蓋寬度的九分之一（至少 6 像素）。
- 誠實回報：影片會回報檢查了幾格、幾格有臉；**從不宣稱「所有臉都蓋住了」**。偵測器無法執行時（不是 Windows、偵測器不能用）會說明原因：圖片不會寫出任何檔案；影片則輸出一份原樣複本，並在結果裡說沒有做成。

## 適合用在哪裡

- 分享活動照片、街景、店面影片前，先把路人的臉蓋掉。
- 剪輯流程裡的「隱私處理」步驟。
- 需要完全在本機處理、不能把照片送到雲端的情況。

## 安裝

```bash
pip install -r requirements.txt
```

需要 `numpy`、`Pillow`；處理影片（`blur_faces`）另外需要 `av`（PyAV）。偵測本身用 Windows 內建的功能：Windows 10 或 11，有 PowerShell（Windows 內建）。部分 Windows N 版需要先安裝「媒體功能套件」。

把 `face_blur/` 資料夾放進你的專案即可匯入。

## 快速開始

```python
from face_blur import blur_faces_in_image, blur_faces

print(blur_faces_in_image("合照.jpg", "合照_馬賽克.jpg"))
# {'ok': True, 'faces': 3, 'boxes': [(412, 180, 96, 96), ...], 'path': '合照_馬賽克.jpg'}

print(blur_faces("街訪.mp4", "街訪_馬賽克.mp4"))
# {'ok': True, 'samples': 150, 'with_faces': 121, 'faces': 2}
```

也可以執行 `python example.py`（示範馬賽克，並在一張沒有臉的圖上跑一次偵測器），或 `python example.py 你的照片.jpg` 處理自己的照片。

## API 說明

### `available() -> bool`

在 Windows 上回傳 `True`。

### `blur_faces_in_image(src, dst, *, grow=0.3) -> dict`

把 `src` 的人臉蓋上馬賽克後存成 `dst`（格式依副檔名；存 JPG 時會去掉透明度）。成功：

```python
{"ok": True, "faces": 2, "boxes": [(x, y, w, h), ...], "path": "out.png"}
```

`faces` 為 0 代表偵測器有跑、但沒找到臉，此時 `dst` 仍會寫出（和原圖相同的畫面）。失敗時不寫任何檔案：

```python
{"ok": False, "reason": "not_windows"}
```

`reason` 可能是：`not_windows`、`no_detector`（偵測器無法執行）、`not_an_image`、`same_file`（`dst` 就是 `src`，拒絕覆寫原圖）。

### `blur_faces(src, dst) -> dict`

處理影片，需要 PyAV。回傳：

```python
{"ok": True, "samples": 50, "with_faces": 31, "faces": 2}
```

`samples` 是檢查了幾格，`with_faces` 是其中幾格有臉，`faces` 是單一格最多看到幾張臉。偵測器無法執行時，`dst` 是 `src` 的原樣複本，回傳 `{"ok": False, "reason": "no_detector" 或 "not_windows", "samples": n}`。

### `detect(pictures, *, timeout=900.0) -> list[list[tuple]] | None`

把一串 PIL 圖片交給 Windows 偵測器，回傳每張圖的臉框 `(x, y, w, h)` 串列；無法執行時回傳 `None`。

### `pixelate(img, box, *, grow=0.3)`

在 RGB uint8 numpy 陣列 `img` 上，把 `box`（x, y, w, h）放大 `grow` 後的範圍蓋上馬賽克，**直接改寫 `img`**。太小（不到 4 像素）的範圍不處理。

### `grown_box(box, shape, *, grow=0.3) -> tuple | None`

馬賽克實際蓋住的範圍 `(x0, y0, x1, y1)`，已裁到圖片 `shape`（高, 寬）以內；範圍太小時回傳 `None`。

### `scale_boxes(boxes, factor) -> list`

把在縮小圖上找到的臉框換算回原圖像素。

### `parse_frames(data, count) -> list | None`

讀 PowerShell 腳本輸出的 JSON（處理 PowerShell 把單一元素串列拆開的情況）；圖片張數對不起來時回傳 `None`，不會當成「沒有臉」。一般不必直接呼叫。

### 常數

- `SAMPLE_EVERY = 0.2`：影片每幾秒取一格偵測。
- `DETECT_WIDTH = 960`：偵測前把畫面縮到這個寬度。

## 限制與注意事項

- 只能在 Windows 10/11 上偵測；其他系統只會回傳原因，不會打馬賽克。
- 偵測器看不到的臉不會被蓋住：側臉、很遠很小的臉、被遮住一半的臉、戴口罩或特殊角度都可能漏掉。**用在隱私要求高的地方，請一定要人工再看一遍**。
- 只偵測臉，不處理車牌、門牌、螢幕上的文字等其他個資。
- 影片每 0.2 秒才偵測一次，非常快速移動的臉在取樣之間可能短暫露出。
- 影片會重新編碼成 H.264（CRF 21），畫質會有輕微損失；沒有臉的格子不重畫，但仍會重新編碼。
- 偵測時圖片會先轉成灰階暫存在系統暫存資料夾，處理完即刪除。
- 與原始碼的差異：
  - 原本只有處理影片的 `blur_faces`；這裡新增處理單張圖片的 `blur_faces_in_image`，並把讀取偵測結果（`parse_frames`）、範圍計算（`grown_box`）、座標換算（`scale_boxes`）拆成可以單獨測試的函式。
  - 原本偵測器無法執行時一律回報 `no_detector`；這裡在不是 Windows 時回報 `not_windows`。

## 執行測試

在 repo 根目錄或本資料夾內：

```bash
python -m pytest skills/face-blur     # 從 repo 根目錄
python -m pytest                      # 在 skills/face-blur 資料夾內
```

馬賽克繪製、臉框處理、圖片與影片的流程（偵測器用假的代替）在任何系統都會跑；影片測試需要 PyAV，沒裝會略過。真正呼叫 Windows 偵測器的測試只在 Windows 上執行，並只確認「沒有臉的圖片找不到臉」；測試裡沒有放任何真人照片。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/media/face_blur.py`。偵測使用 Windows 內建的 Windows.Media.FaceAnalysis API，本 repo 不含也不散布任何偵測模型。
