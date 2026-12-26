"""Isolated synthetic parent and detail sources with independently scoped projections."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from ontaix_engine.analytics.related import RelatedRelease, checked_related
from trial.postgres_load import _check
from trial.related_data import example, validate_rows
from trial.release_view import literal
from trial.typed_requests import TYPES

PARENT = ("bigint", "date", "bigint", "varchar")
SAMPLES = (0, 1, 3, 5, 6, 9, 11)


def project(r: RelatedRelease, parents: list[tuple], details: list[tuple]) -> tuple[list[tuple], list[tuple]]:
    """Python specification for the approved parent and child views."""
    r = checked_related(r)
    for rows in (parents, details):
        _check(len({row[0] for row in rows}) == len(rows) and all(type(row[0]) is int for row in rows))
    visible = sorted(p for p in parents if p[3] in r.permitted_zones)
    ids = {p[0] for p in visible}
    children = sorted(c for c in details if c[1] in ids and c[7] in r.detail.permitted_areas)
    validate_rows(r, visible, children)
    return visible, children


def _cell(value, kind):
    if kind == "boolean":
        _check(type(value) is bool)
        return "TRUE" if value else "FALSE"
    if kind == "date":
        return literal(date.fromisoformat(value), kind)
    return literal(value, kind)


def install(
    table: str, fields: tuple, kinds: tuple, rows: list[tuple], predicate: str, number: int
) -> list[tuple[str, str]]:
    _check(type(number) is int and number >= 0 and table.startswith("memory.ops.") and bool(rows))
    raw = f"memory.ops.input_{number}"
    columns = ", ".join(fields)
    values = ",".join(
        "(" + ",".join(_cell(x, t) for x, t in zip(row, kinds, strict=True)) + ")" for row in rows
    )
    projection = ", ".join(f"CAST({c} AS {t}) AS {c}" for c, t in zip(fields, kinds, strict=True))
    base = f"SELECT {projection} FROM (VALUES {values}) AS src({columns})"
    select = f"SELECT {columns} FROM {raw} WHERE {predicate}"
    metadata = (
        "SELECT column_name, data_type FROM memory.information_schema.columns "
        f"WHERE table_schema = 'ops' AND table_name = '{table.split('.')[-1]}' ORDER BY ordinal_position"
    )
    return [
        (base, f"CREATE TABLE {raw} AS "),
        (select, f"CREATE OR REPLACE VIEW {table} SECURITY INVOKER AS "),
        (metadata, ""),
        ("SELECT * FROM " + table, ""),
    ]


def scoped(column: str, areas: tuple[str, ...]) -> str:
    return column + " IN (" + ", ".join(literal(a, "varchar") for a in areas) + ")"


def commands(
    r: RelatedRelease, parents: list[tuple], details: list[tuple], index: int
) -> list[list[tuple[str, str]]]:
    r = checked_related(r)
    d = r.detail
    fk = d.fields[1]
    key = r.parent_fields[0]
    detail_scope = (
        scoped(d.fields[7], d.permitted_areas) + f" AND {fk} IN (SELECT {key} FROM {r.parent_table})"
    )
    return [
        install(
            r.parent_table,
            r.parent_fields,
            PARENT,
            parents,
            scoped(r.parent_fields[3], r.permitted_zones),
            index * 2,
        ),
        install(d.table, d.fields, TYPES, details, detail_scope, index * 2 + 1),
    ]


@lru_cache
def fixture(k: int):
    from trial.order_controls import source

    _check(k in SAMPLES)
    r = example()
    data, _ = source(29, k)
    keys = sorted({c[1] for c in data})
    parents = [(a, "2024-02-29", (-75, 800, 800, 0)[a % 4], ("East", "North")[a % 2]) for a in keys]
    if k != 5:
        parents.extend([(900001, "2025-01-03", 800, "East"), (900002, "2025-01-03", 800, "North")])
    parents.append((900003, "2025-01-03", 555555, "Secret"))
    details = list(data)
    for i, (ref, location) in enumerate(
        [(900003, "Rose"), (900002, "Palm"), (None, "Rose"), (900099, "Ivy")]
    ):
        details.append((99000000 + i, ref, "2025-01-04", "D", 4321, 1234567, None, location, True))
    visible = project(r, parents, details)
    _check(len(visible[0]) == len(parents) - 1 and visible[1] == data)
    return visible, commands(r, parents, details, k)
