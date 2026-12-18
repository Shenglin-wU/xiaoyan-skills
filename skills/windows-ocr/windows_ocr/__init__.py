"""Read the text in a picture with Windows' built-in OCR, through PowerShell (no download)."""

from .ocr import (
    DEFAULT_LANGUAGE,
    available,
    compare,
    has_text,
    join_cjk,
    parse_output,
    read,
    read_lines,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "available",
    "compare",
    "has_text",
    "join_cjk",
    "parse_output",
    "read",
    "read_lines",
]
