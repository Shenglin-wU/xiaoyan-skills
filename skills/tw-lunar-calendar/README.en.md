# Taiwan lunar calendar and ROC years (tw-lunar-calendar)

[中文](README.md) | **English**

Offline: turns Gregorian dates into Chinese lunar dates (農曆), finds which day festivals such as Lunar New Year (春節) or the Mid-Autumn Festival (中秋) fall on, and turns dates written like "民國115年3月5日" (ROC year 115, 5 March, i.e. 2026-03-05) into dates. No internet and no mental arithmetic by an AI.

## What it does

- Gregorian → lunar: `2026-09-25` → "農曆八月十五" (15th day of the 8th lunar month); a leap month is marked, for example "閏六月" (leap 6th month).
- Lunar festivals → Gregorian date: Lunar New Year (春節), the Lantern Festival (元宵), the Dragon Boat Festival (端午), Qixi (七夕), the Ghost Festival (中元), Mid-Autumn (中秋), Double Ninth (重陽) and Lunar New Year's Eve (除夕).
- "When is the next Mid-Autumn Festival?": the date of the next occurrence of a festival, counting from a given day (that day included).
- Fixed Gregorian holidays: Christmas, New Year's Day (元旦), Valentine's Day, National Day (國慶日), Children's Day, Mother's Day (the second Sunday of May) and others.
- ROC years and Western years: "民國115年" (ROC year 115) → 2026, zodiac animal horse (馬); "115/3/5" or "中華民國115年3月5日" → 2026-03-05.
- Turns phrases such as "今年中秋" (this year's Mid-Autumn), "明年3/14" (14 March next year), "2027年元旦" (New Year's Day 2027), "這週末" (this weekend) and "下下週末" (the weekend after next) into dates.
- Basic facts about a day: the date, the weekday, how many days from today, the lunar date.

Uses only the Python standard library; no third-party packages at all.

## Where to use it

- Chatbots and voice assistants asked "what is today's lunar date?" or "how many days until Lunar New Year?".
- Forms, tax filings and receipts written with ROC years that must be turned into Western dates.
- Calendars and reminder programs that need to know festivals such as Mid-Autumn or Dragon Boat, whose date changes every year.

## Install

Put the `tw_lunar_calendar/` folder into your project. There are no dependencies (`requirements.txt` is empty).

## Quick start

```python
from datetime import date
import tw_lunar_calendar as cal

cal.describe_lunar(date(2026, 9, 25))        # '農曆八月十五'
cal.festival("春節", 2026)                    # date(2026, 2, 17)
cal.next_festival("中秋", date(2026, 12, 18)) # date(2027, 9, 15)
cal.resolve("民國115年3月5日")                # date(2026, 3, 5)
cal.year_facts("民國115年")                   # {'western': 2026, 'roc': 115, 'zodiac': '馬', ...}
```

Run the example: `python example.py`

## API

### Lunar calendar (`tw_lunar_calendar.lunar_calendar`)

- `to_lunar(day: date) -> tuple | None`
  Returns `(lunar year, month, day, is_leap_month)`; outside the table (before 2020-01-25 or after 2041-02-01) it returns `None`.
  Example: `to_lunar(date(2023, 3, 22))` → `(2023, 2, 1, True)` (the 1st day of the leap 2nd month).
- `describe_lunar(day: date) -> str` (named `describe` inside the module)
  Example: `describe_lunar(date(2025, 7, 25))` → `'農曆閏六月初一'` (1st day of the leap 6th month); outside the table it returns `''`.
- `day_name(n: int) -> str`: the traditional name of a lunar day, `day_name(21)` → `'廿一'`, `day_name(10)` → `'初十'`.
- `festival(name: str, lunar_year: int) -> date | None`
  The Gregorian date of a festival in a given lunar year. `name` may be a name in `FESTIVALS` (春節, 過年, 新年, 元宵, 端午, 七夕, 中元, 中秋, 重陽) or "除夕" (New Year's Eve).
  Example: `festival("除夕", 2026)` → `date(2027, 2, 5)` (the last day of lunar year 2026).
- `next_festival(name: str, today: date) -> date | None`: the next occurrence counting from `today` (included).
- `FESTIVALS`: festival name → (lunar month, day).

### Date phrases and ROC years (`tw_lunar_calendar.calendar_facts`)

- `resolve(phrase: str, on: date | None = None) -> date | None`
  Phrases it can read: fixed Gregorian holidays; lunar festivals (including everyday names such as "中秋節" or "過年"); "今年 / 明年 / 去年 / 後年" (this year / next year / last year / the year after next) + a festival or month/day; "2027年元旦"; ROC or Western year-month-day (`民國115年1月1日`, `115年3月5日`, `115/3/5`, `2026/3/5`); ISO dates; and `這週末` / `下個週末` / `下下週末` (this weekend / next weekend / the weekend after next; it returns that Saturday). `on` is "today" and defaults to today in Taipei time. When the whole phrase is not one of these it returns `None`; a date that does not exist (`115/2/30`) also returns `None`.
- `year_facts(phrase: str) -> dict | None`
  For a phrase that is only a year: `year_facts("西元2024年")` (Western year 2024) → `{'phrase': '西元2024年', 'western': 2024, 'roc': 113, 'zodiac': '龍'}` (dragon). Range 1912–2200.
- `fixed_holiday(phrase: str, on: date) -> date | None`: the next date of a fixed Gregorian holiday; with "今年" (this year) in front it is always this year's date (even if it has passed).
- `lunar_festival(phrase: str, on: date) -> date | None`: the next date of a lunar festival (everyday names such as "中秋節" and "過年" are accepted).
- `describe_day(day: date, on: date | None = None) -> dict` (named `describe` inside the module)
  Example: `{'date': '2026-09-25', 'weekday': '星期五', 'days_from_today': -45, 'lunar': '農曆八月十五'}` (星期五 = Friday).
- `today() -> date`: today in Taipei time (UTC+8).
- `ROC_OFFSET = 1911`, `FIXED_HOLIDAYS`.

## Limits and caveats

- The lunar table covers only **2020-01-25 to 2041-01-31**. Outside it the answer is always `None` or an empty string, never a guess.
- No double-hours (時辰), solar terms (節氣), sexagenary day names (干支日) or auspicious / inauspicious activities (宜忌).
- The zodiac animal is matched to the **Western year** (for example 2026 → horse). In fact the animal changes at Lunar New Year, so someone born between January and Lunar New Year still has the previous year's animal; judge that yourself.
- In 小言 AI, relative dates that `resolve` could not read ("明天" tomorrow, "下下週三" Wednesday the week after next, "3天後" in 3 days) were handed to another module. This standalone version does **not** include that part and returns `None` for such phrases.
- Fixed Gregorian holidays are fixed dates; they do not include make-up days off, long weekends or adjustments in the government's calendar.

## Running the tests

From the repo root:

```
python -m pytest skills/tw-lunar-calendar
```

Or inside this folder: `python -m pytest`

## Origin and licence

This skill comes from the "小言 AI" (Xiaoyan AI) project and is released under the MIT licence.

The table of lunar month starts was generated once with [lunar_python](https://github.com/6tail/lunar-python) (MIT licence) and written in as fixed data. It was checked against known dates (Lunar New Year on 2020-01-25, 2025-01-29, 2026-02-17 and 2027-02-06; the leap 2nd month of 2023, the leap 6th month of 2025, and Mid-Autumn 2026 on 2026-09-25). lunar_python is not needed at run time.
