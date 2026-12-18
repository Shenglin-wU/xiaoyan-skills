"""Pick the best target for the goal, and the next one when a click did not work.

Ads, Shorts, dead results, invisible or low-confidence targets and targets already
rejected are left out, so a failed target is never clicked again. Pure: no coordinates
are made up here.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Optional

_AD_ROLES = {"ad", "advertisement", "promoted", "sponsored"}
_SHORTS_ROLES = {"short", "shorts", "shorts_result"}
MIN_CONFIDENCE = 0.5


def _is_excluded(t: dict[str, Any], rejected: set, *, exclude_shorts: bool,
                 min_confidence: float) -> bool:
    if t.get("id") in rejected:
        return True
    if t.get("is_ad") or (t.get("role") or "").lower() in _AD_ROLES:
        return True
    if t.get("is_dead") or t.get("unplayable"):
        return True
    if not t.get("visible", True):
        return True
    if float(t.get("confidence", 1.0) or 0.0) < min_confidence:
        return True
    if exclude_shorts and (t.get("role") or "").lower() in _SHORTS_ROLES:
        return True
    return False


def rank(targets: Iterable[dict[str, Any]], *, prefer_roles: Optional[tuple] = None,
         rejected_ids: Optional[set] = None, exclude_shorts: bool = True,
         min_confidence: float = MIN_CONFIDENCE,
         experience: Optional[Callable[[dict[str, Any]], float]] = None) -> list[dict[str, Any]]:
    """Usable targets, best first.

    prefer_roles : roles in order of preference (an earlier role ranks higher; a role not
                   listed ranks after all listed ones).
    experience   : optional learned bias, target -> [-1, 1], added to the confidence (a
                   kind of target that failed before sinks, one that worked rises)."""
    rejected = set(rejected_ids or ())
    prefer = tuple(prefer_roles or ())
    cands = [t for t in (targets or [])
             if not _is_excluded(t, rejected, exclude_shorts=exclude_shorts,
                                 min_confidence=min_confidence)]

    def key(t: dict[str, Any]):
        role = (t.get("role") or "").lower()
        role_pref = 0
        if prefer:
            role_pref = -(len(prefer) - prefer.index(role)) if role in prefer else 1
        exp = float(experience(t)) if experience else 0.0
        return (role_pref, -(float(t.get("confidence", 0.0) or 0.0) + exp))

    return sorted(cands, key=key)


def select_target(targets: Iterable[dict[str, Any]], **kw) -> Optional[dict[str, Any]]:
    """The best usable target, or None (never a guess). Same keywords as rank()."""
    ranked = rank(targets, **kw)
    return ranked[0] if ranked else None


def click_point(target: dict[str, Any]) -> Optional[tuple]:
    """Centre (x, y) of a target's bounds [x1, y1, x2, y2], or its "center" if given."""
    b = target.get("bounds")
    if not b or len(b) != 4:
        c = target.get("center")
        return tuple(c) if c and len(c) == 2 else None
    x1, y1, x2, y2 = b
    return (int((x1 + x2) / 2), int((y1 + y2) / 2))


class RejectedTargets:
    """Targets that failed (no effect, dead result) during one task, so they are skipped."""

    def __init__(self) -> None:
        self._ids: set = set()

    def reject(self, target_id: str) -> None:
        if target_id:
            self._ids.add(target_id)

    @property
    def ids(self) -> set:
        return set(self._ids)
