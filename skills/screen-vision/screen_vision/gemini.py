"""Optional: an `ask` function for Google's Gemini (generateContent REST API, urllib only).

    ask = gemini_ask(api_key="...", model="...")
    observe(screenshot, ask, goal="...")

You bring your own API key and pay your own usage. The screenshot (and the question) is
sent to Google's service; do not use it on screens holding things that must not leave
the computer. The key goes in the x-goog-api-key header, never in the URL, so it does
not end up in error messages or logs that print the address.
"""

from __future__ import annotations

import base64
import json
import ssl
import urllib.error
import urllib.request
from typing import Callable, Optional

from .errors import NoTextAnswer

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRY_STATUS = (500, 502, 503, 529)


def gemini_ask(api_key: str, model: str, *, timeout: float = 30.0, retries: int = 1,
               ssl_context: Optional[ssl.SSLContext] = None) -> Callable[[str, bytes], str]:
    """An ask(prompt_text, png_bytes) -> str for observe() / is_loading().

    retries : how many times a passing server error (5xx) or an empty answer (HTTP 200
              with no text) is asked again. A 4xx (bad key, rate limit) is never retried:
              it raises urllib.error.HTTPError. An answer still empty after the retries
              raises NoTextAnswer. observe() turns both into a reason (errors.py)."""
    if not api_key:
        raise ValueError("api_key is required")
    if not model:
        raise ValueError("model is required")
    url = ENDPOINT.format(model=model)

    def ask(prompt: str, png: bytes) -> str:
        payload = json.dumps({"contents": [{"role": "user", "parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/png",
                             "data": base64.b64encode(png).decode("ascii")}}]}]}).encode("utf-8")
        last: Exception = NoTextAnswer("no_text")
        for attempt in range(retries + 1):
            req = urllib.request.Request(url, data=payload, method="POST", headers={
                "Content-Type": "application/json", "x-goog-api-key": api_key})
            try:
                with urllib.request.urlopen(req, timeout=timeout, context=ssl_context) as r:
                    data = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in RETRY_STATUS and attempt < retries:
                    last = e
                    continue
                raise
            cand = (data.get("candidates") or [{}])[0]
            parts = (cand.get("content", {}) or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
            if text:
                return text
            last = NoTextAnswer(f"no_text finish_reason={cand.get('finishReason', '')}")
        raise last

    return ask
