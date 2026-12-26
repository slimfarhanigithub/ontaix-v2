"""Two independent references per question, reconciled before grading."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.holdout_agreements import answers as agreements
from trial.holdout_data import SEEDS, fixture
from trial.holdout_meters import answers as meters
from trial.holdout_parcels import answers as parcels
from trial.holdout_productions import answers as productions
from trial.holdout_requests import DOMAINS, PAIRED, spec, verified
from trial.postgres_load import _check

SQL_PIN = "74f269a80ea72b35578b518f74cb78d94c0158e609bc428e7bca72459de21fe4"
REFS = {34: parcels, 35: productions, 36: meters, 37: agreements}


def sqlite_answers(d: int, inputs: tuple) -> list:
    p = spec(d)
    entries = json.loads(verified("references.json", SQL_PIN))[d - 34]
    tables = [(p["table"], p["columns"])]
    if d in PAIRED:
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
    python = REFS[d](*inputs)
    sqlite = sqlite_answers(d, inputs)
    _check(len(python) == len(sqlite) == 20 and sum(type(v) is int for v in sqlite) == 16)
    _check(all(a == b and type(a) is type(b) for a, b in zip(python, sqlite, strict=True)))
    return tuple(sqlite)


def answers(job: dict) -> list:
    d = job["domain"]
    domain, position = map(int, job["id"].split("-"))
    _check(domain == d and 0 <= position < 20)
    expected = [reference(d, seed)[position] for seed in SEEDS]
    _check(
        all(type(v) is int for v in expected) or (isinstance(expected[0], str) and len(set(expected)) == 1)
    )
    return expected
