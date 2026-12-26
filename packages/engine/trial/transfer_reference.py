"""Extend the preregistered reference calculations to the large integer boundary."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.entity_inputs import fixture
from trial.holdout_truth import PAIRED, REFS, SQL_PIN, spec, verified
from trial.postgres_load import _check

# The archived multiplication overflows SQLite's signed 64-bit integer.
# Keep the independent relational comparison of every unordered pair.
# Rounding is monotone, so taking the maximum after rounding is exact.
GAP = """
WITH rates AS (
    SELECT meter_id, depot, SUM(charge_cents) AS cents, SUM(minutes_spent) AS mins
    FROM meter_jobs WHERE minutes_spent > 0 GROUP BY meter_id, depot
)
SELECT COALESCE(MAX(rounded_gap(a.cents, a.mins, b.cents, b.mins)), 0)
FROM rates AS a JOIN rates AS b ON a.meter_id = b.meter_id AND a.depot < b.depot
"""


def rounded_gap(a: int, b: int, c: int, d: int) -> int:
    _check(all(type(v) is int for v in (a, b, c, d)) and min(b, d) > 0)
    quotient, remainder = divmod(100 * abs(a * d - b * c), b * d)
    return quotient + int(2 * remainder >= b * d)


def exact_answers(d: int, inputs: tuple) -> tuple:
    _check(d in REFS)
    spec_ = spec(d)
    statements = json.loads(verified("references.json", SQL_PIN))[d - 34]
    tables = [(spec_["table"], spec_["columns"])]
    if d in PAIRED:
        tables.insert(0, (spec_["parent_table"], spec_["parent_fields"]))
    result = []
    with closing(sqlite3.connect(":memory:")) as db:
        db.create_function("rounded_gap", 4, rounded_gap, deterministic=True)
        for (table, fields), rows in zip(tables, inputs, strict=True):
            db.execute(f"CREATE TABLE {table} ({','.join(fields)})")
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(fields))})", rows)
        db.execute("PRAGMA query_only=ON")
        for position, statement in enumerate(statements):
            if statement.isalpha() and statement.islower():
                result.append(statement)
                continue
            _check(statement.startswith(("WITH ", "SELECT ")))
            if (d, position) == (36, 19):
                statement = GAP
            [(value,)] = db.execute(statement).fetchall()
            _check(type(value) is int)
            result.append(value)
    return tuple(result)


@lru_cache
def targets(d: int, seed: int) -> tuple:
    _check(d in REFS and seed in (6, 7, 8))
    data, _ = fixture(d, seed)
    python = REFS[d](*data)
    sqlite = exact_answers(d, data)
    _check(len(sqlite) == 20 and sum(type(v) is int for v in sqlite) == 16)
    _check(all(type(x) is type(y) and x == y for x, y in zip(python, sqlite, strict=True)))
    return sqlite
