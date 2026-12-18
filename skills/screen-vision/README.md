# 讓視覺模型在截圖上找到要點的地方（screen-vision）

**中文** | [English](README.en.md)

把一張螢幕截圖交給任何一個看得懂圖片的 AI 模型，問它「要完成這件事該點哪裡」，再把模型的回答變成螢幕上真正的座標。這個套件**只負責看和算，不會點擊任何東西**。

## 它能做什麼

### 整個流程

```
截圖 ──► 畫上編號框 ──► 問模型 ──► 讀回答、變成目標 ──► 挑一個目標 ──► 換算成螢幕座標
        (marks_for,     (你的 ask    (observe)            (select_target)   (screen_point)
         draw_marks)     函式)
```

1. **截圖**：你自己截，或用附的 `capture_window(hwnd)` / `capture_screen()`。同時記下截圖的位置資訊（截圖左上角在螢幕上的哪裡、截了多大、圖片本身多大）。
2. **畫上編號框（Set-of-Mark）**：如果你已經知道畫面上有哪些按鈕、連結、輸入框（例如從 Windows 的協助工具介面 UI Automation、網頁的 DOM 讀到），`marks_for` 把它們的螢幕座標換成截圖上的像素，`draw_marks` 在截圖上畫紅框並編號 1、2、3…。
3. **問模型**：`observe` 把（有編號的）截圖和問題交給**你提供的** `ask(提示文字, PNG位元組) -> 回答文字` 函式。任何視覺模型都可以：Gemini、OpenAI、Claude、自己架的模型都行。
4. **讀回答**：模型回 JSON。有編號框時，模型只要回「第 3 號」，套件就直接用那個控制項**自己的框**，不靠模型猜座標；沒框的目標，模型回 0～1000 的比例座標，套件換成截圖像素。編號那一輪的回答讀不懂時，會自動改用不畫框的問法再問一次。
5. **挑目標**：`select_target` 排除廣告、Shorts、失效的結果、看不見或信心太低的目標，以及你已經試過失敗的目標，挑出最好的一個；點了沒反應就 `RejectedTargets.reject(id)`，再挑下一個。
6. **換算成螢幕座標**：`screen_point(target, capture)` 算出目標中心在螢幕上的絕對座標（含截圖位置、縮放、副螢幕在主螢幕左邊時的負座標）。要不要點、用什麼點，由你決定。

### 其他功能

- **讀模型的 JSON**：回答前後夾雜文字、JSON 寫壞、欄位缺漏都不會讓程式出錯；讀不懂就回「沒有目標」。
- **Windows DPI 處理**：`prepare_process()` 讓程式在 125% / 150% 縮放的螢幕上，視窗位置和截圖用同一套像素；也有實體像素與邏輯座標互換的小工具。非 Windows 系統也能匯入，這些函式會誠實回報「不是 Windows」。
- **錯誤分類**：模型呼叫失敗時，分成金鑰無效、額度用完、請求過多、回了空結果、連線問題，並附一句中文說明。
- **頁面還在載入嗎**：`is_loading` 問模型主要內容是不是還在顯示灰色骨架；`capture_until_ready` 等它載完再判斷（有次數上限）。
- **選用的 Gemini 幫手**：`gemini_ask(api_key, model)` 只用 Python 內建的 urllib 呼叫 Google Gemini 的 REST API，不必安裝 Google 的套件。

## 適合用在哪裡

- 自己寫的電腦操作 AI 代理人（computer-use agent），需要「看圖找按鈕」的那一步。
- 自動化測試：在沒有穩定元素選擇器的畫面（Canvas、遊戲、遠端桌面、舊程式）上找按鈕。
- 任何已經有一部分 UI 資訊、又想讓視覺模型補足的地方：有編號框時，點的位置就是控制項本身的框，比讓模型猜座標準確。

## 安裝

```bash
pip install -r requirements.txt
```

