# Xiaoyan AI Skills (xiaoyan-skills)

[中文](README.md) | **English**

This repository collects 19 skills taken out of **Xiaoyan AI** (小言 AI). Each one can be used on its own. Xiaoyan AI is an assistant that operates a Windows computer on the user's behalf; its complete source code is in [xiaoyan-ai](https://github.com/Shenglin-wU/xiaoyan-ai).

Each skill lives in its own folder under `skills/`. Every folder has:

- a Chinese README (`README.md`) and a full English README (`README.en.md`)
- a runnable example (`example.py`)
- tests

To use a skill you do not need to install Xiaoyan, and you do not need any of the other skills. Most skills use only the Python standard library or numpy, and **make no network requests and call no AI service** (screen-vision is the exception: it sends a screenshot to the vision model you choose).

Licence: MIT (see [LICENSE](LICENSE)). A few skills include third-party code or assets. Their licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and in each skill's README.

## The skills

### Text and everyday tasks (standard library only)

| Skill | What it does |
|---|---|
| [scam-check](skills/scam-check) | Looks for the signs of common Taiwanese scams in a text message, a LINE message or a link, and says why each one is suspicious. It covers fake parcel notices, fake bank "cancel the instalment plan" calls, fake police or prosecutors, investment groups, requests for one-time codes, lookalike domains and shortened links. **It never says "this is safe".** |
| [einvoice-qr](skills/einvoice-qr) | Parses the two QR codes on a Taiwanese e-invoice (電子發票) and returns the number, date, amount, tax IDs (統編) and items. It handles Big5, UTF-8 and Base64 item lists. It can also check the invoice against the winning numbers published by the Ministry of Finance. |
| [zh-messy-numbers](skills/zh-messy-numbers) | Reads numbers written the messy ways people write them in Taiwan, such as 「1,200 元」, 「35.2萬」, 「1億2000萬」 and 「十二」. It then computes the mean, median and grouped statistics in code, so no language model does the arithmetic. |
| [tw-lunar-calendar](skills/tw-lunar-calendar) | Converts solar (Gregorian) dates to lunar dates offline, finds the date of a festival, and reads ROC-calendar dates (民國) such as 「民國115年3月5日」. |
| [tw-loan-tax](skills/tw-loan-tax) | Computes monthly mortgage payments, with an optional interest-only period, and estimates Taiwan's personal income tax (綜合所得稅). The tax figure is an estimate, not tax advice. |
| [spoken-cleanup](skills/spoken-cleanup) | Tidies up text that came out of speech recognition. It removes fillers such as 「嗯、呃、那個」 ("um, er, like") and applies the speaker's own corrections, so 「三點，不對，四點」 ("three o'clock, no, four") becomes 「四點」. The result only ever contains words the speaker actually said. |
| [api-key-cleaner](skills/api-key-cleaner) | Cleans up an AI API key that someone pasted (Gemini, OpenAI, Claude, OpenRouter). When the wrong thing was pasted, it says what was pasted instead. When a provider refuses the key, it turns the error into one plain sentence. |

### Audio

| Skill | What it does |
|---|---|
| [audio-loudness](skills/audio-loudness) | Measures integrated loudness (LUFS) as defined by ITU-R BS.1770 / EBU R128, and brings a whole mix to a target loudness. The measurement is verified against the EBU Tech 3341 test signals. |
| [audio-denoise](skills/audio-denoise) | Uses spectral gating to turn down steady background noise, such as air conditioning, fans and hiss, while leaving the voice alone. If there is no steady noise to learn from, it refuses and says why. |
| [video-sound-fx](skills/video-sound-fx) | Sound effects that video editors use often. Whoosh, swish and riser are synthesised in code. Pop, ding, tick and impact are bundled CC0 recordings. It also includes tools for mixing the effects in and rules for how far apart and how many there should be. |

### Video and images

