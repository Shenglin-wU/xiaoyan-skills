"""Taiwan e-invoice (電子發票證明聯) QR codes read into invoices, plus an optional prize check."""

from . import lottery
from .einvoice import (from_record, is_left, is_right, items_text, parse_left,
                       period_label, read)
from .lottery import check as check_prize
from .lottery import fetch as fetch_winning_numbers
from .lottery import parse as parse_winning_numbers

__all__ = ["is_left", "is_right", "parse_left", "read", "period_label", "items_text",
           "from_record", "parse_winning_numbers", "fetch_winning_numbers", "check_prize",
           "lottery"]
