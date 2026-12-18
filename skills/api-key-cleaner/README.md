# API 金鑰清理與錯誤說明（api-key-cleaner）

把使用者貼上的 AI API 金鑰（Gemini、OpenAI、Claude、OpenRouter）整理乾淨；貼錯東西時說出「你貼的是什麼」和正確做法，服務商拒絕時把錯誤翻成一句白話。

## 它能做什麼

- **清理**：去掉全形字、看不見的字元（零寬空白、軟連字號、方向標記、BOM）、引號、括號和換行；金鑰夾在一句話裡（「我的金鑰：AIza…」）也能只取出金鑰本身。
- **認出貼錯的東西**：Google 的專案名稱（gen-lang-client-…）、專案編號、畫面上被遮住的尾碼（…Ab3d）、網址、OAuth 登入憑證（ya29.…）、金鑰的名稱路徑（projects/…/keys/…）、程式範例裡的變數名稱、別家服務的金鑰，並附上「正確做法」。
- **形狀提示**：看起來不像該服務的金鑰時，說明正確的開頭和長度（例如舊式 Gemini 金鑰是 AIza 開頭共 39 字元）。形狀不對的內容仍會保留，因為金鑰格式可能改變。
- **從剪貼簿找金鑰**：在一大段文字裡找出唯一一把金鑰，並判斷是哪一家的。
- **解釋拒絕原因**：把服務商回傳的 API_KEY_INVALID、ACCESS_TOKEN_TYPE_UNSUPPORTED、過期、服務未啟用、地區不支援、使用限制等錯誤，變成使用者看得懂的一句繁體中文。

## 適合用在哪裡

- 讓一般使用者自己貼 API 金鑰的桌面程式、網頁設定頁、聊天機器人。
- 「測試連線」按鈕失敗時，給使用者真正有用的下一步，而不是只顯示「HTTP 400」。

## 安裝

只用 Python 標準函式庫（Python 3.10 以上），不需要安裝任何套件。

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

## 快速開始

```python
from api_key_cleaner import clean, explain, find_key

key, hint = clean("gemini", "我的金鑰：「AIza" + "B" * 35 + "」\n")
print(key, hint or "OK")      # AIzaBBBB…（39 字元）  OK

key, hint = clean("gemini", "gen-lang-client-0612345678")
print(hint)                   # 你貼的是 Google 的「專案名稱」，不是金鑰。…正確做法：…

print(explain("gemini", 400, '{"reason": "API_KEY_INVALID"}'))
# Google 說這把金鑰無效。最常見的原因：① 剛建立的金鑰要等 1～2 分鐘才會生效…
```

執行範例：`python example.py`（範例裡的金鑰都是假的）。

## API 說明

### `clean(provider, raw) -> tuple[str, str]`

- `provider`：`"gemini"`、`"openai"`、`"claude"`、`"openrouter"`。
- `raw`：使用者貼上的原始文字。
- 回傳 `(要存的金鑰, 提示)`。提示為 `""` 表示形狀沒問題；否則是一句說明（貼錯東西時會附上前 8 個字讓使用者對照，因為那不是金鑰，不會洩漏祕密）。
- 例：`clean("gemini", "ＡＩｚａ" + "B"*35)` → `("AIza" + "B"*35, "")`

### `find_key(text, provider="") -> tuple[str, str]`

- 在任意文字裡找唯一一把金鑰，先找指定的服務，再找其他家。
- 回傳 `(服務商, 金鑰)`；找不到或找到兩把以上不同的金鑰時回傳 `("", "")`。
- 例：`find_key("sk-proj-" + "a"*40, "gemini")` → `("openai", "sk-proj-aaaa…")`

### `what_was_pasted(provider, text) -> str`

- 貼上的內容明顯是「別的東西」時，回傳一句說明（例如「你貼的是網址，不是金鑰。」）；看起來可能是金鑰時回傳 `""`。

### `explain(provider, status, detail) -> str`

- `status`：HTTP 狀態碼（目前只用來記錄，判斷依據是 `detail`）。
- `detail`：服務商回傳的錯誤文字或 JSON。
- 回傳一句白話說明；不是已知的金鑰相關錯誤時回傳 `""`（例如伺服器 500 錯誤）。

### 常數

- `HOW_TO_COPY`：各服務「如何正確複製金鑰」的說明文字（dict）。
- `GEMINI_KEY_PAGE`：Gemini 金鑰申請頁的網址（`aistudio.google.com/apikey`）。

## 限制與注意事項

- 只認得 Gemini、OpenAI、Claude、OpenRouter 四家的金鑰格式；格式若改變，`clean` 仍會保留內容，只是提示可能不準。
- 它**不會**連到服務商驗證金鑰，也不會儲存金鑰；請自行用安全的方式（例如作業系統的 keyring）保存。
- 說明文字是繁體中文，並寫入了各服務目前的申請頁網址；服務商改版時可能需要更新。
- 與原始碼的差異：一句說明原本寫「小言用不了」，改成「這裡用不了」。

## 執行測試

在 repo 根目錄：

```
python -m pytest skills/api-key-cleaner
```

或在本資料夾內：`python -m pytest`。測試裡的金鑰全是假的。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/security/key_format.py`。

## English summary

`api-key-cleaner` cleans an AI API key pasted by an ordinary user (Gemini, OpenAI,
Claude, OpenRouter): it removes full-width forms, invisible characters, quotes and line
breaks and pulls a key out of a longer paste. When what was pasted is not a key (a Google
project name or number, a masked tail, a URL, an OAuth token, a key resource path, a
variable name, another provider's key) it says so in Traditional Chinese with how to copy
the real key. `explain()` turns a provider's refusal (API_KEY_INVALID, expired, service
disabled, location, restrictions) into one plain sentence. Standard library only; it
never contacts a provider and never stores the key.
