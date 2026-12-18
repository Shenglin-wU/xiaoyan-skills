# Scam signal check (scam-check)

[中文](README.md) | **English**

Paste in a text message, LINE message or link you received, and it finds the features of common Taiwanese scams on your own machine and explains why each one counts. It **never says "this is safe"**.

## What it does

- Recognises the scam scripts most common in Taiwan: fake parcel / delivery problems, a fake bank asking you to "cancel an instalment plan" (解除分期付款), fake police or prosecutors (money laundering, a "supervised account"), investment groups and hot-stock tips, requests for a verification code or your account and password, requests to install a remote-access program (AnyDesk and the like), a friend or relative who has "changed their number", prizes and tax refunds, and invitations to add someone on LINE for a private chat.
- It also understands the way people *retell* a message, for example "他要我先匯三萬給他朋友" ("he wants me to wire 30,000 to his friend first") or "要我先繳關稅才能領" ("they want me to pay customs duty before I can collect it").
- Checks the links in a message: URL shorteners, links that use a bare IP address, punycode domains (xn--) disguised as ordinary text, and "claims to be Taipower / Chunghwa Telecom / the post office… but the link is not that organisation's official site".
- Every signal comes with a reason and the words it found in the original text, and the result ends with a risk level: `high`, `elevated`, `some_signals` or `no_signals_found`.
- `summarise` writes an explanation in Chinese that you can show to the user as it is. When nothing is found it still says "this does not mean it is definitely safe".
- `soften_safety_claim` removes whole sentences such as "看起來是安全的" ("looks safe") or "可以放心" ("you can relax") from a reply written elsewhere and replaces them with an honest statement. A good fit as the last gate on an AI assistant's reply.

## Where to use it

- The "check whether this is a scam" feature in a chatbot, AI assistant or customer-service system.
- Anti-fraud tools for older people, community awareness pages.
- Anywhere a suspicious message must be judged "offline, without uploading it": what a user pastes is often the most sensitive thing they hand over that day. This package makes no network calls and keeps no records.

## Install

Uses only the Python standard library (Python 3.10 or later); nothing to install. Put the `scam_check/` folder into your project.

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

(The file is empty: there are no dependencies.)

## Quick start

```python
from scam_check import analyse, summarise

result = analyse("您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料")
print(result["risk"])     # elevated
print(result["codes"])    # ['delivery', 'shortened_link', 'urgency']
print(summarise(result))  # 這則很可能是詐騙，有幾個常見的詐騙特徵：…
```

The message says "Your parcel address is incomplete and cannot be delivered; click http://bit.ly/xxq now to fill in the details". The summary begins "This is very likely a scam; it has several common scam features: …".

Run the example: `python example.py`

## API

### `analyse(text) -> dict`

- `text`: the message or link the user pasted (a string).
- Returns:
  - Blank input: `{"checked": False, "reason": "empty", "signals": [], "risk": "unknown"}`
  - Otherwise: `{"checked": True, "signals": [...], "risk": "...", "signal_count": 3, "codes": [...]}`
  - Each signal is `{"code": "urgency", "reason": "製造時間壓力，逼你立刻處理", "evidence": "立即"}` (reason: "creates time pressure to make you act at once"; evidence: "immediately").
- Risk level rules: asking for credentials, asking for a transfer, asking for remote access, a disguised domain, an IP link, a fake prosecutor, investment talk, and "the sender's name does not match the link" are **strong signals**. A strong signal plus any other signal is `high`; a single strong signal, or three or more kinds of signal (or a shortened link together with a parcel / deadline / organisation name) is `elevated`; any other signals give `some_signals`; nothing at all gives `no_signals_found` (**not** "safe").

### `summarise(result) -> str`

- `result`: the return value of `analyse`.
- Returns an explanation in Chinese, for example: `"這很像詐騙，有幾個很典型的詐騙特徵，我建議直接不要理它：\n\n・要你提供帳號、密碼、驗證碼或個資\n…"` ("This looks very much like a scam; it has several typical scam features, and I suggest you simply ignore it: • asks you for your account, password, verification code or personal data …"). With no signals it returns "我沒有在這則訊息裡看到常見的詐騙特徵。這不代表它一定安全——…" ("I did not see any common scam features in this message. That does not mean it is definitely safe — …").

### `soften_safety_claim(text, *, signals_found=False) -> str`

- `text`: a piece of reply text.
- `signals_found`: whether this check found any signals (decides how the added sentence is worded).
- Returns: every **whole sentence** containing "安全的 / 沒有問題 / 不是詐騙 / 可以放心…" ("safe / no problem / not a scam / you can relax…") is removed and an honest sentence is added at the end; text without such sentences comes back unchanged.
- Example: `soften_safety_claim("這封簡訊看起來是安全的。它請您去官網查詢。")` → `"它請您去官網查詢。我沒有在這則訊息裡看到我認得的詐騙特徵，但這不等於它安全——新的手法我不一定認得。"`
  (Input: "This text looks safe. It asks you to check on the official site." Output: "It asks you to check on the official site. I did not see any scam features I recognise in this message, but that does not make it safe — I may not recognise new tricks.")

### `validate_url(url) -> dict`

- Checks the format of a URL and returns `{"valid": bool, "reason": str, "host": str, "flags": [...]}`.
- `reason` can be `ok`, `bad_scheme`, `no_host`, `raw_ip_host`, `host_not_fqdn`, `suspicious_host`, `punycode_host`, `empty_url` or `unparseable`.
- A format check only; no network access.

## Limits and caveats

- This is a check by **keywords and rules**, not an AI judgement, and it does not look anything up in a blacklist. New scripts or reworded sentences may be missed, which is why it never says "safe".
- The rules target common scams written in Traditional Chinese in Taiwan; they do little for other languages or regions.
- The "official site" table covers only a few organisations whose names are often abused (Taipower, Chunghwa Telecom, the water company, the motor vehicles office, FETC (遠通), National Health Insurance, the Ministry of Finance, the post office, Shopee, Black Cat (黑貓) delivery, 7-ELEVEN, FamilyMart). A name that is not in the table is not compared.
- `validate_url` treats URLs such as `example.com` and `localhost` as not valid (its original purpose was to filter out URLs an AI had made up), so such a URL in a message is listed as "the URL itself is not valid".
- Differences from the original source:
  - The original borrowed URL checking from 小言's `source_validator` module; only the one function `validate_url` was copied into this package. The original module's network reachability check was not brought over.
  - In the original, when the URL validator stopped an IP-address URL first, it was recorded only as an ordinary "URL not valid", so the strong signal `raw_ip` could never appear. Here it is recorded directly as `raw_ip` (which was what the original code intended: a strong signal).

## Running the tests

From the repo root:

```
python -m pytest skills/scam-check
```

Or inside this folder: `python -m pytest`

## Origin and licence

This skill comes from the "小言 AI" (Xiaoyan AI) project and is released under the MIT licence. The original module is `app/agent/scam_check.py`; the URL check is taken from part of `app/agent/source_validator.py`.
