"""Demo: a script and what speech recognition heard (with mistakes) -> subtitles."""

import script_subtitle_align as sa

SCRIPT = "大家好，我是王經理。今天教大家怎麼備份手機照片！第一步，打開設定。"

# What a recogniser heard, one character every 0.22 s: 「經理」 heard as 「經裡」, 「備份」 as
# 「燒錄」, and an aside 「好那我們開始」 that is not in the script.
heard_text = "大家好我是王經裡今天教大家怎麼燒錄手機照片好那我們開始一步打開設定"
words = [(round(i * 0.22, 2), round(i * 0.22 + 0.2, 2), ch) for i, ch in enumerate(heard_text)]

r = sa.align(words, SCRIPT)
for start, end, text in r["segments"]:
    print(f"{start:5.2f} - {end:5.2f}  {text}")
print("講稿裡沒有、但說了的:", [u[2] for u in r["unscripted"]])
print("講稿被聽到的比例:", r["matched"])
