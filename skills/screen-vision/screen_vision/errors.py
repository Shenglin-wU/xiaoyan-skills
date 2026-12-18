"""Turn a failed vision call into a specific reason and a plain message."""

from __future__ import annotations


class NoTextAnswer(Exception):
    """The service answered (HTTP 200) but with no text: the model's thinking used up the
    output budget, a safety block, or MAX_TOKENS. Kept apart from transport errors so it
    can be retried and reported as an empty answer."""


def classify_vision_error(e: Exception) -> dict[str, str]:
    """Map an exception from a vision call to {reason, message}.

    reason is one of: insufficient_balance, invalid_key, quota, empty_vision_response,
    vision_sdk_or_transport_error."""
    status = getattr(e, "status_code", None) or getattr(e, "code", None)
    if status is None:
        status = getattr(getattr(e, "response", None), "status_code", None)
    msg = str(getattr(e, "message", "") or e).lower()
    name = type(e).__name__.lower()
    if any(k in msg for k in ("credit", "balance", "billing", "quota", "insufficient", "餘額")):
        return {"reason": "insufficient_balance",
                "message": "讀圖失敗：餘額不足或額度用罄，請到該服務商後台儲值或確認額度。"}
    if status in (401, 403) or "authenticat" in name or "permission" in name:
        return {"reason": "invalid_key",
                "message": "讀圖失敗：該服務商的金鑰無效或權限不足，請確認金鑰。"}
    if status == 429 or "ratelimit" in name:
        return {"reason": "quota",
                "message": "讀圖失敗：請求過多或額度受限（429），請稍後再試或確認額度。"}
    if isinstance(e, NoTextAnswer) or "no_text" in msg:
        return {"reason": "empty_vision_response",
                "message": "讀圖失敗：視覺模型回了空結果，請再試一次。"}
    return {"reason": "vision_sdk_or_transport_error",
            "message": f"讀圖失敗：視覺讀取管道發生問題（{type(e).__name__}），請稍後再試。"}
