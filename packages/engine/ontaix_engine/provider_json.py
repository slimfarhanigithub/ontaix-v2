"""Decode one unambiguous provider response before interpreting its fields."""

from __future__ import annotations

import json
from decimal import Decimal, DecimalException
from typing import Any


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate response field")
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError("invalid JSON number")


def decode_response(body: str | bytes) -> Any:
    try:
        return json.loads(
            body, object_pairs_hook=unique_fields, parse_constant=_invalid_constant, parse_float=Decimal
        )
    except (ValueError, RecursionError, DecimalException):
        raise ValueError("invalid provider response") from None


def failed_response(data: dict[str, Any]) -> bool:
    """An explicit failure at any consumed level overrides the proposed answer."""
    return data.get("error") is not None or data.get("failed", False) is not False


def complete_response(data: dict[str, Any]) -> bool:
    """Check a completed response or candidate before interpreting its own fields."""
    return (
        not failed_response(data)
        and data.get("errors") in (None, [])
        and data.get("run_error") is None
        and data.get("success", True) is True
        and data.get("status", "completed") in ("completed", "success", "succeeded", "ok")
        and data.get("incomplete_details") is None
        and data.get("finish_reason", "stop") == "stop"
        and data.get("role", "assistant") == "assistant"
        and data.get("refusal") in (None, "")
        and data.get("tool_calls") in (None, [])
        and data.get("function_call") is None
    )


def complete_proposal(data: dict[str, Any]) -> bool:
    """Reject a second dialect alongside a native proposal or recorded trial row."""
    window = data.get("window")
    if window is not None and (
        not isinstance(window, dict)
        or not window
        or data.get("answerable") is not True
        or data.get("missing") != []
        or "sql" not in data
        or data["sql"] is not None
    ):
        return False
    return complete_response(data) and all(
        data.get(field) is None
        for field in (
            "answer",
            "result",
            "sql_code",
            "query",
            "executed",
            "is_answerable",
            "missing_concepts",
        )
    )


def without_draft(data: dict[str, Any]) -> bool:
    """Discovery proposals and completion wrappers cannot carry a competing draft."""
    return complete_proposal(data) and all(
        data.get(field) is None
        for field in (
            "window",
            "answerable",
            "missing",
            "sql",
            "figure",
            "refused",
            "executed_by_engine",
            "plan_validated",
            "catalog_errors",
            "in_release_catalog",
        )
    )


def unit_score(value: object) -> Decimal | None:
    """Compare JSON literals before rounding to the public floating point representation."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    score = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    return score if score.is_finite() and 0 <= score <= 1 else None
