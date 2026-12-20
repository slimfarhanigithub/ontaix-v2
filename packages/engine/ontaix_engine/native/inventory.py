"""Check the inventory before discovery uses any field, value or inferred reference."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import ValidationError

from ontaix_engine.discovery_scope import InventoryError, table_index, table_names
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile
from ontaix_engine.native.metadata_source import JoinProfiler, MetadataSource


def _require_table(table: CatalogTable) -> None:
    fields = {col.name.strip().casefold() for col in table.columns}
    if (
        not fields
        or any(not c.type.strip() for c in table.columns)
        or "" in fields
        or len(fields) != len(table.columns)
        or len(set(table.key)) != len(table.key)
        or not set(table.key) <= {col.name for col in table.columns}
    ):
        raise InventoryError("Incomplete or ambiguous discovery inventory.")


def read_tables(source: MetadataSource, refs: tuple[TableRef, ...]) -> dict[TableRef, CatalogTable]:
    """Check all requested names before lookup, then metadata before any profile read."""
    names = table_index(refs)
    tables: dict[TableRef, CatalogTable] = {}
    for table in source.tables(refs):
        ref = table.ref
        matches = {names[name] for name in table_names(ref) if name in names}
        if not matches:
            continue
        if matches != {ref} or ref in tables:
            raise InventoryError("Ambiguous discovery inventory.")
        _require_table(table)
        tables[ref] = table
    if len(tables) != len(refs):
        raise InventoryError("Incomplete discovery inventory.")
    return tables


_TEMPORAL = re.compile(r"(?:date|(?:timestamp|datetime2?)(?:\(\d{1,2}\))?(?: with(?:out)? time zone)?)", re.I)
_MOMENT = re.compile(
    r"(?P<stamp>\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2}(?:\.\d{1,12})?(?:Z| ?[+-]\d{2}:[0-5]\d)?)?)"
    r"(?: (?P<zone>[A-Za-z][A-Za-z0-9_+/-]*))?"
)


def _valid_date(kind: str, value: str) -> bool:
    if not _TEMPORAL.fullmatch(kind.strip()) or not isinstance(value, str):
        return False
    match = _MOMENT.fullmatch(value)
    if not match:
        return False
    try:
        # Trino inserts a space before a fixed offset when casting to varchar.
        stamp = datetime.fromisoformat(match["stamp"].replace(" +", "+").replace(" -", "-"))
        zone = match["zone"]
        if zone:
            if len(match["stamp"]) == 10 or stamp.tzinfo is not None:
                return False
            ZoneInfo(zone)
    except (OSError, ValueError, ZoneInfoNotFoundError):
        return False
    return True


def valid_counts(rows: object, filled: object, distinct: object) -> bool:
    """Check the original counts before conversion or a follow-up read."""
    return (
        type(rows) is int
        and type(filled) is int
        and type(distinct) is int
        and 0 <= distinct <= filled <= rows
        and bool(filled) == bool(distinct)
    )


_JOIN_TYPE = re.compile(
    r"(?:(?:varbinary|binary|varchar|nvarchar|char|character(?: varying)?)(?:\([0-9]{1,10}\))?"
    r"|(?:numeric|decimal)(?:\([0-9]{1,2}(?:, ?[0-9]{1,2})?\))?"
    r"|(?:time|timestamp|datetime2?)(?:\([0-9]{1,2}\))?(?: with(?:out)? time zone)?"
    r"|date|text|string|tinyint|smallint|bigint|int|integer|real|double(?: precision)?|float"
    r"|boolean|bool|uuid|ipaddress|json)",
    re.I | re.ASCII,
)


def _join_type(value: object) -> str:
    """Compare scalar type names without accepting arbitrary text in a finding."""
    if type(value) is not str or not _JOIN_TYPE.fullmatch(value):
        return ""
    kind = value.lower().partition("(")[0]
    if kind in {"varchar", "nvarchar", "character varying", "string", "text"}:
        return "text"
    if kind in {"char", "character"}:
        return "char"
    if kind == "int":
        return "integer"
    return value.lower().replace(", ", ",")


def _same_type(declared: str, observed: str) -> bool:
    if _join_type(declared) != _join_type(observed):
        return False
    # Some metadata providers report TEXT or unbounded VARCHAR without a width.
    return (
        "(" not in declared
        or "(" not in observed
        or declared.partition("(")[2].lower().replace(" ", "")
        == observed.partition("(")[2].lower().replace(" ", "")
    )


def _preserves_distinct(kind: str) -> bool:
    return kind in {
        "text",
        "char",
        "tinyint",
        "smallint",
        "integer",
        "bigint",
        "date",
        "boolean",
        "bool",
        "uuid",
    } or kind.partition("(")[0] in {"decimal", "numeric"}


def valid_join_counts(rows: object, unmatched: object, missing: object, left: object, right: object) -> bool:
    """Missing targets are the distinct keys among unmatched filled references."""
    return valid_counts(rows, unmatched, missing) and bool(_join_type(left)) and bool(_join_type(right))


def read_join(
    source: JoinProfiler, left: TableProfile, field: str, right: TableProfile, key: str
) -> JoinProfile:
    """Reject incoherent joins before any proposed match or defect uses their counts."""
    origin, target = left.column(field), right.column(key)
    if origin is None or target is None:
        raise InventoryError("Incomplete join inventory.")
    left_kind, right_kind = _join_type(origin.column.type), _join_type(target.column.type)
    if not left_kind or not right_kind:
        raise InventoryError("Unsupported join type.")
    try:
        measured = source.join_profile(left.table, field, right.table, key)
    except (InventoryError, ValidationError):
        raise InventoryError("Invalid join observation.") from None
    except Exception:
        # Operational failures must also stop optional checks. Suppress driver diagnostics.
        raise EngineUnavailableError("The relationship check is unavailable.") from None
    # Some metadata providers return copied or preconstructed models. Neither
    # type annotations nor model construction alone prove that the counts agree.
    if not isinstance(measured, JoinProfile) or not valid_join_counts(
        getattr(measured, "rows", None),
        getattr(measured, "unmatched", None),
        getattr(measured, "missing_targets", None),
        getattr(measured, "from_type", None),
        getattr(measured, "to_type", None),
    ):
        raise InventoryError("Invalid join observation.")
    if not _same_type(origin.column.type, measured.from_type) or not _same_type(
        target.column.type, measured.to_type
    ):
        raise InventoryError("Join types disagree with the current inventory.")
    matched = measured.rows - measured.unmatched
    if measured.rows != origin.filled or (matched and not target.filled):
        raise InventoryError("Join counts disagree with the current inventory.")
    # Only for keys with equality-preserving text casts can we subtract distinct
    # missing strings from distinct source values. Timestamp zones can differ.
    if _preserves_distinct(left_kind):
        distinct_matches = origin.distinct - measured.missing_targets
        if not 0 <= distinct_matches <= matched or bool(distinct_matches) != bool(matched):
            raise InventoryError("Join counts disagree with the reference keys.")
        capacity = target.distinct if _preserves_distinct(right_kind) else target.filled
        if distinct_matches > capacity:
            raise InventoryError("Join counts disagree with the target keys.")
    # Keep the verified catalog names when a reader reports dialect aliases.
    return measured.model_copy(update={"from_type": origin.column.type, "to_type": target.column.type})


def _consistent(field: ColumnProfile, rows: int) -> bool:
    # Readers can omit examples or supply just a few. The underlying counts
    # still have to describe all rows, including when every value is null.
    filled, distinct = field.filled, field.distinct
    return (
        valid_counts(rows, filled, distinct)
        and all(isinstance(s, str) for s in field.values)
        and len(field.values) == len(set(field.values)) <= distinct
        and (field.latest is None or (filled > 0 and _valid_date(field.column.type, field.latest)))
    )


def require_tables(tables: dict[TableRef, CatalogTable]) -> None:
    """Validate an already collected inventory before applying trial or profile evidence."""
    table_index(tuple(tables))
    for ref, table in tables.items():
        if table.ref != ref:
            raise InventoryError("Inconsistent discovery inventory.")
        _require_table(table)


def require_profiles(tables: dict[TableRef, CatalogTable], profiles: dict[TableRef, TableProfile]) -> None:
    """Verify all fields, including those outside named relationships and unbound tables."""
    require_tables(tables)
    if tables.keys() != profiles.keys():
        raise InventoryError("Incomplete discovery profile inventory.")
    for ref, table in tables.items():
        profile = profiles[ref]
        if (
            not isinstance(profile, TableProfile)
            or profile.table != ref
            or type(profile.rows) is not int
            or profile.rows < 0
            or Counter(table.columns) != Counter(f.column for f in profile.columns)
            or not all(_consistent(f, profile.rows) for f in profile.columns)
        ):
            raise InventoryError("A discovery profile does not match the current inventory.")
