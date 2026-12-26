"""First-attempt event ranking on a new release. No changes to the production engine."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from random import Random

from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial.meter_order import COMMON, FORMAT
from trial.meter_reader import Gate, Plan, evaluate
from trial.meter_requests import Capture, engine, templates
from trial.meter_requests import parsed as parse_full
from trial.postgres_load import _check, _sha
from trial.release_view import allowed_table, literal
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/station-order"
AUTHOR = "c05750fc266a25787868629f706080d18fd540b93cc56756a329c9d59e009e0f"
QUESTIONS = "bea88b9cf1c6e4d761753980f773f609207f8f930e686e228f73387ae5707c93"
RULES = "9dfce07f7c5cebdec67a0be6ae26e2a3764d1b80335ac9d8d6e81dae7c6bd215"
PLAN = "e51612a659cc0006a6eca1e40f3c205ee72139413f02c29f1b3ac0539fa404d2"
SEEDS = (61417, 67211, 70459)
ARMS = ("native", "langchain", "ranked", "llamaindex")
HINT = (
    "When you need other fields from one chosen event per entity, use ROW_NUMBER() OVER "
    "(PARTITION BY the entity key ORDER BY every requested sort key in its own direction) "
    "in a subquery, then select rank 1. Restrict eligible events before ranking. "
    "Test properties of the chosen row after ranking. Do not join back to the same table."
)
REF = TableRef(source="memory", schema_name="ops", table="stops")
FIELDS = (
    ("Stop ID", "stop_id", "bigint"),
    ("Train ID", "train_id", "bigint"),
    ("Service date", "service_date", "date"),
    ("Disposition", "disposition", "varchar"),
    ("Passengers", "passengers", "bigint"),
    ("Depot", "depot", "varchar"),
)
STATES = (("On time", "T"), ("Cancelled", "C"), ("Late", "L"))
TABLE = CatalogTable(ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in FIELDS))
RELEASE = Catalog(
    concepts=(ConceptBinding(concept="Stop", table=REF, key=("stop_id",)),),
    properties=tuple(
        PropertyBinding(concept="Stop", property=label, column=n, states=STATES if n == "disposition" else ())
        for label, n, _ in FIELDS
    ),
    tables=(TABLE,),
)
type Stop = tuple[int, int, date, str, int, str]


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


def rows(seed: int) -> list[Stop]:
    _check(seed in SEEDS)
    rng = Random(seed)
    ids = rng.sample(range(80000, 980000), 1000)
    stops = []
    for i, train in enumerate(rng.sample(range(120, 8700), 79)):
        first = date(2026, 1, 1) + timedelta(days=(0 if i < 2 else rng.randrange(1, 270)))
        offsets = [0, 0, 8, 8] + [rng.randint(0, 8) for _ in range(rng.randint(0, 4))]
        if train % 11 == 0:
            offsets = [0]
        elif train % 13 == 0:
            offsets = [0, 0, 0]
        for offset in offsets:
            passengers = 0 if rng.randrange(10) == 0 else rng.randint(1, 1299)
            stops.append(
                (
                    ids.pop(),
                    train,
                    first + timedelta(days=offset),
                    rng.choice("TCL"),
                    passengers,
                    rng.choice(("East", "West")),
                )
            )
    rng.shuffle(stops)
    return stops


def view_sql(seed: int) -> str:
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, FIELDS, strict=True)) + ")"
        for r in rows(seed)
    )
    columns = ",".join(f[1] for f in FIELDS)
    return (
        "SELECT stop_id,train_id,service_date,CAST(disposition AS varchar) AS disposition,passengers,"
        f"CAST(depot AS varchar) AS depot FROM (VALUES {values}) AS d({columns})"
    )


def allowed(sql: str) -> bool:
    return allowed_table(sql, RELEASE, REF)


class StopGate(Gate):
    def tables(self, refs):
        _check(refs == (REF,))
        return [TABLE]


def wrap(system: str, job: dict) -> str:
    return system + ("\n\n" + HINT if job["arm"] == "ranked" else "")


def context() -> str:
    return engine(Capture(), StopGate(True, lambda sql: "no", allowed))._catalog_context(RELEASE)[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, StopGate(True, lambda sql: "no", allowed)).draft_query(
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
    gate = StopGate(job["id"].startswith("U"), plan, allowed)
    return evaluate(job, reply, gate, RELEASE, native_body, wrap)


def render() -> list[dict]:
    bodies = templates(schedule(), "SELECT count(*) FROM memory.ops.stops", native_body, peer_job, validate)
    _check(_sha(compact(bodies)) == "6c23a3e6eca3f18df368abd8721f15db36b169440933d3a8996c2cd516cc3eb4")
    return bodies


if __name__ == "__main__":
    from trial.station_score import events

    bodies = render()
    _check([_sha(compact(body)) for body in bodies] == [s["prompt_sha256"] for s in events()[::2]])
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body)) for body in bodies))
