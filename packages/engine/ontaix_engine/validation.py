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
from sqlglot.errors import OptimizeError, ParseError, TokenError
from sqlglot.optimizer.qualify import qualify

from ontaix_engine.key_types import ColumnKey, text_joins
from ontaix_engine.models.catalog import Catalog, TableRef


class ValidationResult(BaseModel):
    """The outcome of the check, with every error and every element the query used."""

    model_config = ConfigDict(frozen=True)

    ok: bool
    errors: tuple[str, ...]
    tables: tuple[str, ...] = ()
    columns: tuple[str, ...] = ()


def validate_drafted_sql(sql: str, catalog: Catalog, dialect: str = "trino") -> ValidationResult:
    """Check that ``sql`` is one SELECT that reads only the tables, columns and joins of ``catalog``."""
    try:
        statements = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
    except (ParseError, TokenError) as error:
        return ValidationResult(ok=False, errors=(f"cannot parse: {error}",))
    if len(statements) != 1:
        return ValidationResult(ok=False, errors=(f"expected one statement, found {len(statements)}",))
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        return ValidationResult(ok=False, errors=(f"only SELECT is allowed, found {tree.key.upper()}",))
    if any(isinstance(node, _WRITES) for node in tree.walk()):
        return ValidationResult(ok=False, errors=("the statement writes or changes data",))

    allowed = _allowed_tables(catalog)
    errors: list[str] = []
    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    physical: dict[str, TableRef] = {}
    for table in tree.find_all(exp.Table):
        if not table.db and table.name.lower() in cte_names:
            continue
        ref = _resolve(table, allowed)
        if ref is None:
            errors.append(f"table {table.sql(dialect=dialect)} is not in the catalog")
            continue
        _set_qualified(table, ref)
        physical[table.alias_or_name.lower()] = ref
    if errors:
        return ValidationResult(ok=False, errors=tuple(errors))

    schema: dict[str, Any] = {}
    for ref in allowed.values():
        schema.setdefault(ref.source, {}).setdefault(ref.schema_name, {})[ref.table] = {
            column: "unknown" for column in sorted(catalog.columns_of(ref))
        }
    try:
        qualified = qualify(
            tree,
            schema=schema,
            dialect=dialect,
            validate_qualify_columns=True,
            quote_identifiers=False,
            identify=False,
        )
    except OptimizeError as error:
        return ValidationResult(ok=False, errors=(f"column outside the catalog: {error}",))

    aliases = _physical_aliases(qualified, allowed)
    columns: set[str] = set()
    for column in qualified.find_all(exp.Column):
        ref = aliases.get(column.table.lower())
        if ref is not None:
            columns.add(f"{ref.qualified}.{column.name}")

    errors.extend(_unapproved_joins(qualified, aliases, catalog))
    return ValidationResult(
        ok=not errors,
        errors=tuple(errors),
        tables=tuple(sorted({ref.qualified for ref in aliases.values()})),
        columns=tuple(sorted(columns)),
    )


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


def _physical_aliases(tree: exp.Expr, allowed: dict[tuple[str, str, str], TableRef]) -> dict[str, TableRef]:
    aliases: dict[str, TableRef] = {}
    for table in tree.find_all(exp.Table):
        key = (table.catalog.lower(), table.db.lower(), table.name.lower())
        if key in allowed:
            aliases[table.alias_or_name.lower()] = allowed[key]
    return aliases


def _exact_text_operand(operand: exp.Expr, *, integer: bool) -> bool:
    operand = operand.unnest()
    if isinstance(operand, exp.Column):
        return not integer
    if not isinstance(operand, exp.Cast):
        return False
    target = operand.args.get("to")
    return (
        isinstance(target, exp.DataType)
        and target.this == exp.DataType.Type.VARCHAR
        and not target.expressions
        and isinstance(operand.this.unnest(), exp.Column)
    )


def _comparison_keys(operand: exp.Expr, aliases: dict[str, TableRef]) -> set[ColumnKey]:
    return {
        (aliases[c.table.lower()], c.name.lower())
        for c in operand.walk(prune=lambda node: isinstance(node, (exp.AggFunc, exp.Query, exp.Window)))
        if isinstance(c, exp.Column) and c.table.lower() in aliases
    }


def _unapproved_joins(tree: exp.Expr, aliases: dict[str, TableRef], catalog: Catalog) -> list[str]:
    approved: set[frozenset[tuple[TableRef, str]]] = {
        frozenset({(r.from_table, r.from_column.lower()), (r.to_table, r.to_column.lower())})
        for r in catalog.relationships
    }
    errors: list[str] = []
    for join in tree.find_all(exp.Join):
        if join.args.get("on") is None and join.args.get("using") is None:
            if isinstance(join.this, exp.Table):
                errors.append(f"join of {join.this.sql()} has no condition")
    mixed = text_joins(catalog)
    for eq in tree.find_all(exp.EQ, exp.NullSafeEQ):
        # Inspect the original operands before unwrapping casts for the location check.
        if mixed:
            a = _comparison_keys(eq.left, aliases)
            b = _comparison_keys(eq.right, aliases)
            for text, number in mixed:
                if text in a and number in b:
                    reference, key = eq.left, eq.right
                elif number in a and text in b:
                    reference, key = eq.right, eq.left
                else:
                    continue
                if not _exact_text_operand(reference, integer=False) or not _exact_text_operand(
                    key, integer=True
                ):
                    errors.append("preserve the text reference and CAST the integer key AS VARCHAR")
                    break
        left, right = eq.left, eq.right
        while isinstance(left, exp.Cast):
            left = left.this
        while isinstance(right, exp.Cast):
            right = right.this
        if not (isinstance(left, exp.Column) and isinstance(right, exp.Column)):
            continue
        left_ref, right_ref = aliases.get(left.table.lower()), aliases.get(right.table.lower())
        if left_ref is None or right_ref is None or left.table.lower() == right.table.lower():
            continue
        pair = frozenset({(left_ref, left.name.lower()), (right_ref, right.name.lower())})
        if pair not in approved:
            errors.append(
                f"join {left_ref.qualified}.{left.name} = {right_ref.qualified}.{right.name} "
                "is not an approved relationship"
            )
    return errors
