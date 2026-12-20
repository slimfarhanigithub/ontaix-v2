"""Cross-catalog service visits. Questions and release only, with no answers."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from random import Random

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
    RelationshipBinding,
    TableRef,
)
from ontaix_engine.validation import validate_drafted_sql
from trial.meter_order import COMMON, FORMAT
from trial.meter_reader import Gate, Plan, evaluate
from trial.meter_requests import Capture, engine, templates
from trial.meter_requests import parsed as parse_full
from trial.postgres_load import _check, _sha
from trial.release_view import literal
from trial.station_order import ARMS, HINT, wrap
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/service-catalogs"
QUESTIONS = "36810ed29429c1406704b3869e94466eafd6f5e6c8dc2a7cd3085b006dfa0ba6"
PLAN = "811dda76c646d293a74df29f90f8f705af4617f4c1f93f858ac247b90ff16a21"
SEEDS = (21089, 36217, 67343)
VISITS = TableRef(source="memory", schema_name="ops", table="visits")
UNITS = TableRef(source="assets", schema_name="ops", table="units")
FIELDS = {
    VISITS: (
        ("Visit ID", "visit_id", "bigint"),
        ("Unit ID", "unit_id", "bigint"),
        ("Service day", "service_day", "date"),
        ("Outcome", "outcome", "varchar"),
        ("Fee in cents", "fee_cents", "bigint"),
    ),
    UNITS: (("Unit ID", "unit_id", "bigint"), ("Region", "region", "varchar")),
}
NAMES = {VISITS: "Visit", UNITS: "Unit"}
VALUES = {"outcome": ("Passed", "Failed", "Pending"), "region": ("Coast", "Hill")}
TABLES = tuple(
    CatalogTable(ref=ref, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in fields))
    for ref, fields in FIELDS.items()
)
RELEASE = Catalog(
    concepts=tuple(
        ConceptBinding(concept=NAMES[ref], table=ref, key=(fields[0][1],)) for ref, fields in FIELDS.items()
    ),
    properties=tuple(
        PropertyBinding(
            concept=NAMES[ref],
            property=label,
            column=name,
            states=tuple((v, v) for v in VALUES.get(name, ())),
        )
        for ref, fields in FIELDS.items()
        for label, name, _ in fields
    ),
    relationships=(
        RelationshipBinding(
            name="Visit to registered unit",
            from_concept="Visit",
            to_concept="Unit",
            from_table=VISITS,
            from_column="unit_id",
            to_table=UNITS,
            to_column="unit_id",
        ),
    ),
    tables=TABLES,
)
type Unit = tuple[int, str]
type Visit = tuple[int, int, date, str, int]


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def schedule() -> list[dict]:
    verified("protocol.md", PLAN)
    questions = json.loads(verified("questions.json", QUESTIONS))
    first = [
        dict(arm=ARMS[(i + j) % 4], id=key, question=q, order="forward")
        for i, (key, q) in enumerate(questions)
        for j in range(4)
    ]
    return first + [dict(j, order="reverse") for j in reversed(first)]


def rows(seed: int) -> tuple[list[Unit], list[Visit]]:
    n = (61, 108, 149)[SEEDS.index(seed)]
    rng = Random(seed)
    keys = rng.sample(range(900, 9999), n + n // 9)
    ids = rng.sample(range(90000, 990000), n * 14)
    units = []
    visits = []
    for i, key in enumerate(keys):
        if i < n:
            region = VALUES["region"][i % 2] if i < 20 else rng.choice(VALUES["region"])
            units.append((key, region))
        if i % 17 in (0, 1) and i < n:
            continue
        if i % 17 in (2, 3):
            days = [0, 0, 0]
        elif i % 17 in (4, 5):
            days = [0]
        else:
            days = [0, 0, 10, 10] + [rng.randint(0, 10) for _ in range(rng.randrange(6))]
        start = date(2025, 9, 1) + timedelta(days=rng.randrange(375))
        for day in days:
            amount = 0 if rng.randrange(8) == 0 else rng.randint(25, 57000)
            visits.append(
                (ids.pop(), key, start + timedelta(days=day), rng.choice(VALUES["outcome"]), amount)
            )
    rng.shuffle(units)
    rng.shuffle(visits)
    return units, visits


def inputs(seed: int, ref: TableRef) -> list[list]:
    units, visits = rows(seed)
    _check(ref in FIELDS)
    if ref == UNITS:
        return [[k, region] for k, region in units]
    return [[i, k, d.isoformat(), o, f] for i, k, d, o, f in visits]


def values_sql(seed: int, ref: TableRef) -> str:
    units, visits = rows(seed)
    fields = FIELDS[ref]
    data = units if ref == UNITS else visits
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, fields, strict=True)) + ")" for r in data
    )
    columns = ",".join(f[1] for f in fields)
    projections = ",".join(f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n for _, n, t in fields)
    return f"SELECT {projections} FROM (VALUES {values}) AS d({columns})"


def allowed(sql: str) -> bool:
    """Check original physical names as well as approved fields and links."""
    result = validate_drafted_sql(sql, RELEASE)
    if not result.ok:
        return False
    try:
        queries = sqlglot.parse(sql, read="trino")
    except SqlglotError:
        return False
    if len(queries) != 1 or not isinstance(queries[0], exp.Query):
        return False
    tree = queries[0]
    logical = logical_tables(tree)
    tables = {(t.catalog, t.db, t.name) for t in tree.find_all(exp.Table) if id(t) not in logical}
    return (
        bool(tables)
        and tables <= {(ref.source, ref.schema_name, ref.table) for ref in FIELDS}
        and {".".join(t) for t in tables} == set(result.tables)
    )


class VisitGate(Gate):
    def tables(self, refs):
        _check(refs == tuple(FIELDS))
        return list(TABLES)


def context() -> str:
    return engine(Capture(), VisitGate(True, lambda sql: "no", allowed))._catalog_context(RELEASE)[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, VisitGate(True, lambda sql: "no", allowed)).draft_query(
        job["question"] + " " + COMMON, RELEASE
    )
    if chat.body is None:
        raise ValueError("No drafting request.")
    msg = chat.body["messages"][0]
    msg["content"] = wrap(msg["content"], job)
    return chat.body


def peer_job(job: dict) -> dict:
    _check(job["arm"] in ("langchain", "llamaindex"))
    return dict(arm=job["arm"], context=context(), question=job["question"] + " " + COMMON + FORMAT)


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    _check(rendered.count(job["question"]) == rendered.count(context()) == rendered.count(COMMON) == 1)
    _check((HINT in rendered) == (job["arm"] == "ranked") and len(compact(body).encode()) < 3900)
    if job["arm"] in {"native", "ranked"}:
        _check(body == native_body(job))
    else:
        _check(set(body) == {"messages"} and rendered.count(peer_job(job)["question"]) == 1)


def parsed(raw: str | None, job: dict) -> dict:
    return parse_full(raw, RELEASE)


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    gate = VisitGate(job["id"].startswith("U"), plan, allowed)
    return evaluate(job, reply, gate, RELEASE, native_body, wrap)


def render() -> list[dict]:
    bodies = templates(schedule(), "SELECT count(*) FROM assets.ops.units", native_body, peer_job, validate)

    _check(_sha(compact(bodies)) == "e3e59efc86ccd339f7ec68aafa9d6ca148b74432da7b0fba1b88bf2e6cf48922")
    return bodies


def install_sql(seed: int, ref: TableRef) -> tuple[str, str, str, str, str]:
    """The setup identity owns physical tables. Only the two view names are released."""
    _check(seed in SEEDS and ref in FIELDS)
    name = ref.qualified
    stage = f"{name}_{seed}"
    return (
        values_sql(seed, ref),
        f"CREATE TABLE {stage} AS ",
        f"SELECT * FROM {stage}",
        f"CREATE OR REPLACE VIEW {name} SECURITY INVOKER AS ",
        f"SELECT * FROM {name}",
    )


def metadata_sql(ref: TableRef) -> str:
    _check(ref in FIELDS)
    return (
        "SELECT table_schema, table_name, column_name, data_type "
        f'FROM "{ref.source}".information_schema.columns '
        f"WHERE (table_schema = 'ops' AND table_name IN ('{ref.table}')) "
        "ORDER BY table_schema, table_name, ordinal_position"
    )


if __name__ == "__main__":
    from trial.service_score import events

    bodies = render()
    _check([_sha(compact(body)) for body in bodies] == [s["prompt_sha256"] for s in events()[::2]])
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body).encode()) for body in bodies))
