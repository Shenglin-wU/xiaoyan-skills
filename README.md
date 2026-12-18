# 小言 AI 技能庫（xiaoyan-skills）

這裡收錄「小言 AI」裡面可以獨立使用的 15 個技能。小言 AI 是一個在 Windows 上替使用者操作電腦的 AI 管家。

每個技能都放在 `skills/` 底下自己的資料夾裡。每個資料夾都有：

- 中文說明（README）
- 可以直接執行的範例（`example.py`）
- 測試

用某一個技能，不需要安裝小言，也不需要其他技能。大部分技能只用 Python 標準函式庫或 numpy，**不連網、不呼叫任何 AI**。

授權：MIT（見 [LICENSE](LICENSE)）。少數技能內含第三方程式或素材，各自的授權寫在 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和該技能的 README 裡。

## 技能一覽

### 文字與日常生活（只用標準函式庫）

| 技能 | 做什麼 |
|---|---|
| [scam-check](skills/scam-check) | 檢查一則簡訊、LINE 訊息或連結裡有哪些台灣常見的詐騙特徵，並說明理由。例如假包裹、解除分期付款、假檢警、投資群組、索取驗證碼、仿冒網址、短網址。**它永遠不會說「這是安全的」。** |
| [einvoice-qr](skills/einvoice-qr) | 解析台灣電子發票證明聯上的兩個 QR Code，取出號碼、日期、金額、統編和品項，支援 Big5、UTF-8、Base64 三種編碼。也可以用財政部公布的號碼對獎。 |
| [zh-messy-numbers](skills/zh-messy-numbers) | 讀懂「1,200 元」「35.2萬」「1億2000萬」「十二」這類寫法雜亂的數字，再算出平均、中位數和分組統計。數字由程式計算，不靠 AI 心算。 |
| [tw-lunar-calendar](skills/tw-lunar-calendar) | 不用連網就能把國曆換成農曆、查節日是哪一天，也能把「民國115年3月5日」換成日期。 |
| [tw-loan-tax](skills/tw-loan-tax) | 計算房貸每月要繳的本息（可含寬限期），並估算台灣綜合所得稅。所得稅是估算值，不能當作報稅依據。 |
| [spoken-cleanup](skills/spoken-cleanup) | 整理語音辨識出來的句子：去掉「嗯、呃、那個」，並照說話者自己的更正改正（「三點，不對，四點」→「四點」）。改正後的句子只會用到說話者說過的字。 |
| [api-key-cleaner](skills/api-key-cleaner) | 整理使用者貼上的 AI API 金鑰（Gemini、OpenAI、Claude、OpenRouter）。貼錯東西時告訴他貼的是什麼，服務商回錯誤時換成一句好懂的話。 |

### 聲音

| 技能 | 做什麼 |
|---|---|
| [audio-loudness](skills/audio-loudness) | 依 ITU-R BS.1770 / EBU R128 測量整合響度（LUFS），並把整段聲音調到指定響度。測量結果用 EBU Tech 3341 的測試訊號驗證過。 |
| [audio-denoise](skills/audio-denoise) | 用頻譜閘門壓低冷氣、風扇、嘶聲這類穩定的背景噪音，人聲不受影響。學不到穩定噪音時會直接拒絕並說明原因。 |
| [video-sound-fx](skills/video-sound-fx) | 剪片常用的音效：咻、刷、漸強用程式合成，啵、叮、滴答、重擊用內附的 CC0 錄音。另外附混音工具，以及控制音效間距和數量的規則。 |

### 影片與畫面

| 技能 | 做什麼 |
|---|---|
| [video-stabilize](skills/video-stabilize) | 讓手持拍攝的影片變穩。裁切前會先試算一次，確定真的有變穩才改畫面；本來就穩的影片會原封不動複製。 |
| [script-subtitle-align](skills/script-subtitle-align) | 影片有講稿時，字幕用講稿上的正確文字，時間沿用語音辨識的時間。 |
| [gl-transitions-numpy](skills/gl-transitions-numpy) | 把 gl-transitions 的 10 種轉場改寫成 numpy + OpenCV 版本，不需要 GPU。 |
| [confetti-particles](skills/confetti-particles) | 在影格上畫彩帶噴發或星光閃爍。同一個時間點畫出來的畫面每次都一樣，任何一格都能單獨算出來。 |
| [text-effects](skills/text-effects) | 字體特效，包括綜藝字、霓虹、漸層、立體、貼紙、柔光、白字黑邊和掃光。字後面不墊色塊，壓在任何畫面上都看得清楚。 |

## 怎麼用

需要 Python 3.10 以上。以 `scam-check` 為例：

```bash
git clone https://github.com/Shenglin-wU/xiaoyan-skills.git
cd xiaoyan-skills/skills/scam-check
pip install -r requirements.txt     # 這個技能只用標準函式庫，檔案是空的
python example.py
```

在自己的程式裡用，最簡單的做法是把技能裡的套件資料夾（例如 `scam_check/`）複製到你的專案：

```python
from scam_check import analyse, summarise

result = analyse("您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料")
print(result["risk"])     # elevated
print(summarise(result))  # 這則很可能是詐騙，有幾個常見的詐騙特徵：…
```

每個技能的 README 都寫了完整的 API、回傳格式、限制和範例。

## 執行測試

```bash
pip install pytest numpy Pillow opencv-python av
python -m pytest            # 在 repo 根目錄執行全部測試（357 個）
python -m pytest skills/scam-check   # 只測一個技能
```

## 這些技能的共同原則

這些技能都來自小言 AI，寫法上有幾條共同原則：

- **不假裝成功。** 做不到就直接說做不到，並說明原因。例如降噪找不到穩定的噪音會拒絕；防手震試算後如果沒有明顯變穩，就不裁切；詐騙檢查不會宣稱任何東西是安全的。
- **數字由程式計算。** 平均、稅額、響度這些數字都由程式算，不交給語言模型心算。
- **不連網，保護隱私。** 除了對獎要下載中獎號碼，其他技能都在本機執行。使用者貼進來的訊息常常是他當天交出去最敏感的東西。

## 貢獻

歡迎提 issue 和 pull request，作法見 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## English

Fifteen self-contained skills taken out of **Xiaoyan AI** (小言 AI), a Windows computer-use assistant. Each folder under `skills/` is a small Python package with a README (Traditional Chinese, plus an English summary at the end), a runnable `example.py` and tests. None of them needs the rest of Xiaoyan or any AI service, and most run fully offline.

The skills cover:

- **Text and everyday tasks:** Taiwan scam-message signals, e-invoice QR parsing, messy Chinese numbers and statistics, lunar calendar and ROC dates, mortgage and income-tax estimates, spoken slip-of-the-tongue cleanup, API-key cleanup.
- **Audio:** BS.1770 loudness, spectral-gating denoise, video sound effects.
- **Video:** video stabilisation, script-to-subtitle alignment, numpy gl-transitions, confetti particles, text effects.

MIT licensed. Third-party notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
