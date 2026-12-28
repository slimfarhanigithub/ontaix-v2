"""Two independent references per question, reconciled before grading."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.effort_campus import campus
from trial.effort_data import SEEDS, fixture
from trial.effort_orchard import orchard
from trial.effort_requests import DOMAINS, spec, verified
from trial.postgres_load import _check

SQL_PIN = "b25f955d53e7f3b0d68f5b529615c3aa4562a3a897ca78632df0b259c5f795ae"


def sqlite_answers(d: int, inputs: tuple) -> list:
    p = spec(d)
    entries = json.loads(verified("references.json", SQL_PIN))[d - 32]
    tables = [(p["table"], p["columns"])]
    if d == 33:
        tables.insert(0, (p["parent_table"], p["parent_fields"]))
    result = []
    with closing(sqlite3.connect(":memory:")) as db:
        for (table, fields), rows in zip(tables, inputs, strict=True):
            db.execute(f"CREATE TABLE {table} ({','.join(fields)})")
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(fields))})", rows)
        db.execute("PRAGMA query_only=ON")
        for stmt in entries:
            if stmt.isalpha() and stmt.islower():
                result.append(stmt)
            else:
                _check(stmt.startswith(("WITH ", "SELECT ")))
                [(value,)] = db.execute(stmt).fetchall()
                _check(type(value) is int)
                result.append(value)
    return result


@lru_cache
def reference(d: int, seed: int) -> tuple:
    _check(d in DOMAINS)
    inputs, _ = fixture(d, seed)
    python = orchard(*inputs) if d == 32 else campus(*inputs)
    sqlite = sqlite_answers(d, inputs)
    _check(len(python) == len(sqlite) == 11 and sum(type(v) is int for v in sqlite) == 8)
    _check(all(a == b and type(a) is type(b) for a, b in zip(python, sqlite, strict=True)))
    return tuple(sqlite)


def answers(job: dict) -> list:
    d = job["domain"]
    domain, position = map(int, job["id"].split("-"))
    _check(domain == d and 0 <= position < 11)
    expected = [reference(d, seed)[position] for seed in SEEDS]
    _check(
        all(type(v) is int for v in expected) or (isinstance(expected[0], str) and len(set(expected)) == 1)
    )
    return expected
