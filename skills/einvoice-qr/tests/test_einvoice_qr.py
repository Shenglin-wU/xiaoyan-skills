"""The e-invoice QR parser, and the prize check (never on the network in tests)."""

from __future__ import annotations

import base64

import pytest

import einvoice_qr
from einvoice_qr import lottery

HEAD = "AB12345678" + "1151021" + "1234" + "00000064" + "0000006E" + "00000000" + "12345678" + "X" * 24


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """A test that reached the real site would fail here rather than go online."""
    def refuse(url):
        raise AssertionError(f"tests must not fetch {url}")
    monkeypatch.setattr(lottery, "_get", refuse)


# ---- ported from the source project's tests -------------------------------------------

def test_the_left_code_gives_number_date_seller_and_total():
    inv = einvoice_qr.parse_left(HEAD + ":**********:1:1:1:咖啡:2:55")
    assert inv["number"] == "AB12345678" and inv["date"] == "2026-10-21"
    assert inv["sales_amount"] == 100 and inv["total"] == 110 and inv["seller"] == "12345678"
    assert inv["items"] == [{"name": "咖啡", "quantity": 2, "unit_price": 55}]
    assert einvoice_qr.period_label(inv["roc_date"]) == "115年09-10月"


def test_names_in_big5_and_base64_are_read():
    big5 = (HEAD + ":**********:1:1:0:").encode("ascii") + "便當".encode("big5") + b":1:90"
    assert einvoice_qr.parse_left(big5.decode("latin-1"))["items"][0]["name"] == "便當"
    b64 = base64.b64encode("沙拉:1:120".encode("utf-8")).decode("ascii")
    inv = einvoice_qr.parse_left(HEAD + ":**********:1:1:2:" + b64)
    assert inv["items"] == [{"name": "沙拉", "quantity": 1, "unit_price": 120}]


def test_what_is_not_an_invoice_is_refused():
    assert einvoice_qr.parse_left("https://example.com/qr") is None
    assert einvoice_qr.parse_left(HEAD.replace("1151021", "1151399")) is None     # no 13th month
    assert einvoice_qr.parse_left(HEAD)["items"] == []                            # no item list printed


def test_items_that_did_not_fit_continue_in_the_right_code():
    found = einvoice_qr.read([HEAD + ":**********:1:2:1:咖啡:1:55", "**蛋糕:1:55"])
    assert [i["name"] for i in found[0]["items"]] == ["咖啡", "蛋糕"]
    assert einvoice_qr.items_text(found[0]["items"]) == "咖啡、蛋糕"


def test_two_receipts_in_one_photo_keep_their_own_items():
    a = HEAD + ":**********:1:2:1:咖啡:1:55"
    b = HEAD.replace("AB12345678", "CD87654321") + ":**********:1:2:1:便當:1:90"
    codes = [("**滷蛋:1:15", (1400, 300)), (b, (1000, 300)), ("**蛋糕:1:55", (400, 900)), (a, (100, 900))]
    found = {inv["number"]: [i["name"] for i in inv["items"]] for inv in einvoice_qr.read(codes)}
    assert found == {"AB12345678": ["咖啡", "蛋糕"], "CD87654321": ["便當", "滷蛋"]}


def test_an_item_cut_between_the_two_codes_is_joined():
    big5 = (HEAD + ":**********:1:2:0:").encode("ascii") + "牛奶:1:65:吐".encode("big5")
    right = b"**" + "司:2:40".encode("big5")
    inv = einvoice_qr.read([big5.decode("latin-1"), right.decode("latin-1")])[0]
    assert [(i["name"], i["quantity"]) for i in inv["items"]] == [("牛奶", 1), ("吐司", 2)]
    b64 = base64.b64encode("沙拉:1:120:湯:1:40".encode("utf-8")).decode("ascii")
    inv = einvoice_qr.read([HEAD + ":**********:1:2:2:" + b64[:10], "**" + b64[10:]])[0]
    assert [i["name"] for i in inv["items"]] == ["沙拉", "湯"]


# ---- added: each public function --------------------------------------------------------

def test_left_and_right_are_told_apart():
    assert einvoice_qr.is_left(HEAD) and not einvoice_qr.is_right(HEAD)
    assert einvoice_qr.is_right("**蛋糕:1:55") and not einvoice_qr.is_left("**蛋糕:1:55")
    assert not einvoice_qr.is_left("") and not einvoice_qr.is_right(None)


