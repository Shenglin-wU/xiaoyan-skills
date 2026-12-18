# E-invoice QR code parser (einvoice-qr)

[中文](README.md) | **English**

Turns the text decoded from the two QR codes on a Taiwanese e-invoice proof (電子發票證明聯) into invoice data (number, date, amounts, tax IDs, items), and can optionally check it against the winning numbers published by the Ministry of Finance (財政部).

## What it does

- Parses the **left QR code**: the invoice number (2 letters + 8 digits), the date in the ROC calendar (民國), the random code, the amount before tax and the total (hexadecimal), the buyer's and seller's tax IDs (統編), and the item list that follows.
- Item names in all three encodings: Big5 (flag 0), UTF-8 (flag 1) and Base64 (flag 2). It also recovers the case where a decoder such as OpenCV hands back non-UTF-8 bytes "one character per byte".
- Joins on the items that did not fit and continue in the **right QR code** (which starts with `**`). Even when an item, a single Big5 character or a piece of Base64 is split across the two codes, it is joined first and then read.
- When one photo holds two invoices, the position of each QR code is used to pair a right-hand code with the left-hand code beside it, so they are not mismatched.
- An impossible date (for example month 13) or text that is not in invoice format always returns `None`; it never guesses.
- `from_record`: normalises the fields read out of an e-mail (for example an "e-invoice issued" notice) into the same format, again accepting only a real invoice number, date and amount.
- Prize check (optional): reads the Ministry of Finance's uniform-invoice winning-numbers page and, by the rules printed on that page, decides the special prize (特別獎), grand prize (特獎) and first (頭獎) to sixth prizes. Given only the last 3 digits it can only say "may have won".

## Where to use it

- Bookkeeping apps and expense systems: photograph the invoice, decode the QR code text and book it directly.
- Invoice prize-check tools.
- Any workflow that turns e-invoices into a spreadsheet.

## Install

Uses only the Python standard library (Python 3.10 or later). This package does **not** decode the QR codes from a photo; use your own decoder (for example OpenCV's `QRCodeDetector` or pyzbar) to get the text and hand that to it.

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

(The file is empty: there are no dependencies.)

## Quick start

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

(咖啡 = coffee, 蛋糕 = cake; `115年09-10月` = the September-October period of ROC year 115, i.e. 2026.)

Run the example: `python example.py` (the example makes no network calls; its winning numbers are made-up data written into the program).

## API

### `read(codes) -> list[dict]`

- `codes`: every QR code decoded from one photo. Each element can be the text, or `(text, (x, y))` (the centre of the QR code, used to pair up two invoices).
- Returns a list of invoices, each one:
  `{"number": "AB12345678", "date": "2026-10-21", "roc_date": "1151021", "random_code": "1234", "sales_amount": 100, "total": 110, "buyer": "00000000", "seller": "12345678", "items": [{"name": "咖啡", "quantity": 2, "unit_price": 55}, ...], "items_in_code": 1, "items_total": 2, "encoding": "1"}`

### `parse_left(text) -> dict | None`

- Parses only the left QR code, in the same format as above (with only the items in the left code); returns `None` when the text is not an invoice.

### `is_left(text) -> bool`, `is_right(text) -> bool`

- Tells whether a text is a left code (starts in the invoice format) or a right code (starts with `**`).

### `period_label(roc_date) -> str`

- `"1151021"` → `"115年09-10月"` (the prize-draw period the invoice belongs to).

### `items_text(items, limit=120) -> str`

- Turns the items into one line of text: `[{"name": "咖啡", "quantity": 2}, {"name": "蛋糕", "quantity": 1}]` → `"咖啡×2、蛋糕"`; anything over `limit` characters is cut and ends with "…".

### `from_record(record) -> dict | None`

- `record`: `{"number": ..., "date": ..., "total": ..., "seller"?: ..., "items"?: ..., "source"?: ...}`. The date may be Gregorian or ROC (`115/10/05`); the amount may carry "元" (dollars), "NT$" and thousands separators.
- Returns `{"number", "date", "roc_date", "total", "seller", "items", "source"}`; if any of the number, date or amount is wrong it returns `None`.

### Prize check (optional)

- `parse_winning_numbers(html) -> dict`: reads one winning-numbers page and returns `{"period": "115年09-10月", "special": "…", "grand": "…", "first": ["…", ...], "claim": "…止"}` (`claim` is the last day to claim, ending in 止 "until"); returns `{}` when it cannot make sense of the page.
- `fetch_winning_numbers(get=None) -> list[dict]`: fetches the two latest periods (newest first). **This is the only function that goes online**, and it downloads `invoice.etax.nat.gov.tw` with the standard library only when you call it and do not pass your own `get(url) -> str`. When the site cannot be read it returns an empty list.
- `check_prize(number, period) -> dict`:
  - 8 digits: `{"won": True, "prize": "頭獎", "amount": "20 萬元"}` (first prize, NT$200,000) or `{"won": False}`
  - Last 3 digits: when they equal the last 3 digits of a first-prize number, `{"won": None, "maybe": True, "note": "…"}`, otherwise `{"won": False, "note": "…"}`
  - Any other length: `{"won": None, "note": "發票號碼要 8 位數字（或末 3 碼）"}` ("the invoice number must be 8 digits (or its last 3)")
- The module itself is also available as `einvoice_qr.lottery` (`parse`, `fetch`, `check`).

## Limits and caveats

- No image recognition: your own decoder must first turn the QR codes into text.
- The item list is parsed only by the official specification; non-standard content a shop puts in may leave the items unread, but the number, date and amounts are still read.
- The prize rules are written into the code (special prize NT$10 million, grand prize NT$2 million, first to sixth prizes). If the Ministry of Finance changes the scheme or redesigns the page, `parse_winning_numbers` returns an empty result rather than a wrong answer.
- Difference from the original source: the original downloaded the winning-numbers page with `httpx`; here the standard library's `urllib` is used, so the package has no third-party dependency at all.

## Running the tests

From the repo root:

```
python -m pytest skills/einvoice-qr
```

Or inside this folder: `python -m pytest`. The tests make no network calls at all (the download function is replaced in the tests by a stand-in that raises at once).

## Origin and licence

This skill comes from the "小言 AI" (Xiaoyan AI) project and is released under the MIT licence. The original modules are `app/agent/einvoice.py` and `app/agent/invoice_lottery.py`. The invoice QR code format follows the Ministry of Finance's "電子發票證明聯一維及二維條碼規格說明" (specification of the 1D and 2D barcodes on the e-invoice proof).
