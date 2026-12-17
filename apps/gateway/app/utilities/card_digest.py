"""The digest of the parts of an agent card whose change stops tasks: address, skills, sign-in."""

from __future__ import annotations

import hashlib
import json
from typing import Any

# The 1.0 names and the 0.3 names of the address, the skills and the authentication of a card.
_WATCHED_FIELDS = (
    "supportedInterfaces",
    "url",
    "preferredTransport",
    "additionalInterfaces",
    "skills",
    "securitySchemes",
    "securityRequirements",
    "security",
)


def card_digest(card: dict[str, Any]) -> str:
    """SHA-256 of the watched fields of a card, in a canonical JSON form."""
    watched = {name: card[name] for name in _WATCHED_FIELDS if name in card}
    canonical = json.dumps(watched, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()
