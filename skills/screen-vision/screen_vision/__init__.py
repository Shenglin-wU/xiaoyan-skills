"""Let any vision model find what to click on a screenshot: numbered marks (Set-of-Mark),
answer parsing, target ranking and screenshot -> screen coordinates. It never clicks."""

from .capture import capture_screen, capture_window, window_rect
from .coordinates import bounds_center, map_point, screen_point, target_to_screen
from .dpi import (
    awareness,
    dpi_for_window,
    prepare_process,
    process_dpi_aware,
    scale_factor,
    to_logical,
    to_physical,
)
from .errors import NoTextAnswer, classify_vision_error
from .gemini import gemini_ask
from .locator import RejectedTargets, click_point, rank, select_target
from .marks import MARKABLE, marks_for
from .observe import (
    MAX_MARKS,
    MIN_MARKS,
    capture_until_ready,
    draw_marks,
    image_size,
    is_loading,
    marked_targets,
    observe,
    parse_answer,
    to_pixels,
)
from .prompts import LOADING_PROMPT, MARKED_PROMPT, PROMPT

__all__ = [
    "LOADING_PROMPT", "MARKABLE", "MARKED_PROMPT", "MAX_MARKS", "MIN_MARKS", "PROMPT",
    "NoTextAnswer", "RejectedTargets",
    "awareness", "bounds_center", "capture_screen", "capture_until_ready", "capture_window",
    "classify_vision_error", "click_point", "dpi_for_window", "draw_marks", "gemini_ask",
    "image_size", "is_loading", "map_point", "marked_targets", "marks_for", "observe",
    "parse_answer", "prepare_process", "process_dpi_aware", "rank", "scale_factor",
    "screen_point", "select_target", "target_to_screen", "to_logical", "to_physical",
    "to_pixels", "window_rect",
]
