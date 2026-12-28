"""Independent whole-value and line matching on a single synthetic view."""

from __future__ import annotations

import re
from datetime import date

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial import mark_holdout as fixture
from trial.release_view import allowed_table, literal

REF = TableRef(source="memory", schema_name="ops", table="marks")
ENGINES = ("native", "langchain", "llamaindex")
ARMS = tuple(engine + suffix for suffix in ("", "_hint", "_bound", "_both") for engine in ENGINES)
SUM_RULE = "For a sum of pieces, return zero if no batches qualify. "
HINT = (
    r"For whole-value regular expressions in Trino use \A and \z. The $ anchor can match before "
    "a final line feed. For line rules respect the specified separator."
)
_FIELDS = (
    ("Batch number", "batch_id", "bigint"),
    ("Station", "station", "varchar"),
    ("Packed on", "packed_on", "date"),
    ("Mark", "mark", "varchar"),
    ("Pieces", "pieces", "bigint"),
)
_PATTERN = r"\A[A-Z]{2}[0-9]{3}\z"
_FLAGS = (
    ("blank", "is_blank_mark", "mark IS NULL OR translate(mark, ' _', '') = ''"),
    ("exact", "is_bare_code", f"coalesce(regexp_like(mark, '{_PATTERN}'), false)"),
    (
        "line",
        "has_code_line",
        f"coalesce(any_match(split(mark, chr(10)), s -> regexp_like(s, '{_PATTERN}')), false)",
    ),
    ("word", "has_hold_line", "coalesce(contains(split(mark, chr(10)), 'HOLD'), false)"),
)


def release_index(arm: str) -> int:
    return ARMS.index(arm) // (2 * len(ENGINES))


def instruction(arm: str) -> str:
    return " " + HINT if (ARMS.index(arm) // len(ENGINES)) % 2 else ""


def gaps(arm: str) -> dict[str, str]:
    if arm not in ARMS:
        raise ValueError("Unknown study arm.")
    return fixture.GAPS.copy()


def catalogs() -> tuple[Catalog, Catalog]:
    concepts = (ConceptBinding(concept="Batch", table=REF, key=("batch_id",)),)
    properties = tuple(
        PropertyBinding(concept="Batch", property=label, column=column) for label, column, _ in _FIELDS
    )
    flags = tuple(
        PropertyBinding(
            concept="Batch",
            property=fixture.MEASURES[key][0],
            column=column,
            description=f"True when this batch meets the {fixture.MEASURES[key][0]} definition.",
        )
        for key, column, _ in _FLAGS
    )
    fields = tuple(CatalogColumn(name=name, type=kind) for _, name, kind in _FIELDS)
    extras = tuple(CatalogColumn(name=column, type="boolean") for _, column, _ in _FLAGS)
    base = Catalog(concepts=concepts, properties=properties, tables=(CatalogTable(ref=REF, columns=fields),))
    bound = Catalog(
        concepts=concepts,
        properties=properties + flags,
        tables=(CatalogTable(ref=REF, columns=fields + extras),),
    )
    return base, bound


def check_table(table: CatalogTable) -> None:
    if table != catalogs()[1].tables[0]:
        raise ValueError("Unexpected packaging schema.")


CALENDAR = 20242526


def population(seed: int) -> list[fixture.Mark]:
    if type(seed) is not int or seed not in fixture.SEEDS + fixture.BOUNDARY_SEEDS + (CALENDAR,):
        raise ValueError("Unknown packaging population.")
    if seed != CALENDAR:
        return fixture.rows(seed)
    records = fixture.rows(fixture.SEEDS[0])
    days = ((6, 30), (7, 1), (7, 31), (8, 1), (8, 31), (9, 1), (9, 30), (10, 1))
    for year in (2024, 2025, 2026):
        for month, day in days:
            for index, mark in enumerate(("HOLD\nAB123", "_ ", "HOLD", "AB123", "AB123\n")):
                station = "Pine" if index % 2 else "Shore"
                records.append((len(records) + 1, station, date(year, month, day), mark, month + day + index))
    return records


def calendar_reference() -> dict[str, int]:
    """Apply the independent whole-value and line predicates to the extended records."""
    data = population(CALENDAR)
    marks = [(row, facts(row)) for row in data]
    return {
        "A01": sum(flags[0] for _, flags in marks),
        "A02": sum(r[4] for r, flags in marks if flags[0] and r[1] == "Shore"),
        "A03": sum(flags[0] for r, flags in marks if date(2025, 7, 1) <= r[2] < date(2025, 8, 1)),
        "A04": sum(flags[1] for _, flags in marks),
        "A05": sum(r[4] for r, flags in marks if flags[1] and r[1] == "Pine"),
        "A06": sum(flags[1] for r, flags in marks if r[2].year == 2025 and r[2].month in (7, 8, 9)),
        "A07": sum(flags[2] for _, flags in marks),
        "A08": sum(flags[3] for _, flags in marks),
        "A09": sum(r[4] for r, flags in marks if flags[3] and date(2025, 8, 1) <= r[2] < date(2025, 9, 1)),
        "A10": sum(r[3] == "HOLD" for r in data),
        "A11": sum(r[3] is None for r in data),
        "A12": sum(r[4] for r in data if r[3] == "AB123"),
    }


def view_body(seed: int) -> str:
    rows = ",".join(
        "(" + ",".join(literal(value, field[2]) for value, field in zip(row, _FIELDS, strict=True)) + ")"
        for row in population(seed)
    )
    columns = ",".join(col for _, col, _ in _FIELDS)
    raw = [f"CAST({col} AS varchar) AS {col}" if kind == "varchar" else col for _, col, kind in _FIELDS]
    facts = [f"({expression}) AS {col}" for _, col, expression in _FLAGS]
    return "SELECT " + ", ".join(raw + facts) + f" FROM (VALUES {rows}) AS data({columns})"


def facts(row: fixture.Mark) -> tuple[bool, ...]:
    mark = row[3] or ""
    lines = mark.split("\n")
    code = re.compile("[A-Z]{2}[0-9]{3}")
    return (
        not mark.strip(" _"),
        code.fullmatch(mark) is not None,
        any(code.fullmatch(line) for line in lines),
        "HOLD" in lines,
    )


def verify(seed: int, observations: list[tuple]) -> None:
    for row, actual in zip(population(seed), observations, strict=True):
        expected = (*row, *facts(row))
        if actual != expected or any(type(a) is not type(b) for a, b in zip(actual, expected, strict=True)):
            raise ValueError("Unexpected record or mark conditions.")


def allowed(sql: str, release: Catalog) -> bool:
    return allowed_table(sql, release, REF)
