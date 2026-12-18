# Messy Chinese number parsing and statistics (zh-messy-numbers)

[中文](README.md) | **English**

Reads the messy numbers common in Taiwanese text, such as "1,200 元", "35.2萬", "1億2000萬", "約 3,500 元/坪", "−3%" and "十二", as their correct values, and computes the count, mean, median, maximum, minimum and grouped statistics locally.

(元 = dollars; 萬 = ten thousand; 億 = a hundred million; 坪 (ping) = the Taiwanese unit of floor area, about 3.3 m²; 約 = "about"; 十二 = twelve.)

## What it does

- **Reads one number** (`parse_number`): thousands separators, full-width digits, `$`, "元 / 坪" units, percentages, every kind of minus sign (-, −, －, and 負 "negative"), `.5`, and the 萬 / 億 / 千 (thousand) multipliers; compound amounts such as "1億2000萬" (120,000,000) or "3萬5千" (35,000) become a single number.
- **Reads every number in a sentence** (`extract_numbers`): "收入 500、支出 -200" ("income 500, expenses -200") keeps the signs; the dashes in "2024-05-01" or "35-42" are not taken as minus signs; a comma that is not a thousands separator, as in "35,42", separates two numbers.
- **Tells "the count in the question" from "the data"** (`sample_numbers`): "幫我算這 3 個的平均：35 42 50" ("work out the average of these 3: 35 42 50") takes only 35, 42 and 50; the 3 is a count, not data.
- **Statistics** (`analyze`): count, sum, mean, median, minimum, maximum. Invalid entries are skipped, and with no data it honestly returns `count=0`.
- **Grouped statistics** (`grouped_analyze`): for example "每坪單價" (price per ping) and "總價" (total price) are computed separately and never averaged together.
- **Ratio columns** (`ratio_series`): for example total price ÷ floor area in ping = price per ping. Rows are paired first and then parsed, so bad data does not shift the rows after it.
- **Range detection** (`mentions_a_range`): "1 到 100 的總和" ("the sum of 1 to 100") is a range, not two data points; callers should refuse to handle it with the mean / sum tools.
- **Safe arithmetic** (`evaluate_expression`): `1,200 × 85%`, `（3萬 + 5千）÷ 5`. It walks the syntax tree itself and never uses `eval`; exponents that are too large are refused.
- **Chinese numerals** (`to_int`): zero to ninety-nine, for example "十二" → 12, "二十五" → 25, "兩" → 2.

## Where to use it

- AI assistants and chatbots: when a user says "work out the average of these", let the program calculate instead of the model doing it in its head.
- Real estate, bookkeeping, reports: cleaning messy number columns that were scraped or pasted in by users.
- Any data-cleaning pipeline that has to read Traditional Chinese number units correctly.

## Install

Uses only the Python standard library (Python 3.10 or later); nothing to install.

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

(The file is empty: there are no dependencies.)

## Quick start

```python
import zh_messy_numbers as zn

zn.parse_number("約 3,500 元/坪")          # 3500.0
zn.parse_number("1億2000萬")              # 120000000.0
zn.extract_numbers("收入 500、支出 -200")   # [500.0, -200.0]
zn.sample_numbers("幫我算這 3 個的平均：35 42 50")
# {'values': [35.0, 42.0, 50.0], 'stated_count': 3}
zn.analyze(["35.2萬", "36萬", "無資料"])["mean"]   # 356000.0
zn.to_int("二十五")                         # 25
```

(無資料 = "no data", which is skipped.)

Run the example: `python example.py`

## API

### `parse_number(value) -> float | None`

- Reads the first number in `value` (applying a 萬 / 億 / 千 that follows it directly). Numeric types are converted to float as they are; with no number it returns `None`.
- Examples: `parse_number("35.2萬")` → `352000.0`; `parse_number("−3.2%")` → `-3.2`; `parse_number("無")` ("none") → `None`

