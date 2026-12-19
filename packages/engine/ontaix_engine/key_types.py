"""Identify approved text-to-integer relationships using the supplied column metadata."""

from __future__ import annotations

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


def text_joins(catalog: Catalog) -> set[tuple[ColumnKey, ColumnKey]]:
    """Return pairs in text, integer order regardless of relationship direction."""
    types = {(t.ref, c.name.lower()): c.type for t in catalog.tables for c in t.columns}
    pairs = set()
    for rel in catalog.relationships:
        a = (rel.from_table, rel.from_column.lower())
        b = (rel.to_table, rel.to_column.lower())
        for left, right in ((a, b), (b, a)):
            if text_to_integer(types.get(left, ""), types.get(right, "")):
                pairs.add((left, right))
    return pairs
