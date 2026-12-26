"""Replay the registered explicit selections on dense synthetic data in two load orders."""

from __future__ import annotations

import json
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal
from importlib import import_module

from trial.explicit_study import ROOT, SCOPE, examples, resolve_one
from trial.postgres_load import _check, _sha
from trial.query_target_study import reference
from trial.suggestion_catalog import compact

SIZE = 1_000_000


def rows(n: int):
    """Stream the reference population without materializing a million Python records."""
    days = tuple(date(2024, 1, 7) + timedelta(days=i) for i in range(97))
    for i in range(n):
        area = ("DENIED", "EAST", "WEST", "EAST", "WEST")[i % 5]
        cents = 10**12 if area == "DENIED" else None if i % 11 == 0 else i % 503 - 251
        yield area, "ABC"[i % 3], days[i % 97], cents, None if i % 7 == 0 else i % 13


_LOAD = """
CREATE TABLE ops.sales AS
SELECT CASE WHEN i % 5 = 0 THEN 'DENIED' WHEN i % 5 IN (1, 3) THEN 'EAST' ELSE 'WEST' END AS area,
       substr('ABC', (i % 3) + 1, 1) AS outlet,
       DATE '2024-01-07' + CAST(i % 97 AS INTEGER) AS sold,
       CASE WHEN i % 5 = 0 THEN 1000000000000 WHEN i % 11 <> 0 THEN (i % 503) - 251 END AS amount,
       CASE WHEN i % 7 <> 0 THEN i % 13 END AS units
FROM (SELECT IF(?, ? - 1 - j, j) AS i FROM range(?) t(j)) AS source
"""


def evaluate(duckdb):
    cases = []
    for question, wanted in examples():
        if wanted is not None:
            sql = resolve_one(question)
            if sql is None:
                raise ValueError("Missing supported plan")
            cases.append((sql[1], wanted.top, reference(wanted, SCOPE, rows(SIZE))))
    _check(len(cases) == 16)
    traces = {}
    mismatches = reads = 0
    denied = 0
    for order in ("forward", "reverse"):
        with closing(
            duckdb.connect(
                ":memory:", config={"threads": 1, "enable_external_access": "false", "memory_limit": "256MB"}
            )
        ) as conn:
            conn.execute("CREATE SCHEMA ops")
            conn.execute(_LOAD, [order == "reverse", SIZE, SIZE])
            size, denied = conn.execute("SELECT COUNT(*), COUNTIF(area = 'DENIED') FROM ops.sales").fetchone()
            _check(size == SIZE and denied == SIZE // 5)
            trace = []
            for query, top, expected in cases:
                actual = []
                for row in conn.execute(query.statement, query.arguments).fetchall():
                    v = row[-1]
                    _check(v is None or type(v) in (int, Decimal) and int(v) == v)
                    actual.append((*map(str, row[:-1]), None if v is None else int(v)))
                if top is None:
                    actual.sort()
                mismatches += int(actual != expected)
                reads += 1
                trace.append((query.context_hash, expected, actual))
            traces[order] = _sha(compact(trace))
    return dict(
        duckdb=duckdb.__version__,
        rows_per_order=SIZE,
        denied_per_order=denied,
        reads=reads,
        mismatches=mismatches,
        **traces,
    )


def saved():
    return json.loads((ROOT / "scale.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    result = evaluate(import_module("duckdb"))
    _check(result == saved())
    print(result)
