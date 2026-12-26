"""Cross-target planning and an independent arithmetic reference on scoped synthetic data."""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.business_query import (
    Access,
    Attribute,
    Binding,
    Filter,
    Measure,
    Period,
    Selection,
)
from ontaix_engine.analytics.query_capacity import QueryCapacity
from ontaix_engine.analytics.query_targets import XMLA, QueryPlanner, Trino, verify_equivalence
from trial.postgres_load import _check
from trial.suggestion_catalog import compact

SCOPES = (("EAST",), ("EAST", "WEST"))
SEEDS = tuple(range(32))
PLANNER = QueryPlanner((Trino(), XMLA()), QueryCapacity(2, 1))


def grid():
    days = Period(key="day", start="2024-02-28", end="2024-03-01")
    for metric in ("net", "units"):
        for period in (None, days):
            for filters in (
                (),
                (Filter(key="shop", members=("A", "B")),),
                (Filter(key="region", members=("EAST",)),),
            ):
                for groups, top in (
                    ((), None),
                    (("region",), None),
                    (("shop",), 2),
                    (("region", "shop"), 2),
                    (("day",), 1),
                ):
                    yield Selection(metric=metric, group_by=groups, filters=filters, period=period, top=top)


def _mapping(target: str) -> Binding:
    dax = target == "xmla"
    return Binding(
        tenant="synthetic",
        source="sales",
        revision="r1",
        target=target,
        connection=target,
        verified_filters=True,
        delegated_scope=True,
        table="Sales Data" if dax else "memory.ops.sales",
        dimensions=(
            Attribute(key="region", column="Zone" if dax else "area"),
            Attribute(key="shop", column="Shop" if dax else "outlet"),
            Attribute(key="day", column="Day" if dax else "sold", kind="date"),
        ),
        metrics=(
            Measure(key="net", field="Net Sales" if dax else "amount", operation="sum"),
            Measure(key="units", field="Unit Count" if dax else "units", operation="count"),
        ),
    )


def render(selection: Selection, scope: tuple[str, ...]):
    sql, dax = _mapping("trino"), _mapping("xmla")
    verify_equivalence(sql, dax)

    def prepare(b):
        a = Access(
            tenant=b.tenant,
            source=b.source,
            principal="viewer",
            revision=b.revision,
            target=b.target,
            connection=b.connection,
            scope_mode="independent",
            allowed_metrics=("net", "units"),
            allowed_dimensions=("region", "shop", "day"),
            scope=(Filter(key="region", members=scope),),
            read_only=True,
            delegated=True,
        )
        return PLANNER.compile(selection, b, a)

    return prepare(sql), prepare(dax)


def population(seed: int):
    if not seed:
        return ()
    rng = Random(1700 + seed)
    start = date(2024, 2, 26)
    rows: list[tuple] = [("DENIED", "A", start + timedelta(days=3), 10**15, 400)]
    for index in range(seed * 4):
        rows.append(
            (
                rng.choice(("EAST", "WEST", "DENIED")),
                rng.choice(("A", "B", "C")),
                start + timedelta(days=rng.randrange(7)),
                rng.choice((None, 0, 50, -50, rng.randint(-10000, 10000))),
                None if index % 4 == 0 else index,
            )
        )
    return tuple(rows)


def reference(selection: Selection, scope: tuple[str, ...], rows):
    totals = {}
    for area, store, sold, cents, units in rows:
        item = dict(region=area, shop=store, day=sold.isoformat())
        if area not in scope or any(item[f.key] not in f.members for f in selection.filters):
            continue
        if selection.period and not selection.period.start <= sold.isoformat() <= selection.period.end:
            continue
        value = cents if selection.metric == "net" else 1 if units is not None else None
        if value is not None:
            key = tuple(item[g] for g in selection.group_by)
            totals[key] = totals.get(key, 0) + value
    if not selection.group_by:
        return [(totals.get(()),)]
    found = [(*k, v) for k, v in totals.items()]
    if selection.top:
        return sorted(found, key=lambda r: (-r[-1], r[:-1]))[: selection.top]
    return sorted(found)


def run(duckdb):
    from contextlib import closing
    from decimal import Decimal

    trace = hashlib.sha256()
    queries = [(s, g, *render(s, g)) for s in grid() for g in SCOPES]
    _check(len(queries) == 120)
    observations = 0
    mismatches = []
    cells = 0
    for reverse in (False, True):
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
                    conn.executemany(
                        "INSERT INTO ops.sales VALUES (?,?,?,?,?)", rows[::-1] if reverse else rows
                    )
                for i, (s, g, sql, dax) in enumerate(queries):
                    expected = reference(s, g, rows)
                    results = conn.execute(sql.statement, sql.arguments).fetchall()
                    actual = []
                    for row in results:
                        n = row[-1]
                        _check(n is None or (type(n) in (int, Decimal) and int(n) == n))
                        actual.append((*map(str, row[:-1]), None if n is None else int(n)))
                    if s.top is None:
                        actual.sort()
                    if actual != expected:
                        mismatches.append([reverse, seed, i, actual, expected])
                    trace.update(
                        compact(
                            [reverse, seed, i, sql.context_hash, dax.context_hash, expected, actual]
                        ).encode()
                    )
                    observations += 1
                    cells += len(actual)
    return dict(
        duckdb=duckdb.__version__,
        plans=len(queries),
        populations=len(SEEDS),
        observations=observations,
        rows=cells,
        mismatches=mismatches,
        trace_sha256=trace.hexdigest(),
        live_dax=0,
    )


if __name__ == "__main__":
    from importlib import import_module

    print(json.dumps(run(import_module("duckdb")), sort_keys=True))
