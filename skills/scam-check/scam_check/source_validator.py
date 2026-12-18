"""URL format checks the scam check needs (copied from the 小言 AI source_validator).

Only `validate_url` is kept: the scam check reads a link's host and whether the link is
well formed (http/https, a real host, no raw IP, no punycode lookalike). The original
module also had a network reachability probe; the scam check never uses it, and this
package makes no network call, so it is left out.

Pure and offline.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Any, Optional
from urllib.parse import urlparse

_ALLOWED_SCHEMES = ("http", "https")
# obviously non-result / junk hosts a model might hallucinate
_SUSPICIOUS_HOST_RE = re.compile(r"(example\.com|test\.test|localhost|invalid|"
                                 r"\.local$|your-?site|placeholder)", re.I)


def validate_url(url: str, *, expect_location: Optional[str] = None,
                 expect_data_type: Optional[str] = None) -> dict[str, Any]:
    """Pure format/relevance validation. Returns {valid, reason, host, flags}."""
    flags: list[str] = []
    u = (url or "").strip()
    if not u:
        return {"valid": False, "reason": "empty_url", "host": "", "flags": flags}
    try:
        p = urlparse(u)
    except Exception:  # noqa: BLE001
        return {"valid": False, "reason": "unparseable", "host": "", "flags": flags}
    if p.scheme not in _ALLOWED_SCHEMES:
        return {"valid": False, "reason": "bad_scheme", "host": p.netloc, "flags": flags}
    host = p.hostname or ""
    if not host:
        return {"valid": False, "reason": "no_host", "host": "", "flags": flags}
    # raw IP hosts are almost never legit sources
    try:
        ipaddress.ip_address(host)
        return {"valid": False, "reason": "raw_ip_host", "host": host, "flags": flags}
    except ValueError:
        pass
    if "." not in host:
        return {"valid": False, "reason": "host_not_fqdn", "host": host, "flags": flags}
    if _SUSPICIOUS_HOST_RE.search(host):
        return {"valid": False, "reason": "suspicious_host", "host": host, "flags": flags}
    # punycode / IDN homograph: flag xn-- and require it be intentional
    if "xn--" in host:
        flags.append("punycode")
        return {"valid": False, "reason": "punycode_host", "host": host, "flags": flags}
    # relevance (soft): if a location/data-type is expected, note whether the URL
    # hints at it — used as a signal, not a hard reject (path may be opaque).
    if expect_location:
        loc = (expect_location or "").lower()
        if loc and loc in u.lower():
            flags.append("location_match")
    return {"valid": True, "reason": "ok", "host": host, "flags": flags}
