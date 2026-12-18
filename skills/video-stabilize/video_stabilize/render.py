"""Steadying a whole video file into a new one.

The corrections come from `stabilize.for_file`; each decoded frame is turned into yuv420p,
moved by `stabilize.warp_yuv` (the same move the Xiaoyan AI video editor applies per frame)
and encoded again. The sound is copied across untouched (no re-encoding).
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from .stabilize import for_file, warp_yuv


def steady_frame(frame, matrix):
    """A decoded PyAV VideoFrame as yuv420p with the steadying move applied
    (`matrix` from FileSteady.matrix; None leaves the picture as it is)."""
    import av

    arr = frame.to_ndarray(format="yuv420p")
    warp_yuv(arr, frame.height, matrix)
    out = av.VideoFrame.from_ndarray(arr, format="yuv420p")
    out.pts, out.time_base = frame.pts, frame.time_base
    return out


def _video_info(path: Path) -> Optional[dict]:
    try:
        import av

        with av.open(str(path)) as box:
            video = next((s for s in box.streams if s.type == "video"), None)
            if video is None:
                return None
            seconds = None
            if video.duration is not None and video.time_base is not None:
                seconds = float(video.duration * video.time_base)
            elif box.duration is not None:
                seconds = box.duration / 1_000_000
            return {"width": int(video.codec_context.width), "height": int(video.codec_context.height),
                    "seconds": seconds}
    except Exception:  # noqa: BLE001 - not a video this can read
        return None


def _pick_codec(codec: Optional[str]) -> str:
    import av

    if codec:
        return codec
    return "libx264" if "libx264" in av.codecs_available else "mpeg4"


def _render(src: Path, dst: Path, steady, codec: str, crf: int, keep_audio: bool, cancelled) -> bool:
    """Write the steadied film to `dst`. False when it was cancelled (nothing is left)."""
    import av

    with av.open(str(src)) as inp, av.open(str(dst), "w") as out:
        vin = next(s for s in inp.streams if s.type == "video")
        ain = next((s for s in inp.streams if s.type == "audio"), None) if keep_audio else None
        vin.thread_type = "AUTO"
        rate = vin.average_rate or vin.guessed_rate or 30
        vout = out.add_stream(codec, rate=rate)
        vout.width, vout.height = vin.codec_context.width, vin.codec_context.height
        vout.pix_fmt = "yuv420p"
        if codec == "libx264":
            vout.options = {"crf": str(int(crf))}
        else:
            vout.bit_rate = 8_000_000
        aout = out.add_stream_from_template(ain) if ain is not None else None
        n = 0
        for packet in inp.demux(*([vin] + ([ain] if ain is not None else []))):
            if packet.stream.index == vin.index:
                for frame in packet.decode():
                    n += 1
                    if cancelled is not None and n % 30 == 0 and cancelled():
                        return False
                    if frame.pts is not None and frame.time_base is not None:
                        t = float(frame.pts * frame.time_base)
                    else:
                        t = (n - 1) / float(rate)
                    moved = steady_frame(frame, steady.matrix(t))
                    if moved.pts is None:
                        moved.pts, moved.time_base = n - 1, 1 / rate
                    for p in vout.encode(moved):
                        out.mux(p)
            elif aout is not None:
                if packet.dts is None:
                    continue
                packet.stream = aout
                out.mux(packet)
        for p in vout.encode():
            out.mux(p)
    return True


def stabilize_file(src, dst, *, cache_dir=None, codec: Optional[str] = None, crf: int = 18,
                   keep_audio: bool = True, cancelled=None) -> dict:
    """Steady the whole video `src` into `dst`.

    Returns what was measured (FileSteady.report) plus:
      ok       - False when the file could not be read / handled (see `reason`)
      changed  - True when the picture was moved; False when it was copied as it is
      written  - whether `dst` exists now
      reason   - "" | "already_steady" | "no_gain" | "unreadable" | "odd_size" | "cancelled"
      output   - str(dst) when written

    Footage that is already steady, or that the trial shows the method cannot help, is
    copied to `dst` byte for byte (`changed` False). `codec` defaults to libx264 (crf
    `crf`) or mpeg4 when libx264 is missing; the sound is copied without re-encoding.
    """
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve():
        raise ValueError("dst must be another file than src")
    info = _video_info(src)
    if info is None:
        return {"ok": False, "changed": False, "written": False, "reason": "unreadable"}
    if info["width"] % 2 or info["height"] % 2:
        return {"ok": False, "changed": False, "written": False, "reason": "odd_size"}
    end = info["seconds"] if info["seconds"] else 1e9
    steady = for_file(src, [(0.0, end)], cancelled=cancelled, cache_dir=cache_dir)
    if steady is None:
        if cancelled is not None and cancelled():
            return {"ok": False, "changed": False, "written": False, "reason": "cancelled"}
        return {"ok": False, "changed": False, "written": False, "reason": "unreadable"}
    report = steady.report()
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not steady.active:
        shutil.copyfile(src, dst)
        reason = "already_steady" if report["already_steady"] == report["pieces"] else "no_gain"
        return {"ok": True, "changed": False, "written": True, "reason": reason, "output": str(dst), **report}
    partial = dst.with_name(dst.stem + ".partial" + dst.suffix)
    try:
        done = _render(src, partial, steady, _pick_codec(codec), crf, keep_audio, cancelled)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    if not done:
        partial.unlink(missing_ok=True)
        return {"ok": False, "changed": False, "written": False, "reason": "cancelled", **report}
    partial.replace(dst)
    return {"ok": True, "changed": True, "written": True, "reason": "", "output": str(dst), **report}