只需要 `Pillow>=10`（Python 3.10 以上）。把 `screen_vision/` 資料夾放進你的專案即可匯入。`capture_window` 只能在 Windows 上用；`capture_screen` 在 Windows 和 macOS 可用（Pillow ImageGrab 的限制）。

## 快速開始

```python
import json
from screen_vision import marks_for, observe, select_target, screen_point

# 1. 截圖：一個左上角在螢幕 (200, 100) 的視窗，原尺寸截下 800x600
#    shot 可以是檔案路徑、PNG/JPEG 位元組或 PIL 圖片
shot = "screenshot.png"
capture = {"origin": (200, 100), "size": (800, 600), "image_size": (800, 600)}

# 2. 已知的控制項（螢幕座標）-> 截圖上的編號框
controls = [
    {"role": "button", "name": "搜尋", "bounds": [220, 120, 340, 160]},
    {"role": "button", "name": "設定", "bounds": [840, 120, 960, 160]},
    {"role": "button", "name": "登出", "bounds": [840, 620, 960, 670]},
]
marks = marks_for(controls, capture)

# 3. 你的視覺模型：收到提示文字和 PNG，回傳模型的文字回答
def my_model(prompt: str, png: bytes) -> str:
    ...  # 呼叫你用的模型；這裡假裝它回答「第 2 號」
    return json.dumps({"clickable_targets": [{"mark": 2, "label": "齒輪圖示", "confidence": 0.92}]})

obs = observe(shot, my_model, marks=marks, goal="打開設定")

# 4. 挑目標，換算成螢幕座標（點擊由你自己做）
target = select_target(obs["clickable_targets"])
print(target["bounds"], screen_point(target, capture))   # [640, 20, 760, 60] (900, 140)
```

用 Gemini（自備金鑰、自付費用）：

```python
from screen_vision import capture_window, gemini_ask, observe

cap = capture_window(hwnd)                         # Windows：只截這個視窗
ask = gemini_ask(api_key="你的金鑰", model="你帳號可用的視覺模型名稱")
obs = observe(cap["png"], ask, goal="按下儲存")
```

執行範例（離線、用假模型）：`python example.py`

## API 說明

座標規則：`bounds` 一律是 `[x1, y1, x2, y2]`；`observe` 回傳的是**截圖像素**，`screen_point` 才換成**螢幕座標**。位置資訊 `capture` 的格式：

```python
{"origin": (左, 上),       # 截圖左上角在螢幕上的座標（副螢幕可能是負數）
 "size": (寬, 高),         # 截的範圍，螢幕像素
 "image_size": (寬, 高)}   # 圖片本身的像素（縮小過就和 size 不同）
```

### `observe(image, ask, marks=None, goal="") -> dict`

- `image`：檔案路徑、PNG/JPEG 位元組或 PIL 圖片（一律轉成 PNG 再交給模型）。
- `ask`：`ask(prompt_text, png_bytes) -> str`，你的模型。丟出例外也沒關係，會變成錯誤原因。
- `marks`：`[{"bounds": [...], "name": "..."}]`（截圖像素），至少 3 個（`MIN_MARKS`）才畫編號框，最多 60 個（`MAX_MARKS`）。
- `goal`：要完成的事，一句話。
- 回傳：

```python
{"available": True, "reason": "ok_marked",          # 或 "ok"（沒畫框的問法）
 "page_type": "settings_page",
 "clickable_targets": [{"id": "mark:002", "label": "齒輪圖示", "role": "button",
                        "bounds": [640, 20, 760, 60], "confidence": 0.92,
                        "is_ad": False, "visible": True, "marked": True}],
 "player_state": {"visible": False, "playing": False},
 "marks_used": 3}                                    # 只有畫框時才有
```

失敗時 `available` 為 `False`，`reason` 是 `vision_call_failed`（模型沒回東西或出錯，`error` 欄有 `{"reason", "message"}`）或 `no_screenshot:...`（圖片讀不了）。`marked` 為 `True` 表示框是控制項自己的，`False` 表示是模型估的。

### `marks_for(controls, capture, *, limit=60, roles=MARKABLE) -> list[dict]`

