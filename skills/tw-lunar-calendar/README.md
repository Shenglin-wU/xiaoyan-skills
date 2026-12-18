# 台灣農曆與民國年換算（tw-lunar-calendar）

離線把國曆換成農曆、查春節／中秋等節日是哪一天、把「民國115年3月5日」這種寫法換成日期，不用上網、不用 AI 心算。

## 它能做什麼

- 國曆 → 農曆：`2026-09-25` → 「農曆八月十五」，閏月會標成「閏六月」。
- 農曆節日 → 國曆：春節、元宵、端午、七夕、中元、中秋、重陽、除夕。
- 「下一個中秋是哪天」：從某天算起，下一次節日的日期（當天也算）。
- 國曆節日：聖誕節、元旦、情人節、國慶日、兒童節、母親節（五月第二個星期日）等。
- 民國年與西元年：「民國115年」→ 西元 2026、生肖馬；「115/3/5」「中華民國115年3月5日」→ 2026-03-05。
- 「今年中秋」「明年3/14」「2027年元旦」「這週末」「下下週末」這類片語換成日期。
- 一天的基本資料：日期、星期幾、距今幾天、農曆。

只用 Python 標準庫，沒有任何第三方套件。

## 適合用在哪裡

- 聊天機器人、語音助理被問到「今天農曆幾號」「離過年還有幾天」。
- 表單、報稅、收據上寫民國年的資料要轉成西元日期。
- 行事曆、提醒程式要知道中秋、端午這類每年日期都不同的節日。

## 安裝

把 `tw_lunar_calendar/` 資料夾放進你的專案即可。沒有相依套件（`requirements.txt` 是空的）。

## 快速開始

```python
from datetime import date
import tw_lunar_calendar as cal

cal.describe_lunar(date(2026, 9, 25))        # '農曆八月十五'
cal.festival("春節", 2026)                    # date(2026, 2, 17)
cal.next_festival("中秋", date(2026, 12, 18)) # date(2027, 9, 15)
cal.resolve("民國115年3月5日")                # date(2026, 3, 5)
cal.year_facts("民國115年")                   # {'western': 2026, 'roc': 115, 'zodiac': '馬', ...}
```

執行範例：`python example.py`

## API 說明

### 農曆（`tw_lunar_calendar.lunar_calendar`）

- `to_lunar(day: date) -> tuple | None`
  回傳 `(農曆年, 月, 日, 是否閏月)`；表外（2020-01-25 以前、2041-02-01 以後）回傳 `None`。
  例：`to_lunar(date(2023, 3, 22))` → `(2023, 2, 1, True)`（閏二月初一）。
- `describe_lunar(day: date) -> str`（模組內名稱是 `describe`）
  例：`describe_lunar(date(2025, 7, 25))` → `'農曆閏六月初一'`；表外回傳 `''`。
- `day_name(n: int) -> str`：農曆日的叫法，`day_name(21)` → `'廿一'`、`day_name(10)` → `'初十'`。
- `festival(name: str, lunar_year: int) -> date | None`
  某個農曆年的節日是國曆哪天。`name` 可用 `FESTIVALS` 裡的名稱（春節、過年、新年、元宵、端午、七夕、中元、中秋、重陽）或「除夕」。
  例：`festival("除夕", 2026)` → `date(2027, 2, 5)`（農曆 2026 年的最後一天）。
- `next_festival(name: str, today: date) -> date | None`：從 `today`（含）起算的下一次。
- `FESTIVALS`：節日名稱 → (農曆月, 日)。

### 日期片語與民國年（`tw_lunar_calendar.calendar_facts`）

- `resolve(phrase: str, on: date | None = None) -> date | None`
  能讀的片語：國曆節日、農曆節日（含「中秋節」「過年」等俗稱）、「今年／明年／去年／後年 + 節日或月/日」、「2027年元旦」、民國或西元的年月日（`民國115年1月1日`、`115年3月5日`、`115/3/5`、`2026/3/5`）、ISO 日期、`這週末`／`下個週末`／`下下週末`（回傳那個星期六）。`on` 是「今天」，預設台北時間的今天。整句不是上述其中之一就回傳 `None`；不存在的日期（`115/2/30`）也回傳 `None`。
- `year_facts(phrase: str) -> dict | None`
  只有年份的片語：`year_facts("西元2024年")` → `{'phrase': '西元2024年', 'western': 2024, 'roc': 113, 'zodiac': '龍'}`。範圍 1912–2200 年。
- `fixed_holiday(phrase: str, on: date) -> date | None`：國曆節日的下一次日期；前面加「今年」就固定是今年那天（即使已過）。
- `lunar_festival(phrase: str, on: date) -> date | None`：農曆節日（接受「中秋節」「過年」等俗稱）的下一次日期。
- `describe_day(day: date, on: date | None = None) -> dict`（模組內名稱是 `describe`）
  例：`{'date': '2026-09-25', 'weekday': '星期五', 'days_from_today': -45, 'lunar': '農曆八月十五'}`。
- `today() -> date`：台北時間（UTC+8）的今天。
- `ROC_OFFSET = 1911`、`FIXED_HOLIDAYS`。

## 限制與注意事項

- 農曆對照表只涵蓋 **2020-01-25 到 2041-01-31**。表外一律回傳 `None` 或空字串，絕不猜。
- 不做時辰、節氣、干支日、宜忌。
- 生肖是用「西元年」對應（例如 2026 → 馬）。實際上生肖在農曆新年才換，1 月到春節前出生的人仍屬前一年的生肖，請自行判斷。
- 原本在小言 AI 裡，`resolve` 讀不懂的相對日期（「明天」「下下週三」「3天後」）會交給另一個模組處理；這個獨立版本**沒有**那部分，遇到這類片語會回傳 `None`。
- 國曆節日是固定日期，不含補假、連假或政府行事曆的調整。

## 執行測試

在專案根目錄：

```
python -m pytest skills/tw-lunar-calendar
```

或在本資料夾內：`python -m pytest`

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。

農曆月首對照表是用 [lunar_python](https://github.com/6tail/lunar-python)（MIT 授權）一次產生後寫成固定資料，並以確定的日期（2020-01-25、2025-01-29、2026-02-17、2027-02-06 的農曆新年，2023 年閏二月、2025 年閏六月、2026 年中秋 2026-09-25）核對過。執行時不需要 lunar_python。

## English summary

Offline Taiwan calendar facts with no dependencies: Gregorian ↔ Chinese lunar dates for 2020-2040 (leap months marked), lunar festivals (春節, 中秋, 端午, 除夕 …) and fixed holidays, the next occurrence of a festival, 民國 (ROC) years and dates such as 「民國115年3月5日」 or 「115/3/5」, and the zodiac animal of a year. Outside the table the answer is `None`, never a guess. Relative phrases (明天, 下下週三) are not handled in this standalone version. The month table was generated once with lunar_python (MIT). Run the tests with `python -m pytest skills/tw-lunar-calendar`.
