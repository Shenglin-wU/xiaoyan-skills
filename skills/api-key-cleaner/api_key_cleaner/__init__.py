"""Clean a pasted AI API key, name what was pasted instead, and explain a provider's refusal."""

from .key_format import (GEMINI_KEY_PAGE, HOW_TO_COPY, clean, explain, find_key,
                         what_was_pasted)

__all__ = ["clean", "find_key", "what_was_pasted", "explain", "HOW_TO_COPY", "GEMINI_KEY_PAGE"]
