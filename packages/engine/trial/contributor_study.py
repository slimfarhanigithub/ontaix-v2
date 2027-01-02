"""Seven authorized releases, two references and an earlier independently graded item."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.contributors import compile_contributors
from ontaix_engine.analytics.scoped_labels import checked_labels
from trial import holdout_requests as old
from trial import integer_requests as current
from trial.candidate_inputs import fixture as recent
from trial.contributor_reference import python, sqlite
from trial.holdout_data import fixture as previous
from trial.holdout_policy import screen as prior_screen
from trial.holdout_truth import reference
from trial.integer_policy import screen
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def bank(d: int):
    return old if d in old.DOMAINS else current


def populations():
    for d in old.DOMAINS:
        for seed in range(5):
            yield d, seed, previous
    for d in current.DOMAINS:
        for seed in range(6):
            yield d, seed, recent


def controls(d: int) -> dict[str, dict]:
    code = bank(d).release(d).states[0][1]
    base = dict(
        kind="contributors", by="area", period="month", measure="cents", codes=[], flag="any", n=4, d=5
    )
    return {
        "monthly": base,
        "weekly": dict(base, by="code", period="week", measure="quantity", n=1, d=3),
        "all_positive": dict(base, by="all", period="all", n=1, d=1),
        "daily": dict(base, period="day", flag="clear", measure="count", n=1, d=2),
        "quarter": dict(base, period="quarter", codes=[code], n=999999, d=1000000),
        "annual": dict(base, by="all", period="year", measure="quantity", flag="set", n=1, d=1000000),
    }


@lru_cache
def plans(d: int) -> dict[str, str]:
    r = bank(d).binding(d)
    gate = prior_screen if d in old.DOMAINS else screen
    compiled = {}
    for name, p in controls(d).items():
        sql = compile_contributors(p, r)
        _check(gate(sql, d) is None and checked_labels(sql, r) == sql)
        compiled[name] = sql
    return compiled


@lru_cache
def targets(d: int, seed: int) -> dict[str, int]:
    fn = previous if d in old.DOMAINS else recent
    data, _ = fn(d, seed)
    result = {}
    for name, p in controls(d).items():
        a, b = python(p, data[-1]), sqlite(p, data[-1])
        _check(type(a) is type(b) is int and a == b)
        result[name] = a
    if d == 36:
        _check(reference(d, seed)[11] == result["monthly"])
    return result


def fingerprint() -> str:
    old.freeze()
    current.freeze()
    items = [(d, controls(d), plans(d)) for d in (*old.DOMAINS, *current.DOMAINS)]
    inputs = [(d, seed, fn(d, seed), targets(d, seed)) for d, seed, fn in populations()]
    return _sha(compact((items, inputs)))
