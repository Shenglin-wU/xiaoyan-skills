# 貢獻方式

**中文** | [English](CONTRIBUTING.en.md)

歡迎回報問題（issue）和提交修改（pull request）。

## 每個技能的資料夾長這樣

```
skills/<技能名稱>/
  README.md          繁體中文說明
  README.en.md       完整英文說明
  requirements.txt   這個技能用到的套件（只用標準函式庫時是空檔）
  conftest.py        空檔，讓 pytest 能從這個資料夾匯入套件
  example.py         可以直接執行的範例
  <套件名稱>/         Python 套件
  tests/             測試
```

## 規則

1. 每個技能都要能獨立使用，不能 import 其他技能。
2. 新增或修改功能時一併補測試；`python -m pytest skills/<技能名稱>` 要全部通過。
3. 範例和測試只用虛構資料（王小明、0912-345-678、範例店家），不要放真實的人名、電話、地址或金鑰。
4. 用到第三方程式碼或素材時，保留原授權聲明，並登記在 `THIRD_PARTY_NOTICES.md`。
5. README（中文）和 README.en.md（英文）都要寫清楚：做什麼、怎麼裝、怎麼用、每個函式的參數和回傳值、做不到什麼。
