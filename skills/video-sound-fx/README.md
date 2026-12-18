# 影片音效（video-sound-fx）

剪影片常用的七種音效：whoosh（咻）、swish（刷）、riser（漸強）用 numpy 即時合成；pop（啵）、ding（叮）、tick（滴答）、impact（重擊）播放內附的 CC0 錄音；並附上放進音軌、避免太密集、每支影片音效數量上限的工具。

## 它能做什麼

- `make(kind)`：產生一段 48 kHz 立體聲音效（`(2, n)` float32）。每次用不同的種子（例如用時間點當種子），聲音都會略有不同，不會像機關槍一樣同一個聲音重複。
  - whoosh / swish / riser：白噪音經過一個中心頻率會移動的帶通濾波，再加上包絡，聽起來像東西掃過或漸漸逼近；whoosh、swish 會左右移動。
  - pop / ding / tick / impact：從內附的 15 個 Kenney CC0 錄音中挑一個，每次音高隨機升降 ±5%。讀不到錄音（例如沒裝 PyAV）時自動改用合成版本，不會出錯。
- `mix_into()`：把一串 `(秒數, 種類)` 音效加進影片的音軌；whoosh / swish / riser 會提早開始，讓聲音的最高點剛好落在那個時間點。
- `spaced()`：太靠近（預設 0.25 秒內）的音效只留第一個。
- `budget()`：每支影片最多每 10 秒一個音效（至少兩個），優先留下較有份量的種類（impact > riser > whoosh > ding > swish > pop > tick）。依據：分析 100 支高觀看短影音，半數完全沒用音效，用的中位數只有兩個；每個轉場、每句字幕都加音效聽起來很吵。
- `write_wav()`：用標準函式庫存成 16 位元 WAV。

## 適合用在哪裡

- 自動剪輯程式：轉場加 whoosh、圖片或字卡出現加 pop、開場標題加 impact、清單逐項出現加 tick。
- 簡報、動畫、遊戲原型需要簡單音效，又不想找音效庫的時候。

## 安裝

```bash
pip install -r requirements.txt
```

- `numpy>=1.24`：必要。
- `av>=12.0`（PyAV）：用來解碼內附的 .ogg 錄音。**可選**：沒有安裝時 pop / ding / tick / impact 會改用合成版本。

把 `video_sound_fx/` 整個資料夾（包含 `sfx/` 子資料夾）放進專案即可匯入。

## 快速開始

```python
import numpy as np
from video_sound_fx import RATE, make, mix_into, spaced, budget, write_wav

track = np.zeros((2, RATE * 10), dtype=np.float32)        # 影片的 10 秒音軌（立體聲）
events = [(1.0, "whoosh"), (1.1, "pop"), (3.0, "ding"), (8.0, "impact")]
events = budget(spaced(events), total=10.0)               # 去掉太近的、限制數量
mix_into(track, track.shape[1], events)                   # 直接加進 track
write_wav("demo.wav", track)
```

執行 `python example.py` 會列出每種音效的長度與來源，並在系統暫存資料夾存一個示範 WAV。

## API 說明

### `make(kind, seed=0, seconds=None) -> numpy.ndarray`

產生一個音效，回傳 `(2, n)` float32 立體聲，取樣率 `RATE`（48000）。

- `kind`：`"whoosh"`、`"swish"`、`"riser"`、`"pop"`、`"ding"`、`"impact"`、`"tick"`（即 `KINDS`），其他值會丟出 `ValueError`。
- `seed`：同一個種子產生同一個聲音；不同種子聲音略有不同。
- `seconds`：只對 whoosh / swish / riser 有效，指定長度。對 pop / ding / tick / impact 傳入 `seconds` 只會讓它改用合成版本（長度仍是固定的 `seconds_of(kind)`），不會改變長度。

例：`make("whoosh", seed=1).shape` → `(2, 21600)`（0.45 秒）