def test_utf8_bytes_returned_one_per_character_are_recovered():
    raw = (HEAD + ":**********:1:1:1:").encode("ascii") + "紅茶".encode("utf-8") + b":1:30"
    assert einvoice_qr.parse_left(raw.decode("latin-1"))["items"][0]["name"] == "紅茶"


def test_period_label_for_odd_and_even_months():
    assert einvoice_qr.period_label("1150105") == "115年01-02月"
    assert einvoice_qr.period_label("1151231") == "115年11-12月"


def test_items_text_shows_quantities_and_is_cut_short():
    items = [{"name": "咖啡", "quantity": 2}, {"name": "蛋糕", "quantity": 1}]
    assert einvoice_qr.items_text(items) == "咖啡×2、蛋糕"
    long = [{"name": "品項" * 10, "quantity": 1}] * 10
    text = einvoice_qr.items_text(long, limit=30)
    assert len(text) == 30 and text.endswith("…")


def test_a_record_read_from_mail_becomes_an_invoice():
    inv = einvoice_qr.from_record({"number": "ab-1234 5678", "date": "115/10/05",
                                   "total": "NT$1,250 元", "seller": "12-345-678",
                                   "items": "咖啡、蛋糕"})
    assert inv["number"] == "AB12345678" and inv["date"] == "2026-10-05"
    assert inv["roc_date"] == "1151005" and inv["total"] == 1250 and inv["seller"] == "12345678"
    assert inv["items"] == [{"name": "咖啡", "quantity": 1}, {"name": "蛋糕", "quantity": 1}]


@pytest.mark.parametrize("record", [
    {"number": "A1234567", "date": "2026-10-05", "total": 100},     # not 2 letters + 8 digits
    {"number": "AB12345678", "date": "2026-13-05", "total": 100},   # no 13th month
    {"number": "AB12345678", "date": "2026-10-05", "total": "多少"},  # no amount
    {"number": "AB12345678", "date": "昨天", "total": 100},
])
def test_a_guess_is_never_an_invoice(record):
    assert einvoice_qr.from_record(record) is None


# ---- the prize check --------------------------------------------------------------------

PAGE = """
<a class="etw-on" title="115年09-10月中獎號碼單">115年09-10月</a>
<td>特別獎</td><td>12345678</td>
<td>特獎</td><td>87654321</td>
<td>頭獎</td><td><span>11112</span> <span>222</span> 33334444 55556666</td>
<p>領獎期間自116年01月06日起至116年04月05日止</p>
"""


def test_the_numbers_page_is_parsed():
    period = einvoice_qr.parse_winning_numbers(PAGE)
    assert period == {"period": "115年09-10月", "special": "12345678", "grand": "87654321",
                      "first": ["11112222", "33334444", "55556666"],
                      "claim": "116年01月06日起至116年04月05日止"}
    assert einvoice_qr.parse_winning_numbers("<html>維護中</html>") == {}


def test_prizes_follow_the_printed_rules():
    period = einvoice_qr.parse_winning_numbers(PAGE)
    check = einvoice_qr.check_prize
    assert check("12345678", period)["prize"] == "特別獎"
    assert check("87654321", period)["prize"] == "特獎"
    assert check("11112222", period)["prize"] == "頭獎"
    assert check("91112222", period)["prize"] == "二獎"
    assert check("00000222", period)["prize"] == "六獎"
    assert check("AB 00000000", period) == {"won": False}
    assert check("222", period)["maybe"] is True and check("222", period)["won"] is None
    assert check("999", period)["won"] is False
    assert "8 位數字" in check("12", period)["note"]


def test_fetch_uses_the_given_getter_and_skips_unreadable_pages():
    seen = []

    def get(url):
        seen.append(url)
        if url.endswith("lastNumber.html"):
            raise OSError("offline")
        return PAGE

    periods = einvoice_qr.fetch_winning_numbers(get)
    assert len(seen) == 2 and [p["period"] for p in periods] == ["115年09-10月"]


def test_fetch_with_no_getter_goes_through_the_one_network_helper(monkeypatch):
    calls = []
    monkeypatch.setattr(lottery, "_get", lambda url: calls.append(url) or PAGE)
    assert len(einvoice_qr.fetch_winning_numbers()) == 2
    assert calls == list(lottery._PAGES)
