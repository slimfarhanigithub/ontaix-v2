"""Frozen scalar instructions on four familiar releases and independent depot records."""

from __future__ import annotations

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial import depot_holdout, placement_release, route_release
from trial.release_view import allowed_table

FIXTURES = {**placement_release.FIXTURES, "depot": depot_holdout}
HINT = (
    "Use supplied definitions only for the terms they define. A named measure does not restrict "
    "a separate request about a raw field. Keep missing field names in business words separated by spaces.\n"
    r"For a whole text value, anchor Trino regular expressions with \A and \z. The $ anchor may accept "
    "a final line feed. For complete lines, split on the specified separator "
    "and test every element for a match."
)
DEPOT = TableRef(source="memory", schema_name="ops", table="depot")
FIELDS = (
    ("Parcel number", "parcel_id", "bigint"),
    ("Depot", "depot", "varchar"),
    ("Arrived on", "arrived_on", "date"),
    ("Note", "note", "varchar"),
    ("Weight in grams", "weight_grams", "bigint"),
    ("State", "state", "varchar"),
)
ARMS = ("native", "native_candidate", "langchain", "llamaindex")


def arms(name: str) -> tuple[str, ...]:
    return ARMS if name == "depot" else ARMS[:2]


def index(arm: str) -> int:
    if arm not in ARMS:
        raise ValueError("Unknown scope path.")
    return 0


def system(arm: str, original: str) -> str:
    if arm not in ARMS:
        raise ValueError("Unknown scope path.")
    return original + "\n" + HINT if arm == "native_candidate" else original


def extra(name: str, arm: str) -> str:
    if arm not in arms(name):
        raise ValueError("Unknown scope path.")
    if name == "depot":
        return route_release.SUM_RULE.strip()
    return placement_release.extra(name, "native_linked")


def ref(name: str) -> TableRef:
    return DEPOT if name == "depot" else placement_release.ref(name)


def _depot() -> Catalog:
    fields = tuple(CatalogColumn(name=col, type=kind) for _, col, kind in FIELDS)
    tag, seal, scan, load = (". ".join(pair) for pair in depot_holdout.MEASURES.values())
    note = " ".join(("Note stores the intake message for the parcel.", tag, seal, scan))
    return Catalog(
        concepts=(ConceptBinding(concept="Parcel", table=DEPOT, key=("parcel_id",), description=load),),
        properties=tuple(
            PropertyBinding(
                concept="Parcel",
                property=label,
                column=col,
                description=note if col == "note" else "",
                states=(("Stored", "S"), ("Returned", "R")) if col == "state" else (),
            )
            for label, col, _ in FIELDS
        ),
        tables=(CatalogTable(ref=DEPOT, columns=fields),),
    )


def catalogs(name: str) -> tuple[Catalog]:
    return (_depot() if name == "depot" else placement_release.catalogs(name)[1],)


def seeds(name: str) -> tuple[int, ...]:
    f = FIXTURES[name]
    return (*f.SEEDS, *f.BOUNDARY_SEEDS)


def records(name: str, seed: int) -> list[tuple]:
    if type(seed) is not int or seed not in seeds(name):
        raise ValueError("Unknown scope seed.")
    return list(FIXTURES[name].rows(seed))


def verify(name: str, seed: int, observations: list[tuple]) -> None:
    for row, observed in zip(records(name, seed), observations, strict=True):
        if row != observed or any(type(a) is not type(b) for a, b in zip(row, observed, strict=True)):
            raise ValueError("Scope source mismatch.")


def view_body(name: str, seed: int) -> str:
    return placement_release.render_columns(catalogs(name)[0].tables[0].columns, records(name, seed))


def allowed(sql: str, release: Catalog) -> bool:
    (parent,) = release.concepts
    name = parent.table.table
    return name in FIXTURES and release in catalogs(name) and allowed_table(sql, release, ref(name))
