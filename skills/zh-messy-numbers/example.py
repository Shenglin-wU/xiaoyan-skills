"""Demo: read messy Chinese/Taiwan numbers and compute statistics locally."""

import sys

# Chinese output on a Windows console that is not set to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import zh_messy_numbers as zn

print(zn.parse_number("約 3,500 元/坪"), zn.parse_number("1億2000萬"), zn.parse_number("−3.2%"))
print(zn.to_int("二十五"), zn.to_int("十二"))
print(zn.extract_numbers("收入 500、支出 -200，總價 3萬5千"))
print(zn.sample_numbers("幫我算這 3 個的平均：35 42 50"))
print(zn.analyze(["35.2萬", "36萬", "無資料", "34.8萬"]))
print(zn.grouped_analyze(
    [{"type": "每坪單價", "v": "35.2萬"}, {"type": "每坪單價", "v": "36萬"},
     {"type": "總價", "v": "1200萬"}],
    group_key=lambda r: r["type"], value_key=lambda r: r["v"]))
print(zn.ratio_series(["1200萬", "900萬"], ["30", "25"])["values"])
print(zn.mentions_a_range("算 1 到 100 的總和"), zn.evaluate_expression("1,200 × 85%"))
