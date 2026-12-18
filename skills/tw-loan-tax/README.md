# 台灣房貸試算與綜所稅估算（tw-loan-tax）

在本機用 Python 算房貸每月本息（含寬限期）和台灣綜合所得稅的估算值，不上網查、不靠 AI 心算。

> **重要：所得稅的結果只是「估算」，不是報稅建議。** 稅額標準是財政部公告的 **114 年度**（2025 年所得、2026 年 5 月申報）與 **115 年度**（2026 年所得、2027 年 5 月申報）的數字；115 年度的「基本生活費」尚未公告，暫用 114 年度的金額（213,000 元），結果會標註。正式報稅請以財政部報稅軟體與公告為準。

## 它能做什麼

**房貸**
- 等額本息每月應繳金額（標準年金公式，利率 0 也能算）。
- 寬限期：寬限期內只繳利息的月付金、期滿後的月付金、總利息、總繳金額。
- 總價 × 貸款成數 → 貸款金額與自備款。
- 用「萬」說金額：`12_500_000` → 「1,250 萬」。

**綜合所得稅**
- 薪資 + 其他所得，扣除免稅額（年滿 70 歲較高）、標準扣除額、薪資所得特別扣除額、基本生活費差額，套用累進稅率與累進差額。
- 已婚夫妻比較「合併計稅」「配偶薪資分開計稅」「本人薪資分開計稅」，取最低者（與報稅系統相同的做法）。
- 從「月薪 × 月數」或「年薪」估算，年度可以寫民國（115）或西元（2026）。

只用 Python 標準庫。

## 適合用在哪裡

- 房仲、代書、理財工具需要快速算月付金、自備款。
- 聊天機器人或語音助理被問「月薪 5 萬一年要繳多少稅」。
- 任何不希望讓 AI 模型自己算數字的地方：數字由程式算，模型只負責轉述。

## 安裝

把 `tw_loan_tax/` 資料夾放進你的專案即可，沒有相依套件（`requirements.txt` 是空的）。

## 快速開始

```python
import tw_loan_tax as t

r = t.compute(t.LoanTerms(price=12_500_000, ratio=0.8, annual_rate=0.021, years=30))
round(r.monthly_payment)              # 37464
t.in_wan(r.terms.down_payment)        # '250 萬'

tax = t.estimate_from_salary(year=115, monthly_salary=50_000)
tax["net_income"], tax["tax"]         # (136000, 6800)
```

執行範例：`python example.py`

## API 說明

### 房貸（`tw_loan_tax.loan_math`）

- `LoanTerms(price, ratio, annual_rate, years, grace_years=0)`
  `price` 總價（元）、`ratio` 貸款成數（0–1，八成 = 0.8）、`annual_rate` 年利率（0–1，2.1% = 0.021）、`years` 年限、`grace_years` 寬限期年數。屬性 `principal`（貸款金額）、`down_payment`（自備款）。
- `level_payment(principal, monthly_rate, months) -> float`
  等額本息月付。例：`level_payment(1_200_000, 0.0, 120)` → `10000.0`。`months <= 0` 回傳 0。
- `compute(terms) -> LoanResult`
  `LoanResult` 有 `monthly_payment`（寬限期後）、`grace_monthly_payment`（寬限期內，只繳息）、`total_interest`、`total_paid`、`notes`（有寬限期時提醒本金沒還）。`result.public()` 回傳四捨五入後的 dict，例如 `{'monthly_payment': 37464, 'down_payment': 2500000, 'loan_ratio': 80, ...}`。寬限期最多到總年限減 1 年。
- `in_wan(amount) -> str`：`in_wan(15_000)` → `'1.5 萬'`、`in_wan(9_999)` → `'9,999 元'`。
- `MAX_YEARS = 40`、`MAX_RATE = 0.30`：給呼叫端檢查輸入用的合理上限（`compute` 本身不檢查）。

### 綜所稅（`tw_loan_tax.income_tax`）

