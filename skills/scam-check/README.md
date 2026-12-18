# 詐騙訊號檢查（scam-check）

把收到的簡訊、LINE 訊息或連結貼進來，在本機找出台灣常見的詐騙特徵並說明理由；它**永遠不會說「這是安全的」**。

## 它能做什麼

- 辨認台灣最常見的詐騙話術：假包裹／物流、假銀行「解除分期付款」、假檢警（涉及洗錢、監管帳戶）、投資群組與飆股、要你提供驗證碼或帳號密碼、要你安裝遠端程式（AnyDesk 等）、假冒熟人換號碼、中獎退稅、要你加 LINE 私訊。
- 也聽得懂「轉述」的說法，例如「他要我先匯三萬給他朋友」「要我先繳關稅才能領」。
- 檢查訊息裡的連結：短網址、直接用 IP 位址、偽裝成正常文字的 punycode 網域（xn--），以及「自稱是台電／中華電信／郵局…，連結卻不是那家的官網」。
- 每一個訊號都附上理由和在原文裡找到的字，最後給出風險等級：`high`、`elevated`、`some_signals`、`no_signals_found`。
- `summarise` 產生一段可以直接給使用者看的中文說明；沒找到訊號時也會說「這不代表它一定安全」。
- `soften_safety_claim` 把別處寫好的回覆裡「看起來是安全的」「可以放心」這類句子整句拿掉，換成誠實的說法。適合放在 AI 助理回覆的最後一道關卡。

## 適合用在哪裡

- 聊天機器人、AI 助理、客服系統裡的「幫我看這是不是詐騙」功能。
- 長輩防詐小工具、社區宣導網頁。
- 任何需要「離線、不上傳」判斷可疑訊息的地方：使用者貼上的內容常常是當天最敏感的東西，這個套件完全不連網、不記錄。

## 安裝

只用 Python 標準函式庫（Python 3.10 以上），不需要安裝任何套件。把 `scam_check/` 資料夾放進你的專案即可。

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

## 快速開始

```python
from scam_check import analyse, summarise

result = analyse("您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料")
print(result["risk"])     # elevated
print(result["codes"])    # ['delivery', 'shortened_link', 'urgency']
print(summarise(result))  # 這則很可能是詐騙，有幾個常見的詐騙特徵：…
```

執行範例：`python example.py`

## API 說明

### `analyse(text) -> dict`

- `text`：使用者貼上的訊息或連結（字串）。
- 回傳：
  - 空白輸入：`{"checked": False, "reason": "empty", "signals": [], "risk": "unknown"}`
  - 否則：`{"checked": True, "signals": [...], "risk": "...", "signal_count": 3, "codes": [...]}`
  - 每個 signal 是 `{"code": "urgency", "reason": "製造時間壓力，逼你立刻處理", "evidence": "立即"}`。
- 風險等級規則：要帳密、要轉帳、要遠端、偽裝網域、IP 連結、假檢警、投資話術、「名義和連結不符」屬於「強訊號」；強訊號加上其他訊號是 `high`，單一強訊號或三種以上訊號（或短網址配包裹／期限／機構名義）是 `elevated`，其他有訊號是 `some_signals`，什麼都沒有是 `no_signals_found`（**不是**「安全」）。

### `summarise(result) -> str`

- `result`：`analyse` 的回傳值。
- 回傳一段中文說明，例如：`"這很像詐騙，有幾個很典型的詐騙特徵，我建議直接不要理它：\n\n・要你提供帳號、密碼、驗證碼或個資\n…"`。沒有訊號時回傳「我沒有在這則訊息裡看到常見的詐騙特徵。這不代表它一定安全——…」。

### `soften_safety_claim(text, *, signals_found=False) -> str`

- `text`：一段回覆文字。
- `signals_found`：這次檢查是否有找到訊號（決定補上的那句話怎麼說）。
- 回傳：含有「安全的／沒有問題／不是詐騙／可以放心…」的**整句**會被拿掉，最後補一句誠實的說明；沒有這類句子時原文照回。
- 例：`soften_safety_claim("這封簡訊看起來是安全的。它請您去官網查詢。")` → `"它請您去官網查詢。我沒有在這則訊息裡看到我認得的詐騙特徵，但這不等於它安全——新的手法我不一定認得。"`

### `validate_url(url) -> dict`

- 檢查網址格式，回傳 `{"valid": bool, "reason": str, "host": str, "flags": [...]}`。
- `reason` 可能是 `ok`、`bad_scheme`、`no_host`、`raw_ip_host`、`host_not_fqdn`、`suspicious_host`、`punycode_host`、`empty_url`、`unparseable`。
- 純格式檢查，不連網。

## 限制與注意事項

- 這是**關鍵字與規則**的檢查，不是 AI 判斷，也不查黑名單資料庫。新型話術或改寫過的字句可能抓不到；所以它從不說「安全」。
- 規則針對台灣繁體中文的常見詐騙；其他語言或地區效果有限。
- 「官方網站對照表」只收了少數常被冒用的機構（台電、中華電信、自來水、監理、遠通、健保、財政部、郵局、蝦皮、黑貓、7-ELEVEN、全家），不在表裡的名義不會做這項比對。
- `validate_url` 會把 `example.com`、`localhost` 這類網址判為不合格（原本用途是過濾 AI 亂編的網址），所以訊息裡出現這類網址會被列為「網址本身不合格」。
- 與原始碼的差異：
  - 原本向 小言 的 `source_validator` 模組借用網址檢查；這裡只複製了 `validate_url` 一個函式到套件內，原模組的連網可達性檢查沒有帶過來。
  - 原本的程式在網址驗證器先擋下「IP 位址網址」時，只會記成一般的「網址不合格」，使得強訊號 `raw_ip` 永遠不會出現；這裡改成直接記為 `raw_ip`（原本程式碼的意圖就是把它當強訊號）。

## 執行測試

在 repo 根目錄：

```
python -m pytest skills/scam-check
```

或在本資料夾內：`python -m pytest`

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/agent/scam_check.py`，網址檢查取自 `app/agent/source_validator.py` 的一部分。

## English summary

`scam-check` is an offline, dependency-free check for the scam scripts most common in
Taiwan (fake parcel, fake bank "cancel instalments", fake prosecutor, investment groups,
OTP/credential requests, remote-access installs, impersonated family, prizes, private
chat lures) plus link checks (shorteners, raw IP hosts, punycode lookalikes, and a sender
name whose link is not that organisation's site). `analyse(text)` returns signals with
reasons and a risk level; `summarise(result)` writes a Traditional Chinese explanation;
`soften_safety_claim(text)` removes any sentence that asserts a message is safe. By design
it never says a message is safe. Rule-based only: no network, no blacklist, no AI.
