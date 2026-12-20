"""Two projections of the same synthetic Trino rental view. No model or execution here."""

from __future__ import annotations

from datetime import date

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from ontaix_engine.validation import validate_drafted_sql
from trial import rental_holdout as fixture

REF = TableRef(source="memory", schema_name="ops", table="rentals")
RATE_SEEDS = (38557, 39619, 40763, 41903, 42179, 43237)
ROUNDING_SEED = 44194
_FIELDS = (
    ("Hire number", "rental_id", "bigint"),
    ("Depot", "depot", "varchar"),
    ("Hired on", "hired_on", "date"),
    ("Due on", "due_on", "date"),
    ("Returned on", "returned_on", "date"),
    ("Status", "status", "varchar"),
    ("Voucher", "voucher", "varchar"),
    ("Charge in cents", "charge_cents", "bigint"),
)
_STATES = (("Returned", "R"), ("Active", "A"), ("Voided", "V"))
# These are per-record conditions. They do not depend on a question or reference answer.
_FLAGS = (
    (
        "Return base",
        "return_base",
        "timely",
        "included in the denominator",
        "status = 'R' AND due_on IS NOT NULL AND returned_on IS NOT NULL",
    ),
    (
        "Return hit",
        "return_hit",
        "timely",
        "included in the numerator",
        "status = 'R' AND coalesce(returned_on <= due_on, false)",
    ),
    ("Deadline base", "deadline_base", "dated", "included in the denominator", "status IN ('R','A')"),
    (
        "Deadline hit",
        "deadline_hit",
        "dated",
        "included in the numerator",
        "status IN ('R','A') AND due_on IS NOT NULL",
    ),
    ("Voucher absent", "voucher_absent", "missing", "included in the count", "voucher IS NULL"),
    (
        "Voucher unusable",
        "voucher_unusable",
        "unusable",
        "included in the count",
        "voucher IS NULL OR translate(voucher, ' ' || chr(9), '') = ''",
    ),
)


def catalogs() -> tuple[Catalog, Catalog]:
    concepts = (ConceptBinding(concept="Hire", table=REF, key=("rental_id",)),)
    properties = tuple(
        PropertyBinding(concept="Hire", property=label, column=col, states=_STATES if col == "status" else ())
        for label, col, _ in _FIELDS
    )
    columns = tuple(CatalogColumn(name=col, type=kind) for _, col, kind in _FIELDS)
    flags = tuple(
        PropertyBinding(
            concept="Hire",
            property=label,
            column=col,
            description=f"True when this hire is {role} of {fixture.MEASURES[code][0]}.",
        )
        for label, col, code, role, _ in _FLAGS
    )
    booleans = tuple(CatalogColumn(name=flag.column, type="boolean") for flag in flags)
    base = Catalog(concepts=concepts, properties=properties, tables=(CatalogTable(ref=REF, columns=columns),))
    bound = Catalog(
        concepts=concepts,
        properties=properties + flags,
        tables=(CatalogTable(ref=REF, columns=columns + booleans),),
    )
    return base, bound


def check_table(table: CatalogTable) -> None:
    if table != catalogs()[1].tables[0]:
        raise ValueError("Unexpected rental schema.")


def _literal(value: date | str | int | None, kind: str) -> str:
    if value is None:
        return f"CAST(NULL AS {kind})"
    if isinstance(value, date):
        return f"DATE '{value.isoformat()}'"
    if isinstance(value, int):
        return f"BIGINT '{value}'"
    return "'" + value.replace("'", "''") + "'"


def view_body(seed: int) -> str:
    allowed_seeds = fixture.SEEDS + fixture.BOUNDARY_SEEDS + RATE_SEEDS + (ROUNDING_SEED,)
    if type(seed) is not int or seed not in allowed_seeds:
        raise ValueError("Unknown rental population.")
    rows = ",".join(
        "(" + ",".join(_literal(value, field[2]) for value, field in zip(row, _FIELDS, strict=True)) + ")"
        for row in fixture.rows(seed)
    )
    columns = ",".join(field[1] for field in _FIELDS)
    raw = [f"CAST({col} AS varchar) AS {col}" if kind == "varchar" else col for _, col, kind in _FIELDS]
    facts = [f"({expression}) AS {col}" for _, col, _, _, expression in _FLAGS]
    return "SELECT " + ", ".join(raw + facts) + f" FROM (VALUES {rows}) AS data({columns})"


def facts(row: fixture.Rental) -> tuple[bool, ...]:
    """Independently check every flag even when an aggregate happens to match."""
    _, _, _, due, returned, status, voucher, _ = row
    completed = status == "R" and due is not None and returned is not None
    active = status != "V"
    return (
        completed,
        status == "R" and returned is not None and due is not None and (returned - due).days <= 0,
        active,
        active and due is not None,
        voucher is None,
        voucher is None or all(ord(char) in (9, 32) for char in voucher),
    )


def verify(seed: int, observations: list[tuple]) -> None:
    rows = fixture.rows(seed)
    for row, observed in zip(rows, observations, strict=True):
        expected = (*row, *facts(row))
        if observed != expected or any(
            type(a) is not type(b) for a, b in zip(observed, expected, strict=True)
        ):
            raise ValueError("Unexpected rental record or Boolean.")


def allowed(sql: str, release: Catalog) -> bool:
    """Verify physical names on the original SQL as well as the resolved binding."""
    result = validate_drafted_sql(sql, release)
    if not result.ok or set(result.tables) != {REF.qualified}:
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
    return bool(tables) and all((t.catalog, t.db, t.name) == ("memory", "ops", "rentals") for t in tables)
