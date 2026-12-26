"""Use only hand-authored calculations and synthetic rows in this SQLite diagnostic."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import date

from ontaix_engine.analytics.calculation import compile_calculation
from trial.blind_data import DOMAINS, SEEDS, inputs
from trial.blind_truth import compare
from trial.postgres_load import _check, _sha
from trial.pressure_samples import examples
from trial.typed_literal import materialize
from trial.typed_reader import permits
from trial.typed_requests import ROOT as TYPED
from trial.typed_requests import release

ROOT = TYPED.parent / "composable-plans"
AUTHOR = "c26b791d67e176b6186a99e5f7267b1d36e14f7fa7fa492247cb2ce6b123a314"


def authored() -> dict:
    src = (ROOT / "author.json").read_text(encoding="utf-8")
    _check(_sha(src) == AUTHOR)
    return json.loads(src)


def _days(unit, start, end):
    _check(unit == "day")
    if start is None or end is None:
        return None
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def execute(domain: int, rows: list[tuple], plan: dict) -> int:
    r = release(domain)
    q = compile_calculation(plan, r)
    _check(permits(domain, materialize(q)))
    stmt = q.sql.replace(r.table, "events").replace("DATE '1970-01-01'", "'1970-01-01'")
    with closing(sqlite3.connect(":memory:")) as db:
        db.create_function("date_diff", 3, _days)
        db.create_function("date_trunc", 2, lambda unit, d: d[:7] + "-01" if d and unit == "month" else None)
        db.create_function("day_of_week", 1, lambda d: date.fromisoformat(d).isoweekday() if d else None)
        db.create_function("strpos", 2, lambda s, part: s.find(part) + 1)
        db.execute("CREATE TABLE events (" + ",".join(r.fields) + ")")
        db.executemany("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)", rows)
        db.execute("PRAGMA query_only=ON")
        db.execute("EXPLAIN QUERY PLAN " + stmt, q.parameters).fetchall()
        ((value,),) = db.execute(stmt, q.parameters).fetchall()
        _check(type(value) is int)
        return value


def check_examples() -> tuple[int, int]:
    plans = authored()
    _check(len(plans) == 52)
    counts = [0, 0]
    for d in DOMAINS:
        groups = ([inputs(d, seed) for seed in SEEDS], examples(d))
        for kind, samples in enumerate(groups):
            for i, rows in enumerate(samples):
                truth = compare(d, rows)
                for pos, ref in enumerate(truth):
                    key = f"{d}-{pos:02}"
                    plan = plans[key]
                    if isinstance(ref, str):
                        _check(plan == {"missing": ref})
                        continue
                    actual = execute(d, rows, plan)
                    if actual != ref:
                        raise ValueError(f"{key} population {kind}/{i}, expected {ref}, got {actual}")
                    counts[kind] += 1
    return counts[0], counts[1]
