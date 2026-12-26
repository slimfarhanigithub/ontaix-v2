"""Print shop holdout with the same aggregate contract for all adapters."""

from __future__ import annotations

import json
from pathlib import Path

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial.meter_order import ARMS, COMMON, FORMAT
from trial.meter_reader import Gate, Plan, evaluate
from trial.meter_requests import Capture, engine, templates
from trial.meter_requests import parsed as parse_full
from trial.postgres_load import _check, _sha
from trial.press_data import SEEDS as SEEDS
from trial.press_data import rows
from trial.print_edges import CASES, edge_rows
from trial.release_view import allowed_table, literal
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/print-corrections"
AUTHOR = "c8f430f063cdacbccd2681c7969ae8903a9a8116c69f8e5dd216634852da6cf7"
QUESTIONS = "1072572eb3901c08d5a21d5e41989f336125fc4265e56536767f8427fce11dfd"
RULES = "cdb54db7efc7f8bdbaf1f8751af5f8c65d109b6fb9f315b14a89ef9e3fb2599a"
PLAN = "7491de0f8d11c3e91f97df1d1755871fd717c1e04815f46c3e625483d4da370c"
REF = TableRef(source="memory", schema_name="ops", table="print_lines")
FIELDS = {
    REF: (
        ("Line ID", "line_id", "bigint"),
        ("Run ID", "run_id", "bigint"),
        ("Printed on", "printed_on", "date"),
        ("Outcome", "outcome", "varchar"),
        ("Sheets", "sheets", "bigint"),
        ("Cost cents", "cost_cents", "bigint"),
    )
}
STATES = (("Passed", "P"), ("Error", "E"), ("Void", "V"))
TABLE = CatalogTable(ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in FIELDS[REF]))
RELEASE = Catalog(
    concepts=(ConceptBinding(concept="PrintLine", table=REF, key=("line_id",)),),
    properties=tuple(
        PropertyBinding(
            concept="PrintLine", property=label, column=n, states=STATES if n == "outcome" else ()
        )
        for label, n, _ in FIELDS[REF]
    ),
    tables=(TABLE,),
)


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def schedule() -> list[dict]:
    verified("protocol.md", PLAN)
    questions = json.loads(verified("questions.json", QUESTIONS))
    first = [
        dict(arm=ARMS[(i + j) % 3], id=key, question=q, order="forward")
        for i, (key, q) in enumerate(questions)
        for j in range(3)
    ]
    return first + [dict(j, order="reverse") for j in reversed(first)]


def _population(seed: int):
    return edge_rows(seed) if seed in CASES else rows(seed)


def inputs(seed: int, ref: TableRef) -> list[list]:
    _check(ref == REF)
    return [[i, k, d.isoformat(), o, p, c] for i, k, d, o, p, c in _population(seed)]


def values_sql(seed: int, ref: TableRef) -> str:
    data = _population(seed)
    fields = FIELDS[ref]
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, fields, strict=True)) + ")" for r in data
    )
    columns = ",".join(f[1] for f in fields)
    projections = ",".join(f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n for _, n, t in fields)
    return f"SELECT {projections} FROM (VALUES {values}) AS d({columns})"


def install_sql(seed: int, ref: TableRef) -> tuple[str, str, str, str, str]:
    """The setup identity owns physical tables. Only the view name is released."""
    _check((seed in SEEDS or seed in CASES) and ref in FIELDS)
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


def allowed(sql: str) -> bool:
    return allowed_table(sql, RELEASE, REF)


class LineGate(Gate):
    def tables(self, refs):
        _check(refs == (REF,))
        return [TABLE]


def context() -> str:
    return engine(Capture(), LineGate(True, lambda sql: "no", allowed))._catalog_context(RELEASE)[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, LineGate(True, lambda sql: "no", allowed)).draft_query(
        job["question"] + " " + COMMON, RELEASE
    )
    if chat.body is None:
        raise ValueError("No drafting request.")
    return chat.body


def peer_job(job: dict) -> dict:
    _check(job["arm"] in ("langchain", "llamaindex"))
    return dict(arm=job["arm"], context=context(), question=job["question"] + " " + COMMON + FORMAT)


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    _check(rendered.count(job["question"]) == rendered.count(context()) == rendered.count(COMMON) == 1)
    _check(len(compact(body).encode()) < 4800)
    if job["arm"] == "native":
        _check(body == native_body(job))
    else:
        _check(set(body) == {"messages"} and rendered.count(peer_job(job)["question"]) == 1)


def parsed(raw: str | None) -> dict:
    return parse_full(raw, RELEASE)


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    gate = LineGate(job["id"].startswith("U"), plan, allowed)
    if job["arm"] != "native" and "sql" in reply:
        check, query = resolve_drafted_sql(reply["sql"], RELEASE)
        if not check.ok or not single_aggregate(query):
            return {"failed": "rejected"}
    return evaluate(job, reply, gate, RELEASE, native_body)


def render() -> list[dict]:
    bodies = templates(
        schedule(), "SELECT count(*) FROM memory.ops.print_lines", native_body, peer_job, validate
    )
    _check(_sha(compact(bodies)) == "70ed6c17030cd013cc96ad14a5dab0c749d2ad7d093f18128f9b5ee6275600ec")
    return bodies
