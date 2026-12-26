"""First-attempt event ranking on a new release. No changes to the production engine."""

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
from trial.kiln_data import SEEDS, rows
from trial.meter_order import COMMON, FORMAT
from trial.meter_reader import Gate, Plan, evaluate
from trial.meter_requests import Capture, engine, templates
from trial.meter_requests import parsed as parse_full
from trial.postgres_load import _check, _sha
from trial.release_view import allowed_table, literal
from trial.station_order import ARMS, HINT, wrap
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/kiln-holdout"
AUTHOR = "cc8db76827c5ba19defc3a8ecd30d77d58cea28137d225fccec805ed4a55cf29"
QUESTIONS = "5e3c64a24836eb2e16b5cee06ce98749e7dd3fb3f95c96ad54ed917a4e178c5e"
RULES = "18030cd087048972e11e0fb79e040a210185b6b213db546b56a2ecb8f38f3cb7"
PLAN = "125b4bd25c4bc28ce87e4fd279f160586245bee919a4b30c3fb5ece1245d106b"
REF = TableRef(source="memory", schema_name="ops", table="firings")
FIELDS = {
    REF: (
        ("Firing ID", "firing_id", "bigint"),
        ("Kiln ID", "kiln_id", "bigint"),
        ("Firing date", "firing_date", "date"),
        ("Outcome", "outcome", "varchar"),
        ("Pieces", "pieces", "bigint"),
        ("Batch cost cents", "batch_cost_cents", "bigint"),
    )
}
STATES = (("Passed", "P"), ("Cracked", "C"), ("Rejected", "R"))
TABLE = CatalogTable(ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in FIELDS[REF]))
RELEASE = Catalog(
    concepts=(ConceptBinding(concept="Firing", table=REF, key=("firing_id",)),),
    properties=tuple(
        PropertyBinding(concept="Firing", property=label, column=n, states=STATES if n == "outcome" else ())
        for label, n, _ in FIELDS[REF]
    ),
    tables=(TABLE,),
)


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def schedule() -> list[dict]:
    _check("> " + HINT + "\n" in verified("protocol.md", PLAN))
    questions = json.loads(verified("questions.json", QUESTIONS))
    first = [
        dict(arm=ARMS[(i + j) % 4], id=key, question=q, order="forward")
        for i, (key, q) in enumerate(questions)
        for j in range(4)
    ]
    return first + [dict(j, order="reverse") for j in reversed(first)]


def inputs(seed: int, ref: TableRef) -> list[list]:
    _check(ref == REF)
    return [[i, k, d.isoformat(), o, p, c] for i, k, d, o, p, c in rows(seed)]


def values_sql(seed: int, ref: TableRef) -> str:
    data = rows(seed)
    fields = FIELDS[ref]
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, fields, strict=True)) + ")" for r in data
    )
    columns = ",".join(f[1] for f in fields)
    projections = ",".join(f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n for _, n, t in fields)
    return f"SELECT {projections} FROM (VALUES {values}) AS d({columns})"


def install_sql(seed: int, ref: TableRef) -> tuple[str, str, str, str, str]:
    """The setup identity owns physical tables. Only the view name is released."""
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


def allowed(sql: str) -> bool:
    return allowed_table(sql, RELEASE, REF)


class FiringGate(Gate):
    def tables(self, refs):
        _check(refs == (REF,))
        return [TABLE]


def context() -> str:
    return engine(Capture(), FiringGate(True, lambda sql: "no", allowed))._catalog_context(RELEASE)[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, FiringGate(True, lambda sql: "no", allowed)).draft_query(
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
    _check((HINT in rendered) == (job["arm"] == "ranked") and len(compact(body).encode()) < 4800)
    if job["arm"] in {"native", "ranked"}:
        _check(body == native_body(job))
    else:
        _check(set(body) == {"messages"} and rendered.count(peer_job(job)["question"]) == 1)


def parsed(raw: str | None) -> dict:
    return parse_full(raw, RELEASE)


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    gate = FiringGate(job["id"].startswith("U"), plan, allowed)
    return evaluate(job, reply, gate, RELEASE, native_body, wrap)


def render() -> list[dict]:
    bodies = templates(schedule(), "SELECT count(*) FROM memory.ops.firings", native_body, peer_job, validate)
    _check(_sha(compact(bodies)) == "bc0f015e04f99a4400f66688440f975ec3fcf2f227f5fd1e266aae7449d00545")
    return bodies
