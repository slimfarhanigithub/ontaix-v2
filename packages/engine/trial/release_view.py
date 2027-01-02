"""Literal-only study views and a single explicit physical table per release."""

from __future__ import annotations

from datetime import date

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.models.catalog import Catalog, TableRef
from ontaix_engine.validation import validate_drafted_sql


def literal(value: date | str | int | None, kind: str) -> str:
    if value is None:
        return f"CAST(NULL AS {kind})"
    if isinstance(value, date):
        return f"DATE '{value.isoformat()}'"
    if isinstance(value, int):
        return f"BIGINT '{value}'"
    return "'" + value.replace("'", "''") + "'"


def allowed_table(sql: str, release: Catalog, ref: TableRef) -> bool:
    """Verify physical names on the original SQL as well as the resolved binding."""
    result = validate_drafted_sql(sql, release)
    if not result.ok or set(result.tables) != {ref.qualified}:
        return False
    try:
        queries = sqlglot.parse(sql, read="trino")
    except SqlglotError:
        return False
    if len(queries) != 1 or not isinstance(queries[0], exp.Query):
        return False
    tree = queries[0]
    logical = logical_tables(tree)
    tables = [table for table in tree.find_all(exp.Table) if id(table) not in logical]
    return bool(tables) and all(
        (t.catalog, t.db, t.name) == (ref.source, ref.schema_name, ref.table) for t in tables
    )
