# 影片防手震（video-stabilize）

用 OpenCV 把手持拍攝的晃動影片穩定下來：追蹤特徵點、用 RANSAC 找出鏡頭怎麼動、把路徑平滑化，並在裁切之前先試算一次，確認真的有變穩才動畫面。

## 它能做什麼

1. **算出鏡頭怎麼動。** 在縮小的灰階畫面上，用 Lucas-Kanade 光流從每一格追蹤角點到下一格，用 RANSAC 找出大多數點同意的移動（平移 + 繞畫面中心的小旋轉）。走過鏡頭前的人是少數，會被背景「投票」排除。
2. **分出手抖的部分。** 每格的移動累加成鏡頭的路徑；把路徑平滑後，就是一隻穩定的手會走的路線，差值就是晃動。平移（pan）、往前走這類刻意的運鏡在平滑路徑裡，會保留下來。平滑寬度會依每段影片自動挑選。
3. **把畫面移回去。** 每一格往反方向移動那個差值，並把畫面放大一點點（整支影片同一個倍率，最多 1.12 倍），讓邊緣滑進來的黑邊永遠看不到。
4. **不該做就不做：**
   - 本來就很穩（腳架、穩定器、慢慢的 pan）：完全不動。
   - 方法幫不上忙（畫面裡滿滿都是在動的人、鏡頭大幅甩動）：先在小圖上試算，晃動減少不到四分之一就保留原畫面，不會白白裁掉 12% 的畫面。
   - 影片裡有剪接點（一格之間大幅跳動）：從那裡開始一條新路徑。
5. **說出量到的數字：** 修正前與試算後的晃動量、放大倍率。

## 適合用在哪裡

- 手機手持拍的口說影片、活動紀錄、Vlog。
- 自動剪輯程式的「防手震」功能。
- 只想知道「這支影片晃不晃」：用 `shake_of()` 得到一個數字。

## 安裝

```bash
pip install -r requirements.txt
```

需要 `numpy`、`opencv-python`（追蹤與畫面移動）、`av`（PyAV，讀寫影片）。輸出預設用 libx264（PyAV 的官方 wheel 內建），沒有時改用 mpeg4。

## 快速開始

```python
from video_stabilize import stabilize_file, shake_of

report = stabilize_file("shaky.mp4", "steady.mp4")
print(report["changed"], report["reason"], report["zoom"])
print(shake_of("shaky.mp4"), shake_of("steady.mp4"))
```

執行 `python example.py` 會自己產生一段 4 秒的晃動影片（慢慢 pan + 手抖），穩定後印出前後的晃動量（約減少 90% 以上）。

## API 說明

### `stabilize_file(src, dst, *, cache_dir=None, codec=None, crf=18, keep_audio=True, cancelled=None) -> dict`

把整支影片 `src` 穩定後寫到 `dst`（不能是同一個檔案）。聲音原樣複製，不重新編碼。回傳：

```python
{"ok": True, "changed": True, "written": True, "reason": "", "output": "steady.mp4",
 "pieces": 1, "steadied": 1, "already_steady": 0, "no_gain": 0, "frames": 100,
 "before": 0.01823, "after": 0.00105, "zoom": 1.05}
```

- `changed=False`：本來就很穩（`reason="already_steady"`）或幫不上忙（`reason="no_gain"`），`dst` 是原檔逐位元組的複本。
- `ok=False`：`reason` 為 `"unreadable"`（讀不到影片）、`"odd_size"`（寬或高是奇數）、`"cancelled"`（`cancelled()` 回傳 True，不會留下半成品）。
- `before` / `after`：晃動量（每格移動的變化量的平均，以長邊的比例表示；`after` 是試算值）。
- `cache_dir`：分析結果存放的資料夾（以檔案路徑、大小、修改時間為鍵），同一支影片下次不必重新分析；預設 `None` 不在硬碟上留任何東西。
- `codec`：`"libx264"`（預設，品質由 `crf` 控制）或其他 PyAV 支援的編碼器。

### `shake_of(path, start=0.0, end=None, *, cache_dir=None) -> float | None`

這支影片（或其中一段，單位秒）晃得多厲害。讀不到回傳 `None`。低於 `STEADY_BELOW`（0.00025）視為本來就穩。

例：`shake_of("shaky.mp4")` → `0.0182`

### `measure(path, start=0.0, end=None, *, cancelled=None, cache_dir=None) -> Motion | None`

逐格量出鏡頭的移動。`Motion` 欄位：`times`（每格的秒數）、`dx`、`dy`（原始像素）、`da`（弧度）、`cuts`（剪接點的格索引）、`width`、`height`。

### `correction(motion, fps=30.0) -> Steady`

