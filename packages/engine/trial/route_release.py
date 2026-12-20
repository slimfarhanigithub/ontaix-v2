"""One synthetic fare release and a frozen native scalar prompt candidate."""

from __future__ import annotations

from datetime import date

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial import mark_release, route_holdout
from trial.release_view import allowed_table, literal

REF = TableRef(source="memory", schema_name="ops", table="fares")
ARMS = ("native", "native_candidate", "langchain", "llamaindex")
SUM_RULE = "Return zero for every sum over no matches. "
_FIELDS = (
    ("Fare number", "fare_id", "bigint"),
    ("Route", "route", "varchar"),
    ("Boarded on", "boarded_on", "date"),
    ("Note", "note", "varchar"),
    ("Amount in cents", "amount_cents", "bigint"),
    ("State", "state", "varchar"),
)
_STATES = (("Paid", "P"), ("Voided", "V"))


def system(arm: str, original: str) -> str:
    if arm not in ARMS:
        raise ValueError("Unknown transit arm.")
    return original + "\n" + mark_release.HINT if arm == "native_candidate" else original


def catalog() -> Catalog:
    fields = tuple(CatalogColumn(name=name, type=kind) for _, name, kind in _FIELDS)
    return Catalog(
        concepts=(ConceptBinding(concept="Fare", table=REF, key=("fare_id",)),),
        properties=tuple(
            PropertyBinding(
                concept="Fare", property=label, column=col, states=_STATES if col == "state" else ()
            )
            for label, col, _ in _FIELDS
        ),
        tables=(CatalogTable(ref=REF, columns=fields),),
    )


def view_body(seed: int) -> str:
    if type(seed) is not int or seed not in route_holdout.SEEDS + route_holdout.BOUNDARY_SEEDS:
        raise ValueError("Unknown fare population.")
    return _render(tuple(route_holdout.rows(seed)))


def diagnostic_view() -> str:
    return _render(DIAGNOSTIC)


def _render(fares: tuple[route_holdout.Fare, ...]) -> str:
    rows = ",".join(
        "(" + ",".join(literal(value, field[2]) for value, field in zip(row, _FIELDS, strict=True)) + ")"
        for row in fares
    )
    columns = ",".join(col for _, col, _ in _FIELDS)
    raw = [f"CAST({col} AS varchar) AS {col}" if kind == "varchar" else col for _, col, kind in _FIELDS]
    return "SELECT " + ", ".join(raw) + f" FROM (VALUES {rows}) AS data({columns})"


def verify(seed: int, observations: list[tuple]) -> None:
    for expected, actual in zip(route_holdout.rows(seed), observations, strict=True):
        if actual != expected or any(type(a) is not type(b) for a, b in zip(actual, expected, strict=True)):
            raise ValueError("Unexpected transit fare.")


def allowed(sql: str, release: Catalog) -> bool:
    return allowed_table(sql, release, REF)


# Post-trial counterexamples. Keep all six blind populations byte-for-byte unchanged.
DIAGNOSTIC: tuple[route_holdout.Fare, ...] = (
    (1, "Quay", date(2024, 12, 30), "x\ny\nSTOP", 105, "P"),
    (2, "Oak", date(2024, 2, 29), "x\ny\nz\nSTOP\nw", 155, "P"),
    (3, "Oak", date(2025, 2, 28), "STOP\nSTOP", 190, "V"),
    (4, "Oak", date(2024, 2, 27), "STOP\r\n", 245, "V"),
    (5, "Meadow", date(2025, 1, 1), ".\n", 275, "V"),
    (6, "Meadow", date(2023, 1, 1), ".\t", 350, "V"),
    (7, "Harbor", date(2023, 12, 31), None, 425, "P"),
    (8, "Harbor", date(2025, 3, 1), "F-1820\n", 105, "P"),
    (9, "Harbor", date(2025, 2, 1), "F-1820", 155, "P"),
    (10, "Harbor", date(2024, 12, 28), "STOP", 190, "P"),
    (11, "Oak", date(2024, 12, 29), "STOP\n", 245, "P"),
    (12, "Meadow", date(2025, 1, 4), "", 275, "V"),
    (13, "Oak", date(2025, 1, 5), "\t", 350, "P"),
    (14, "Oak", date(2025, 2, 1), "STOP", 425, "V"),
    (15, "Oak", date(2023, 1, 1), "F-1820", 105, "P"),
    (16, "Quay", date(2024, 1, 1), "STOP\r", 155, "P"),
)


def diagnostic_expected() -> dict[str, int]:
    """Hand-selected fare IDs supply the expected contributions to each answer."""
    records = {r[0]: r for r in DIAGNOSTIC}

    def cents(*ids: int) -> int:
        return sum(records[i][4] for i in ids)

    return {
        "A01": 4,  # 6, 7, 12, 13
        "A02": cents(7, 13),
        "A03": 2,  # 6, 12
        "A04": 2,  # 9, 15
        "A05": cents(9),
        "A06": 1,  # 9
        "A07": 6,  # 1, 2, 3, 10, 11, 14
        "A08": cents(2, 3, 11, 14),
        "A09": 4,  # 1, 2, 10, 11
        "A10": 4,  # 1, 5, 11, 12
        "A11": cents(3, 14),
        "A12": 2,  # 10, 14
        "A13": 8,  # 1, 2, 8, 9 (= 15), 10, 11, 13, 16
        "A14": cents(10),
        "A15": cents(7, 15),
        "A16": cents(1, 2, 7, 8, 9, 10, 11, 13, 15, 16),
    }
