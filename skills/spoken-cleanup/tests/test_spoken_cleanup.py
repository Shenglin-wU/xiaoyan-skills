"""The speaker's own correction is applied, hesitation sounds are dropped, and nothing is guessed."""

from __future__ import annotations

import pytest

import spoken_cleanup as sc
from spoken_cleanup import cleanup as spoken_cleanup
from spoken_cleanup import fillers as spoken_fillers
from spoken_cleanup import zh_numbers


def _said(text: str) -> str:
    return spoken_cleanup.clean(spoken_fillers.strip(text))


@pytest.mark.parametrize("text,meant", [
    ("明天下午三點，不對，四點提醒我開會", "明天下午四點提醒我開會"),
    ("明天下午三點提醒我開會，啊不是，是後天", "後天下午三點提醒我開會"),
    ("幫我算 1200 乘以 3，不對，乘以 4", "幫我算 1200 乘以 4"),
    ("打開 Excel，啊不對，打開 Word", "打開 Word"),
    ("三點開會，不對，四點開會", "四點開會"),
    ("幫我訂三張票，不對，五張", "幫我訂五張票"),
    ("幫我訂明天的票，我是說後天的", "幫我訂後天的票"),
    ("音量調到 30，不對 50", "音量調到 50"),
    ("嗯，明天三點，呃，不對，四點叫我起床", "明天四點叫我起床"),
])
def test_what_the_speaker_took_back_is_replaced_by_what_they_said_instead(text, meant):
    assert _said(text) == meant
    assert sc.tidy(text) == meant


@pytest.mark.parametrize("text", [
    "不是開架，是開價",                 # corrects what was heard last turn, not this sentence
    "不對，是四點", "不對，我是說高雄",    # answers what the assistant said last
    "好，不對，等一下",
    "這樣不對，幫我重做",               # 不對 is part of a clause, not a clause of its own
    "幫我找紅色的，不是我要的就不要",
    "幫我查一下不對稱加密是什麼", "我是說真的", "啊對了，幫我訂位",
    "把那個音量調小一點", "那個資料夾裡有什麼", "嗯",
    "幫我寫一句：三點，不對，四點",       # after a colon: material
    "跟他說「三點，不對，四點」",          # in quotes: material
    "第一行三點\n不對\n四點",             # several lines: a pasted text
])
def test_what_is_not_a_slip_comes_back_exactly_as_said(text):
    assert spoken_cleanup.clean(text) == text
    assert not spoken_cleanup.has_open_correction(text)


@pytest.mark.parametrize("text,meant", [
    ("提醒我下週三開會，不對，下週五", "提醒我下週五開會"),
    ("六點去接小孩，不對，六點半", "六點半去接小孩"),
    ("提醒我明天早上八點吃藥，不對，明天晚上", "提醒我明天晚上八點吃藥"),
    ("今天晚上九點提醒我倒垃圾，不對，明天早上九點", "明天早上九點提醒我倒垃圾"),
    ("三月五號提醒我繳費，不對，六號", "三月六號提醒我繳費"),
    ("明天 3 點開會，不對，4 點", "明天 4 點開會"),
    ("明天三點不對四點提醒我開會", "明天四點提醒我開會"),
    ("打開 Excel 不對 打開 Word", "打開 Word"),
    ("六點去接小孩，不對，六點半去接小孩再去買菜", "六點半去接小孩再去買菜"),
    ("轉帳 3,000 元給房東，不對，4,000", "轉帳 4,000 元給房東"),      # a comma inside a number is not a pause
    ("音量調到 30，不對，50", "音量調到 50"),
    ("晚上十點提醒我吃藥，不對，十一點", "晚上十一點提醒我吃藥"),
])
def test_the_old_word_is_replaced_where_it_stood_and_the_rest_stays(text, meant):
    assert _said(text) == meant
    assert not spoken_cleanup.has_open_correction(text)


@pytest.mark.parametrize("text", [
    "你說的不對，應該是四點",            # an answer, and 「應該是」 is an opinion
    "我三點到，應該是四點結束",
    "三點開會，早一點提醒我",             # 「一點」 after 早 is a degree, not one o'clock
    "是三點不是四點",                     # KEEPS three
    "我覺得不對勁，幫我查一下",
    "這個不對吧，再算一次",
])
def test_words_that_only_look_like_a_correction(text):
    assert spoken_cleanup.clean(text) == text
    assert not spoken_cleanup.has_open_correction(text)


