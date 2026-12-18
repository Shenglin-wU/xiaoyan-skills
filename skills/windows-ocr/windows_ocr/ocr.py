"""Read the text in a picture with Windows' own OCR (no download, nothing uploaded).

Windows 10/11 ship an OCR engine (Windows.Media.Ocr). It is called here through
PowerShell and the WinRT bridge, so no Python OCR package and no model download is
needed. Small text is read better when the picture is enlarged first, so the picture
is enlarged 2x before recognition (unless it is already very large).

Off Windows every function answers honestly that OCR is not available here
(`read` gives ``{"ok": False, "reason": "not_windows"}``, `read_lines` gives None);
nothing raises and nothing pretends to have read an empty picture.

The comparison helpers (`compare`, `has_text`) are useful as a check after an image
was processed: read the words before and after, and say which lines differ instead of
promising the text is intact.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

_SCRIPT = r"""
param([string]$Image, [string]$Out, [double]$Scale = 2.0, [string]$Language = "zh-Hant-TW")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, $type) {
    $task = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))
    $task.Wait(-1) | Out-Null
    $task.Result
}
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Media, ContentType = WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime] | Out-Null
$engine = $null
if ($Language) {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language $Language))
}
if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if ($null -eq $engine) { throw "no_ocr_language" }
$tmpBase = [System.IO.Path]::GetTempFileName()
$tmp = $tmpBase + ".png"
$stream = $null
try {
    $src = [System.Drawing.Image]::FromFile($Image)
    $w = [int]($src.Width * $Scale); $h = [int]($src.Height * $Scale)
    $big = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($big)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawImage($src, 0, 0, $w, $h)
    $big.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $big.Dispose(); $src.Dispose()
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = @()
    foreach ($line in $result.Lines) { $lines += $line.Text }
    $tag = [string]$engine.RecognizerLanguage.LanguageTag
    ConvertTo-Json -InputObject @{ lines = $lines; language = $tag } -Depth 3 | Out-File -FilePath $Out -Encoding utf8
} finally {
    if ($null -ne $stream) { $stream.Dispose() }
    Remove-Item $tmp -ErrorAction SilentlyContinue
    Remove-Item $tmpBase -ErrorAction SilentlyContinue
}
"""

# Windows OCR reads a big picture slowly when it is enlarged; past this it is read as is.
_MAX_ENLARGED_PX = 40_000_000

DEFAULT_LANGUAGE = "zh-Hant-TW"


def available() -> bool:
    """True on Windows, where the built-in OCR engine can be asked. Whether an OCR
    language is installed is only known when `read` is tried (reason ``no_ocr_language``)."""
    return os.name == "nt"


# Windows OCR returns a Chinese line with a space between every two characters
# (「你 的 帳 號」): it treats each character as a word. A phrase search over what OCR
# read then misses it. The spaces are taken out where OCR reads, once, for every caller.
_CJK_GAP_RE = re.compile(r"(?<=[　-鿿＀-￯])\s+(?=[　-鿿＀-￯])")


def join_cjk(line: str) -> str:
    """A line as it was written: no space between two Chinese (full-width) characters.
    Spaces between Latin words and numbers stay."""
    return _CJK_GAP_RE.sub("", str(line or "")).strip()


def parse_output(data) -> list[str]:
    """The cleaned lines from the JSON the PowerShell script writes.

    PowerShell unwraps a one-element list into a plain string, and an empty result may
    come back as null; both are handled. Blank lines are dropped."""
    if not isinstance(data, dict):
        return []
    lines = data.get("lines") or []
    if isinstance(lines, str):
        lines = [lines]
    out = []
    for item in lines:
        text = join_cjk(item if isinstance(item, str) else str(item))
        if text:
            out.append(text)
    return out


def _scale_for(path: Path) -> Optional[float]:
    from PIL import Image

    try:
        with Image.open(path) as im:
            px = im.width * im.height
    except Exception:  # noqa: BLE001 - not a picture is a reason, never a crash
        return None
    return 2.0 if px * 4 <= _MAX_ENLARGED_PX else 1.0


def read(path, *, language: str = DEFAULT_LANGUAGE, timeout: float = 90.0) -> dict:
    """Read the text in a picture.

    Returns ``{"ok": True, "lines": [...], "language": "zh-Hant-TW"}`` (the language the
    engine actually used), or ``{"ok": False, "reason": ..., "lines": None}`` where the
    reason is one of ``not_windows``, ``not_an_image``, ``no_ocr_language``, ``timeout``,
    ``ocr_failed``. An empty ``lines`` list with ``ok`` True means the engine ran and
    found no text."""
    if not available():
        return {"ok": False, "reason": "not_windows", "lines": None}
    path = Path(path)
    scale = _scale_for(path)
    if scale is None:
        return {"ok": False, "reason": "not_an_image", "lines": None}
    with tempfile.TemporaryDirectory(prefix="windows_ocr_") as tmp:
        script = Path(tmp) / "ocr.ps1"
        script.write_text(_SCRIPT, encoding="utf-8-sig")
        out = Path(tmp) / "out.json"
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                 "-Image", str(path.resolve()), "-Out", str(out), "-Scale", str(scale),
                 "-Language", str(language or "")],
                capture_output=True, timeout=timeout,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return {"ok": False, "reason": "timeout", "lines": None}
        except Exception:  # noqa: BLE001 - PowerShell missing or blocked
            return {"ok": False, "reason": "ocr_failed", "lines": None}
        if not out.exists():
            err = (proc.stderr or b"").decode("utf-8", "replace") + \
                  (proc.stdout or b"").decode("utf-8", "replace")
            reason = "no_ocr_language" if "no_ocr_language" in err else "ocr_failed"
            return {"ok": False, "reason": reason, "lines": None}
        try:
            data = json.loads(out.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            return {"ok": False, "reason": "ocr_failed", "lines": None}
    return {"ok": True, "lines": parse_output(data), "language": str(data.get("language") or "")}


def read_lines(path, *, language: str = DEFAULT_LANGUAGE, timeout: float = 90.0) -> Optional[list[str]]:
    """The lines of text Windows OCR reads in the picture; None when OCR could not be
    run here (not Windows, no OCR language, not a picture, a failure)."""
    result = read(path, language=language, timeout=timeout)
    return result["lines"] if result["ok"] else None


def _plain(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def compare(before: list[str], after: list[str]) -> dict:
    """How alike the text read from two pictures is, and the lines that differ.

    ``similarity`` is 0..1 over all characters (spaces ignored); ``lines_changed`` are
    lines of `before` not found in `after`, ``lines_new`` the other way round, and
    ``pairs`` puts each changed line beside the most similar line of `after` - a blurred
    original is often what was misread, and only the pair shows it."""
    before, after = list(before or []), list(after or [])
    a, b = _plain("".join(before)), _plain("".join(after))
    ratio = difflib.SequenceMatcher(None, a, b).ratio() if (a or b) else 1.0
    gone = [ln for ln in before if _plain(ln) and _plain(ln) not in b]
    new = [ln for ln in after if _plain(ln) and _plain(ln) not in a]
    pairs = []
    for ln in gone:
        best = max(after, key=lambda x: difflib.SequenceMatcher(None, _plain(ln), _plain(x)).ratio(),
                   default="")
        pairs.append((_plain(ln), _plain(best)))
    return {"chars_before": len(a), "chars_after": len(b), "similarity": round(ratio, 3),
            "lines_changed": gone[:5], "lines_new": new[:5], "pairs": pairs[:5]}


def has_text(lines: Optional[list[str]], *, min_chars: int = 4) -> bool:
    """Enough words in a picture to call it a text image (poster, flyer, slide)."""
    return bool(lines) and len(_plain("".join(lines))) >= min_chars