把已知控制項（螢幕座標，`{"role", "name", "bounds", "visible"}`）換成截圖像素的編號框。只留可操作的種類（button、link、edit、checkbox、tab、listitem…，大小寫不拘）、看得見、裁到圖片範圍內後每邊至少 8 像素的；由上而下（每 20 像素一列）、由左而右排序。位置資訊不能用時回傳 `[]`。

例：`marks_for([{"role": "button", "name": "發佈", "bounds": [1100, 700, 1200, 740]}], {"origin": (1000, 500), "size": (800, 600), "image_size": (400, 300)})` → `[{"bounds": [50, 100, 100, 120], "name": "發佈", "role": "button"}]`

### `draw_marks(png_bytes, marks) -> bytes | None`

在截圖上畫紅框和白底紅字編號，回傳 PNG 位元組；圖片讀不了時回 `None`。

### `parse_answer(text) -> dict`、`marked_targets(text, marks, size) -> dict | None`

讀模型的回答（`observe` 內部用；想自己組流程時可單獨用）。`parse_answer` 保留模型寫的 0～1000 座標，座標不是 4 個數字就變成 `None`；`marked_targets` 把編號換成控制項的框、不存在的編號丟掉，什麼都讀不到時回 `None`。

### `to_pixels(box, size) -> list`

0～1000 比例座標換成圖片像素（超出範圍會夾到 0～1000）。例：`to_pixels([400, 500, 600, 620], (1696, 1026))` → `[678, 513, 1018, 636]`

### `select_target(targets, *, prefer_roles=None, rejected_ids=None, exclude_shorts=True, min_confidence=0.5, experience=None)`、`rank(...)`

`rank` 回傳排好的可用目標（最好的在前），`select_target` 回傳第一個或 `None`（**不會亂猜**）。排除：廣告（`is_ad` 或 role 是 ad/sponsored…）、`is_dead` / `unplayable`、`visible` 為 `False`、信心低於 `min_confidence`、Shorts（可關）、`rejected_ids` 裡的。`prefer_roles` 依順序優先；`experience(target) -> -1～1` 是選用的經驗加權（以前失敗過的往下排）。

### `RejectedTargets`、`click_point(target)`

`RejectedTargets().reject(id)` 記下這次任務失敗過的目標，`.ids` 交給 `rejected_ids`。`click_point` 回傳框的中心（截圖像素）。

### `screen_point(target_or_point, capture=None) -> (x, y) | None`、`map_point(...)`、`target_to_screen(...)`

把目標（框的中心）或一個點 `[x, y]` 從截圖像素換成螢幕座標。沒有位置資訊時視為「截圖就是整個螢幕」。例：`screen_point({"bounds": [10, 10, 30, 30]}, {"origin": (100, 100), "size": (800, 600), "image_size": (800, 600)})` → `(120, 120)`

### DPI：`prepare_process()`、`awareness()`、`process_dpi_aware()`、`dpi_for_window(hwnd)`、`scale_factor(dpi)`、`to_physical(x, y, dpi)`、`to_logical(x, y, dpi)`

`prepare_process()` 讓整個程式變成「每個螢幕各自 DPI」模式並回報 `{"before", "after", "ok"}`；請在程式一開始、讀螢幕之前呼叫一次。`scale_factor(144)` → `1.5`；`to_physical(100, 200, 120)` → `(125, 250)`。非 Windows 時回傳 `False` / `None` / `96`。

### 截圖（選用）：`capture_window(hwnd)`、`capture_screen(all_screens=True)`、`window_rect(hwnd)`

用 Pillow ImageGrab 截圖，回傳 `{"ok": True, "image", "png", "origin", "size", "image_size"}`，失敗時 `{"ok": False, "reason": "..."}`。會先呼叫 `prepare_process()`。只讀畫面，不移動、不點擊視窗；被其他視窗蓋住的部分也會被截進去。

### `gemini_ask(api_key, model, *, timeout=30.0, retries=1, ssl_context=None)`（選用）

