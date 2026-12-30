"""Two independent references per question, reconciled before grading."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.postgres_load import _check
from trial.shape_archive import archive
from trial.shape_data import SEEDS, fixture
from trial.shape_repair import repair
from trial.shape_requests import DOMAINS, spec, verified

SQL_PIN = "0b6311bf17130dbdcbcabe1f04e8cf7aa1595ad60939133d6c07fe0638ed7ebd"


def sqlite_answers(d: int, inputs: tuple) -> list:
    p = spec(d)
    entries = json.loads(verified("references.json", SQL_PIN))[d - 30]
    tables = [(p["table"], p["columns"])]
    if d == 31:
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
    python = archive(*inputs) if d == 30 else repair(*inputs)
    sqlite = sqlite_answers(d, inputs)
    _check(len(python) == len(sqlite) == 40 and sum(type(v) is int for v in sqlite) == 32)
    _check(all(a == b and type(a) is type(b) for a, b in zip(python, sqlite, strict=True)))
    return tuple(sqlite)


def answers(job: dict) -> list:
    d = job["domain"]
    domain, position = map(int, job["id"].split("-"))
    _check(domain == d and 0 <= position < 40)
    expected = [reference(d, seed)[position] for seed in SEEDS]
    _check(
        all(type(v) is int for v in expected) or (isinstance(expected[0], str) and len(set(expected)) == 1)
    )
    return expected
