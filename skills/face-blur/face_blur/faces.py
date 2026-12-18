"""A mosaic over the faces in a picture or a film, found by Windows' own face detector.

Nothing is downloaded or uploaded: Windows.Media.FaceAnalysis.FaceDetector ships with
Windows 10/11 and runs on the computer, called once through PowerShell for a whole
batch of pictures. (A typical OpenCV wheel carries no face model, so it is not used.)

A film is sampled every 0.2 s; a frame between two samples covers the faces of both,
each box widened, so a face that moves between samples stays covered. What the
detector cannot see - a profile, a face far away, one half hidden - is not covered,
and the result says how many samples had faces rather than promising every face.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from typing import Optional

_SCRIPT = r"""
param([string]$List, [string]$Out)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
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
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.FaceAnalysis.FaceDetector, Windows.Media, ContentType = WindowsRuntime] | Out-Null
$detector = Await ([Windows.Media.FaceAnalysis.FaceDetector]::CreateAsync()) ([Windows.Media.FaceAnalysis.FaceDetector])
$found = @()
foreach ($line in (Get-Content -LiteralPath $List -Encoding UTF8)) {
    $path = [string]$line
    if (-not $path) { continue }
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $gray = [Windows.Graphics.Imaging.SoftwareBitmap]::Convert($bitmap, [Windows.Graphics.Imaging.BitmapPixelFormat]::Gray8)
    $faces = Await ($detector.DetectFacesAsync($gray)) ([System.Collections.Generic.IList[Windows.Media.FaceAnalysis.DetectedFace]])
    $boxes = @()
    foreach ($f in $faces) { $b = $f.FaceBox; $boxes += ,@([int]$b.X, [int]$b.Y, [int]$b.Width, [int]$b.Height) }
    $found += ,@($boxes)
    $stream.Dispose()
}
ConvertTo-Json -InputObject @{ frames = $found } -Depth 5 -Compress | Out-File -FilePath $Out -Encoding utf8
"""

SAMPLE_EVERY = 0.2          # seconds between looks in a film
DETECT_WIDTH = 960          # pictures are looked at this wide (small faces need the pixels)

Box = tuple[int, int, int, int]


def available() -> bool:
    """True on Windows, where the built-in face detector can be asked."""
    return os.name == "nt"


def parse_frames(data, count: int) -> Optional[list[list[Box]]]:
    """Face boxes per picture from the JSON the PowerShell script writes.

    PowerShell unwraps one-element lists: one picture with one face arrives as a bare
    ``[x, y, w, h]``, and a single face inside a picture's list arrives unwrapped too.
    Returns None when the number of pictures does not match `count` (a broken answer
    is never read as "no faces")."""
    if not isinstance(data, dict):
        return None
    frames = data.get("frames") or []
    if count == 1 and frames and isinstance(frames[0], (int, float)):
        frames = [[frames]]                      # one picture, one face: PowerShell unwrapped it
    out: list[list[Box]] = []
    for entry in frames:
        boxes = entry or []
        if boxes and isinstance(boxes[0], (int, float)):
            boxes = [boxes]                      # a single face arrives unwrapped
        out.append([tuple(int(v) for v in b[:4]) for b in boxes
                    if isinstance(b, (list, tuple)) and len(b) >= 4])
    if len(out) != count:
        return None
    return out


def detect(pictures: list, *, timeout: float = 900.0) -> Optional[list[list[Box]]]:
    """Face boxes (x, y, w, h) in each picture (PIL images), or None when Windows'
    detector could not be run here."""
    if not available():
        return None
    if not pictures:
        return []
    with tempfile.TemporaryDirectory(prefix="face_blur_") as tmp:
        names = []
        for i, im in enumerate(pictures):
            name = Path(tmp) / f"f{i:05d}.png"
            im.convert("L").save(name)
            names.append(str(name))
        listing = Path(tmp) / "list.txt"
        listing.write_text("\n".join(names), encoding="utf-8")
        script = Path(tmp) / "faces.ps1"
        script.write_text(_SCRIPT, encoding="utf-8-sig")
        out = Path(tmp) / "out.json"
        try:
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                            "-List", str(listing), "-Out", str(out)],
                           capture_output=True, timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            data = json.loads(out.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001 - no detector is reported, never a fake pass
            return None
    return parse_frames(data, len(pictures))


def scale_boxes(boxes: list[Box], factor: float) -> list[Box]:
    """Boxes found on a shrunk picture, in the full picture's pixels."""
    return [tuple(int(round(v * factor)) for v in b) for b in boxes]


