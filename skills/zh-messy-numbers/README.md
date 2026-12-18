# 雜亂中文數字解析與統計（zh-messy-numbers）

把「1,200 元」「35.2萬」「1億2000萬」「約 3,500 元/坪」「−3%」「十二」這類台灣常見的雜亂數字讀成正確的數值，並在本機算出筆數、平均、中位數、最大最小與分組統計。

## 它能做什麼

- **讀一個數字**（`parse_number`）：千分位、全形數字、`$`、「元／坪」、百分比、各種負號（-、−、－、「負」）、`.5`，以及萬／億／千單位，複合金額如「1億2000萬」「3萬5千」算成一個數。
- **讀一整句裡所有數字**（`extract_numbers`）：「收入 500、支出 -200」保留正負號；「2024-05-01」「35-42」中間的橫線不會被當成負號；「35,42」裡不是千分位的逗號會把兩個數字分開。
- **分辨「題目裡的筆數」和「資料」**（`sample_numbers`）：「幫我算這 3 個的平均：35 42 50」只取 35、42、50，3 是筆數不是資料。
- **統計**（`analyze`）：筆數、總和、平均、中位數、最小、最大；無效資料自動略過，沒有資料時誠實回傳 `count=0`。
- **分組統計**（`grouped_analyze`）：例如把「每坪單價」和「總價」分開算，不會混在一起平均。
- **比值欄位**（`ratio_series`）：例如總價 ÷ 坪數 = 每坪單價；先配對再解析，壞資料不會讓後面的列錯位。
- **範圍判斷**（`mentions_a_range`）：「1 到 100 的總和」是範圍，不是兩筆資料，呼叫端應該拒絕用平均／總和工具處理。
- **安全四則運算**（`evaluate_expression`）：`1,200 × 85%`、`（3萬 + 5千）÷ 5`；自己走語法樹、從不用 `eval`，過大的次方會拒絕。
- **中文數字**（`to_int`）：零到九十九，例如「十二」→ 12、「二十五」→ 25、「兩」→ 2。

## 適合用在哪裡

- AI 助理或聊天機器人：使用者說「幫我算這幾筆的平均」，讓程式算、不要讓模型心算。
- 房地產、記帳、報表：整理爬下來或使用者貼上的雜亂數字欄位。
- 任何需要正確讀懂繁體中文數字單位的資料清理流程。

## 安裝

只用 Python 標準函式庫（Python 3.10 以上），不需要安裝任何套件。

```
pip install -r requirements.txt   # 檔案是空的，沒有相依套件
```

## 快速開始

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

執行範例：`python example.py`

## API 說明

### `parse_number(value) -> float | None`

- 讀出 `value` 的第一個數字（套用緊接在後的萬／億／千）。數字型別直接轉 float；沒有數字時回傳 `None`。
- 例：`parse_number("35.2萬")` → `352000.0`；`parse_number("−3.2%")` → `-3.2`；`parse_number("無")` → `None`

### `extract_numbers(text) -> list[float]`

- 句子裡所有數字。例：`extract_numbers("35、42 和 50.5萬")` → `[35.0, 42.0, 505000.0]`

### `sample_numbers(text) -> dict`

- 回傳 `{"values": [...], "stated_count": int | None}`。句中有冒號時只取冒號後的數字；「這 3 個」「以下 4 筆」這類筆數不算資料。

### `to_numbers(values, *, drop_zero=False) -> list[float]`

- 把一串值清理成 float 清單，略過讀不出數字和 NaN；`drop_zero=True` 時也略過 0。

### `analyze(values, *, drop_zero=False) -> dict`

- 回傳 `{"count", "sum", "mean", "median", "min", "max", "sample"}`（數值四捨五入到小數 2 位，`sample` 最多 50 筆）。沒有有效資料時回傳 `{"count": 0, "mean": None, "median": None, "min": None, "max": None, "sample": []}`。

### `group_by(records, key) -> dict`

- 依 `key(record)` 把紀錄分組，回傳 `{分組值: [紀錄, ...]}`。

### `grouped_analyze(records, *, group_key, value_key) -> dict`

- 先分組再對每組做 `analyze`。例：回傳 `{"每坪單價": {"count": 2, "mean": 356000.0, ...}, "總價": {...}}`。

### `default_average_report(values) -> dict`

- 使用者只說「均價」時的預設報告（0 會被略過）：`{"primary_metric": "mean", "mean", "median", "sample_count", "min", "max", "has_data"}`。

### `ratio_series(numerator, denominator) -> dict`

- 逐列相除，回傳 `{"values": [...], "pairs": 成功配對數, "dropped": 略過數, ...analyze 的欄位}`。任一邊讀不出數字或分母為 0 的列會略過，不會讓後面的列錯位。
- 例：`ratio_series(["1200萬", "900萬"], ["30", "25"])["values"]` → `[400000.0, 360000.0]`

### `mentions_a_range(text) -> bool`

- 「1 到 100」「1~100」「從 1 到 100」「1 至 50」等範圍寫法回傳 `True`；一般數字清單回傳 `False`。

### `evaluate_expression(expr) -> float | None`

- 支援 `+ - * / **`、括號、`×` `÷` `^`、全形符號、千分位、萬／億／千、百分比（`15%` = 0.15）。不是算式、除以零、次方或結果過大時回傳 `None`。
- 例：`evaluate_expression("1,200 × 85%")` → `1020.0`

### `to_int(text) -> int | None`、`DIGITS`

- 中文數字零到九十九（含「十」開頭）以及半形／全形阿拉伯數字；讀不懂（「幾」「半」「十幾」）回傳 `None`。`DIGITS` 是零到九的對照表（含「兩」「〇」）。

## 限制與注意事項

- `to_int` 只處理到九十九；「一百二十」「三千」這類較大的中文數字請用 `parse_number`／`evaluate_expression` 的萬／千單位寫法，或自行擴充。
- `parse_number` 讀的是**第一個**數字；一個欄位裡有多個數字時請用 `extract_numbers`。
- 百分比被讀成數字本身（`"12.5%"` → 12.5），只有 `evaluate_expression` 會把 `%` 當成除以 100。
- 統計結果四捨五入到小數 2 位。
- 與原始碼的差異：只改了 import 路徑，以及一段提到原專案其他模組的註解。

## 執行測試

在 repo 根目錄：

```
python -m pytest skills/zh-messy-numbers
```

或在本資料夾內：`python -m pytest`

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/agent/zh_numbers.py` 與 `app/agent/data_analysis.py`。

## English summary

`zh-messy-numbers` reads the messy numbers common in Taiwan text - thousands separators,
full-width digits, currency signs, 元/坪 units, every kind of minus sign, percentages,
萬/億/千 multipliers and compound amounts like 1億2000萬 - and computes count, sum, mean,
median, min and max locally, including grouped statistics and element-wise ratios. It tells
a stated count ("these 3") from the data, recognises a range (1 到 100) so callers do not
average its endpoints, evaluates simple arithmetic safely without `eval`, and converts
Chinese numerals 零..九十九 to int. Standard library only.
