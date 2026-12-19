"""Canonical form of a resource identifier (RFC 8707), so that two spellings compare equal."""

from __future__ import annotations

import re
from urllib.parse import urlsplit, urlunsplit

_DEFAULT_PORTS = {"http": 80, "https": 443}
# URI characters except the fragment delimiter. Every percent sign starts an encoded octet.
_INVALID_URI = re.compile(r"[^A-Za-z0-9._~:/?\[\]@!$&'()*+,;=%-]|%(?![0-9A-Fa-f]{2})")


def canonical_resource(url: str) -> str:
    """Validate an absolute HTTP(S) resource and normalize its host, port and trailing slash."""
    # Check first because urlsplit silently removes some whitespace and control characters.
    if _INVALID_URI.search(url):
        raise ValueError("Invalid resource URI.")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise ValueError("Invalid resource authority.") from None
    if parts.scheme not in _DEFAULT_PORTS or not parts.hostname:
        raise ValueError("The resource must be an absolute HTTP(S) URI.")

    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    # The authority must contain only that host and an optional numeric port, no userinfo.
    authority_host = parts.netloc if port is None else parts.netloc.rsplit(":", 1)[0]
    if authority_host.lower() != host:
        raise ValueError("Invalid resource authority.")
    netloc = host if port is None or _DEFAULT_PORTS[parts.scheme] == port else f"{host}:{port}"
    return urlunsplit((parts.scheme, netloc, parts.path.rstrip("/"), parts.query, ""))
