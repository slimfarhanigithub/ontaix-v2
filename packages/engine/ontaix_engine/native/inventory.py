"""Check the inventory before discovery uses any field, value or inferred reference."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ontaix_engine.discovery_scope import InventoryError, table_index, table_names
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.native.metadata_source import MetadataSource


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


def valid_counts(rows: int, filled: int, distinct: int) -> bool:
    """Check the original counts before conversion or a follow-up read."""
    return (
        type(rows) is int
        and type(filled) is int
        and type(distinct) is int
        and 0 <= distinct <= filled <= rows
        and bool(filled) == bool(distinct)
    )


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
