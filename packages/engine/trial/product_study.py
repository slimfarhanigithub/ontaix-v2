"""Audit independent thresholds and integer products on two real archived question types."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import lru_cache

from ontaix_engine.analytics.integer_products import widen_products
from trial import calendar_study, entity_inputs, holdout_data, product_inputs
from trial.contributor_study import bank
from trial.holdout_policy import screen
from trial.holdout_requests import binding
from trial.holdout_truth import REFS, SQL_PIN, spec, verified
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

POSITION = {34: 19, 36: 11}


def populations():
    for d in POSITION:
        for seeds, source in (
            (range(5), holdout_data),
            ((6, 7, 8), entity_inputs),
            (calendar_study.SEEDS, calendar_study),
            (product_inputs.EXTRA, product_inputs),
        ):
            for s in seeds:
                yield d, s, source.fixture


def relational(d: int, rows: list, *, exact: bool = True) -> int:
    p = spec(d)
    sql = json.loads(verified("references.json", SQL_PIN))[d - 34][POSITION[d]]
    if d == 36 and exact:
        # For a positive integral total t, ceil(4t/5) = t - floor(t/5).
        # The parcel reference already uses the corresponding 3/4 identity.
        old = "5 * COALESCE(prior_net, 0) < 4 * full_net"
        _check(sql.count(old) == 1)
        sql = sql.replace(old, "COALESCE(prior_net, 0) < full_net - full_net / 5")
    with closing(sqlite3.connect(":memory:")) as db:
        fields = p["columns"]
        table = p["table"]
        db.execute(f"CREATE TABLE {table} ({','.join(fields)})")
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(fields))})", rows)
        db.execute("PRAGMA query_only=ON")
        [(value,)] = db.execute(sql).fetchall()
        _check(type(value) is int)
        return value


@lru_cache
def targets(d: int, s: int) -> int:
    fn = next(f for domain, seed, f in populations() if (domain, seed) == (d, s))
    data, _ = fn(d, s)
    value = REFS[d](*data)[POSITION[d]]
    _check(type(value) is int and value == relational(d, data[0]))
    return value


def examples(d: int) -> dict[str, str]:
    source = bank(d).release(d)
    qty, amount = source.fields[4:6]
    left = f"{amount} * 9223372036854775807"
    right = f"9223372036854775806 * {amount}"
    return {
        "negative": f"SELECT COALESCE(SUM({qty}),0) FROM {source.table} WHERE {left} < {right}",
        "zero": f"SELECT COALESCE(SUM(CASE WHEN {left} = {right} THEN {qty} ELSE 0 END),0) "
        f"FROM {source.table}",
        "positive": f"SELECT COALESCE(SUM({qty}),0) FROM {source.table} WHERE {right} < {left}",
    }


@lru_cache
def signs(d: int, s: int) -> dict[str, int]:
    fn = next(f for domain, seed, f in populations() if (domain, seed) == (d, s))
    rows = fn(d, s)[0][0]
    # The two positive factors differ by one. Their difference times
    # the signed amount has the same sign as the original amount.
    totals = {"negative": 0, "zero": 0, "positive": 0}
    for r in rows:
        totals["negative" if r[5] < 0 else "positive" if r[5] > 0 else "zero"] += r[4]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE items(amount,quantity)")
        db.executemany("INSERT INTO items VALUES (?,?)", [(r[5], r[4]) for r in rows])
        db.execute("PRAGMA query_only=ON")
        for label, op in zip(totals, ("<", "=", ">"), strict=True):
            [(result,)] = db.execute(
                f"SELECT COALESCE(SUM(quantity),0) FROM items WHERE amount {op} 0"
            ).fetchall()
            _check(type(result) is int and totals[label] == result)
    return totals


@lru_cache
def plans(d: int) -> dict[str, str]:
    result = {}
    members = [a for a in calendar_study.attempts() if (a.domain, a.position) == (d, POSITION[d])]
    _check(len(members) == 3 and all(not a.repeat for a in members))
    for a in members:
        if not a.proposed:
            _check(a.key == "36-11-native-first" and a.status == "blocked")
            continue
        _check(a.proposed == a.revised and screen(a.proposed, d) is None)
        fixed = widen_products(a.proposed, binding(d))
        _check((fixed != a.proposed) == (a.arm == "llamaindex"))
        if fixed != a.proposed:
            result[a.key + "-before"] = a.proposed
        result[a.key] = fixed
    for label, sql in examples(d).items():
        fixed = widen_products(sql, binding(d))
        _check(fixed != sql and screen(sql, d) is None)
        result[label] = fixed
    _check(all(screen(q, d) is None for q in result.values()))
    return result


def fingerprint() -> str:
    inputs = [(d, s, f(d, s), targets(d, s), signs(d, s)) for d, s, f in populations()]
    _check(len(inputs) == len({(d, s) for d, s, *_ in inputs}) == 70)
    return _sha(compact(([(d, list(plans(d).items())) for d in POSITION], inputs)))
