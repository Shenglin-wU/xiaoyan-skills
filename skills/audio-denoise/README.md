# 背景底噪消除（audio-denoise）

用「頻譜閘門」（spectral gating）把人聲底下穩定的背景噪音（冷氣、風扇、車流、手機麥克風的嘶聲）壓低，人聲不動；找不到穩定噪音可學時會拒絕並說明原因，只用 numpy。

## 它能做什麼

1. **先聽出噪音長什麼樣。** 把錄音切成每 0.1 秒一段，最安靜的一成（說話之間的停頓）當作「只有環境音」，算出每個頻率的噪音大小（噪音輪廓）。
2. **只壓噪音單獨存在的地方。** 每個時間點、每個頻率，如果只比噪音大一點點就壓低；人聲明顯蓋過噪音的地方不動。閘門立刻打開（字頭不會被吃掉），關閉時慢慢收（約 35 毫秒，字尾不會被切斷），而且有下限：保留一點點環境音，因為字與字之間完全死寂聽起來很怪，也會產生水聲般的失真。
3. **做不到就不做，並說明原因：**
   - `no_quiet_parts`：從頭到尾都有音樂或人聲在變化，找不到只有穩定噪音的安靜片段（硬做會把想留的聲音一起吃掉）。
   - `clean`：本來就很乾淨。
   - `silent`：幾乎沒有聲音。
   - `too_short`：不到 3 秒，聽不出噪音。
4. **做完量給你看：** 安靜處（停頓）壓低了幾 dB，人聲（大聲處）變了幾 dB。

## 適合用在哪裡

- 手機錄的口說影片、訪談、Podcast、語音備忘錄，背景有冷氣或風扇聲。
- 影片剪輯程式裡「降噪」按鈕的後端。
- 語音辨識前的前處理（底噪穩定的情況）。

## 安裝

```bash
pip install -r requirements.txt
```

只需要 `numpy>=1.24`。把 `audio_denoise/` 資料夾放進專案即可匯入。

## 快速開始

```python
import numpy as np
from audio_denoise import reduce_noise

# sound：(聲道數, 取樣數) 或一維單聲道，float，範圍 -1~1，取樣率 48 kHz
got = reduce_noise(sound, 48000)
if got["ok"]:
    clean = got["sound"]
    print("停頓處壓低了", got["measured"]["reduced_db"], "dB")
else:
    print("沒有降噪：", got["message"])   # 中文原因；英文在 got["message_en"]
```

執行 `python example.py` 可看到一段「人聲 + 白噪音」被壓低約 13 dB、人聲幾乎不變，以及一段穩定音被拒絕的例子。

## API 說明

### `reduce_noise(sound, rate=48000, *, strong=False, in_place=False) -> dict`

一次完成：從 `sound` 本身學噪音、再壓低。回傳：

```python
{
  "ok": True,                 # False 表示拒絕
  "reason": "",               # 拒絕時是 "no_quiet_parts" / "clean" / "silent" / "too_short"
  "message": "",              # 拒絕原因（繁體中文）
  "message_en": "",           # 拒絕原因（英文）
  "sound": ndarray,           # 處理後的聲音；拒絕時是原樣（預設是複本）
  "measured": {"floor_before_db": -30.5, "floor_after_db": -44.1, "reduced_db": 13.6,
               "voice_change_db": -0.4, "strong": False},
  "profile": Profile,         # 學到的噪音輪廓
}
```

- `strong=True`：壓得更多（下限 -22 dB，預設 -14 dB）。
- `in_place=True`：直接寫進傳入的陣列（只有傳入的本來就是 float32 才有效，其他型別會先轉換成新陣列）。

### `profile_from(chunks, rate=48000) -> Profile | None`

聽一段錄音並學出噪音輪廓。`chunks` 是可迭代的 `(聲道, n)` float 陣列（可以一次給整段 `[sound]`，也可以分段串流給，最多聽前 10 分鐘）。不到 3 秒回傳 `None`。

`Profile` 欄位：`noise`（每個頻率的噪音大小，513 個值）、`floor_db`（安靜處音量）、`loud_db`（大聲處音量）、`seconds`（聽了幾秒）、`reason`（不能用的原因，空字串代表可用）、`varies`（安靜片段變化多大，越小越像穩定噪音）、`usable`（屬性）。

### `apply(sound, start, end, profile, rate=48000, strong=False, cancelled=None, level=1.0) -> dict | None`

把 `sound[:, start:end]` 的噪音壓低，**直接改寫**（float32；numpy memmap 也可以，適合很長的檔案）。回傳的 dict 同上面的 `measured`；區段太短、`profile` 不可用、或 `cancelled()` 回傳 True 時回傳 `None`。

- `level`：這段聲音實際播放的音量倍數（例如混音時乘了 0.5，噪音也跟著變小，傳 0.5 讓輪廓對得上）。
- `cancelled`：可選的函式，長檔案處理中途回傳 True 就停止。

### `levels(sound, rate=48000) -> (float, float)`

以每 0.1 秒為單位，回傳（最安靜一成的平均音量 dB, 最大聲一成的平均音量 dB）。

例：`levels(sound, 48000)` → `(-30.5, -14.0)`

### 常數

- `STRENGTHS`：`{"normal": (過減係數, 下限), "strong": (...)}`。
- `REASONS` / `REASONS_EN`：拒絕原因的中文 / 英文說明。

## 限制與注意事項

- 只處理**穩定**的噪音。風聲、路過的車、旁人說話、背景音樂這類會變的聲音不會被處理（會被判定為 `no_quiet_parts` 而拒絕）。
- 需要錄音裡有停頓（說話之間的空檔）才能學噪音；一直講話沒有停頓的錄音學不到。
- 多聲道是用各聲道平均算一個增益，再套到每個聲道（不會讓左右聲道各自不同）。
- 噪音輪廓只聽前 10 分鐘；之後環境改變（換房間）不會重新學。
- 不是 AI 降噪（沒有神經網路模型），重度噪音下效果有限；會保留一點底噪避免失真。
- 參數（FFT 1024、跳距 256）以 48 kHz 調整；其他取樣率可用，但時間解析度會跟著變。

## 執行測試

```bash
python -m pytest skills/audio-denoise     # 從 repo 根目錄
python -m pytest                          # 在 skills/audio-denoise 資料夾內
```

測試用合成訊號（斷續的人聲般音調 + 白噪音），答案是已知的：停頓要降 8 dB 以上、人聲變化小於 2 dB；也測拒絕情況（穩定音、變動的背景、太短、太乾淨、靜音）。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。依教科書的頻譜閘門方法自行撰寫，沒有使用其他專案的程式碼。

## English summary

`audio_denoise` turns down steady background noise (air conditioner, fan, traffic, phone hiss) under a
voice with spectral gating in numpy. It learns a noise profile from the quietest tenth of the recording
(the pauses), gates each frequency that holds little more than that, opens instantly and releases over
~35 ms, and never goes below a floor. It refuses — and says why (`no_quiet_parts`, `clean`, `silent`,
`too_short`) — when there is no steady noise to learn (music or a crowd throughout). `reduce_noise()` does it
in one call and reports the pause level before/after and the voice change; `profile_from()` + `apply()`
work on chunks or memmaps for long files. Not AI denoising; changing noise (wind, passing cars) is not
handled. MIT licence.