@pytest.mark.parametrize("text", [
    "提醒我明天開會，不對，算了",
    "幫我訂位，不對，改成外帶",
    "三點提醒我開會，不對，後天四點",                       # no day was said: where does 後天 go
    "用LINE跟媽媽說我晚點到，不對，跟爸爸",                 # a short restart after a long tail
    "把報表寄給王經理說明天開會，不對，給李經理",
    "先不要寄，不對，寄",                                   # placing it changes nothing
    "三點開會在五樓，不對，四點在六樓",                     # two different endings
    "三加五，不對，四加五",                                 # which number
    "幫我算 35 加 42，不對，35 加 24",
    "提醒我 12/25，不對，12/24",
    "提醒我開會三點到五點，不對，四點到六點",
    "匯三千給房東，幫我記一下，不對，五千",                 # 「一下」 is not an amount
    "預算三千，跟上次一樣，不對，五千",
    "3600 的百分之十五，不對，百分之二十",
    "提醒我六點起床，不對，六點太早了，七點",               # thinking aloud
    "提醒我十點開會，不對，十點是午餐，十一點開會",
    "提醒我明天準備週五的簡報，不對，後天",                 # two days were said
    "提醒我五點去接小孩他三點半下課，不對，四點",
    "明天下午三點到五點開會，不對，四點",
    "會議改到下午三點，不對，晚上",                         # 晚上三點 is not a time anyone means
    "提醒我明天早上到公司開會，不對，到客戶那邊",           # one repeated verb does not say where
    "播周杰倫的，不是，播五月天的歌",
    "明天台北，不是，明天台中天氣如何",
    "把報表寄給王經理，副本給陳小姐，不對，給李小姐",
])
def test_a_correction_no_rule_can_place_is_left_whole(text):
    assert spoken_cleanup.clean(text) == text                    # never guessed
    assert spoken_cleanup.has_open_correction(text)


def test_the_result_holds_nothing_the_speaker_did_not_say(monkeypatch):
    """The guard: a rule that put in a word of its own is thrown away."""
    assert spoken_cleanup._only_what_was_said("後天下午三點提醒我開會", "明天下午三點提醒我開會，啊不是，是後天")
    assert not spoken_cleanup._only_what_was_said("後天下午五點提醒我開會", "明天下午三點提醒我開會，啊不是，是後天")
    assert not spoken_cleanup._only_what_was_said("明天明天三點", "明天三點")          # no more of any than were said
    monkeypatch.setattr(spoken_cleanup, "_same_kind", lambda before, after: (before + "而且順便訂位", True))
    assert spoken_cleanup.clean("明天三點，不對，四點叫我") == "明天三點，不對，四點叫我"


def test_empty_and_long_text():
    assert sc.clean("") == "" and sc.clean(None) == ""
    assert not sc.has_open_correction("")
    long = "三點，不對，四點" + "。" * 400                     # over 400 characters: treated as material
    assert sc.clean(long) == long


# ── hesitation sounds (ported) ────────────────────────────────────────────────
def test_a_sound_taken_out_between_two_pauses_leaves_one_pause():
    assert spoken_fillers.strip("提醒我明天，呃，下午兩點打給王先生") == "提醒我明天，下午兩點打給王先生"
    assert spoken_fillers.strip("嗯…那個…明天早上九點提醒我繳電費") == "明天早上九點提醒我繳電費"
    assert spoken_fillers.strip("第一段，\n\n第二段") == "第一段，\n\n第二段"        # a pasted text keeps its lines


def test_hesitation_sounds_are_dropped_and_words_are_kept():
    s = sc.strip_fillers
    assert s("嗯 那個 幫我查一下明天台北天氣") == "幫我查一下明天台北天氣"
    assert s("幫我把那個 呃 報告的截止日期記一下 下週五") == "幫我把那個 報告的截止日期記一下 下週五"
    assert s("嗯…算了") == "算了"
    assert s("那個檔案打開") == "那個檔案打開"
    assert s("嗯") == "嗯"
    assert s("um what time is it") == "what time is it"
    assert s("album cover") == "album cover"


# ── Chinese numerals (ported) ─────────────────────────────────────────────────
def test_the_numbers_people_say():
    cases = {"一": 1, "兩": 2, "十": 10, "十二": 12, "二十": 20, "二十五": 25, "九十九": 99,
             "零": 0, "12": 12, "８": 8}
    for text, want in cases.items():
        assert zh_numbers.to_int(text) == want, text
        assert sc.to_int(text) == want, text
    for not_a_number in ("", "幾", "半", "十幾", "①", "abc", None):
        assert zh_numbers.to_int(not_a_number) is None, not_a_number
