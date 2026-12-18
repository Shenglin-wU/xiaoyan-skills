"""The questions sent to the vision model together with the screenshot.

PROMPT and MARKED_PROMPT are .format(goal=...)'d, so their literal JSON braces are
doubled. LOADING_PROMPT is sent as it is.
"""

from __future__ import annotations

# The plain look: the model reads the screenshot and gives boxes on a 0-1000 scale.
PROMPT = (
    "你是畫面理解模組。看這張螢幕截圖（瀏覽器或桌面程式），找出與使用者目標相關、可點擊的目標。"
    "只回傳 JSON，格式：{{\"page_type\":\"...\",\"clickable_targets\":[{{\"id\":\"visual:001\","
    "\"label\":\"...\",\"role\":\"video_result|button|link|input|...\",\"bounds\":[x1,y1,x2,y2],"
    "\"confidence\":0.0,\"is_ad\":false,\"visible\":true}}],\"player_state\":{{\"visible\":false,"
    "\"playing\":false}}}}。bounds 一律用 0 到 1000 的比例座標"
    "（截圖左上角是 0,0、右下角是 1000,1000，x 是橫向、y 是縱向），不要用像素。排除廣告。"
    "使用者目標：{goal}"
)

# Set-of-Mark (the idea of microsoft/SoM, MIT): the screenshot carries numbered boxes drawn
# on controls the caller already knows; the model answers with the box's number, and the
# click uses that control's exact box instead of the model's guess at coordinates.
MARKED_PROMPT = (
    "你是畫面理解模組。這張螢幕截圖上，有些可操作的元素外面畫了紅框，框的左上角有白底數字編號。"
    "找出與使用者目標相關、可點擊的目標：有編號框的就回它的編號 mark；重要但沒有框的才回 bounds"
    "（0 到 1000 的比例座標，左上 0,0、右下 1000,1000）。只回傳 JSON，格式："
    "{{\"page_type\":\"...\",\"clickable_targets\":[{{\"mark\":3,\"label\":\"...\","
    "\"role\":\"video_result|button|link|input|...\",\"confidence\":0.0,\"is_ad\":false}}],"
    "\"player_state\":{{\"visible\":false,\"playing\":false}}}}。"
    "label 寫你在畫面上看到它是什麼（框裡的字或圖示的意思）。排除廣告。使用者目標：{goal}"
)

# "Is the main content still a loading / skeleton screen?" (a yes/no look).
LOADING_PROMPT = (
    "這張截圖的『主要內容區』是否仍在載入中（顯示灰色骨架/佔位方塊、實際內容尚未出現）？"
    "只回 JSON：{\"loading\": true} 或 {\"loading\": false}。"
)
