"""Evaluate the active-week compiler, retaining every earlier 36-14 proposal and refusal."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.active_weeks import compile_active_week
from trial.contributor_study import bank
from trial.holdout_policy import screen as prior_screen
from trial.holdout_truth import REFS
from trial.integer_policy import screen as recent_screen
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_study import attempts
from trial.week_inputs import populations
from trial.week_reference import python, sqlite


def controls() -> dict[str, dict]:
    base = dict(kind="active_week", by="area", score="cents", op="lt", value="quantity", side="weekend")
    return {
        "weekend": base,
        "work": dict(base, op="gt", value="count", side="weekday"),
        "equal": dict(base, op="eq", score="quantity", value="cents", side="both"),
        "at_most": dict(base, by="entity", op="le", score="count", value="quantity", side="both"),
        "at_least": dict(base, by="entity", op="ge", score="cents", value="count", side="weekend"),
        "unequal": dict(base, by="entity", op="ne", score="quantity", value="cents", side="weekday"),
    }


def screen(sql: str, d: int) -> str | None:
    return (prior_screen if d < 38 else recent_screen)(sql, d)


@lru_cache
def plans(d: int) -> dict[str, tuple[str, str]]:
    r = bank(d).binding(d)
    statements = {k: (compile_active_week(p, r), k) for k, p in controls().items()}
    if d == 36:
        matches = [a for a in attempts() if a.domain == 36 and a.position == 14]
        _check(len(matches) == 6)
        for a in matches:
            if not a.proposed:
                _check(a.arm == "native" and not a.repeat and a.status == "false_refusal")
                continue
            _check(a.revised == a.proposed)
            statements[a.key] = (a.proposed, "weekend")
        _check(len(statements) == 11)
    _check(all(screen(q, d) is None for q, _ in statements.values()))
    return statements


@lru_cache
def targets(d: int, s: int) -> dict[str, int]:
    fn = next(f for domain, seed, f in populations() if (domain, seed) == (d, s))
    data = fn(d, s)[0][-1]
    result = {}
    for key, p in controls().items():
        target = python(data, p)
        _check(type(target) is int and target == sqlite(data, p))
        result[key] = target
    if d == 36:
        _check(result["weekend"] == REFS[d](data)[14])
    return result


def fingerprint() -> str:
    entries = [(d, list(plans(d).items())) for d in range(34, 41)]
    inputs = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(inputs) == len({(d, s) for d, s, *_ in inputs}) == 108)
    return _sha(compact((entries, inputs)))
