"""Independent Python and SQLite interpretations of blind business questions."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from functools import lru_cache

from trial.blind_bins import bins
from trial.blind_data import DOMAINS, SEEDS, inputs
from trial.blind_requests import verified
from trial.blind_scans import scans
from trial.postgres_load import _check
from trial.typed_requests import release

SQL = "750dfa7c78aca5101c63f78ccea91bb3e68566bb9bd579c44e530287c5c1a3ef"


@lru_cache
def reference(d: int, seed: int) -> tuple[int | str, ...]:
    _check(d in DOMAINS and seed in SEEDS)
    return compare(d, inputs(d, seed))


def compare(d: int, rows: list[tuple]) -> tuple[int | str, ...]:
    _check(d in DOMAINS)
    expected = (bins if d == 24 else scans)(rows)
    queries = json.loads(verified("references.json", SQL))[d - 24]
    _check(len(expected) == 26 and sum(type(v) is int for v in expected) == 20)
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
    _check(d == domain and 0 <= pos < 26)
    vals = [reference(d, seed)[pos] for seed in SEEDS]
    first = vals[0]
    if isinstance(first, str):
        _check(all(v == first for v in vals))
        return first
    _check(all(type(v) is int for v in vals))
    return [int(v) for v in vals]


if __name__ == "__main__":
    for d in DOMAINS:
        results = [answers(dict(domain=d, id=f"{d}-{i:02}")) for i in range(26)]
        print(d, "references agreed", sum(len(x) for x in results if isinstance(x, list)))
        print(
            "Constant figures",
            [(i, x[0]) for i, x in enumerate(results) if isinstance(x, list) and len(set(x)) == 1],
        )
