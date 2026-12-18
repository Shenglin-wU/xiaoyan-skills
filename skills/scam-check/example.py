"""Demo: check two pasted messages for common scam signals (offline)."""

import sys

# Chinese output on a Windows console that is not set to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from scam_check import analyse, soften_safety_claim, summarise

MESSAGES = [
    "您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料",
    "明天下午三點開會，記得帶筆電",
]

for text in MESSAGES:
    result = analyse(text)
    print("訊息：", text)
    print("風險：", result["risk"], " 訊號：", result["codes"])
    print(summarise(result))
    print("-" * 40)

# A reply written elsewhere that claims safety is rewritten, never passed on.
print(soften_safety_claim("這封簡訊看起來是安全的。它請您去官網查詢。"))