def grown_box(box: Box, shape: tuple[int, int], *, grow: float = 0.3) -> Optional[tuple[int, int, int, int]]:
    """The area the mosaic covers, as (x0, y0, x1, y1) clipped to an image of `shape`
    (height, width): the face box widened by `grow` on each side, a little more upwards
    for the forehead and hair. None when too little of it is inside the image."""
    H, W = shape[:2]
    x, y, w, h = box
    x0, y0 = max(0, int(x - w * grow)), max(0, int(y - h * grow * 1.2))
    x1, y1 = min(W, int(x + w * (1 + grow))), min(H, int(y + h * (1 + grow)))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    return x0, y0, x1, y1


def pixelate(img, box: Box, *, grow: float = 0.3):
    """A mosaic over `box` (x, y, w, h) of an RGB uint8 array, widened by `grow`, in place.
    The blocks are about a ninth of the covered width (at least 6 px)."""
    import numpy as np

    area = grown_box(box, img.shape, grow=grow)
    if area is None:
        return img
    x0, y0, x1, y1 = area
    block = max(6, (x1 - x0) // 9)
    region = img[y0:y1, x0:x1]
    hh, ww = region.shape[:2]
    small = region[:hh - hh % block or hh, :ww - ww % block or ww]
    sh, sw = small.shape[0] // block, small.shape[1] // block
    if sh and sw:
        means = small[:sh * block, :sw * block].reshape(sh, block, sw, block, 3).mean(axis=(1, 3))
        region[:sh * block, :sw * block] = np.repeat(np.repeat(means, block, 0), block, 1).astype(np.uint8)
        if sh * block < hh:
            region[sh * block:, :sw * block] = region[sh * block - 1:sh * block, :sw * block]
        if sw * block < ww:
            region[:, sw * block:] = region[:, sw * block - 1:sw * block]
    return img


def _for_detection(im):
    """A copy no wider than DETECT_WIDTH, and the factor back to the full picture."""
    from PIL import Image

    scale = min(1.0, DETECT_WIDTH / max(1, im.width))
    if scale < 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    return im, 1.0 / scale


def blur_faces_in_image(src, dst, *, grow: float = 0.3) -> dict:
    """Write `dst`: the picture `src` with a mosaic over the faces found. `src` is never
    changed. Returns ``{"ok": True, "faces": n, "boxes": [...], "path": dst}``, or
    ``{"ok": False, "reason": ...}`` with nothing written when the detector could not
    be run (``not_windows``, ``no_detector``), the picture could not be opened
    (``not_an_image``) or `dst` is `src` (``same_file``)."""
    import numpy as np
    from PIL import Image, ImageOps

    src, dst = Path(src), Path(dst)
    if dst.exists() and src.exists() and dst.resolve() == src.resolve():
        return {"ok": False, "reason": "same_file"}
    if not available():
        return {"ok": False, "reason": "not_windows"}
    try:
        with Image.open(src) as opened:
            im = ImageOps.exif_transpose(opened)
            im.load()
    except Exception:  # noqa: BLE001
        return {"ok": False, "reason": "not_an_image"}
    if im.mode == "P" and "transparency" in im.info:
        im = im.convert("RGBA")
    alpha = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    rgb = im.convert("RGB")
    small, back = _for_detection(rgb)
    found = detect([small])
    if found is None:
        return {"ok": False, "reason": "no_detector"}
    boxes = scale_boxes(found[0], back)
    arr = np.array(rgb)
    for b in boxes:
        pixelate(arr, b, grow=grow)
    out = Image.fromarray(arr, "RGB")
    if alpha is not None:
        out = out.convert("RGBA")
        out.putalpha(alpha.convert("L"))
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.suffix.lower() in (".jpg", ".jpeg") and out.mode == "RGBA":
        out = out.convert("RGB")
    out.save(dst)
    return {"ok": True, "faces": len(boxes), "boxes": boxes, "path": str(dst)}


def blur_faces(src, dst) -> dict:
    """Write `dst`: the film `src` with a mosaic over the faces found (H.264). The sound
    is copied as is. Returns ``{"ok", "samples", "with_faces", "faces"}`` - ``faces`` is
    the most faces seen in one sample. When the detector cannot be run, `dst` is a plain
    copy of `src` and the result says ``{"ok": False, "reason": ...}``. Needs PyAV."""
    import av
    import numpy as np
    from PIL import Image

    src, dst = Path(src), Path(dst)
    with av.open(str(src)) as box:
        vin = box.streams.video[0]
        fps = float(vin.average_rate or 30)
        every = max(1, int(round(SAMPLE_EVERY * fps)))
        samples, sample_frames = [], []
        width = None
        for i, frame in enumerate(box.decode(vin)):
            if i % every:
                continue
            im = frame.to_image()
            width = im.width
            scale = min(1.0, DETECT_WIDTH / im.width)
            if scale < 1.0:
                im = im.resize((int(im.width * scale), int(im.height * scale)), Image.BILINEAR)
            samples.append(im)
            sample_frames.append(i)
    found = detect(samples) if samples else []
    if found is None:
        shutil.copyfile(src, dst)
        return {"ok": False, "reason": "no_detector" if available() else "not_windows",
                "samples": len(samples)}
    scale = (width or DETECT_WIDTH) / max(1, samples[0].width) if samples else 1.0
    found = [scale_boxes(boxes, scale) for boxes in found]

    def boxes_at(i: int):
        j = min(len(sample_frames) - 1, i // every)
        near = list(found[j])
        if j + 1 < len(found):
            near += found[j + 1]
        if j > 0 and i % every == 0:
            near += found[j - 1]
        return near

    with av.open(str(src)) as box, av.open(str(dst), "w") as out:
        vin = box.streams.video[0]
        ain = next((s for s in box.streams if s.type == "audio"), None)
        rate = vin.average_rate or Fraction(30)
        vout = out.add_stream("libx264", rate=rate)
        vout.width, vout.height = vin.codec_context.width, vin.codec_context.height
        vout.pix_fmt = "yuv420p"
        vout.options = {"crf": "21", "preset": "veryfast"}
        aout = out.add_stream_from_template(ain) if ain is not None else None
        k = 0
        streams = [s for s in (vin, ain) if s is not None]
        for packet in box.demux(*streams):
            if packet.stream.type == "audio":
                if packet.dts is None:
                    continue
                packet.stream = aout
                out.mux(packet)
                continue
            for frame in packet.decode():
                near = boxes_at(k) if found else []
                if near:
                    img = frame.to_ndarray(format="rgb24")
                    for b in near:
                        pixelate(img, b)
                    vf = av.VideoFrame.from_ndarray(np.ascontiguousarray(img), format="rgb24")
                    vf = vf.reformat(format="yuv420p")
                else:
                    vf = frame
                vf.pts = k
                vf.time_base = Fraction(1, 1) / rate
                for p in vout.encode(vf):
                    out.mux(p)
                k += 1
        for p in vout.encode():
            out.mux(p)
    with_faces = sum(1 for boxes in found if boxes)
    return {"ok": True, "samples": len(found), "with_faces": with_faces,
            "faces": max((len(b) for b in found), default=0)}
