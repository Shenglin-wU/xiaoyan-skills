"""Demo: lunar dates, festivals and 民國 years, all offline."""

from datetime import date

import tw_lunar_calendar as cal

on = date(2026, 12, 18)
print("2026-12-18 是", cal.describe_lunar(on))
print("2026 年春節（農曆新年）:", cal.festival("春節", 2026))
print("2026 年除夕:", cal.festival("除夕", 2025))
print("下一個中秋（從 2026-12-18 算）:", cal.next_festival("中秋", on))
print("「民國115年3月5日」:", cal.resolve("民國115年3月5日", on))
print("「明年端午節」:", cal.resolve("明年端午節", on))
print("「下個週末」的星期六:", cal.resolve("下個週末", on))
print("民國115年:", cal.year_facts("民國115年"))
print("2027-02-06 這天:", cal.describe_day(date(2027, 2, 6), on))
