"""Compare exact filtered means with the original 36-14 SQL and independent references."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.exact_means import compare_exact_means
from trial.contributor_study import bank
from trial.holdout_truth import REFS
from trial.mean_inputs import populations
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.week_reference import python, sqlite
from trial.week_study import plans as previous
from trial.week_study import screen


def controls() -> dict[str, dict]:
    base = dict(kind="active_week", by="area", score="cents", op="lt", value="quantity", side="weekend")
    return {
        "lower": base,
        "higher": dict(base, op="gt"),
        "same": dict(base, op="eq", score="quantity", by="entity"),
    }


def query(d: int, plan: dict) -> str:
    r = bank(d).release(d)
    key = r.fields[7 if plan["by"] == "area" else 1]
    day, qty, cents = r.fields[2], r.fields[4], r.fields[5]
    score = qty if plan["score"] == "quantity" else cents
    op = {"lt": "<", "gt": ">", "eq": "="}[plan["op"]]
    return f"""WITH periods AS (
 SELECT {key} AS m, {day} AS stamp, DATE_TRUNC('week',{day}) AS wk,
        SUM({score}) AS amount, SUM({qty}) AS units
 FROM {r.table} GROUP BY {key},{day}
), averages AS (
 SELECT m,wk,SUM(units) FILTER (WHERE DAY_OF_WEEK(stamp)>5) AS result_units,
        AVG(amount) FILTER (WHERE DAY_OF_WEEK(stamp)>5) AS x,
        AVG(amount) FILTER (WHERE DAY_OF_WEEK(stamp)<6) AS y
 FROM periods GROUP BY m,wk
)
SELECT COALESCE(SUM(result_units),0) FROM averages WHERE x {op} y"""


@lru_cache
def plans(d: int) -> dict[str, tuple[str, str]]:
    r = bank(d).binding(d)
    statements = {}
    for key, p in controls().items():
        raw = query(d, p)
        fixed = compare_exact_means(raw, r)
        _check(raw != fixed and screen(raw, d) is None)
        statements[key] = (fixed, key)
    if d == 36:
        for key, (sql, _) in previous(d).items():
            if not key.startswith("36-14-"):
                continue
            fixed = compare_exact_means(sql, r)
            if fixed != sql:
                _check(key == "36-14-langchain-first")
                statements[key + "-before"] = (sql, "lower")
            statements[key] = (fixed, "lower")
        _check(len(statements) == 9)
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
        _check(result["lower"] == REFS[d](data)[14])
    return result


def fingerprint() -> str:
    inputs = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(inputs) == len({(d, s) for d, s, *_ in inputs}) == 135)
    return _sha(compact(([(d, list(plans(d).items())) for d in range(34, 41)], inputs)))
