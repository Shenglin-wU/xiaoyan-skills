"""Demo: clean pasted API keys and explain a provider's refusal (keys are made up)."""

import sys

# Chinese output on a Windows console that is not set to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from api_key_cleaner import clean, explain, find_key

FAKE = "AIza" + "B" * 35

for pasted in (f"我的金鑰：「{FAKE}」\n", "gen-lang-client-0612345678", "sk-proj-" + "a" * 40):
    key, hint = clean("gemini", pasted)
    print("貼上：", repr(pasted[:30]))
    print("  存下：", key[:12] + "…", " 提示：", hint or "（沒問題）")

print(find_key("剪貼簿裡有：sk-ant-" + "x" * 30, "gemini"))
print(explain("gemini", 400, '{"reason": "API_KEY_INVALID"}'))