| Skill | What it does |
|---|---|
| [video-stabilize](skills/video-stabilize) | Steadies hand-held footage. Before cropping, it runs a trial and only changes the picture if the result is really steadier. Footage that is already steady is copied unchanged. |
| [script-subtitle-align](skills/script-subtitle-align) | When a video has a written script, the subtitles use the script's correct words and the timings that speech recognition heard. |
| [gl-transitions-numpy](skills/gl-transitions-numpy) | Ten transitions from gl-transitions, rewritten in numpy and OpenCV so they need no GPU. |
| [confetti-particles](skills/confetti-particles) | Draws a confetti burst or a sparkle on a video frame. The same moment always gives the same picture, so any single frame can be computed on its own. |
| [text-effects](skills/text-effects) | Lettering effects: variety-show style, neon, gradient, 3D extrude, sticker, glow, white with a black edge, and a moving gleam. There is no colour box behind the letters, so they stay readable over any picture. |

### Vision (understanding the screen)

| Skill | What it does |
|---|---|
| [screen-vision](skills/screen-vision) | Lets an AI model understand a screenshot and find where to click. It draws numbered marks on the screenshot for the model to refer to (Set-of-Mark), turns the model's 0–1000 coordinates into real screen pixels (handling DPI scaling), and picks the best target while leaving out ads. You choose the vision model: pass in your own function, or use the bundled Gemini helper. **It only looks and calculates; it never clicks.** |
| [windows-ocr](skills/windows-ocr) | Reads Chinese and English text in a picture with the OCR built into Windows 10/11. Nothing to install and nothing is uploaded. |
| [face-blur](skills/face-blur) | Pixelates faces in pictures and videos with the face detector built into Windows. It reports how many frames were checked and how many had faces, and never claims every face was found. |
| [image-enhance](skills/image-enhance) | Makes blurry or small posters, flyers and photos printable. It really adds pixels, saves at 300 DPI, and can size the output to a print size in centimetres. It uses no generative AI, so the words on a poster are never rewritten. |

## How to use

You need Python 3.10 or later. Using `scam-check` as an example:

```bash
git clone https://github.com/Shenglin-wU/xiaoyan-skills.git
cd xiaoyan-skills/skills/scam-check
pip install -r requirements.txt     # this skill uses only the standard library, so the file is empty
python example.py
```

To use a skill in your own program, the simplest way is to copy the skill's package folder (for example `scam_check/`) into your project:

```python
from scam_check import analyse, summarise

result = analyse("您的包裹地址不完整無法配送，請立即點擊 http://bit.ly/xxq 補填資料")
# "Your parcel address is incomplete and cannot be delivered; click the link now to fill it in"
print(result["risk"])     # elevated
print(summarise(result))  # 這則很可能是詐騙，有幾個常見的詐騙特徵：… ("This is very likely a scam; it has several common signs: …")
```

Each skill's README documents the full API, the return formats, the limits and examples.

## Running the tests

```bash
pip install pytest numpy Pillow opencv-python av
python -m pytest            # all tests from the repository root (444)
python -m pytest skills/scam-check   # one skill only
```

## Principles shared by these skills

These skills come from Xiaoyan AI and follow its rules:

- **Never pretend to succeed.** If something cannot be done, the skill says so and says why. Denoise refuses when there is no steady noise to learn from. Stabilisation does not crop when the trial shows no clear gain. The scam check never claims that anything is safe.
- **Numbers are computed in code.** Averages, tax and loudness are calculated by the program. A language model is never asked to do the arithmetic in its head.
- **Offline and private.** Everything runs on your own machine, except the e-invoice prize check, which downloads the winning numbers, and screen-vision, which sends a screenshot to the vision model you choose. A message someone pastes in is often the most sensitive thing they hand over all day.

## Contributing

Issues and pull requests are welcome, in English or Chinese. See [CONTRIBUTING.en.md](CONTRIBUTING.en.md).
