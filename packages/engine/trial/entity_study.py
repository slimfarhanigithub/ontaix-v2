"""Prespecified transfer controls on two historical tasks and seven event releases."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.entity_ranking import compile_entity_ranking
from ontaix_engine.analytics.scoped_labels import checked_labels
from trial import holdout_requests as old
from trial import integer_requests as current
from trial.contributor_study import bank
from trial.contributor_study import populations as earlier
from trial.entity_inputs import fixture as boundary
from trial.entity_reference import python, sqlite
from trial.holdout_policy import screen as prior_screen
from trial.holdout_truth import reference
from trial.integer_policy import screen
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def populations():
    yield from earlier()
    for d in (*old.DOMAINS, *current.DOMAINS):
        for seed in range(6, 9):
            yield d, seed, boundary


def controls(d: int) -> dict[str, dict]:
    first = bank(d).release(d).states[0][1]
    base = dict(
        kind="entity_rank",
        by="area",
        score="quantity",
        codes=[],
        flag="clear",
        best="max",
        tie="competition",
        k=3,
        places="one",
        elsewhere="set",
        value="entities",
    )
    return {
        "other_group": base,
        "distinct_scores": dict(base, tie="dense"),
        "exact_slots": dict(base, tie="id"),
        "any_code": dict(
            base, by="code", tie="id", flag="any", places="any", elsewhere="none", value="cents"
        ),
        "minimum_amount": dict(
            base, score="cents", places="any", best="min", elsewhere="none", value="count"
        ),
        "repeated": dict(
            base, tie="dense", places="multiple", flag="any", elsewhere="none", value="quantity"
        ),
        "qualified": dict(
            base, codes=[first], k=1, score="cents", flag="any", elsewhere="clear", value="cents"
        ),
        "unranked": dict(base, by="code", score="count", k=1, flag="set", places="any", elsewhere="any"),
        "broad": dict(
            base, k=2**63 - 1, flag="set", best="min", places="any", elsewhere="none", value="cents"
        ),
    }


@lru_cache
def plans(d: int) -> dict[str, str]:
    r = bank(d).binding(d)
    gate = prior_screen if d in old.DOMAINS else screen
    compiled = {}
    for name, p in controls(d).items():
        sql = compile_entity_ranking(p, r)
        _check(gate(sql, d) is None and checked_labels(sql, r) == sql)
        compiled[name] = sql
    return compiled


@lru_cache
def targets(d: int, seed: int) -> dict[str, int]:
    fn = next(f for domain, s, f in populations() if domain == d and s == seed)
    data, _ = fn(d, seed)
    result = {}
    for name, p in controls(d).items():
        a, b = python(p, data[-1]), sqlite(p, data[-1])
        _check(type(a) is type(b) is int and a == b)
        result[name] = a
    if seed < 5 and d in (34, 36):
        index, name = (17, "any_code") if d == 34 else (5, "other_group")
        _check(reference(d, seed)[index] == result[name])
    return result


def fingerprint() -> str:
    old.freeze()
    current.freeze()
    items = [(d, controls(d), plans(d)) for d in (*old.DOMAINS, *current.DOMAINS)]
    inputs = [(d, seed, fn(d, seed), targets(d, seed)) for d, seed, fn in populations()]
    return _sha(compact((items, inputs)))
