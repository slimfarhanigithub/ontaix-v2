"""Check the inventory before discovery uses any field, value or inferred reference."""

from __future__ import annotations

import re

from pydantic import ValidationError

from ontaix_engine.discovery_scope import InventoryError, table_index, table_names
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile
from ontaix_engine.native import freshness
from ontaix_engine.native.metadata_source import JoinProfiler, MetadataSource


def field_key(name: str) -> str:
    """Find ambiguous names only. A value still needs an exact metadata match."""
    return name.strip().casefold()


def _plain_ref(ref: object) -> bool:
    return type(ref) is TableRef and all(
        type(getattr(ref, attr, None)) is str for attr in ("source", "schema_name", "table")
    )


def require_materialized(table: CatalogTable) -> None:
    """A copied model can contain deferred values that fail after the source read."""
    if (
        type(table) is not CatalogTable
        or not _plain_ref(table.ref)
        or type(table.columns) is not tuple
        or type(table.key) is not tuple
        or any(type(name) is not str for name in table.key)
        or any(
            type(field) is not CatalogColumn or type(field.name) is not str or type(field.type) is not str
            for field in table.columns
        )
    ):
        raise InventoryError("Incomplete table metadata.")


def _require_table(table: CatalogTable) -> None:
    require_materialized(table)
    fields = {field_key(col.name) for col in table.columns}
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
    measured = None
    unavailable = False
    try:
        measured = source.join_profile(left.table, field, right.table, key)
    except (InventoryError, ValidationError):
        # An absent measurement follows the same validation path as invalid counts below.
        pass
    except Exception:
        unavailable = True
    if unavailable:
        # Stop optional checks too, without retaining a reference to the driver error.
        raise EngineUnavailableError("The relationship check is unavailable.")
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
    # Validate the original carrier before any conversion or set operation.
    filled = getattr(field, "filled", None)
    distinct = getattr(field, "distinct", None)
    values = getattr(field, "values", None)
    if isinstance(values, tuple) and type(values) is not tuple:
        raise InventoryError("Incomplete example values.")
    return (
        valid_counts(rows, filled, distinct)
        and isinstance(values, tuple)
        and len(values) <= field.distinct
        and all(type(value) is str for value in values)
        and len(values) == len(set(values))
        and (
            field.latest is None
            or (
                type(field.latest) is str
                and field.filled > 0
                and freshness.parse(field.column.type, field.latest) is not None
            )
        )
    )


def profile_fields(profile: TableProfile | None, ref: TableRef) -> dict[str, ColumnProfile | None] | None:
    """Index this observation once. An invalid or ambiguous field cannot supply examples."""
    if (
        type(profile) is not TableProfile
        or not _plain_ref(getattr(profile, "table", None))
        or profile.table != ref
    ):
        return None
    rows = getattr(profile, "rows", None)
    columns = getattr(profile, "columns", None)
    if isinstance(columns, tuple) and type(columns) is not tuple:
        raise InventoryError("Incomplete column inventory.")
    if type(rows) is not int or rows < 0 or not isinstance(columns, tuple):
        return None
    fields: dict[str, ColumnProfile | None] = {}
    for field in columns:
        if type(field) is not ColumnProfile:
            return None
        column = getattr(field, "column", None)
        if type(column) is not CatalogColumn or type(getattr(column, "name", None)) is not str:
            return None
        key = field_key(column.name)
        if not key:
            return None
        if key in fields or type(getattr(column, "type", None)) is not str or not _consistent(field, rows):
            fields[key] = None
        else:
            fields[key] = field
    return fields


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
        fields = profile_fields(profiles[ref], ref)
        if (
            fields is None
            or len(fields) != len(table.columns)
            or any(
                (field := fields.get(field_key(column.name))) is None or field.column != column
                for column in table.columns
            )
        ):
            raise InventoryError("A discovery profile does not match the current inventory.")
