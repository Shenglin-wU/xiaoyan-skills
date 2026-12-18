# Windows 內建文字辨識（windows-ocr）

**中文** | [English](README.en.md)

用 Windows 10/11 內建的 OCR 引擎（Windows.Media.Ocr）讀出圖片裡的文字。透過 PowerShell 呼叫，不用安裝 OCR 套件、不用下載模型，圖片也不會上傳到任何地方。

## 它能做什麼

- `read(path)`：讀出圖片裡每一行文字，並告訴你實際用了哪種辨識語言（預設先用繁體中文 zh-Hant-TW，沒裝就改用使用者設定的語言）。
- 讀之前先把圖片放大 2 倍再辨識，小字比較讀得出來；圖片很大時（放大後超過 4000 萬像素）就照原尺寸讀。
- Windows OCR 讀中文時會在每個字中間插空格（「你 的 帳 號」），這裡會把中文字之間的空格拿掉，英文與數字之間的空格保留（`join_cjk`）。
- `compare(before, after)`：比對兩次讀到的文字有多像，列出不一樣的行，並把每一行跟另一邊最像的那一行配對，適合用來檢查「圖片處理過後字有沒有變」。
- `has_text(lines)`：判斷一張圖的字夠不夠多，可以當作文字圖（海報、傳單、簡報）。
- 讀不到時誠實說原因：不是 Windows、不是圖片、沒有安裝 OCR 語言、逾時、執行失敗。不在 Windows 上時函式不會拋出例外，也不會假裝讀到一張「沒有字」的圖。

## 適合用在哪裡

- 海報、DM、截圖的文字擷取，完全在本機進行。
- 圖片清晰化、壓縮、轉檔之後的文字檢查：處理前後各讀一次，用 `compare` 找出被改壞的字。
- 自動化流程裡判斷一張圖是「文字圖」還是「照片」。

## 安裝

```bash
pip install -r requirements.txt
```

只需要 `Pillow>=10.0`（用來先確認檔案是圖片並取得尺寸）。辨識本身用 Windows 內建的功能，需要：

- Windows 10 或 11，有 PowerShell（Windows 內建）。
- 至少安裝一種 OCR 語言。繁體中文：「設定 → 時間與語言 → 語言」加入「中文（台灣）」，Windows 通常會一起裝好光學字元辨識功能。

把 `windows_ocr/` 資料夾放進你的專案即可匯入。

## 快速開始

```python
from windows_ocr import read, compare

result = read("poster.png")
if result["ok"]:
    print(result["language"])   # 例如 zh-Hant-TW
    print(result["lines"])      # ['歲末特賣全面八折', ...]
else:
    print("讀不到：", result["reason"])

print(compare(["報名截止12月3巧日"], ["報名截止12月31日"])["pairs"])
# [('報名截止12月3巧日', '報名截止12月31日')]
```

也可以執行 `python example.py` 看示範（會畫一張小海報再讀回來）。

## API 說明

### `available() -> bool`

在 Windows 上回傳 `True`。是否真的有安裝 OCR 語言，要實際呼叫 `read` 才知道（原因會是 `no_ocr_language`）。

### `read(path, *, language="zh-Hant-TW", timeout=90.0) -> dict`

讀一張圖。成功時：

```python
{"ok": True, "lines": ["歲末特賣全面八折", "Open daily 2026"], "language": "zh-Hant-TW"}
```

`lines` 是空串列代表引擎有跑、但沒找到字。失敗時：

```python
{"ok": False, "reason": "not_windows", "lines": None}
```

`reason` 可能是：`not_windows`、`not_an_image`、`no_ocr_language`、`timeout`、`ocr_failed`。`language` 參數指定想用的辨識語言（BCP-47，例如 `"en-US"`、`"ja-JP"`）；沒安裝那種語言時會改用使用者設定的語言，實際用的語言寫在回傳的 `language`。

### `read_lines(path, *, language="zh-Hant-TW", timeout=90.0) -> list[str] | None`

同上，只回傳文字行；讀不到時回傳 `None`。

### `join_cjk(line) -> str`

拿掉兩個中文（全形）字元之間的空白。例：`join_cjk("烤 25 分 鐘")` → `"烤 25 分鐘"`。

### `parse_output(data) -> list[str]`

把 PowerShell 腳本輸出的 JSON 整理成文字行（處理 PowerShell 把單一元素串列拆成字串、空結果為 null 等情況）。一般不必直接呼叫。

### `compare(before, after) -> dict`

```python
{"chars_before": 10, "chars_after": 10, "similarity": 0.9,
 "lines_changed": ["報名截止12月3巧日"], "lines_new": ["報名截止12月31日"],
 "pairs": [("報名截止12月3巧日", "報名截止12月31日")]}
```

`similarity` 是 0 到 1 的整體相似度（不計空白）；`lines_changed` 是 before 有、after 找不到的行，`lines_new` 相反；`pairs` 把每一行改變的字配上 after 裡最像的一行。各清單最多 5 筆。

### `has_text(lines, *, min_chars=4) -> bool`

去掉空白後至少 `min_chars` 個字才算有字。`None` 或空串列回傳 `False`。

## 限制與注意事項

- 只能在 Windows 10/11 上辨識；其他系統只會回傳 `not_windows`。
- 這是 Windows 內建的辨識，準確度不及專門的 OCR 服務：模糊、很小、手寫、藝術字、直書文字容易讀錯或漏讀。用繁體中文語言讀英文時，相近的字母有時會被讀成別的符號（例如 `il` 讀成 `Ⅱ`）。
- 只回傳文字行，不回傳每個字的位置與信心值。
- 每次呼叫都會啟動一個 PowerShell，大約需要一到數秒；大量圖片要批次處理時會比較慢。
- 辨識語言要另外在 Windows 安裝；沒有任何 OCR 語言時一律回傳 `no_ocr_language`。
- 與原始碼的差異：
  - 原本只回傳文字行或 `None`；這裡多了 `read()`，會說出讀不到的原因與實際使用的語言，並可指定辨識語言。
  - 原本的 PowerShell 腳本會留下一個 0 位元組的暫存檔；這裡改成辨識完一併刪除，出錯時也會清理。

## 執行測試

在 repo 根目錄或本資料夾內：

```bash
python -m pytest skills/windows-ocr     # 從 repo 根目錄
python -m pytest                        # 在 skills/windows-ocr 資料夾內
```

純邏輯的測試在任何系統都會跑；「畫一張中英文海報再讀回來」的真實辨識測試只在 Windows 上、而且有安裝中文 OCR 語言時才會執行，否則自動略過。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/media/ocr.py`。辨識使用 Windows 內建的 Windows.Media.Ocr API，本 repo 不含也不散布任何辨識模型。
