"""Read the reference or a trial report without silently changing JSON evidence."""

from __future__ import annotations

import json
from decimal import Decimal, DecimalException
from typing import Any

from ontaix_engine.provider_json import unique_fields


def _recorded_float(token: str) -> float:
    """Reject a token if rewriting the run would change its numeric value."""
    value = float(token)
    original = Decimal(token)
    if not original.is_finite() or Decimal(str(value)) != original:
        raise ValueError("unrepresentable recorded number")
    return value


def read_object(name: str, text: str) -> dict[str, Any]:
    try:
        payload = json.loads(
            text,
            object_pairs_hook=unique_fields,
            parse_float=_recorded_float,
            parse_constant=_recorded_float,
        )
    except (ValueError, RecursionError, DecimalException):
        raise ValueError(f"{name}: unreadable or ambiguous result file.") from None
    if not isinstance(payload, dict):
        raise ValueError(f"{name}: expected a result object.")
    return payload