### `extract_numbers(text) -> list[float]`

- Every number in a sentence. Example: `extract_numbers("35、42 和 50.5萬")` → `[35.0, 42.0, 505000.0]` (和 = "and")

### `sample_numbers(text) -> dict`

- Returns `{"values": [...], "stated_count": int | None}`. When the sentence has a colon, only the numbers after it are taken; counts such as "這 3 個" ("these 3") or "以下 4 筆" ("the following 4 entries") are not data.

### `to_numbers(values, *, drop_zero=False) -> list[float]`

- Cleans a list of values into a list of floats, skipping anything with no readable number and NaN; with `drop_zero=True` it also skips 0.

### `analyze(values, *, drop_zero=False) -> dict`

- Returns `{"count", "sum", "mean", "median", "min", "max", "sample"}` (values rounded to 2 decimal places, `sample` at most 50 entries). With no valid data it returns `{"count": 0, "mean": None, "median": None, "min": None, "max": None, "sample": []}`.

### `group_by(records, key) -> dict`

- Groups records by `key(record)` and returns `{group value: [record, ...]}`.

### `grouped_analyze(records, *, group_key, value_key) -> dict`

- Groups first, then runs `analyze` on each group. Example: returns `{"每坪單價": {"count": 2, "mean": 356000.0, ...}, "總價": {...}}`.

### `default_average_report(values) -> dict`

- The default report when the user only says "均價" ("average price"; zeros are skipped): `{"primary_metric": "mean", "mean", "median", "sample_count", "min", "max", "has_data"}`.

### `ratio_series(numerator, denominator) -> dict`

- Divides row by row and returns `{"values": [...], "pairs": number of rows paired, "dropped": number skipped, ...the fields of analyze}`. A row where either side has no readable number, or the denominator is 0, is skipped without shifting the rows after it.
- Example: `ratio_series(["1200萬", "900萬"], ["30", "25"])["values"]` → `[400000.0, 360000.0]`

### `mentions_a_range(text) -> bool`

- Returns `True` for ways of writing a range such as "1 到 100", "1~100", "從 1 到 100" ("from 1 to 100") and "1 至 50" ("1 to 50"); returns `False` for an ordinary list of numbers.

### `evaluate_expression(expr) -> float | None`

- Supports `+ - * / **`, brackets, `×` `÷` `^`, full-width symbols, thousands separators, 萬 / 億 / 千 and percentages (`15%` = 0.15). Returns `None` when it is not an expression, divides by zero, or the exponent or the result is too large.
- Example: `evaluate_expression("1,200 × 85%")` → `1020.0`

### `to_int(text) -> int | None`, `DIGITS`

- Chinese numerals from zero to ninety-nine (including ones starting with 十 "ten") and half-width / full-width Arabic digits. What it cannot read ("幾" "several", "半" "half", "十幾" "ten-something") returns `None`. `DIGITS` is the table for zero to nine (including "兩" and "〇").

## Limits and caveats

- `to_int` only goes up to ninety-nine. For larger Chinese numerals such as "一百二十" (120) or "三千" (3,000), write them with the 萬 / 千 units understood by `parse_number` / `evaluate_expression`, or extend it yourself.
- `parse_number` reads the **first** number; when a field holds several numbers, use `extract_numbers`.
- A percentage is read as the number itself (`"12.5%"` → 12.5); only `evaluate_expression` treats `%` as dividing by 100.
- Statistics are rounded to 2 decimal places.
- Differences from the original source: only the import paths changed, plus one comment that mentioned other modules of the original project.

## Running the tests

From the repo root:

```
python -m pytest skills/zh-messy-numbers
```

Or inside this folder: `python -m pytest`

## Origin and licence

This skill comes from the "小言 AI" (Xiaoyan AI) project and is released under the MIT licence. The original modules are `app/agent/zh_numbers.py` and `app/agent/data_analysis.py`.
