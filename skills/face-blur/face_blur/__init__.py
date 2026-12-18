"""A mosaic over faces in a picture or a film, found by Windows' built-in face detector."""

from .faces import (
    DETECT_WIDTH,
    SAMPLE_EVERY,
    available,
    blur_faces,
    blur_faces_in_image,
    detect,
    grown_box,
    parse_frames,
    pixelate,
    scale_boxes,
)

__all__ = [
    "DETECT_WIDTH",
    "SAMPLE_EVERY",
    "available",
    "blur_faces",
    "blur_faces_in_image",
    "detect",
    "grown_box",
    "parse_frames",
    "pixelate",
    "scale_boxes",
]
