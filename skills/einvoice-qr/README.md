# 電子發票 QR Code 解析（einvoice-qr）

把台灣電子發票證明聯上兩個 QR Code 解碼出來的文字，轉成發票資料（號碼、日期、金額、統編、品項），並可選擇用財政部公布的中獎號碼對獎。

## 它能做什麼

- 解析**左邊 QR Code**：發票號碼（2 碼英文 + 8 碼數字）、民國日期、隨機碼、未稅金額與總金額（16 進位）、買方與賣方統編，以及後面的品項清單。
- 品項名稱支援三種編碼：Big5（旗標 0）、UTF-8（旗標 1）、Base64（旗標 2），也能還原 OpenCV 這類解碼器把非 UTF-8 位元組「一個位元組一個字元」交回來的情形。
- 接上**右邊 QR Code**（以 `**` 開頭）裡放不下的品項；就算一個品項、一個 Big5 字或一段 Base64 被切在兩個 QR Code 中間，也會先接起來再讀。
- 一張照片裡有兩張發票時，用 QR Code 的位置把右邊的碼配給它左邊那張，不會配錯。
- 日期不合理（例如 13 月）或不是發票格式的文字一律回傳 `None`，不會猜。
- `from_record`：把從電子郵件（例如電子發票開立通知）讀出來的欄位整理成同樣格式，同樣只接受真的發票號碼、日期和金額。
- 對獎（選用）：讀財政部統一發票中獎號碼頁面，依印在頁面上的規則判斷特別獎、特獎、頭獎到六獎；只給末 3 碼時只能說「可能中獎」。

## 適合用在哪裡

- 記帳 App、報帳系統：拍發票、解出 QR Code 文字後直接入帳。
- 發票對獎小工具。
- 任何需要把電子發票轉成試算表的流程。

## 安裝

只用 Python 標準函式庫（Python 3.10 以上）。本套件**不**負責從照片解出 QR Code；請用你自己的解碼器（例如 OpenCV 的 `QRCodeDetector`、pyzbar）取得文字後再交給它。

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

## 快速開始

```python
from einvoice_qr import read, items_text, period_label

left = ("AB12345678" "1151021" "1234" "00000064" "0000006E" "00000000"
        "12345678" + "X" * 24 + ":**********:1:2:1:咖啡:2:55")
right = "**蛋糕:1:55"

inv = read([left, right])[0]
print(inv["number"], inv["date"], inv["total"])   # AB12345678 2026-10-21 110
print(items_text(inv["items"]))                   # 咖啡×2、蛋糕
print(period_label(inv["roc_date"]))              # 115年09-10月
```

執行範例：`python example.py`（範例不連網，中獎號碼是寫在程式裡的假資料）。

## API 說明

### `read(codes) -> list[dict]`

- `codes`：一張照片解出的所有 QR Code。每個元素可以是文字，或 `(文字, (x, y))`（QR Code 中心座標，用來配對兩張發票）。
- 回傳發票清單，每張是：
  `{"number": "AB12345678", "date": "2026-10-21", "roc_date": "1151021", "random_code": "1234", "sales_amount": 100, "total": 110, "buyer": "00000000", "seller": "12345678", "items": [{"name": "咖啡", "quantity": 2, "unit_price": 55}, ...], "items_in_code": 1, "items_total": 2, "encoding": "1"}`

### `parse_left(text) -> dict | None`

- 只解析左邊那一個 QR Code，格式同上（只含左邊碼裡的品項）；不是發票時回傳 `None`。

### `is_left(text) -> bool`、`is_right(text) -> bool`

- 判斷一段文字是左邊碼（發票開頭格式）還是右邊碼（以 `**` 開頭）。

### `period_label(roc_date) -> str`

- `"1151021"` → `"115年09-10月"`（該發票屬於哪一期對獎）。

### `items_text(items, limit=120) -> str`

- 品項變成一行文字：`[{"name": "咖啡", "quantity": 2}, {"name": "蛋糕", "quantity": 1}]` → `"咖啡×2、蛋糕"`；超過 `limit` 字會截斷並加「…」。

### `from_record(record) -> dict | None`

- `record`：`{"number": ..., "date": ..., "total": ..., "seller"?: ..., "items"?: ..., "source"?: ...}`。日期可寫西元或民國（`115/10/05`），金額可帶「元」「NT$」與千分位。
- 回傳 `{"number", "date", "roc_date", "total", "seller", "items", "source"}`；號碼、日期或金額任何一個不對就回傳 `None`。

### 對獎（選用）

- `parse_winning_numbers(html) -> dict`：讀一頁中獎號碼頁面，回傳 `{"period": "115年09-10月", "special": "…", "grand": "…", "first": ["…", ...], "claim": "…止"}`；讀不懂回傳 `{}`。
- `fetch_winning_numbers(get=None) -> list[dict]`：抓最新兩期（新的在前）。**只有這個函式會連網**，而且只在你呼叫它、且沒有傳入自己的 `get(url) -> str` 時才用標準函式庫下載 `invoice.etax.nat.gov.tw`。網站讀不到時回傳空清單。
- `check_prize(number, period) -> dict`：
  - 8 碼：`{"won": True, "prize": "頭獎", "amount": "20 萬元"}` 或 `{"won": False}`
  - 末 3 碼：與頭獎末 3 碼相同時 `{"won": None, "maybe": True, "note": "…"}`，否則 `{"won": False, "note": "…"}`
  - 其他長度：`{"won": None, "note": "發票號碼要 8 位數字（或末 3 碼）"}`
- 模組本體也以 `einvoice_qr.lottery` 提供（`parse`、`fetch`、`check`）。

## 限制與注意事項

- 不做影像辨識：QR Code 要先由你自己的解碼器解出文字。
- 品項清單只依官方規格解析；店家自行塞入的非標準內容可能讀不到品項，但號碼、日期、金額仍會讀出。
- 對獎規則寫死在程式裡（特別獎 1,000 萬、特獎 200 萬、頭獎到六獎）；若財政部改制或改版網頁，`parse_winning_numbers` 會回傳空結果，不會亂給答案。
- 與原始碼的差異：原本用 `httpx` 下載中獎號碼頁面，這裡改用標準函式庫 `urllib`，讓套件沒有任何第三方相依。

## 執行測試

在 repo 根目錄：

```
python -m pytest skills/einvoice-qr
```

或在本資料夾內：`python -m pytest`。測試完全不連網（下載函式在測試中被換成會直接報錯的替身）。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/agent/einvoice.py` 與 `app/agent/invoice_lottery.py`。發票 QR Code 格式依財政部「電子發票證明聯一維及二維條碼規格說明」。

## English summary

`einvoice-qr` parses the two QR codes printed on a Taiwan e-invoice proof
(電子發票證明聯): invoice number, ROC date, random code, pre-tax and total amounts,
buyer/seller tax IDs and the item list (Big5, UTF-8 or Base64), joining items that
continue in the right-hand code and pairing codes by position when two receipts share a
photo. `from_record` normalises invoice fields read from e-mail. An optional prize check
parses the Ministry of Finance winning-numbers page and applies the published prize rules;
`fetch_winning_numbers()` is the only function that goes online, and only when called
without your own `get`. Standard library only; QR image decoding is not included.
