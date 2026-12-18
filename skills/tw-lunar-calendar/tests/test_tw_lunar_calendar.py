"""Lunar dates from the table, festivals, 民國 dates and years."""

from __future__ import annotations

from datetime import date

import pytest

import tw_lunar_calendar as cal
from tw_lunar_calendar import calendar_facts, lunar_calendar

ON = date(2026, 11, 9)


# ── the lunar table (ported) ──────────────────────────────────────────────────
def test_lunar_dates_are_answered_from_the_table():
    assert lunar_calendar.describe(date(2026, 9, 25)) == "農曆八月十五"
    assert lunar_calendar.describe(date(2025, 7, 25)) == "農曆閏六月初一"
    assert lunar_calendar.festival("春節", 2026) == date(2026, 2, 17)
    assert lunar_calendar.festival("除夕", 2026) == date(2027, 2, 5)
    assert lunar_calendar.describe(date(2019, 6, 1)) == ""        # outside: never a guess


# ── known dates ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("year,new_year", [
    (2020, date(2020, 1, 25)), (2025, date(2025, 1, 29)), (2026, date(2026, 2, 17)),
    (2027, date(2027, 2, 6)), (2028, date(2028, 1, 26)), (2030, date(2030, 2, 3)),
])
def test_lunar_new_year(year, new_year):
    assert cal.festival("春節", year) == new_year
    assert cal.to_lunar(new_year) == (year, 1, 1, False)
    assert cal.describe_lunar(new_year) == "農曆正月初一"


def test_the_day_before_new_year_is_the_last_day_of_the_old_year():
    eve = date(2026, 2, 16)
    assert cal.festival("除夕", 2025) == eve
    year, month, day, leap = cal.to_lunar(eve)
    assert (year, month, leap) == (2025, 12, False) and day in (29, 30)


def test_leap_months():
    assert cal.to_lunar(date(2023, 3, 22)) == (2023, 2, 1, True)
    assert cal.describe_lunar(date(2023, 3, 22)) == "農曆閏二月初一"
    assert cal.to_lunar(date(2025, 7, 25)) == (2025, 6, 1, True)


def test_festivals_of_2026():
    assert cal.festival("中秋", 2026) == date(2026, 9, 25)
    assert cal.festival("端午", 2026) == date(2026, 6, 19)
    assert cal.festival("元宵", 2026) == date(2026, 3, 3)
    assert cal.festival("不存在的節日", 2026) is None


def test_outside_the_table_is_none_not_a_guess():
    assert cal.to_lunar(date(2019, 12, 31)) is None
    assert cal.to_lunar(date(2041, 6, 1)) is None
    assert cal.next_festival("中秋", date(2050, 1, 1)) is None
    assert cal.festival("春節", 2045) is None


@pytest.mark.parametrize("n,name", [(1, "初一"), (10, "初十"), (11, "十一"), (15, "十五"),
                                    (20, "二十"), (21, "廿一"), (29, "廿九"), (30, "三十")])
def test_day_names(n, name):
    assert cal.day_name(n) == name


def test_next_festival_counts_today_and_rolls_to_next_year():
    assert cal.next_festival("中秋", date(2026, 9, 25)) == date(2026, 9, 25)
    assert cal.next_festival("中秋", date(2026, 9, 26)) == date(2027, 9, 15)
    assert cal.next_festival("春節", date(2026, 12, 18)) == date(2027, 2, 6)
    assert cal.next_festival("除夕", date(2026, 12, 18)) == date(2027, 2, 5)


# ── 民國 dates (ported) ───────────────────────────────────────────────────────
@pytest.mark.parametrize("phrase,expected", [
    ("民國115年1月1日", date(2026, 1, 1)), ("中華民國115年3月5日", date(2026, 3, 5)),
    ("115年3月5日", date(2026, 3, 5)), ("115/3/5", date(2026, 3, 5)), ("民國115/12/31", date(2026, 12, 31)),
    ("2026/3/5", date(2026, 3, 5)), ("西元2027年1月1日", date(2027, 1, 1)), ("民國115年中秋", date(2026, 9, 25)),
    ("2026年12月1日", date(2026, 12, 1)),
])
def test_a_roc_or_western_date_is_a_day(phrase, expected):
    assert calendar_facts.resolve(phrase, ON) == expected


def test_an_impossible_date_is_not_a_day():
    assert calendar_facts.resolve("115/2/30", ON) is None


@pytest.mark.parametrize("phrase,western,roc,zodiac", [
    ("民國115年", 2026, 115, "馬"), ("2026年", 2026, 115, "馬"), ("西元2024年", 2024, 113, "龍"), ("民國100", 2011, 100, "兔"),
])
def test_a_year_by_itself_is_converted(phrase, western, roc, zodiac):
    y = calendar_facts.year_facts(phrase)
    assert (y["western"], y["roc"], y["zodiac"]) == (western, roc, zodiac)


def test_what_is_not_a_year_is_none():
    assert cal.year_facts("民國115年3月") is None
    assert cal.year_facts("今天") is None
    assert cal.year_facts("1800年") is None


# ── holidays, festivals, weekends ─────────────────────────────────────────────
def test_fixed_holidays():
    assert calendar_facts.fixed_holiday("母親節", date(2026, 10, 4)) == date(2027, 5, 9)
    assert calendar_facts.fixed_holiday("聖誕節", date(2026, 10, 4)) == date(2026, 12, 25)
    assert calendar_facts.fixed_holiday("今年聖誕節", date(2026, 12, 26)) == date(2026, 12, 25)
    assert calendar_facts.fixed_holiday("不是節日", ON) is None


def test_lunar_festival_by_everyday_name():
    assert cal.lunar_festival("過年", ON) == date(2027, 2, 6)
    assert cal.lunar_festival("中秋節", date(2026, 1, 1)) == date(2026, 9, 25)
    assert cal.lunar_festival("聖誕節", ON) is None


def test_resolve_named_years_holidays_and_weekends():
    assert cal.resolve("今年中秋", ON) == date(2026, 9, 25)
    assert cal.resolve("明年3/14", ON) == date(2027, 3, 14)
    assert cal.resolve("2027年元旦", ON) == date(2027, 1, 1)
    assert cal.resolve("2027-01-01", ON) == date(2027, 1, 1)
    assert cal.resolve("聖誕節", ON) == date(2026, 12, 25)
    assert cal.resolve("這週末", ON) == date(2026, 11, 14)         # ON is a Monday
    assert cal.resolve("下下週末", ON) == date(2026, 11, 28)
    assert cal.resolve("這週末", date(2026, 11, 15)) == date(2026, 11, 14)   # Sunday: began yesterday
    assert cal.resolve("", ON) is None
    assert cal.resolve("幫我訂位", ON) is None
    assert cal.resolve("明天", ON) is None                          # relative phrases: not handled here


def test_describe_day():
    facts = cal.describe_day(date(2026, 9, 25), ON)
    assert facts == {"date": "2026-09-25", "weekday": "星期五", "days_from_today": -45,
                     "lunar": "農曆八月十五"}
    assert cal.describe_day(date(2045, 1, 1), ON)["lunar"] is None


def test_today_is_a_date():
    assert isinstance(cal.today(), date)
