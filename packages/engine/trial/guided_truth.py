"""Independent Python and SQLite interpretations of blind business questions."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.guided_data import DOMAINS, SEEDS, inputs
from trial.guided_garden import garden
from trial.guided_mill import mill
from trial.guided_requests import verified
from trial.postgres_load import _check
from trial.typed_requests import release

SQL = "07a08c345ed6b3c17cf41c4e832e0ffb9e4eaa53ce245bd31a83bcb50cd380ca"


@lru_cache
def reference(d: int, seed: int) -> tuple[int | str, ...]:
    _check(d in DOMAINS and seed in SEEDS)
    return compare(d, inputs(d, seed))


def compare(d: int, rows: list[tuple]) -> tuple[int | str, ...]:
    _check(d in DOMAINS)
    expected = (mill if d == 28 else garden)(rows)
    queries = json.loads(verified("references.json", SQL))[d - 28]
    _check(len(expected) == 38 and sum(type(v) is int for v in expected) == 30)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events (" + ",".join(release(d).fields) + ")")
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", rows)
        db.execute("PRAGMA query_only=ON")
        for i, (sql, want) in enumerate(zip(queries, expected, strict=True)):
            if isinstance(want, str):
                _check(bool(re.fullmatch("[a-z]+", want)) and sql == want)
                continue
            _check(sql.startswith(("SELECT ", "WITH ")))
            db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
            answer = db.execute(sql).fetchall()
            if answer != [(want,)] or type(answer[0][0]) is not int:
                raise ValueError(f"References disagree on {d}-{i:02}: {want}, {answer}")
    return tuple(expected)


def answers(job: dict) -> list[int] | str:
    domain = job["domain"]
    d, pos = map(int, job["id"].split("-"))
    _check(d == domain and 0 <= pos < 38)
    vals = [reference(d, seed)[pos] for seed in SEEDS]
    first = vals[0]
    if isinstance(first, str):
        _check(all(v == first for v in vals))
        return first
    _check(all(type(v) is int for v in vals))
    return [int(v) for v in vals]


if __name__ == "__main__":
    for d in DOMAINS:
        results = [answers(dict(domain=d, id=f"{d}-{i:02}")) for i in range(38)]
        print(d, "references agreed", sum(len(x) for x in results if isinstance(x, list)))
        print(
            "Constant figures",
            [(i, x[0]) for i, x in enumerate(results) if isinstance(x, list) and len(set(x)) == 1],
        )
