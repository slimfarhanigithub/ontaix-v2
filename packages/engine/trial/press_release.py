"""Print-job releases with and without row conditions and account identification."""

from __future__ import annotations

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial import press_holdout as fixture
from trial.release_view import allowed_table, literal

REF = TableRef(source="memory", schema_name="ops", table="print_jobs")
_FIELDS = (
    ("Job number", "job_id", "bigint"),
    ("Press", "press", "varchar"),
    ("Submitted on", "submitted_on", "date"),
    ("Promised on", "promised_on", "date"),
    ("Finished on", "finished_on", "date"),
    ("State", "state", "varchar"),
    ("Docket", "docket", "varchar"),
    ("Fee in cents", "fee_cents", "bigint"),
    ("Account code", "account_code", "varchar"),
)
_STATES = (("Completed", "C"), ("Pending", "P"), ("Cancelled", "X"))
_FLAGS = (
    (
        "Completion base",
        "completion_base",
        "timely",
        "in the denominator",
        "state = 'C' AND promised_on IS NOT NULL AND finished_on IS NOT NULL",
    ),
    (
        "Completion hit",
        "completion_hit",
        "timely",
        "in the numerator",
        "state = 'C' AND coalesce(finished_on <= promised_on, false)",
    ),
    ("Schedule base", "schedule_base", "dated", "in the denominator", "state IN ('C','P')"),
    (
        "Schedule hit",
        "schedule_hit",
        "dated",
        "in the numerator",
        "state IN ('C','P') AND promised_on IS NOT NULL",
    ),
    ("Docket absent", "docket_absent", "missing", "in the count", "docket IS NULL"),
    (
        "Docket unusable",
        "docket_unusable",
        "unusable",
        "in the count",
        "docket IS NULL OR translate(docket, ' -', '') = ''",
    ),
)


ENGINES = ("native", "langchain", "llamaindex")
ARMS = tuple(engine + suffix for suffix in ("", "_bound", "_account") for engine in ENGINES)


def release_index(arm: str) -> int:
    return ARMS.index(arm) // len(ENGINES)


def gaps(arm: str) -> dict[str, str]:
    """Withhold unsupported questions before planning. Never use as model input."""
    result = fixture.GAPS.copy()
    if release_index(arm) != 2:
        result.update({k: "account" for k in fixture.QUESTIONS if k.startswith("I")})
    return result


def catalogs() -> tuple[Catalog, Catalog, Catalog]:
    props = tuple(
        PropertyBinding(concept="Job", property=label, column=col, states=_STATES if col == "state" else ())
        for label, col, _ in _FIELDS
    )
    flags = tuple(
        PropertyBinding(
            concept="Job",
            property=label,
            column=col,
            description=f"True when this job is included {role} for {fixture.MEASURES[key][0]}.",
        )
        for label, col, key, role, _ in _FLAGS
    )
    fields = (*props[:-1], *flags, props[-1])
    kinds = {col: kind for _, col, kind in _FIELDS}

    def release(size: int) -> Catalog:
        properties = fields[:size]
        columns = tuple(CatalogColumn(name=p.column, type=kinds.get(p.column, "boolean")) for p in properties)
        return Catalog(
            concepts=(ConceptBinding(concept="Job", table=REF, key=("job_id",)),),
            properties=properties,
            tables=(CatalogTable(ref=REF, columns=columns),),
        )

    return release(8), release(14), release(15)


def check_table(table: CatalogTable) -> None:
    if table != catalogs()[2].tables[0]:
        raise ValueError("Unexpected print job schema.")


def view_body(seed: int) -> str:
    if type(seed) is not int or seed not in fixture.SEEDS + fixture.BOUNDARY_SEEDS:
        raise ValueError("Unknown print job population.")
    rows = ",".join(
        "(" + ",".join(literal(value, field[2]) for value, field in zip(job, _FIELDS, strict=True)) + ")"
        for job in fixture.rows(seed)
    )
    columns = ",".join(field[1] for field in _FIELDS)
    raw = [f"CAST({col} AS varchar) AS {col}" if kind == "varchar" else col for _, col, kind in _FIELDS]
    flags = [f"({expression}) AS {col}" for _, col, _, _, expression in _FLAGS]
    selected = [*raw[:-1], *flags, raw[-1]]
    return "SELECT " + ", ".join(selected) + f" FROM (VALUES {rows}) AS data({columns})"


def facts(job: fixture.Job) -> tuple[bool, ...]:
    _, _, _, due, finish, state, docket, _, _ = job
    completed = state == "C" and due is not None and finish is not None
    active = state != "X"
    return (
        completed,
        completed and finish is not None and due is not None and (finish - due).days <= 0,
        active,
        active and due is not None,
        docket is None,
        docket is None or not docket.strip(" -"),
    )


def verify(seed: int, observations: list[tuple]) -> None:
    for job, actual in zip(fixture.rows(seed), observations, strict=True):
        expected = (*job[:8], *facts(job), job[8])
        if actual != expected or any(type(a) is not type(b) for a, b in zip(actual, expected, strict=True)):
            raise ValueError("Unexpected print job, flag or account identifier.")


def allowed(sql: str, release: Catalog) -> bool:
    return allowed_table(sql, release, REF)