回傳一個可以交給 `observe` 的 `ask`。金鑰放在 `x-goog-api-key` 標頭，不放在網址裡。伺服器暫時錯誤（5xx）和「回了空結果」會重試 `retries` 次；金鑰錯、請求過多（4xx）不重試，直接丟出例外（`observe` 會把它變成錯誤原因）。

### 其他

- `is_loading(image, ask) -> bool`：主要內容還在載入嗎？任何失敗都回 `False`（等待只能延後判斷，不能卡住流程）。
- `capture_until_ready(capture_fn, loading_fn, *, max_waits=2, wait_fn=None)`：還在載入就等一下再截，最多 `max_waits` 次。
- `classify_vision_error(exc) -> {"reason", "message"}`：`insufficient_balance`、`invalid_key`、`quota`、`empty_vision_response`、`vision_sdk_or_transport_error`。
- `PROMPT`、`MARKED_PROMPT`、`LOADING_PROMPT`：送給模型的中文提示（前兩個要 `.format(goal=...)`）。

## 限制與注意事項

- **模型會看錯。** 它可能指錯按鈕、把廣告當結果、估錯座標。點下去之後一定要再看一次畫面，確認真的發生了你要的事；沒效果就 `reject` 換下一個。
- **這個套件不會點擊、不會打字。** 它只給你一個座標；真正的點擊（以及點之前確認那個位置是對的視窗、沒被擋住）是你的程式要做的事。
- 有編號框時最準：點的是控制項自己的框。沒有框時，位置是模型估的 0～1000 比例座標，小按鈕可能偏一點。
- 用 `gemini_ask` 或任何雲端模型時，**截圖會被傳到那家服務**。不要拿含有密碼、驗證碼、個資的畫面去問；金鑰要自己申請，使用費用自己付。模型名稱會變動，請以 Google 的文件為準。
- 提示文字是繁體中文，要求模型只回 JSON；大多數視覺模型都能照做，但不保證每次格式都對（讀不懂時回傳沒有目標）。
- Windows 上若沒有先 `prepare_process()`，在 125% / 150% 縮放下，視窗位置和截圖可能是兩套不同的像素，算出來的點會偏。
- `capture_screen` 的多螢幕截圖、負座標原點只在 Windows 上處理。
- 與原始碼的差異：
  - 原本 `observe` 讀檔案路徑、內建呼叫 Gemini；這裡改成由呼叫者提供 `ask`，任何模型都能用，Gemini 變成選用的 `gemini_ask`。
  - 原本 `marks_for` 直接從 Windows UI Automation 讀控制項；這裡改成由你傳入控制項清單（任何來源都可以）。
  - 原本只用在小言自己情境的欄位與規則（社群頁的 own_profile 判斷、不能把社群畫面送給模型的限制、追蹤紀錄）沒有帶過來；提示中的「排除 Shorts」也拿掉了（`select_target` 仍可排除 Shorts）。
  - `parse_answer` 會把不是 4 個數字的座標變成 `None`（原本會原樣保留），信心值寫壞時當 0。
  - 呼叫模型失敗時，原本只記在模組的全域變數裡，這裡直接放在回傳的 `error` 欄。

## 執行測試

```bash
python -m pytest skills/screen-vision     # 從 repo 根目錄
python -m pytest                          # 在 skills/screen-vision 資料夾內
```

測試用假的模型函式和假的網路回應，不會連網、不會呼叫任何 AI 服務、不會操作滑鼠鍵盤。

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。原始模組為 `app/browser/vision_observer.py`、`app/browser/vision/prompts.py`、`app/browser/vision/errors.py`、`app/browser/page_visual_observer.py`（`marks_for`）、`app/browser/visual_element_locator.py`、`app/desktop/dpi_scaling.py`、`app/desktop/screen_coordinate_mapper.py`。在截圖上畫編號框讓模型回答編號的做法，參考了 Microsoft 的 Set-of-Mark（SoM，MIT 授權）的想法，沒有複製它的程式碼。
