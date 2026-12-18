"""Demo: spoken sentences as the speaker meant them."""

import spoken_cleanup as sc

for said in ("嗯，明天三點，呃，不對，四點叫我起床",
             "明天下午三點提醒我開會，啊不是，是後天",
             "幫我訂三張票，不對，五張",
             "打開 Excel，啊不對，打開 Word",
             "提醒我明天開會，不對，算了",
             "幫我寫一句：三點，不對，四點"):
    out = sc.tidy(said)
    note = "  （規則放不準，交給模型或人判斷）" if sc.has_open_correction(sc.strip_fillers(said)) else ""
    print(f"{said}\n  → {out}{note}")
print("十二 →", sc.to_int("十二"))
