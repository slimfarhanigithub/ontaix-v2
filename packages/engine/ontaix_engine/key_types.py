"""Identify approved text-to-integer relationships using the supplied column metadata."""

from __future__ import annotations

from collections.abc import Iterator

from ontaix_engine.models.catalog import Catalog, CatalogTable, TableRef

type ColumnKey = tuple[TableRef, str]

_TEXT = {"char", "character", "character varying", "varchar", "nvarchar", "text", "string"}
_INTEGERS = {"tinyint", "smallint", "integer", "int", "bigint"}


def text_to_integer(left: str, right: str) -> bool:
    return left.partition("(")[0].strip().lower() in _TEXT and right.strip().lower() in _INTEGERS


def with_current_types(catalog: Catalog, tables: dict[TableRef, CatalogTable]) -> Catalog:
    """Retain release types when the current metadata omits or cannot type a field."""
    by_table = {t.ref: t for t in catalog.tables}
    for ref, table in tables.items():
        previous = by_table.get(ref)
        columns = {c.name.lower(): c for c in previous.columns} if previous else {}
        for column in table.columns:
            if column.type.strip().lower() not in ("", "unknown"):
                columns[column.name.lower()] = column
        by_table[ref] = table.model_copy(update={"columns": tuple(columns.values())})
    return catalog.model_copy(update={"tables": tuple(by_table.values())})


def _endpoints(catalog: Catalog) -> Iterator[tuple[ColumnKey, ColumnKey, str, str]]:
    types = {(t.ref, c.name.lower()): c.type.strip().lower() for t in catalog.tables for c in t.columns}
    for rel in catalog.relationships:
        a = (rel.from_table, rel.from_column.lower())
        b = (rel.to_table, rel.to_column.lower())
        for left, right in ((a, b), (b, a)):
            yield left, right, types.get(left, ""), types.get(right, "")


def integer_keys(catalog: Catalog) -> set[ColumnKey]:
    """Only these keys may be widened before converting them to text."""
    return {a for a, _, kind, _ in _endpoints(catalog) if kind in _INTEGERS}


def text_joins(catalog: Catalog) -> set[tuple[ColumnKey, ColumnKey]]:
    """Return pairs in text, integer order regardless of relationship direction."""
    return {(a, b) for a, b, x, y in _endpoints(catalog) if text_to_integer(x, y)}


def bigint_casts(catalog: Catalog) -> set[tuple[ColumnKey, ColumnKey]]:
    """Allow widening a known integer, retaining legacy behavior only for two unknown types."""
    unknown = {"", "unknown"}
    return {(a, b) for a, b, x, y in _endpoints(catalog) if x in _INTEGERS or (x in unknown and y in unknown)}
