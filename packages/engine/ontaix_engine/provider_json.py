"""Decode one unambiguous provider response before interpreting its fields."""

from __future__ import annotations

import json
from decimal import Decimal, DecimalException
from typing import Any


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate response field")
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError("invalid JSON number")


def decode_response(body: str | bytes) -> Any:
    try:
        return json.loads(
            body, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant, parse_float=Decimal
        )
    except (ValueError, RecursionError, DecimalException):
        raise ValueError("invalid provider response") from None


def failed_response(data: dict[str, Any]) -> bool:
    """An explicit failure at any consumed level overrides the proposed answer."""
    return data.get("error") is not None or data.get("failed", False) is not False


def unit_score(value: object) -> Decimal | None:
    """Compare JSON literals before rounding to the public floating point representation."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    score = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    return score if score.is_finite() and 0 <= score <= 1 else None