由 `Motion` 算出每一格的修正量。`Steady` 欄位：`cx`、`cy`、`ca`（每格要套用的位移與旋轉）、`shake`、`zoom`、`steady_already`、`after`、`no_gain`，屬性 `moved`（這段有沒有要動）、`span`（起訖秒數）。

### `for_file(path, ranges, *, cancelled=None, cache_dir=None) -> FileSteady | None`

一支影片中要用到的各段（`ranges` 為 `[(開始秒, 結束秒), ...]`，靠得很近的會合併）的修正，已經過試算篩選。`FileSteady`：

- `matrix(t)`：第 `t` 秒那一格要套用的 2x3 仿射矩陣（原始像素座標），不需要修正時為 `None`。
- `report()`：量到的數字（同上方 `stabilize_file` 的那些欄位）。
- `active`：是否有任何一段要動。
- `zoom`：整支影片的放大倍率。

### `trial(path, steady, start, end, *, cancelled=None) -> float | None`

把修正實際套在小圖上再量一次，回傳剩下的晃動量。`for_file` 內部用它決定要不要保留。

### `warp_yuv(arr, height, matrix) -> ndarray`

把移動套用在一格 yuv420p 畫面上（`arr` 形狀為 `(height*3/2, width)`，直接改寫）：Y 平面照矩陣移動，U、V 平面以一半的距離移動。寬或高為奇數、`matrix` 為 `None` 或沒有 OpenCV 時原樣回傳。

### `steady_frame(frame, matrix) -> av.VideoFrame`

把一個 PyAV 解碼出的畫面轉成 yuv420p 並套用移動，保留原本的時間戳。自己寫剪輯管線時逐格呼叫：`steady_frame(frame, steady.matrix(t))`。

### `merged(ranges) -> list`

把相距不到 2 秒的時間段合併。例：`merged([(0, 2), (3, 4), (20, 21)])` → `[(0.0, 4.0), (20.0, 21.0)]`

### 常數

`STEADY_BELOW`（視為穩定的門檻）、`MAX_ZOOM`（1.12，最多裁切）、`MIN_GAIN`（0.25，試算後至少要少掉的比例）。

## 限制與注意事項

- 只修正平移與繞中心的小旋轉；捲簾快門造成的果凍效應（rolling shutter）、縮放晃動不處理。
- 最多放大 1.12 倍；晃動大到需要更多空間時，超出的部分會保留下來（不會讓黑邊滑進畫面）。
- 影片的旋轉中繼資料（手機直拍的 rotate 標記）不會處理，輸出的畫面方向與解碼出來的一樣。
- 輸出一律是 yuv420p，寬與高必須是偶數。
- 畫面中幾乎沒有紋理（一面白牆）時讀不到移動，就不修正。
- 分析在 640 像素的縮圖上進行，速度約每 12 秒的 720p 影片 3 秒（視電腦而定）；輸出需要重新編碼整支影片。
- 程序內有一個小快取（最多 64 段，以路徑、檔案大小與修改時間為鍵）。

## 執行測試

```bash
python -m pytest skills/video-stabilize     # 從 repo 根目錄
python -m pytest                            # 在 skills/video-stabilize 資料夾內
```

測試會用 `tests/_footage.py` 產生合成影片（有紋理的畫面、每格隨機抖動幾個像素、同時慢慢 pan），答案是已知的：穩定後晃動要少於原本的 35%、pan 要保留、角落不能出現黑邊、聲音要複製過去；也測本來就穩、幫不上忙、讀不到、中途取消的情況。約 7 秒。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。依教科書方法（Lucas-Kanade 光流、RANSAC 估計、路徑平滑）自行撰寫，沒有使用其他專案的程式碼。原本的分析快取放在小言的資料夾，這裡改成可選的 `cache_dir` 參數（預設不快取）；`stabilize_file` / `steady_frame` 是依小言剪輯器逐格套用修正的做法整理出來的獨立版本。

## English summary

`video_stabilize` steadies hand-held footage with OpenCV: corners are tracked frame to frame on a small grey
copy (Lucas-Kanade), the camera move most agree on is found with RANSAC (shift + small turn about the centre),
the accumulated path is smoothed (width chosen per stretch against the crop limit), and each frame is moved by
the difference with one enlargement for the whole file (≤1.12x) so no edge shows. Already-steady footage is
left alone, and a trial on the small copy keeps the picture whole when the gain would be under 25 %.
`stabilize_file(src, dst)` writes a steadied copy (sound copied as is) and returns what was measured;
`shake_of()` gives one number for how much a clip shakes; `for_file()` / `FileSteady.matrix(t)` /
`steady_frame()` / `warp_yuv()` let you plug it into your own pipeline. The original disk cache is now an
optional `cache_dir`. Not handled: rolling-shutter wobble, zoom shake, rotation metadata. MIT licence.
