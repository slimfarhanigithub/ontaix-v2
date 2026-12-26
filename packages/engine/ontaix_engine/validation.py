"""The check of a drafted query against a release catalog: one SELECT, approved tables, columns and joins.

The data plane runs the same kind of check before a drafted query reaches a data source. The engine
uses it to send its own errors back to the model before it returns a draft, and the trial uses it to
measure whether a draft stays inside the catalog.
"""

from __future__ import annotations

from typing import Any

import sqlglot
from pydantic import BaseModel, ConfigDict
from sqlglot import exp
from sqlglot.errors import OptimizeError, ParseError, SchemaError, TokenError
from sqlglot.optimizer.normalize_identifiers import normalize_identifiers
from sqlglot.optimizer.qualify import qualify
from sqlglot.schema import MappingSchema

from ontaix_engine.draft_sources import DraftSources, has_source_wildcard, logical_tables
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog, TableRef
from ontaix_engine.release import require_bindings


class ValidationResult(BaseModel):
    """The outcome of the check, with every error and every element the query used."""

    model_config = ConfigDict(frozen=True)

    ok: bool
    errors: tuple[str, ...]
    tables: tuple[str, ...] = ()
    columns: tuple[str, ...] = ()


def validate_drafted_sql(sql: str, catalog: Catalog, dialect: str = "trino") -> ValidationResult:
    """Check that ``sql`` is one SELECT that reads only the tables, columns and joins of ``catalog``."""
    return resolve_drafted_sql(sql, catalog, dialect)[0]


def resolve_drafted_sql(
    sql: str, catalog: Catalog, dialect: str = "trino"
) -> tuple[ValidationResult, exp.Query | None]:
    """Return a qualified tree for analysis only when all release checks succeeded."""
    try:
        require_bindings(catalog)
    except EngineUnavailableError as error:
        return ValidationResult(ok=False, errors=(str(error),)), None
    try:
        statements = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
    except (ParseError, TokenError) as error:
        return ValidationResult(ok=False, errors=(f"cannot parse: {error}",)), None
    if len(statements) != 1:
        return ValidationResult(ok=False, errors=(f"expected one statement, found {len(statements)}",)), None
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        return ValidationResult(ok=False, errors=(f"only SELECT is allowed, found {tree.key.upper()}",)), None
    if any(isinstance(node, _WRITES) for node in tree.walk()):
        return ValidationResult(ok=False, errors=("the statement writes or changes data",)), None

    # A natural join can also read matching columns absent from the caller's release.
    # Check before qualification infers a condition using only the visible subset.
    if any(join.method == "NATURAL" for join in tree.find_all(exp.Join)):
        return ValidationResult(ok=False, errors=("name the approved relationship with ON or USING",)), None

    allowed = _allowed_tables(catalog)
    errors: list[str] = []
    try:
        normalize_identifiers(tree, dialect=dialect)
        derived = logical_tables(tree)
    except OptimizeError as error:
        return ValidationResult(ok=False, errors=(f"cannot resolve query sources: {error}",)), None
    for table in tree.find_all(exp.Table):
        if id(table) in derived:
            continue
        ref = _resolve(table, allowed)
        if ref is None:
            errors.append(f"table {table.sql(dialect=dialect)} is not in the catalog")
            continue
        if table.alias_column_names:
            errors.append("use the catalog column names instead of positional names on a physical table")
            continue
        _set_qualified(table, ref)
    if errors:
        return ValidationResult(ok=False, errors=tuple(errors)), None

    # A caller may see a concept and count its rows without any visible fields.
    # An empty SQLGlot table is invalid. Check actual resolved columns separately.
    visible = {ref: {name.lower() for name in catalog.columns_of(ref)} for ref in allowed.values()}
    schema: dict[str, Any] = {}
    for ref, columns in visible.items():
        if columns:
            schema.setdefault(ref.source, {}).setdefault(ref.schema_name, {})[ref.table] = {
                column: "unknown" for column in sorted(columns)
            }
    try:
        if has_source_wildcard(tree):
            return ValidationResult(
                ok=False, errors=("list explicit catalog columns instead of a source wildcard",)
            ), None
        mapping = MappingSchema(schema, dialect=dialect)
        qualified = qualify(
            tree,
            schema=mapping,
            expand_alias_refs=False,
            dialect=dialect,
            validate_qualify_columns=True,
            quote_identifiers=False,
            identify=False,
        )
    except (OptimizeError, SchemaError) as error:
        return ValidationResult(ok=False, errors=(f"column outside the catalog: {error}",)), None

    try:
        sources = DraftSources(qualified, allowed, visible, mapping)
        errors.extend(sources.check(catalog))
    except OptimizeError as error:
        return ValidationResult(ok=False, errors=(f"cannot resolve query sources: {error}",)), None
    result = ValidationResult(
        ok=not errors,
        errors=tuple(errors),
        tables=tuple(sorted({ref.qualified for ref in sources.tables.values()})),
        columns=tuple(sorted(sources.columns)),
    )
    return result, qualified if result.ok and isinstance(qualified, exp.Query) else None


_WRITES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.Command,
)


def _allowed_tables(catalog: Catalog) -> dict[tuple[str, str, str], TableRef]:
    refs = {b.table for b in catalog.concepts}
    return {(r.source.lower(), r.schema_name.lower(), r.table.lower()): r for r in refs}


def _resolve(table: exp.Table, allowed: dict[tuple[str, str, str], TableRef]) -> TableRef | None:
    name, db, cat = table.name.lower(), table.db.lower(), table.catalog.lower()
    matches = [
        ref
        for (source, schema, tbl), ref in allowed.items()
        if tbl == name and (not db or db == schema) and (not cat or cat == source)
    ]
    return matches[0] if len(matches) == 1 else None


def _set_qualified(table: exp.Table, ref: TableRef) -> None:
    table.set("catalog", exp.to_identifier(ref.source))
    table.set("db", exp.to_identifier(ref.schema_name))
    table.set("this", exp.to_identifier(ref.table))
