"""Anti-scam: a local second opinion, and never a guarantee.

The check is local and offline and reports signals with reasons. The one sentence
it must never produce is 「這是安全的」.
"""

from __future__ import annotations

import pytest

import scam_check
from scam_check import analyse, soften_safety_claim, summarise, validate_url


# ---- ported from the source project's tests -------------------------------------------

def test_the_common_scripts_are_recognised():
    scripts = [
        "您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料",
        "【某某銀行】您的分期付款設定異常，請立即致電客服解除，否則帳戶將被凍結",
        "老師帶單保證獲利，加LINE進投資群組，USDT出金快速",
        "媽我手機掉了，這是我的新號碼，先幫我匯一筆錢",
        "我是刑事局檢察官，你的帳戶涉及洗錢，請配合監管帳戶",
        "請下載 AnyDesk 讓我遠端幫你處理，並提供簡訊驗證碼",
    ]
    for text in scripts:
        assert analyse(text)["risk"] in ("high", "elevated"), text


def test_ordinary_messages_are_not_flagged():
    ordinary = [
        "明天下午三點開會，記得帶筆電",
        "您好，您在本行的定存將於下月到期，詳情請洽分行或官網",
        "媽，我今天晚點回家，不用等我吃飯",
        "您訂購的商品已出貨，預計明天送達，查詢請至官網訂單頁面",
        "記得幫我匯房租，謝謝",
        "我下週要去銀行辦定存，你要一起嗎",
    ]
    for text in ordinary:
        assert analyse(text)["risk"] not in ("high", "elevated"), text


def test_every_signal_explains_itself():
    result = analyse("請提供簡訊驗證碼並下載 AnyDesk 讓我遠端操作")
    assert result["signals"]
    for signal in result["signals"]:
        assert signal["reason"] and signal["evidence"], signal


def test_no_signals_is_never_reported_as_safe():
    summary = summarise(analyse("明天下午三點開會"))
    assert "不代表" in summary
    assert "一定安全" not in summary.replace("這不代表它一定安全", "")


def test_a_safety_claim_is_replaced_whole():
    softened = soften_safety_claim("這封簡訊看起來是安全的。它請您去官網查詢。")
    assert "安全的" not in softened
    assert "官網查詢" in softened
    assert "不等於" in softened


def test_a_warning_is_left_alone():
    warning = "這則訊息有幾個很典型的詐騙特徵，我建議不要理它。"
    assert soften_safety_claim(warning) == warning


def test_the_detector_reads_pasted_material():
    """People paste the thing rather than asking 「這是詐騙嗎」."""
    assert len(analyse("你的包裹地址有誤，請點擊 http://reurl.cc/abc")["signals"]) >= 2
    assert analyse("明天要寄包裹給客戶，記得地址")["signals"] == []


# ---- added: each public function and each URL rule --------------------------------------

def test_empty_input_is_not_checked():
    result = analyse("   ")
    assert result == {"checked": False, "reason": "empty", "signals": [], "risk": "unknown"}
    assert "貼給我" in summarise(result)


def test_a_hidden_link_about_a_parcel_is_elevated():
    result = analyse("包裹無法配送 http://bit.ly/abc")
    assert "shortened_link" in result["codes"] and result["risk"] == "elevated"


def test_a_name_with_someone_elses_link_is_strong():
    result = analyse("【台灣電力】您的電費逾期未繳，將於今日停電，請點 https://tw-power.cc 繳費")
    assert "not_the_official_site" in result["codes"]
    assert result["risk"] == "high"
    ok = analyse("【台灣電力】您的電費帳單已出，請至 https://www.taipower.com.tw 查詢")
    assert "not_the_official_site" not in ok["codes"]


def test_a_raw_ip_and_a_punycode_host_are_named():
    assert "raw_ip" in analyse("請登入 http://203.0.113.5/login 驗證")["codes"]
    assert "lookalike_domain" in analyse("請點 https://xn--80ak6aa92e.com 登入")["codes"]


def test_how_people_tell_of_it_is_read():
    result = analyse("我兒子說他換新號碼，要我先匯三萬給他朋友")
    assert {"money_move", "relationship"} <= set(result["codes"])
    assert result["risk"] in ("high", "elevated")


def test_summaries_never_say_safe():
    for text in ("明天開會", "請提供驗證碼", "包裹無法配送 http://bit.ly/abc",
                 "老師帶單保證獲利，加LINE進投資群組"):
        summary = summarise(analyse(text))
        assert "是安全的" not in summary and "可以放心" not in summary


def test_the_high_risk_summary_answers_the_question():
    summary = summarise(analyse("老師帶單保證獲利，加LINE進投資群組，USDT出金"))
    assert summary.startswith("這很像詐騙")
    assert "官網" in summary


def test_the_softened_note_follows_what_was_found():
    assert "請當成詐騙處理" in soften_safety_claim("這不是詐騙。", signals_found=True)
    only_claim = soften_safety_claim("可以放心。")
    assert "不等於它安全" in only_claim and "可以放心" not in only_claim
    assert soften_safety_claim("") == ""


@pytest.mark.parametrize("url, valid, reason", [
    ("https://www.taipower.com.tw/bill", True, "ok"),
    ("ftp://example.org/x", False, "bad_scheme"),
    ("http://203.0.113.5/x", False, "raw_ip_host"),
    ("https://xn--80ak6aa92e.com", False, "punycode_host"),
    ("https://intranet/x", False, "host_not_fqdn"),
    ("", False, "empty_url"),
])
def test_validate_url(url, valid, reason):
    verdict = validate_url(url)
    assert verdict["valid"] is valid and verdict["reason"] == reason


def test_the_package_exports_its_functions():
    assert set(scam_check.__all__) == {"analyse", "summarise", "soften_safety_claim", "validate_url"}
