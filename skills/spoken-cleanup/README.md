# 口語句子校正（spoken-cleanup）

把語音辨識出來的中文句子整理成說話者真正的意思：去掉「嗯、呃、那個」，並套用說話者自己說的更正（「三點，不對，四點」→「四點」）。

## 它能做什麼

- **去掉猶豫聲**：「嗯 那個 幫我查一下明天台北天氣」→「幫我查一下明天台北天氣」。只去掉單獨存在的「嗯／呃／欸／um／uh」，以及句首後面接停頓的「那個／就是／然後／這個」；「那個檔案打開」裡的「那個」會保留。
- **套用說話者自己的更正**（只用規則，不用 AI 模型）：
  - 時間、日期、數量換在原本的位置，其他字保留：「提醒我下週三開會，不對，下週五」→「提醒我下週五開會」；「下午三點，不對，四點」仍是下午；「三月五號…，不對，六號」仍是三月。
  - 從頭重說：「打開 Excel，啊不對，打開 Word」→「打開 Word」。
  - 沒有停頓也認得：「明天三點不對四點提醒我開會」。
- **保護機制**：結果只能包含說話者說過的字，而且每個字出現的次數不能比原句多；不符合就原句奉還。
- **不猜**：規則放不準的更正（「提醒我明天開會，不對，算了」「三加五，不對，四加五」）原樣保留，並由 `has_open_correction` 回報，讓呼叫端把整句交給模型或人判斷。
- **中文數字**：`to_int("二十五")` → 25（零到九十九，也接受半形／全形阿拉伯數字）。

只用 Python 標準庫。

## 適合用在哪裡

- 語音助理、聽寫工具：辨識結果要交給固定規則（提醒解析、指令路由）之前先整理。
- 客服或會議逐字稿的前處理。
- 任何要把「說錯了再改口」的口語變成乾淨指令的地方。

## 安裝

把 `spoken_cleanup/` 資料夾放進你的專案即可，沒有相依套件（`requirements.txt` 是空的）。

## 快速開始

```python
import spoken_cleanup as sc

sc.tidy("嗯，明天三點，呃，不對，四點叫我起床")      # '明天四點叫我起床'
sc.clean("幫我訂三張票，不對，五張")                  # '幫我訂五張票'
sc.has_open_correction("提醒我明天開會，不對，算了")   # True（規則放不準，原句不動）
```

執行範例：`python example.py`

## API 說明

- `tidy(text: str) -> str`
  先 `strip_fillers` 再 `clean`，一般使用這個就好。例：`tidy("嗯，明天三點，呃，不對，四點叫我起床")` → `'明天四點叫我起床'`。
- `clean(text: str) -> str`
  套用說話者自己的更正；規則放不準的、或根本不是更正的句子，原樣回傳（只去掉前後空白）。例：`clean("明天下午三點提醒我開會，啊不是，是後天")` → `'後天下午三點提醒我開會'`。
- `has_open_correction(text: str) -> bool`
  說話者有更正、但規則放不準時回傳 `True`。這時不該把原句當指令直接執行，應交給能理解整句的模型或人。例：`has_open_correction("三加五，不對，四加五")` → `True`。
- `strip_fillers(text: str) -> str`（模組 `spoken_cleanup.fillers` 的 `strip`）
  去掉猶豫聲。整句只有猶豫聲時原樣回傳（`"嗯"` → `"嗯"`）；多行文字的換行保留。
- `to_int(text: str) -> int | None`（模組 `spoken_cleanup.zh_numbers`）
  `"十"` → 10、`"二十五"` → 25、`"兩"` → 2、`"８"` → 8；`"幾"`、`"半"`、`"十幾"` → `None`。

## 限制與注意事項

- 以下情況**刻意不處理**，原句奉還：
  - 冒號後面、引號內、多行文字、超過 400 字的內容（視為要翻譯、要傳送、貼上的「素材」，不是對助理說的話）。
  - 句子前面沒有內容的「不對，我是說高雄」（那是在回應上一句，不是改這句）。
  - 「應該是」「不對勁」「不對吧」「是三點不是四點」這類只是看起來像更正的話。
- 只有在原句裡**剛好只有一個**同類詞（一個日期、一個時間、一個同單位的數量）時才會替換；有兩個以上就交給 `has_open_correction`。
- 單獨的中文數字（不是阿拉伯數字）不會被當成數量替換，因為「一下」「一樣」「百分之」裡都有中文數字。
- `to_int` 只到九十九，不處理百、千、萬。
- 規則是為中文（台灣用語）寫的，不處理其他語言的更正。

## 執行測試

在專案根目錄：

```
python -m pytest skills/spoken-cleanup
```

或在本資料夾內：`python -m pytest`

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。

「先用規則、並保證結果只含說話者說過的字」的想法參考自開源聽寫工具 Umless（Apache-2.0）的文章；本技能沒有使用 Umless 的任何程式碼。

## English summary

Cleans up a spoken Chinese sentence before rule-based code reads it: removes hesitation sounds (嗯 / 呃 / 那個 / um) and applies the speaker's own mid-sentence corrections — 「下午三點，不對，四點」 becomes 「下午四點」, keeping everything else in place. Rules only, no model, with a guard that the result contains only characters the speaker said (no more of each than were said). Corrections the rules cannot place are never guessed: the sentence is returned unchanged and `has_open_correction()` says so, so a caller can hand it to a model or a person. Also includes a small Chinese-numeral parser (`to_int`, 0-99). Run the tests with `python -m pytest skills/spoken-cleanup`.
