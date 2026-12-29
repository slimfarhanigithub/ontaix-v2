"""Independent populations, numerical targets and audited reads for release-bound entity measures."""

from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache

from ontaix_engine.analytics.entity_measures import Measure, compile_measure, options
from trial import entity_extra, entity_sqlite
from trial.end_replay import ROOT, targets
from trial.end_replay import population as earlier
from trial.integer_policy import screen
from trial.integer_requests import DOMAINS, binding, linked, release
from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha
from trial.related_fixture import commands, install, project, scoped
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

DIRECTORY = ROOT.parent / "entity-measures"


@lru_cache
def fixture(d: int, seed: int):
    if seed in range(8):
        return earlier(d, seed)
    parents, details = entity_extra.population(d, seed)
    r = release(d)
    _check(len({row[0] for row in details}) == len(details) <= 100)
    _check(any(row[7] not in r.permitted_areas for row in details))
    for row in details:
        _check(row[8] is is_flag(row[6], r.definition))
        _check(row[3] in dict(r.states).values() and 0 <= row[4] <= 1000 and abs(row[5]) <= 99999)
    number = 10 * d + seed
    if parents:
        b = linked(d)
        _check(any(row[3] not in b.permitted_zones for row in parents))
        return project(b, parents, details), commands(b, parents, details, number)
    view = sorted(row for row in details if row[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
    return (view,), [parts]


def reference(rows: tuple, plan: Measure) -> int:
    details = rows[-1]
    if plan.op == "peak":
        totals: dict[tuple, int] = defaultdict(int)
        for row in details:
            totals[row[7], row[2]] += row[4]
        return max(totals.values(), default=0)
    groups = defaultdict(list)
    for row in details:
        groups[row[1]].append(row)
    if plan.op == "places":
        return sum(len({x[7] for x in group}) > 1 for group in groups.values())
    if plan.op in {"max", "min"}:
        amount = 0
        for group in groups.values():
            eligible = [x for x in group if x[3] == plan.code]
            if eligible:
                value = (max if plan.op == "max" else min)(x[4] for x in eligible)
                day = min(x[2] for x in eligible if x[4] == value)
                amount += min(x for x in eligible if x[4] == value and x[2] == day)[5]
        return amount
    parents, _ = rows
    if plan.op == "empty":
        return sum(row[0] not in groups for row in parents)
    _check(plan.op in ("before", "after"))
    return sum(
        any(x[8] and (x[2] < day if plan.op == "before" else x[2] > day) for x in groups[k])
        for k, day, *_ in parents
    )


def matrix():
    original = targets(False) | targets(True)
    cross = {(38, "places"): 1, (39, "empty"): 1, (39, "after"): 3, (40, "max:H"): 2, (40, "peak"): 3}
    for d in DOMAINS:
        b = binding(d)
        statements = {}
        for key, (plan, _) in options(b).items():
            sql = compile_measure(plan, b)
            _check(screen(sql, d) is None)
            statements[key] = (plan, sql)
        for seed in range(10):
            visible, _ = fixture(d, seed)
            for key, (plan, sql) in statements.items():
                n = reference(visible, plan)
                _check(n == entity_sqlite.answer(visible, plan.op, plan.code))
                if (d, key) in cross and seed < 8:
                    _check(original[d, cross[d, key], seed] == (n, n))
                yield d, seed, key, sql, n


def replay(events):
    stream = iter(events)
    first = next(stream)
    seen = set()
    _check(first["schema"] == "memory" and len(first["audit"]) == 1)
    verify_event(first["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    cells = []
    for d, seed, key, sql, expected in matrix():
        if (d, seed) not in active:
            snapshot(next(stream), d, seed, seen, True, fixture=fixture)
            active.add((d, seed))
        item = next(stream)
        _check(item["domain"] == d and item["seed"] == seed)
        result = inspect(item, sql, seen, expected)
        cells.append(
            dict(
                domain=d,
                seed=seed,
                choice=key,
                expected=expected,
                observed=item["rows"],
                verdict=result["verdict"],
            )
        )
    _check(len(cells) == 350 and len(active) == 30 and next(stream, None) is None)
    return dict(cells=cells, events=len(seen))


def audit() -> dict:
    raw = (DIRECTORY / "controls.jsonl").read_text(encoding="utf-8")
    _check(_sha(raw) == "2e7047fc4f7ba95b9e2a0ed19a3aa9d1713d82afb37ee2e4c48e6f47b32f8f84")
    return replay(map(json.loads, raw.splitlines()))