### `mix_into(sound, n_samples, events, gain=0.55) -> int`

把 `events`（`[(秒數, 種類), ...]`）加進 `sound`（`(2, n)`，**直接改寫**），回傳實際放進去的數量。不認得的種類、超出音軌長度的會略過。每個音效的種子取自它的時間點。

例：`mix_into(track, track.shape[1], [(1.0, "pop"), (2.0, "ding")])` → `2`

### `spaced(events, gap=0.25) -> list`

依時間排序，比前一個近於 `gap` 秒的略過。

例：`spaced([(1.0, "pop"), (1.1, "pop"), (2.0, "ding")])` → `[(1.0, "pop"), (2.0, "ding")]`

### `budget(events, total, per=10.0) -> list`

一支 `total` 秒的影片最多留 `round(total / per)` 個（至少 2 個），份量較重的種類優先，結果依時間排序。

例：30 秒影片、28 個音效 → 留 3 個（impact、whoosh 這類優先）。

### `seconds_of(kind) -> float`

合成版本的長度（秒）。不認得的種類回傳 0.3。

### `recordings(kind) -> list[Path]`

這個種類內附的錄音檔路徑；whoosh / swish / riser 是空清單。

### `write_wav(path, sound, rate=RATE) -> None`

把 `(聲道, n)`（或一維）float 聲音存成 16 位元 WAV，超過 ±1 的部分會被截斷。

### 常數

`RATE = 48000`、`KINDS`、`SECONDS_PER_EFFECT = 10.0`。

## 限制與注意事項

- 合成音效是簡單的訊號處理，不是擬真的音效庫；需要特定聲音（玻璃碎裂、掌聲）請另找素材。
- 只有 48 kHz 立體聲；其他取樣率請自行重新取樣。
- `mix_into` 只是相加，不會自動壓低人聲或做限幅；混完的音軌可能超過 1.0，輸出前請自己處理（例如搭配 audio-loudness 技能做響度標準化）。
- 解碼過的錄音會留在記憶體快取中（15 個短檔案，很小）。

## 執行測試

```bash
python -m pytest skills/video-sound-fx     # 從 repo 根目錄
python -m pytest                           # 在 skills/video-sound-fx 資料夾內
```

沒有安裝 PyAV 時，需要解碼錄音的那一項測試會自動略過，其餘照常執行。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。合成音效為自行撰寫。

**第三方素材（THIRD-PARTY）：** `video_sound_fx/sfx/` 內的 15 個 .ogg 錄音由 Kenney（www.kenney.nl）製作，取自 *Interface Sounds 1.0* 與 *Impact Sounds* 兩個素材包，以 Creative Commons Zero（CC0 1.0，公眾領域）授權釋出：http://creativecommons.org/publicdomain/zero/1.0/ 。原始授權文字保留在 `sfx/Kenney-License.txt`，每個檔案對應的原始檔名列在 `sfx/README.md`。CC0 不要求標示出處，這裡仍然標示以示感謝。

## English summary

`video_sound_fx` makes seven sound effects for video editing at 48 kHz stereo: whoosh, swish and riser are
synthesised with numpy (a band-pass whose centre sweeps over noise, with an envelope and a pan); pop, ding,
tick and impact play one of 15 bundled CC0 recordings by Kenney, pitched ±5 % per use, falling back to a
synthesised version when PyAV is missing or a file cannot be read. Each use is seeded so no two sound
identical. Helpers: `mix_into()` adds `(seconds, kind)` events to a track (swells peak on their moment),
`spaced()` drops effects too close together, `budget()` keeps at most one per 10 s of film (strongest kinds
first), `write_wav()` saves with the standard library. Code: MIT. THIRD-PARTY: the .ogg files in
`video_sound_fx/sfx/` are by Kenney (www.kenney.nl), CC0 1.0; licence text in `sfx/Kenney-License.txt`.
