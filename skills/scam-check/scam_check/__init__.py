"""Offline scam-signal check for a pasted message or link (Taiwan scripts); never says "safe"."""

from .scam_check import analyse, soften_safety_claim, summarise
from .source_validator import validate_url

__all__ = ["analyse", "summarise", "soften_safety_claim", "validate_url"]
