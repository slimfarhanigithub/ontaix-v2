"""The original spread proposals and independently generated wider release controls."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
from functools import lru_cache

from ontaix_engine.analytics.exact_spreads import exact_rate_spread
from trial import spread_boundaries, spread_study, week_inputs, wide_spread_inputs
from trial.contributor_study import bank
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.week_study import screen

SCALES = (1, 100, 10000)


def populations():
    yield from spread_study.populations()
    for d in (34, 35, 37, 38, 39, 40):
        for s in (50, 56):
            yield d, s, week_inputs.fixture
        if d in (34, 40):
            for source in (wide_spread_inputs, spread_boundaries):
                for s in source.EXTRA:
                    yield d, s, source.fixture


def rational(rows: list, scale: int) -> int:
    grouped = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for row in rows:
        if row[4] > 0:
            amounts = grouped[row[1]][row[7]]
            amounts[0] += row[5]
            amounts[1] += row[4]
    widest = Fraction()
    for sites in grouped.values():
        values = [Fraction(n, d) for n, d in sites.values()]
        widest = max(widest, max(values) - min(values))
    return (widest * scale + Fraction(1, 2)) // 1


def pairwise(rows: list, scale: int) -> int:
    def rounded(a, b, c, d):
        _check(b > 0 and d > 0 and all(type(v) is int for v in (a, b, c, d)))
        integral, remainder = divmod(abs(a * d - c * b) * scale, b * d)
        # SQLite UDF integers stop at the signed 64-bit range. Return
        # exact internal decimal digits, then maximize as Python integers.
        return str(integral + (2 * remainder >= b * d))

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events(who,site,n,d)")
        db.executemany("INSERT INTO events VALUES(?,?,?,?)", [(r[1], r[7], r[5], r[4]) for r in rows])
        db.create_function("rounded", 4, rounded, deterministic=True)
        db.execute("PRAGMA query_only=ON")
        results = db.execute("""WITH a AS (
            SELECT who,site,SUM(n) AS num,SUM(d) AS den FROM events WHERE d>0 GROUP BY who,site
        ) SELECT rounded(i.num,i.den,j.num,j.den)
        FROM a i JOIN a j ON i.who=j.who AND i.site<j.site""").fetchall()
        return max((int(x) for (x,) in results), default=0)


@lru_cache
def targets(d: int, seed: int) -> dict[int, int]:
    fn = next(f for dd, s, f in populations() if (dd, s) == (d, seed))
    rows = fn(d, seed)[0][-1]
    _check({row[7] for row in rows} <= set(bank(d).release(d).permitted_areas))
    result = {}
    for scale in (100,) if d == 36 else SCALES:
        answer = rational(rows, scale)
        _check(type(answer) is int and answer == pairwise(rows, scale))
        result[scale] = answer
    if d == 36:
        _check(result[100] == spread_study.target(seed))
    return result


def examples(d: int) -> dict[str, tuple[str, int]]:
    r = bank(d).release(d)
    who, where, units, money = [r.fields[i] for i in (1, 7, 4, 5)]
    prefix = f"""WITH totals AS (
 SELECT {who}, {where}, CAST(SUM({money}) AS DOUBLE)/SUM({units}) AS per_unit
 FROM {r.table} WHERE {units} > 0 GROUP BY {who}, {where}
), """
    result = {}
    for scale in SCALES:
        result[f"max-{scale}"] = (
            prefix
            + f"""spans AS (
 SELECT {who}, MAX(per_unit)-MIN(per_unit) AS width FROM totals
 GROUP BY {who} HAVING COUNT(*) >= 2
)
SELECT COALESCE(SUM(ROUND(width * {scale},0)),0) AS peak
FROM (SELECT width FROM spans ORDER BY width DESC LIMIT 1)""",
            scale,
        )
        result[f"integer-{scale}"] = (
            prefix
            + f"""ranges AS (
 SELECT {who}, MAX(per_unit) OVER (PARTITION BY {who})
 - MIN(per_unit) OVER (PARTITION BY {who}) AS width,
 COUNT(*) OVER (PARTITION BY {who}) AS places,
 ROW_NUMBER() OVER (PARTITION BY {who} ORDER BY {where}) AS first_site
 FROM totals
), ordered_ranges AS (
 SELECT width, ROW_NUMBER() OVER (ORDER BY width DESC, {who}) AS place_no
 FROM ranges WHERE places >= 2 AND first_site = 1
)
SELECT COALESCE(SUM(CAST(FLOOR(width * {scale} + 0.5) AS BIGINT)),0) AS peak
FROM ordered_ranges WHERE place_no = 1""",
            scale,
        )
    return result


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    if d == 36:
        queries = {k: (q, 100) for k, q in spread_study.plans(d).items() if k != "control"}
        _check(len(queries) == 3)
    else:
        queries = examples(d)
    result = {}
    for key, (sql, scale) in queries.items():
        fixed = exact_rate_spread(sql, bank(d).binding(d))
        _check(sql != fixed and screen(sql, d) is None and screen(fixed, d) is None)
        if d == 36:
            result[key + "-before"] = (sql, scale)
        result[key] = (fixed, scale)
    _check(len(result) == 6)
    return result


def fingerprint() -> str:
    inputs = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(inputs) == len({(d, s) for d, s, *_ in inputs}) == 83)
    return _sha(compact(([(d, list(plans(d).items())) for d in range(34, 41)], inputs)))