- `estimate(*, year, salary, other_income=0, married=False, spouse_salary=0, dependents=0, elderly=0) -> dict`
  `year` 是民國年度（必須在 `YEARS` 裡），金額是整數元／年；`dependents` 不含本人與配偶，`elderly` 是全戶年滿 70 歲人數。回傳例：
  `{'year': 115, 'filed_in': 2027, 'income_year': 2026, 'total_income': 600000, 'exemption': 101000, 'standard_deduction': 136000, 'salary_deduction': 227000, 'basic_living_difference': 0, 'basic_living_estimated': True, 'method': '合併計稅', 'net_income': 136000, 'tax': 6800, 'rate': 0.05}`
- `estimate_from_salary(*, year=None, monthly_salary=None, months=None, annual_salary=None, other_income=None, married=False, spouse_annual_salary=None, dependents=None, elderly=None, today=None) -> dict`
  依一般人的說法估算：沒說年終就是 12 個月；有年薪就用年薪；年度可用 115 或 2026，不給就是今年的所得年度。數字可以是含千分位逗號的字串。回傳 `estimate` 的結果，加上 `months` 與 `notes`（沒算進的項目、基本生活費是否為暫用值）。無法估算時丟出 `TaxInputError`，其 `code` 為 `"unknown_tax_year"`、`"bad_number"` 或 `"no_income"`。
- `bracket_tax(net, year: TaxYear) -> (tax, rate)`：所得淨額套累進稅率。例：`bracket_tax(610_000, YEARS[115])` → `(30500, 0.05)`。
- `current_tax_year(today=None) -> int`：今天的所得屬於哪個民國年度（2026 → 115）。
- `normalize_tax_year(year) -> int | None`：`2025` → `114`、`115` → `115`、`None` → `None`。
- `YEARS`：各年度的 `TaxYear`（免稅額、標準扣除額、薪資扣除額、基本生活費、稅率級距）。
- `NOT_COUNTED`：沒有計算的項目說明文字。

## 限制與注意事項

- **只是估算，不是稅務建議。** 只處理常見情況：薪資與其他所得、免稅額、標準扣除額、薪資特別扣除額、基本生活費差額、夫妻薪資分開計稅。**沒算**：列舉扣除額、房屋租金、幼兒學前、長照、身障、儲蓄投資等特別扣除額，以及勞退自提、股利分開計稅、最低稅負制。
- 只有 114、115 兩個年度的數字；其他年度會丟出 `unknown_tax_year`。每年財政部公告新數字後，需要在 `YEARS` 加一筆。
- 115 年度基本生活費尚未公告，暫用 114 年度的 213,000 元，結果的 `basic_living_estimated` 為 `True`。
- 房貸只算等額本息，不算等額本金、階梯利率、機動利率變動、手續費、保險。
- 金額單位一律是新台幣「元」。

## 執行測試

在專案根目錄：

```
python -m pytest skills/tw-loan-tax
```

或在本資料夾內：`python -m pytest`

## 出處與授權

本技能來自「小言 AI」專案，以 MIT 授權釋出。`estimate_from_salary` / `normalize_tax_year` 取自小言 AI 所得稅工具中不依賴其他模組的參數處理部分。稅額標準取自財政部公告的 114、115 年度數字。

## English summary

Local Taiwan money math with no dependencies. Mortgages: level-payment instalments, the interest-only grace period (寬限期) common in Taiwan, down payment, total interest, and amounts in 萬. Income tax (綜合所得稅): an **estimate** (not tax advice) from the Ministry of Finance figures for tax years 114 (2025 income, filed May 2026) and 115 (2026 income, filed May 2027; its basic living cost is not yet announced, so 114's is used and flagged), with exemptions, the standard and salary deductions, the basic-living-cost difference, progressive brackets, and for couples the cheapest of joint and separate salary taxation. Itemised and other special deductions are not modelled. Run the tests with `python -m pytest skills/tw-loan-tax`.
