"""Messy numbers are read with their sign, decimal point, unit and whole amount, and a
count of the data is never counted as a datum. A wrong number stated as fact is the
worst thing these functions could produce.
"""

from __future__ import annotations

import pytest

import zh_messy_numbers as da
from zh_messy_numbers import to_int


# ---- Chinese numerals (ported) ---------------------------------------------------------

def test_the_numbers_people_say():
    cases = {"一": 1, "兩": 2, "十": 10, "十二": 12, "二十": 20, "二十五": 25, "九十九": 99,
             "零": 0, "12": 12, "８": 8}
    for text, want in cases.items():
        assert to_int(text) == want, text
    for not_a_number in ("", "幾", "半", "十幾", "①", "abc"):
        assert to_int(not_a_number) is None, not_a_number


def test_digits_table_holds_both_twos():
    assert da.DIGITS["二"] == da.DIGITS["兩"] == 2 and da.DIGITS["〇"] == 0


# ---- parse_number / analyze (ported) ---------------------------------------------------

def test_parse_number_messy_inputs():
    assert da.parse_number("1,234.5") == 1234.5
    assert da.parse_number("３５") == 35.0
    assert da.parse_number("35.2萬") == 352000.0
    assert da.parse_number("1.2億") == 120000000.0
    assert da.parse_number("$1,200 元") == 1200.0
    assert da.parse_number("約 3,500 元/坪") == 3500.0
    assert da.parse_number("無") is None
    assert da.parse_number(None) is None
    assert da.parse_number(7) == 7.0


@pytest.mark.parametrize("raw, expected", [
    ("-5", -5.0),
    ("−3.2%", -3.2),     # U+2212 minus sign
    ("－12", -12.0),          # full-width
    ("負3", -3.0),
    (".5", 0.5),
    ("1億2000萬", 120_000_000.0),
    ("3萬5千", 35_000.0),
    ("1.2億", 120_000_000.0),
    ("約 3,500 元/坪", 3500.0),
    ("35.2萬", 352_000.0),
])
def test_parse_number_reads_the_whole_value(raw, expected):
    assert da.parse_number(raw) == pytest.approx(expected)


def test_analyze_computes_stats_and_handles_empty():
    a = da.analyze(["100", "200", "300", "無", None])
    assert a["count"] == 3 and a["sum"] == 600
    assert a["mean"] == 200.0 and a["median"] == 200.0
    assert a["min"] == 100.0 and a["max"] == 300.0
    empty = da.analyze(["", "x", None])
    assert empty["count"] == 0 and empty["mean"] is None


def test_a_mean_of_signed_percentages():
    a = da.analyze(["-3%", "5%", "-1.5%"])
    assert a["mean"] == pytest.approx(0.17, abs=0.01)
    assert a["min"] == -3


def test_grouped_analyze_separates_types():
    records = [
        {"type": "每坪單價", "v": "35.2萬"},
        {"type": "每坪單價", "v": "36萬"},
        {"type": "總價", "v": "1200萬"},
    ]
    grouped = da.grouped_analyze(records, group_key=lambda r: r["type"],
                                 value_key=lambda r: r["v"])
    assert grouped["每坪單價"]["count"] == 2
    assert grouped["總價"]["count"] == 1
    assert grouped["每坪單價"]["mean"] != grouped["總價"]["mean"]


def test_default_average_report():
    rep = da.default_average_report(["35.2萬", "36萬", "34.8萬", "0"])
    assert rep["has_data"] and rep["sample_count"] == 3        # a zero is dropped
    assert rep["primary_metric"] == "mean"
    assert rep["mean"] and rep["median"]
    assert da.default_average_report([])["has_data"] is False


# ---- extract_numbers / sample_numbers (ported) -----------------------------------------

def test_income_and_expenses_sum_with_their_signs():
    nums = da.extract_numbers("收入 500、支出 -200、支出 -100")
    assert nums == [500.0, -200.0, -100.0] and sum(nums) == 200


def test_a_dash_between_numbers_is_not_a_sign():
    assert da.extract_numbers("2024-05-01") == [2024.0, 5.0, 1.0]
    assert da.extract_numbers("35-42") == [35.0, 42.0]


def test_a_compound_amount_is_one_sample():
    assert da.extract_numbers("總價 1億2000萬，另一間 8500萬") == [120_000_000.0, 85_000_000.0]


def test_a_list_comma_splits_and_a_thousands_comma_does_not():
    assert da.extract_numbers("35,42") == [35.0, 42.0]
    assert da.extract_numbers("1,234 和 50.5萬") == [1234.0, 505000.0]


def test_a_stated_count_is_not_data():
    sample = da.sample_numbers("幫我算這 3 個的平均：35 42 50")
    assert sample["values"] == [35.0, 42.0, 50.0] and sample["stated_count"] == 3
    assert da.sample_numbers("35 42 50 這三個的平均")["values"] == [35.0, 42.0, 50.0]
    assert da.sample_numbers("以下 4 筆算總和 10 20 30 40")["values"] == [10.0, 20.0, 30.0, 40.0]


def test_no_colon_and_no_count_keeps_every_number():
    sample = da.sample_numbers("平均 12 18 30")
    assert sample == {"values": [12.0, 18.0, 30.0], "stated_count": None}


# ---- ranges (ported) --------------------------------------------------------------------

def test_a_range_is_recognised_in_the_forms_people_write():
    for text in ("算 1 到 100 的總和", "從 1 到 100 的總和", "算 1~100 的平均",
                 "1 至 50 的平均", "計算 1～20 的總和"):
        assert da.mentions_a_range(text), text


def test_a_list_of_samples_is_not_a_range():
    for text in ("幫我算 120、340、55、780 的平均",
                 "這五筆 980萬、1250萬、870萬 的平均",
                 "幫我算 12 和 34 的總和"):
        assert not da.mentions_a_range(text), text


# ---- added: the rest of the public functions -------------------------------------------

def test_to_numbers_cleans_and_may_drop_zero():
    assert da.to_numbers(["1", "x", None, "0", float("nan")]) == [1.0, 0.0]
    assert da.to_numbers(["1", "0"], drop_zero=True) == [1.0]


def test_group_by_keeps_records_whole():
    groups = da.group_by([{"t": "a", "v": 1}, {"t": "b", "v": 2}, {"t": "a", "v": 3}],
                         lambda r: r["t"])
    assert [r["v"] for r in groups["a"]] == [1, 3] and len(groups["b"]) == 1


def test_ratio_series_pairs_before_parsing():
    r = da.ratio_series(["bad", "200", "300"], ["2", "4", "0"])
    assert r["values"] == [50.0] and r["pairs"] == 1 and r["dropped"] == 2
    unit = da.ratio_series(["1200萬", "900萬"], ["30", "25"])
    assert unit["values"] == [400000.0, 360000.0] and unit["mean"] == 380000.0


@pytest.mark.parametrize("expr, expected", [
    ("1200*0.85", 1020.0),
    ("1,200 × 85%", 1020.0),
    ("（3萬 + 5千）÷ 5", 7000.0),
    ("2^10", 1024.0),
    ("-3 + 5", 2.0),
])
def test_evaluate_expression(expr, expected):
    assert da.evaluate_expression(expr) == pytest.approx(expected)


@pytest.mark.parametrize("expr", ["", "1/0", "9**9**9", "__import__('os')", "abc", None])
def test_evaluate_expression_refuses_what_is_not_safe_arithmetic(expr):
    assert da.evaluate_expression(expr) is None
