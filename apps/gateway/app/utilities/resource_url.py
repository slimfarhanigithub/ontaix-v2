"""Canonical form of a resource identifier (RFC 8707), so that two spellings compare equal."""

from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

_DEFAULT_PORTS = {"http": 80, "https": 443}


def canonical_resource(url: str) -> str:
    """Lower-case scheme and host, drop a default port, a fragment and a trailing slash.

    `http://Gateway.example:443/` and `https://gateway.example` differ in scheme and stay
    different; `https://gateway.example/` and `https://gateway.example` are the same resource.
    """
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    netloc = host if port is None or _DEFAULT_PORTS.get(scheme) == port else f"{host}:{port}"
    path = parts.path.rstrip("/")
    return urlunsplit((scheme, netloc, path, parts.query, ""))
