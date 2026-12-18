# 講稿字幕對齊（script-subtitle-align）

有講稿的影片，字幕用講稿上的正確文字，時間則用語音辨識聽到的時間——辨識聽錯的人名、數字、專有名詞都會換回講稿的寫法。

## 它能做什麼

把「講稿」和「語音辨識的逐字結果（每個字詞的開始、結束時間）」逐字對齊：

- **對得上的字**：用講稿的字、聽到的時間。
- **聽錯的地方**（講稿一段對上聽到的另一段）：用講稿的字，時間用聽到那段的時間——這就是校正。例：聽到「王經裡」「燒錄」，字幕顯示講稿的「王經理」「備份」。
- **辨識漏掉的少數字**（3 個以內）：放在前後兩個字之間的時間。
- **說話者整段跳過沒講的**：不出字幕（沒說的話不該有字幕）。
- **講稿裡沒有、但說了的**（臨時加的話、重講）：照聽到的出字幕，並另外列在 `unscripted`。
- **同一句講了兩次**（重講、或影片開頭先放一次精華）：兩次都用講稿的字，列在 `repeated`。
- **英文單字當一個單位**：講稿 `ChatGPT`、聽成 `Chat` `GTP`，字幕仍是 `ChatGPT`。
- **講稿的標點跟著前一個字**，所以字幕可以在講稿的句尾斷句；`segments` 已經依句尾（。！？；）分好。
- **不是同一份講稿就拒絕**：講稿和聽到的內容太少相同時回傳 `{}`，不硬套。影片只用了長講稿的一小段也認得出來。
- 講稿可以直接貼文字，或給 `.txt` / `.md` / `.docx` / `.pdf` 檔的路徑。

## 適合用在哪裡

- 照稿念的口播影片、教學影片、房屋介紹影片、新聞稿錄影，自動上字幕。
- 已經有 Whisper、雲端語音辨識等工具產生的逐字時間，想把字幕換成正確寫法。

## 安裝

把 `script_subtitle_align/` 資料夾放進你的專案即可。核心只用 Python 標準庫；以下都是選用：

```
pip install opencc-python-reimplemented   # 簡體、繁體視為相同的字來比對
pip install python-docx                   # 讀 .docx 講稿
pip install pypdf                         # 讀 .pdf 講稿
```

沒裝 OpenCC 時，字詞照原樣比對（辨識結果是簡體、講稿是繁體時就對不上，建議安裝）。沒裝 python-docx / pypdf 時，`problem()` 會回報 `"needs_package"`。

## 快速開始

```python
import script_subtitle_align as sa

script = "大家好，我是王經理。今天教大家怎麼備份手機照片！"
heard = "大家好我是王經裡今天教大家怎麼燒錄手機照片"
words = [(i * 0.22, i * 0.22 + 0.2, ch) for i, ch in enumerate(heard)]   # (開始秒, 結束秒, 文字)

r = sa.align(words, script)
r["segments"]
# [(0.0, 1.74, '大家好，我是王經理。'), (1.76, 4.6, '今天教大家怎麼備份手機照片！')]
```

執行範例：`python example.py`

## API 說明

- `align(words, script: str) -> dict`
  `words`：語音辨識的結果，每項是 `(start, end, text)`（秒、秒、字詞；一個字詞的時間會平均分給它的每個字）。`script`：講稿文字，或講稿檔案路徑。回傳：
  - `words`：`[(start, end, text)]`，用講稿的字，標點跟在字後面；
  - `segments`：`[(start, end, text)]`，依講稿句尾斷好的一句一句；
  - `matched`：講稿被聽到的比例（0–1）；`heard`：聽到的內容在講稿裡找得到的比例；
  - `unscripted`：`[(start, end, text)]`，說了但講稿沒有的（兩個字以上）；
  - `repeated`：`[(start, end, 聽到的text)]`，第二次講到、已換成講稿文字的段落。
  講稿和聽到的內容不像同一份（講稿對到不到 30%，而且聽到的內容在講稿裡也不到 50%）時回傳 `{}`。
- `as_written(heard_text: str, script: str) -> str`
  一句聽到的話，換成講稿上的寫法；講稿裡沒有（或少於 4 個字）就原樣回傳。例：`as_written("中山路這間三房,開架1380萬,每坪28萬", "…中山路這間三房，開價一千三百八十萬，每坪二十八萬。…")` → `'中山路這間三房，開價一千三百八十萬，每坪二十八萬'`。
- `read_script(script: str) -> str`
  講稿本身：貼上的文字原樣回傳；一行以 `.txt`/`.md`/`.docx`/`.pdf` 結尾的路徑會讀檔（文字檔試 UTF-8、cp950、UTF-16）。讀不到回傳 `""`。
- `problem(script: str) -> str`
  講稿不能用的原因：`"not_found"`（檔案不存在）、`"unsupported"`（例如 `.doc`）、`"needs_package"`（沒裝 python-docx / pypdf）、`"empty"`（沒有內容），可以用就回傳 `""`。不存在的路徑絕不會被當成講稿文字。
- `to_traditional(text: str) -> str`
  有 OpenCC 時把簡體轉成台灣繁體（`s2tw`），沒有就原樣回傳。

## 限制與注意事項

- 本身**不做語音辨識**；需要你先用其他工具取得逐字（或逐詞）的時間。
- 比對是逐字（中文）／逐詞（英數）的序列比對（`difflib`），講稿和實際說的話差太多時（大幅改寫、口語化的即興）效果會變差，可能整段判定為「講稿沒有」而照聽到的出字幕。
- 中文數字與阿拉伯數字不會互換比對（講稿「一千三百八十萬」對聽到「1380萬」是靠前後文對上、當成「聽錯」整段替換）。
- 不處理字幕的長度斷行、樣式或輸出 SRT；`segments` 是以句為單位，請自行再切成適合畫面的長度。
- `.doc`、`.rtf`、`.odt` 等格式不支援。

## 執行測試

在專案根目錄：

```
python -m pytest skills/script-subtitle-align
```

或在本資料夾內：`python -m pytest`（有些測試在沒裝 OpenCC 或 python-docx 時會改測無套件的行為或略過）

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。選用套件：OpenCC Python 版（opencc-python-reimplemented，Apache-2.0）、python-docx（MIT）、pypdf（BSD）；本技能不包含它們的程式碼。

## English summary

Aligns a written script to speech-recognition word timings, so subtitles use the script's exact words (names, numbers and terms the recogniser misheard are replaced) with the times the voice gave. Matched characters take the heard time; misheard stretches take the script's words over the heard time; a few dropped characters are timed between neighbours; skipped passages are left out; unscripted asides are kept as heard and reported; lines said twice are reported and shown in the script's words. English words are one token. A script that is not this talk is refused (`{}`). The core is standard-library only; OpenCC (Simplified/Traditional matching), python-docx (.docx scripts) and pypdf (.pdf scripts) are optional. Run the tests with `python -m pytest skills/script-subtitle-align`.
