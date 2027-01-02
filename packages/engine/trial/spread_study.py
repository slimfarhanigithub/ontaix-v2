"""Audit every preserved rate-spread proposal on previous and difficult signed inputs."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from functools import lru_cache

from ontaix_engine.analytics.integer_products import widen_products
from trial import calendar_study, entity_inputs, holdout_data, spread_inputs
from trial.holdout_policy import screen
from trial.holdout_requests import release, spec
from trial.holdout_truth import REFS
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_reference import GAP, rounded_gap

# A separate authored control. Sorted cyclic neighbours cover every
# unordered pair only for at most three depots per meter. A single
# depot compares with itself, which can never raise the maximum.
CONTROL = """WITH grouped_rates AS (
 SELECT meter_id AS who, depot AS place,
        CAST(SUM(charge_cents) AS DECIMAL(38,0)) * 100 AS numerator,
        CAST(SUM(minutes_spent) AS DECIMAL(38,0)) AS d
 FROM memory.ops.meter_jobs WHERE minutes_spent > 0
 GROUP BY meter_id, depot
), remainders AS (
 SELECT who, place, numerator, d, numerator % d AS rem FROM grouped_rates
), fractions AS (
 SELECT who, place, numerator, d, IF(rem < 0, rem + d, rem) AS r FROM remainders
), parts AS (
 SELECT who, place, d, r, (numerator-r)/d AS q FROM fractions
), adjacent AS (
 SELECT q, r, d,
        COALESCE(LEAD(q) OVER (PARTITION BY who ORDER BY place),
                 FIRST_VALUE(q) OVER (PARTITION BY who ORDER BY place)) AS next_q,
        COALESCE(LEAD(r) OVER (PARTITION BY who ORDER BY place),
                 FIRST_VALUE(r) OVER (PARTITION BY who ORDER BY place)) AS next_r,
        COALESCE(LEAD(d) OVER (PARTITION BY who ORDER BY place),
                 FIRST_VALUE(d) OVER (PARTITION BY who ORDER BY place)) AS next_d
 FROM parts
), distances AS (
 SELECT q-next_q AS z, r*next_d-next_r*d AS t, d*next_d AS m FROM adjacent
), rounded AS (
 SELECT ABS(z + CASE WHEN ABS(t)>m-ABS(t)
      OR (ABS(t)=m-ABS(t) AND ((t>0 AND z>=0) OR (t<0 AND z<=0)))
      THEN IF(t<0,-1,1) ELSE 0 END) AS delta FROM distances
)
SELECT COALESCE(SUM(largest),0) FROM (SELECT MAX(delta) AS largest FROM rounded)"""


def populations():
    for seeds, source in (
        (range(5), holdout_data),
        ((6, 7, 8), entity_inputs),
        (calendar_study.SEEDS, calendar_study),
        (spread_inputs.EXTRA, spread_inputs),
    ):
        for seed in seeds:
            yield 36, seed, source.fixture


@lru_cache
def plans(d: int) -> dict[str, str]:
    _check(d == 36 and len(release(d).permitted_areas) == 3)
    result = {}
    members = [a for a in calendar_study.attempts() if (a.domain, a.position) == (d, 19)]
    _check(len(members) == 3 and all(not a.repeat for a in members))
    for a in members:
        _check(a.status == "sql" and a.proposed == a.revised)
        if a.proposed is None:
            raise ValueError("Missing archived statement")
        _check(widen_products(a.proposed, release(d)) == a.proposed)
        result[a.key] = a.proposed
    result["control"] = CONTROL
    _check(len(result) == 4 and all(screen(q, d) is None for q in result.values()))
    return result


@lru_cache
def target(seed: int) -> int:
    fn = next(f for _, s, f in populations() if s == seed)
    (rows,), _ = fn(36, seed)
    _check({row[7] for row in rows} <= set(release(36).permitted_areas))
    answer = REFS[36](rows)[19]
    p = spec(36)
    fields = p["columns"]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"CREATE TABLE {p['table']} ({','.join(fields)})")
        db.executemany(f"INSERT INTO {p['table']} VALUES ({','.join('?' * len(fields))})", rows)
        db.create_function("rounded_gap", 4, rounded_gap, deterministic=True)
        db.execute("PRAGMA query_only=ON")
        [(value,)] = db.execute(GAP).fetchall()
    _check(type(value) is type(answer) is int and value == answer and 0 <= value < 2**63)
    return value


def fingerprint() -> str:
    inputs = [(d, s, f(d, s), target(s)) for d, s, f in populations()]
    _check(len(inputs) == len({s for _, s, *_ in inputs}) == 43)
    return _sha(compact((list(plans(36).items()), inputs)))
