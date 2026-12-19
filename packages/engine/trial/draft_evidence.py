"""Check recorded draft evidence without consulting questions or expected results."""

from __future__ import annotations

from typing import Any, TypeGuard

from ontaix_engine.provider_json import failed_response


def has_gap(missing: object) -> TypeGuard[list[str] | tuple[str, ...]]:
    return (
        isinstance(missing, (list, tuple))
        and bool(missing)
        and all(isinstance(item, str) and item.strip() for item in missing)
    )


def recorded_attempts(row: dict[str, Any]) -> int:
    """Zero marks an invalid count. The draft model defaults to one if omitted."""
    attempts = row.get("attempts", 1)
    return attempts if type(attempts) is int and attempts > 0 else 0


def _usable(row: dict[str, Any]) -> bool:
    return (
        not failed_response(row)
        and recorded_attempts(row) > 0
        and row.get("run_error") is None
        and row.get("catalog_errors", []) == []
        and row.get("in_release_catalog") is True
    )


def confirmed_refusal(row: dict[str, Any]) -> bool:
    reason = row.get("refused")
    return (
        _usable(row)
        and "sql" in row
        and row["sql"] is None
        and row.get("answerable", False) is False
        and row.get("figure") is None
        and row.get("executed_by_engine") is False
        and row.get("plan_validated") is None
        and isinstance(reason, str)
        and bool(reason.strip())
        and has_gap(row.get("missing"))
    )


def usable_sql(row: dict[str, Any]) -> bool:
    """The original trials recorded execution but predate a separate plan marker."""
    sql = row.get("sql")
    return (
        _usable(row)
        and isinstance(sql, str)
        and bool(sql.strip())
        and row.get("answerable", True) is True
        and row.get("refused") is None
        and row.get("missing", []) in ([], ())
        and row.get("plan_validated", True) is True
        and isinstance(row.get("executed_by_engine"), bool)
    )
