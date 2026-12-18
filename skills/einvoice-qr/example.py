"""Demo: read a Taiwan e-invoice from its two QR code texts, then check it against
made-up winning numbers (no network: the numbers page is given here)."""

import sys

# Chinese output on a Windows console that is not set to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from einvoice_qr import check_prize, items_text, parse_winning_numbers, period_label, read

# What a QR decoder (e.g. OpenCV) would hand back for the left and right codes.
LEFT = ("AB12345678" + "1151021" + "1234" + "00000064" + "0000006E" + "00000000"
        + "12345678" + "X" * 24 + ":**********:1:2:1:咖啡:2:55")
RIGHT = "**蛋糕:1:55"

invoice = read([LEFT, RIGHT])[0]
print("發票號碼：", invoice["number"])
print("日期：", invoice["date"], "（期別", period_label(invoice["roc_date"]) + "）")
print("總金額：", invoice["total"], "元，賣方統編：", invoice["seller"])
print("品項：", items_text(invoice["items"]))

# A made-up numbers page in the shape of the Ministry of Finance's; call
# fetch_winning_numbers() instead to read the real one (that goes online).
PAGE = ('<a class="etw-on" title="115年09-10月中獎號碼單"></a>特別獎 99999999 特獎 88888888 '
        '頭獎 11112678 22223333 44445555')
period = parse_winning_numbers(PAGE)
print("對獎（", period["period"], "）：", check_prize(invoice["number"], period))
