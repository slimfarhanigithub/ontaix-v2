"""Reproduce the separate authored control run. No model or provider access."""

from __future__ import annotations

from contextlib import closing
from decimal import Decimal
from importlib import import_module
from pathlib import Path

from trial.postgres_load import _check, _sha
from trial.query_target_study import SEEDS, population, reference
from trial.suggestion_catalog import compact
from trial.typed_local import SCOPE, keyset, pair

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/typed-local"


def baseline(duckdb):
    controls = [(s, pair(s)[0]) for _, s in keyset(ROOT / "questions.json") if s is not None]
    _check(len(controls) == 9)
    trace = []
    with closing(
        duckdb.connect(":memory:", config={"threads": 1, "enable_external_access": "false"})
    ) as conn:
        conn.execute("CREATE SCHEMA ops")
        conn.execute(
            "CREATE TABLE ops.sales(area VARCHAR,outlet VARCHAR,sold DATE,amount BIGINT,units BIGINT)"
        )
        for seed in SEEDS:
            rows = population(seed)
            conn.execute("DELETE FROM ops.sales")
            if rows:
                conn.executemany("INSERT INTO ops.sales VALUES (?,?,?,?,?)", rows)
            for s, p in controls:
                actual = []
                for row in conn.execute(p.statement, p.arguments).fetchall():
                    v = row[-1]
                    _check(v is None or (type(v) in (int, Decimal) and int(v) == v))
                    actual.append((*map(str, row[:-1]), None if v is None else int(v)))
                if s.top is None:
                    actual.sort()
                expected = reference(s, SCOPE, rows)
                _check(actual == expected)
                trace.append((seed, p.context_hash, expected, actual))
    return dict(
        controls=len(controls), reads=len(trace), duckdb=duckdb.__version__, trace_sha256=_sha(compact(trace))
    )


if __name__ == "__main__":
    import json

    result = baseline(import_module("duckdb"))
    _check(result == json.loads((ROOT / "reference.json").read_text(encoding="utf-8")))
    print(result)
