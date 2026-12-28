"""Meter event order. Generate inputs without requiring the author's selection rules."""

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
from trial.postgres_load import _check, _sha
from trial.release_view import allowed_table, literal

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/meter-order"
AUTHOR = "cea55809de9b45879e85eebf2b5bb32b6c33e9f3df0a13747952e62f4835edaa"
QUESTIONS = "13d5695feea3b2847d84fde0a47e68afb7d0b4b73cea25ba047d1843aed88719"
RULES = "ecf3184041466c4eed285c78a664bcd3c9b120b9a83e9f248b88c4fcec19242d"
PLAN = "04f0618eeddc0dde51483b7d965e3182b0f0c9c3ef631323db1cda2d31f1f117"
SEEDS = (32807, 35117, 38447)
ARMS = ("native", "langchain", "llamaindex")
COMMON = (
    "Return one scalar using only the listed release, three-part table names and exact approved joins. "
    "If the question cannot be answered from it, refuse and identify what is missing."
)
FORMAT = (
    " Use just the SQL statement, or REFUSE followed by a colon and the missing fact. Never invent results."
)
REF = TableRef(source="memory", schema_name="ops", table="readings")
FIELDS = (
    ("Reading ID", "reading_id", "bigint"),
    ("Meter ID", "meter_id", "bigint"),
    ("Recorded on", "recorded_on", "date"),
    ("Outcome", "outcome", "varchar"),
    ("Charge in cents", "charge_cents", "bigint"),
)
STATES = (("Accepted", "A"), ("Queried", "Q"), ("Rejected", "R"))
TABLE = CatalogTable(ref=REF, columns=tuple(CatalogColumn(name=n, type=t) for _, n, t in FIELDS))
RELEASE = Catalog(
    concepts=(ConceptBinding(concept="Reading", table=REF, key=("reading_id",)),),
    properties=tuple(
        PropertyBinding(concept="Reading", property=label, column=n, states=STATES if n == "outcome" else ())
        for label, n, _ in FIELDS
    ),
    tables=(TABLE,),
)
type Reading = tuple[int, int, date, str, int]


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def questions() -> dict[str, str]:
    verified("protocol.md", PLAN)
    result = dict(json.loads(verified("questions.json", QUESTIONS)))
    _check(list(result) == [f"A{i:02}" for i in range(1, 17)] + [f"U{i:02}" for i in range(1, 5)])
    return result


def schedule() -> list[dict]:
    first = [
        dict(arm=ARMS[(i + j) % 3], id=key, question=q, order="forward")
        for i, (key, q) in enumerate(questions().items())
        for j in range(3)
    ]
    return first + [dict(j, order="reverse") for j in reversed(first)]


def rows(seed: int) -> list[Reading]:
    _check(seed in SEEDS)
    rng = Random(seed)
    ids = rng.sample(range(80000, 980000), 1000)
    readings = []
    for meter_id in rng.sample(range(1300, 6200), 83):
        start = date(2026, 1, 1) + timedelta(days=rng.randrange(285))
        offsets = (
            [0]
            if meter_id % 11 == 0
            else [0, 0, 9, 9] + [rng.randint(0, 9) for _ in range(rng.randint(0, 5))]
        )
        for days in offsets:
            readings.append(
                (
                    ids.pop(),
                    meter_id,
                    start + timedelta(days=days),
                    rng.choice("AQR"),
                    rng.randrange(11, 23000),
                )
            )
    rng.shuffle(readings)
    return readings


def view_sql(seed: int) -> str:
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, FIELDS, strict=True)) + ")"
        for r in rows(seed)
    )
    columns = ",".join(f[1] for f in FIELDS)
    return (
        "SELECT reading_id,meter_id,recorded_on,CAST(outcome AS varchar) AS outcome,charge_cents "
        f"FROM (VALUES {values}) AS d({columns})"
    )


def allowed(sql: str) -> bool:
    return allowed_table(sql, RELEASE, REF)
