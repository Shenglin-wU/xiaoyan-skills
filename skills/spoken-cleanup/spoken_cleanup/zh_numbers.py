"""Chinese numerals 零 … 九十九 (and ASCII / full-width digits) -> int.

Ported from 小言 AI, where it replaced eight copies that disagreed (「十二」 was 12 in one
parser and 2 in another). Callers keep only their own default for 「not a number」.
"""

from __future__ import annotations

DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "兩": 2, "三": 3, "四": 4,
          "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def to_int(text: str) -> int | None:
    """十 -> 10, 十五 -> 15, 二十 -> 20, 二十五 -> 25, 八 -> 8, 12 -> 12; else None."""
    s = (text or "").strip()
    if not s:
        return None
    if s.isdecimal():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        head_s, tail_s = s.split("十", 1)
        head = DIGITS.get(head_s) if head_s else 1
        tail = DIGITS.get(tail_s) if tail_s else 0
        if head is None or tail is None:
            return None
        return head * 10 + tail
    return DIGITS.get(s)
