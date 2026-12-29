"""Cross-engine execution control using only the verified visible calendar inputs."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from functools import lru_cache

from trial import rolling_policy_replay as prior
from trial.holdout_requests import verified
from trial.postgres_load import _check, _sha, _strict
from trial.rolling_policy_study import fingerprint, goals, plans, populations, screen
from trial.suggestion_catalog import compact

VERSIONS = {"postgres": "16.10", "duckdb": "2.0.1"}
PASSES = ("first", "reverse")


def scalar(value: object) -> int:
    if type(value) is str and re.fullmatch(r"0|-?[1-9][0-9]{0,37}", value):
        return int(value)
    if type(value) is int and abs(value) < 10**38:
        return value
    if (
        type(value) is Decimal
        and value.is_finite()
        and value.adjusted() < 38
        and value == value.to_integral_value()
    ):
        return int(value)
    raise ValueError("An exact integral result is required")


def classify(rows: list, expected: int) -> tuple[str, int | None]:
    try:
        [[raw]] = rows
        got = scalar(raw)
    except (ValueError, TypeError):
        return "invalid", None
    return ("correct" if got == expected else "wrong_number"), got


def verify_source(original: list, loaded: list) -> str:
    if compact(original) != compact(loaded):
        raise ValueError("Changed or missing authorized rows")
    return _sha(_strict((original,)))


@lru_cache
def registered() -> list:
    _check(fingerprint() == prior.PIN)
    baseline = prior.replay()
    _check(baseline["observed"] == {"correct": 513})
    records = iter(map(json.loads, verified("controls.jsonl", prior.ARCHIVE, folder=prior.ROOT).splitlines()))
    _check(next(records)["schema"] == "memory")
    output = []
    for d, s, fn in populations():
        (rows,), _ = fn(d, s)
        snapshot = next(records)
        source = verify_source(rows, rows)
        _check(snapshot["source"] == source and (snapshot["domain"], snapshot["seed"]) == (d, s))
        statements = []
        for name, (sql, index) in plans(d, s).items():
            old = next(records)
            _check((old["domain"], old["seed"], old["key"]) == (d, s, name))
            _check(old["audit"][-1]["sql"] == _sha(sql) and screen(sql, d) is None)
            _check(";" not in sql and "\\" not in sql and sql.startswith("WITH _daily AS ("))
            statements.append((name, sql, goals(d, s)[index]))
        output.append((d, s, rows, source, statements))
    _check(next(records, None) is None and len(output) == 63)
    _check(sum(len(rows) for _, _, rows, _, _ in output) == 4722)
    _check(sum(len(x[-1]) for x in output) == 513)
    return output
