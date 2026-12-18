# 音量響度測量與標準化（audio-loudness）

依 ITU-R BS.1770-4 / EBU R128 測量一段聲音的整合響度（LUFS），並把整段混音調到指定響度，只用 numpy。

## 它能做什麼

- 測量整合響度（Integrated Loudness, LUFS）：K 加權濾波（高架濾波 + 高通）、400 毫秒區塊每 100 毫秒一塊、-70 LUFS 絕對門檻、低於未門檻響度 10 LU 的相對門檻，全部照標準做。
- 把整段聲音調到目標響度（預設 -14 LUFS，YouTube、Instagram、Facebook 大致都把影片調到這個值播放）。
- 調大音量時，超過 -1 dBFS 的峰值用「軟膝」平滑壓回去，不會硬切成平頂破音。
- 幾乎無聲的聲音最多只放大 15 dB，不會把底噪放大成一片嘶聲；已經差不多在目標值（相差不到 0.5 dB）就不動。
- 不需要 scipy：濾波在頻域做，每 30 秒一段。

## 適合用在哪裡

- 剪輯程式在輸出影片前統一音量，避免一支很小聲、一支很大聲。
- Podcast、旁白、語音訊息的音量檢查。
- 任何需要「這段聲音多大聲」數字的地方（例如判斷錄音是否太小聲）。

## 安裝

```bash
pip install -r requirements.txt
```

只需要 `numpy>=1.24`。把 `audio_loudness/` 資料夾放進你的專案即可匯入。

## 快速開始

```python
import numpy as np
from audio_loudness import measure, normalise

RATE = 48_000
t = np.arange(RATE * 10) / RATE
sound = np.vstack([0.05 * np.sin(2 * np.pi * 1000 * t)] * 2).astype("float32")  # (聲道, 取樣數)

print(measure(sound, RATE))                       # 約 -26.0 LUFS
report = normalise(sound, sound.shape[1], RATE)   # 直接改寫 sound
print(report)  # {'before': -26.0, 'after': -14.0, 'gain_db': 12.0, 'changed': True}
```

也可以執行 `python example.py` 看示範。

## API 說明

聲音的格式一律是 `(聲道數, 取樣數)` 的 numpy 陣列，數值範圍 -1 到 1（float32 為佳）。

### `measure(sound, rate=48000) -> float | None`

整段聲音的整合響度。`sound` 可以是 `(聲道, n)` 或單聲道的一維陣列。整段都低於 -70 LUFS 門檻時回傳 `None`。

例：`measure(sound, 48000)` → `-23.0`

### `integrated_lufs(sound, n_samples, rate) -> float | None`

同上，但要自己給取樣數 `n_samples`（只量前 `n_samples` 個取樣；適合很大的陣列或 memmap 只量一部分）。`sound` 必須是二維。

例：`integrated_lufs(s, s.shape[1], 48000)` → `-23.0`

### `block_powers(sound, n_samples, rate) -> numpy.ndarray`

K 加權後的均方值（各聲道相加），每 400 毫秒一塊、每 100 毫秒一塊。可用來畫響度隨時間的變化，或自己做短期響度。轉成 LUFS：`-0.691 + 10 * log10(power)`。

例：5 秒的穩定音 → 長度 47 的陣列，每個值都差不多。

### `normalise(sound, n_samples, rate, *, target=-14.0) -> dict`

把整段聲音調到 `target` LUFS，**直接改寫 `sound`**（所以要可寫入的陣列）。回傳：

```python
{"before": -25.6, "after": -14.0, "gain_db": 11.6, "changed": True}
```

- 全靜音：`{"before": None, "after": None, "gain_db": 0.0, "changed": False}`
- 已在目標值 ±0.5 dB 內：`changed` 為 `False`，不動任何取樣。
- 最多放大 `MAX_BOOST_DB`（15 dB），所以很小聲的聲音 `after` 可能還達不到目標。

### 常數

- `TARGET_LUFS = -14.0`：預設目標響度。
- `CEILING`：-1 dBFS（約 0.891），軟膝壓峰值的上限。
- `MAX_BOOST_DB = 15.0`：最多放大幾 dB。
- `MIN_CHANGE_DB = 0.5`：差距小於這個值就不調。

## 限制與注意事項

- 只做「整合響度」，沒有做短期（short-term）、瞬時（momentary）響度與響度範圍（LRA）；需要的話可從 `block_powers` 自己算。
- 峰值是用取樣值判斷，不是真峰值（true peak，需要超取樣）；壓過的峰值在取樣點上不會超過 -1 dBFS。
- 聲道權重：所有聲道權重都是 1（標準對左右聲道就是這樣）；5.1 環繞聲的環繞聲道 1.41 權重沒有做。
- 響度一律以整段計算，不會分段調整（不是自動增益/壓縮器）。
- `normalise` 會直接改寫傳入的陣列；要保留原始資料請先 `copy()`。

## 執行測試

在 repo 根目錄或本資料夾內：

```bash
python -m pytest skills/audio-loudness     # 從 repo 根目錄
python -m pytest                           # 在 skills/audio-loudness 資料夾內
```

測試會用 EBU Tech 3341 的校正訊號（-23 / -33 dBFS 的 1 kHz 立體聲正弦波）確認測量誤差在 0.1 LU 內。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。演算法依公開標準 ITU-R BS.1770-4 與 EBU R128 自行實作；K 加權濾波器的係數是標準本身的數值（與 pyloudnorm、libebur128 使用的相同），沒有複製這兩個專案的程式碼。

## English summary

`audio_loudness` measures integrated loudness (LUFS) per ITU-R BS.1770-4 / EBU R128 — K-weighting,
400 ms blocks every 100 ms, absolute (-70 LUFS) and relative (-10 LU) gating — using numpy only (the filter
is applied in the frequency domain, no scipy). `normalise()` sets a whole `(channels, n)` mix to a target
(default -14 LUFS, what most video platforms play at) in place, rounding off peaks above -1 dBFS with a soft
knee and never boosting more than 15 dB. Verified against EBU Tech 3341 calibration sines (within 0.1 LU).
Not included: short-term/momentary loudness, LRA, true-peak, surround channel weights. MIT licence.
