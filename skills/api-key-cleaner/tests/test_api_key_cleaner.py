"""A pasted API key is cleaned, and a refusal says what to do.

All keys below are made up; none is a real key.
"""

from __future__ import annotations

import api_key_cleaner as k

GOOD = "AIza" + "B" * 35
AQ = "AQ.Ab8RN6LfakeFAKEfake0123456789abcdefGHIJKLmnopQRSTuvw"


# ---- ported from the source project's tests -------------------------------------------

def test_the_key_is_taken_out_of_the_paste():
    for raw in (GOOD, f"  {GOOD}\n", f"我的金鑰：{GOOD}", f"「{GOOD}」", "ＡＩｚａ" + "B" * 35,
                "AIza" + "B" * 20 + "​" + "B" * 15):
        assert k.clean("gemini", raw) == (GOOD, ""), raw


def test_a_wrong_shape_is_kept_but_named():
    key, hint = k.clean("gemini", GOOD[:-1])
    assert key == GOOD[:-1] and "38 個字元" in hint
    key, hint = k.clean("gemini", "sk-proj-" + "a" * 40)
    assert "OpenAI 的金鑰" in hint and "切到「OpenAI」" in hint
    assert k.clean("openai", "sk-proj-" + "a" * 40)[1] == ""


def test_googles_refusals_in_plain_words():
    invalid = 'HTTP Error 400: {"error": {"message": "API key not valid. Please pass a valid API key.", ' \
              '"status": "INVALID_ARGUMENT", "reason": "API_KEY_INVALID"}}'
    said = k.explain("gemini", 400, invalid)
    assert "1～2 分鐘" in said and "AIza" in said and "免費" in said
    assert "沒有開啟 Gemini API" in k.explain("gemini", 403, "SERVICE_DISABLED")
    assert "地區" in k.explain("gemini", 400, "User location is not supported for the API use.")
    assert k.explain("gemini", 500, "internal") == ""


def test_the_new_auth_keys_are_gemini_keys():
    aq = "AQ.Ab8RN6J" + "x" * 50
    assert k.clean("gemini", aq) == (aq, "")
    assert k.clean("gemini", f"金鑰：{aq} ") == (aq, "")
    assert "新式金鑰" in k.explain("gemini", 401, "ACCESS_TOKEN_TYPE_UNSUPPORTED")


def test_what_sits_next_to_the_key_is_named_with_how_to_copy_the_key():
    cases = {"gen-lang-client-0612345678": "專案名稱", "123456789012": "專案編號",
             "…Ab3d": "遮住", "Gemini API Key": "名稱", "https://aistudio.google.com/apikey": "網址",
             "sk-proj-abcdefghijklmnopqrstuvwxyz123456": "OpenAI", "ya29.a0AfB_byCdef": "登入用的憑證"}
    for raw, said in cases.items():
        key, hint = k.clean("gemini", raw)
        assert said in hint and "正確做法" in hint and "AQ." in hint, raw
    for good in ("AQ.Ab8RN6LxYzAbCdEfGhIjKlMnOpQrStUv", "AIza" + "SyA1234567890abcdefghijklmnopqrstuv"):
        assert k.clean("gemini", good) == (good, "")


def test_hidden_characters_inside_a_key_are_taken_out():
    for dirty in (AQ[:10] + "\xad" + AQ[10:], "‪" + AQ + "‬", "﻿" + AQ,
                  AQ[:20] + "​" + AQ[20:]):
        assert k.clean("gemini", dirty) == (AQ, "")


def test_a_key_is_found_on_the_clipboard_and_only_a_key():
    assert k.find_key("API 金鑰：" + AQ + "\n", "gemini") == ("gemini", AQ)
    assert k.find_key("sk-proj-" + "a" * 40, "gemini")[0] == "openai"
    assert k.find_key("我上次複製的一段文字", "gemini") == ("", "")
    assert k.find_key("projects/12/locations/global/keys/abc", "gemini") == ("", "")


# ---- added: each public function --------------------------------------------------------

def test_other_providers_are_recognised_by_their_prefix():
    claude = "sk-ant-" + "a" * 30
    router = "sk-or-" + "b" * 30
    assert k.clean("claude", claude) == (claude, "")
    assert k.clean("openrouter", router) == (router, "")
    assert k.find_key(f"key={router}") == ("openrouter", router)
    _, hint = k.clean("openai", claude)
    assert "Claude 的金鑰" in hint and "platform.openai.com" in hint


def test_two_different_keys_in_one_paste_are_not_guessed():
    assert k.find_key(GOOD + " " + "AIza" + "C" * 35, "gemini") == ("", "")


def test_what_was_pasted_names_the_thing():
    assert "變數名稱" in k.what_was_pasted("gemini", "$GEMINI_API_KEY")
    assert "名稱路徑" in k.what_was_pasted("gemini", "projects/1/keys/abc")
    assert "OAuth" not in k.what_was_pasted("gemini", "ya29.abc") and \
        "登入用的憑證" in k.what_was_pasted("gemini", "ya29.abc")
    assert k.what_was_pasted("gemini", GOOD) == ""


def test_a_paste_that_is_not_shaped_like_a_gemini_key_is_kept_with_a_hint():
    key, hint = k.clean("gemini", "Zx9" + "q" * 30)
    assert key == "Zx9" + "q" * 30
    assert "不像 Gemini 金鑰" in hint and "開頭是「Zx9qqq」" in hint


def test_more_refusals_in_plain_words():
    assert "過期" in k.explain("gemini", 400, "API_KEY_EXPIRED")
    assert "使用限制" in k.explain("gemini", 403, "API_KEY_HTTP_REFERRER_BLOCKED")
    assert "金鑰無效" in k.explain("openai", 401, "Incorrect API key provided")
    assert "sk-ant-" in k.explain("claude", 401, "invalid x-api-key")


def test_the_how_to_copy_texts_name_each_providers_page():
    assert k.GEMINI_KEY_PAGE in k.HOW_TO_COPY["gemini"]
    assert set(k.HOW_TO_COPY) == {"gemini", "openai", "claude", "openrouter"}
