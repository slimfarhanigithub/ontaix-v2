"""Independent locker questions with an optional, owner-authored catalog definition."""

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
from trial.station_order import ARMS, HINT, wrap
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/locker-definitions"
AUTHOR = "30428c2db17a834f85e13697ccf44f27bbca572007dc4bf98588d8da20863b7e"
QUESTIONS = "6aace112f3179597d414efc28445cba84115523b87d1d5ede0a51fd435ec76b4"
RULES = "e6a1a0480bcc86704fe2f9abeba3dfa6d25de998e437153e59b01b8bcbb07933"
PLAN = "33971241eaba74f27713f680588374e5b082312769eac76b5b0b2737f2c4ad7c"
SEEDS = (18047, 27259, 90631)
REF = TableRef(source="memory", schema_name="ops", table="scans")
FIELDS = (
    ("Scan ID", "scan_id", "bigint"),
    ("Locker ID", "locker_id", "bigint"),
    ("Scan date", "scan_date", "date"),
    ("Result", "result", "varchar"),
    ("Fee in cents", "fee_cents", "bigint"),
    ("Facility", "facility", "varchar"),
)
STATES = (("Clear", "K"), ("Warning", "W"), ("Failed", "F"))
TABLE = CatalogTable(ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in FIELDS))
PLAIN = Catalog(
    concepts=(ConceptBinding(concept="Scan", table=REF, key=("scan_id",)),),
    properties=tuple(
        PropertyBinding(concept="Scan", property=label, column=n, states=STATES if n == "result" else ())
        for label, n, _ in FIELDS
    ),
    tables=(TABLE,),
)
type Scan = tuple[int, int, date, str, int, str]


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def schedule() -> list[dict]:
    verified("protocol.md", PLAN)
    questions = json.loads(verified("questions.json", QUESTIONS))["items"]
    first = []
    for i, (key, q) in enumerate(questions):
        for defined in (bool(i % 2), not bool(i % 2)):
            for j in range(len(ARMS)):
                first.append(
                    dict(arm=ARMS[(i + j) % 4], id=key, question=q, order="forward", defined=defined)
                )
    return first + [dict(j, order="reverse") for j in reversed(first)]


def release(job: dict) -> Catalog:
    if not job["defined"]:
        return PLAIN
    glossary = json.loads(verified("questions.json", QUESTIONS))["glossary"]
    concept = PLAIN.concepts[0].model_copy(update={"description": glossary})
    return PLAIN.model_copy(update={"concepts": (concept,)})


EXTRA = (29161, 47917)


def _small(seed: int) -> list[Scan]:
    size, multi = (11, 4) if seed == EXTRA[0] else (57, 43)
    rng = Random(seed)
    ids = rng.sample(range(8000, 16000), size * 6)
    data = []
    for i, locker in enumerate(rng.sample(range(3500, 5400), size)):
        start = date(2025, 11, 1) + timedelta(days=i % 5)
        days = [0, 0, 1, 1, 5, 5] if i < multi else ([0, 0, 0] if i % 2 else [0])
        for j, day in enumerate(days):
            data.append(
                (
                    ids.pop(),
                    locker,
                    start + timedelta(days=day),
                    "WFK"[(i + j) % 3],
                    (0, 25, 25, 75, 9999)[(i * 2 + j) % 5],
                    ("Oak", "Elm")[(i + j) % 2],
                )
            )
    rng.shuffle(data)
    return data


def rows(seed: int) -> list[Scan]:
    if seed in EXTRA:
        return _small(seed)
    _check(seed in SEEDS)
    rng = Random(seed)
    ids = rng.sample(range(90000, 960000), 1500)
    scans = []
    for i, locker in enumerate(rng.sample(range(190, 13000), 101)):
        first = date(2026, 1, 1) + timedelta(days=rng.randrange(290))
        if i % 11 == 0:
            offsets = [0]
        elif i % 13 == 0:
            offsets = [0, 0, 0]
        else:
            offsets = [0, 0, 7, 7] + [rng.randint(0, 7) for _ in range(rng.randint(0, 5))]
        for offset in offsets:
            fee = 0 if rng.randrange(9) == 0 else rng.randint(8, 45000)
            scans.append(
                (
                    ids.pop(),
                    locker,
                    first + timedelta(days=offset),
                    rng.choice("WFK"),
                    fee,
                    rng.choice(("Oak", "Elm")),
                )
            )
    rng.shuffle(scans)
    return scans


def view_sql(seed: int) -> str:
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, FIELDS, strict=True)) + ")"
        for r in rows(seed)
    )
    columns = ",".join(f[1] for f in FIELDS)
    return (
        "SELECT scan_id,locker_id,scan_date,CAST(result AS varchar) AS result,fee_cents,"
        f"CAST(facility AS varchar) AS facility FROM (VALUES {values}) AS d({columns})"
    )


def allowed(sql: str) -> bool:
    # The glossary does not grant any additional capability.
    return allowed_table(sql, PLAIN, REF)


class ScanGate(Gate):
    def tables(self, refs):
        _check(refs == (REF,))
        return [TABLE]


def context(job: dict) -> str:
    return engine(Capture(), ScanGate(True, lambda sql: "no", allowed))._catalog_context(release(job))[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, ScanGate(True, lambda sql: "no", allowed)).draft_query(
        job["question"] + " " + COMMON, release(job)
    )
    if chat.body is None:
        raise ValueError("No drafting request.")
    msg = chat.body["messages"][0]
    msg["content"] = wrap(msg["content"], job)
    return chat.body


def peer_job(job: dict) -> dict:
    _check(job["arm"] in ("langchain", "llamaindex"))
    return dict(arm=job["arm"], context=context(job), question=job["question"] + " " + COMMON + FORMAT)


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    _check(rendered.count(job["question"]) == rendered.count(context(job)) == rendered.count(COMMON) == 1)
    _check(("definition=" in rendered) == job["defined"])
    _check((HINT in rendered) == (job["arm"] == "ranked") and len(compact(body).encode()) < 4800)
    if job["arm"] in {"native", "ranked"}:
        _check(body == native_body(job))
    else:
        _check(set(body) == {"messages"} and rendered.count(peer_job(job)["question"]) == 1)


def parsed(raw: str | None, job: dict) -> dict:
    return parse_full(raw, release(job))


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    gate = ScanGate(job["id"].startswith("U"), plan, allowed)
    return evaluate(job, reply, gate, release(job), native_body, wrap)


def render() -> list[dict]:
    bodies = templates(schedule(), "SELECT count(*) FROM memory.ops.scans", native_body, peer_job, validate)
    _check(_sha(compact(bodies)) == "a6677e019f000c6166099e14e854a836e0fdc812a486d7cd0d5c83a59a12e5e3")
    return bodies


if __name__ == "__main__":
    from trial.locker_score import events

    bodies = render()
    _check([_sha(compact(body)) for body in bodies] == [s["prompt_sha256"] for s in events()[::2]])
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body)) for body in bodies))
