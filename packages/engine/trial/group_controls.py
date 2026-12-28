"""Authored comparison controls. No language-model credit or data access."""

from __future__ import annotations

import json
from pathlib import Path
from random import Random

from ontaix_engine.analytics.group_comparison import Comparison, compile_comparison
from trial import combined_edges, group_oracle
from trial.combined_replay import population as original
from trial.end_to_end import require
from trial.integer_policy import screen
from trial.integer_requests import DOMAINS, PAIRED, binding, linked, release
from trial.meter_score import verify_event
from trial.postgres_load import _sha
from trial.related_fixture import commands, install, project, scoped
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES


def plans():
    def op(grain, x, relation, y, report="groups", **extra):
        return Comparison.model_validate(
            dict(grain=grain, left=x, relation=relation, right=y, report=report, **extra)
        )

    return {
        38: [
            op("entity", dict(status="R"), "only", dict(status="W")),
            op("area_day", dict(metric="cents"), "lt", 0, require=dict(sign="positive")),
            op("area_day", dict(metric="units", status="F"), "gt", dict(metric="units", status="D"), "areas"),
            op("entity", dict(flag=True), "ge", 2),
        ],
        39: [
            op("entity", dict(area="Sable"), "both", dict(area="Thistle"), "parent"),
            op("entity", dict(metric="cents"), "gt", dict(metric="parent")),
            op("entity", dict(metric="units", status="L"), "gt", dict(metric="units", status="R"), "parent"),
            op("entity", {}, "eq", 0),
        ],
        40: [
            op("entity_area", dict(flag=True), "both", dict(flag=False), "entities"),
            op(
                "day",
                dict(status="H", area="Forum", metric="units"),
                "gt",
                dict(status="H", area="Park", metric="units"),
            ),
            op("entity_day", dict(status="S"), "both", dict(status="T"), "entities"),
            op("area_day", dict(status="R"), "gt", 1),
        ],
    }


def population(d: int, seed: int):
    """Additional inputs cover 64-bit overflow and high multiplicity on the same few keys."""
    if seed in range(11):
        return original(d, seed)
    require(seed in (11, 12) and d in DOMAINS)
    parents, details = combined_edges.population(d)
    if seed == 11:
        big = 2**63 - 1
        day = "2026-03-01"
        if d == 39:
            parents.extend((key, day, big, "Delta") for key in (801, 802))
            extra = [
                (key, "L", n, n, place) for key in (801, 802) for n, place in [(big, "Sable"), (4, "Thistle")]
            ]
        elif d == 38:
            extra = [
                (801, "F", big, -big, "Indigo"),
                (801, "F", 2, -8, "Indigo"),
                (801, "D", big, 1, "Indigo"),
            ]
        else:
            extra = [(801, "H", big, 0, "Forum"), (802, "H", 12, 0, "Forum"), (801, "H", big, 0, "Park")]
        for n, (key, state, units, amount, place) in enumerate(extra):
            details.append(
                (5000 + n, key, day, state, units, amount, None, place, is_flag(None, release(d).definition))
            )
    else:
        rng = Random(70501 + d)
        pool = list(details)
        for n in range(240):
            _, key, day, state, _, _, note, place, flag = rng.choice(pool)
            details.append(
                (6000 + n, key, day, state, rng.randrange(100), rng.randint(-90, 90), note, place, flag)
            )
        rng.shuffle(details)
    number = seed * 1000 + d
    if d in PAIRED:
        b = linked(d)
        return project(b, parents, details), commands(b, parents, details, number)
    r = release(d)
    view = sorted(c for c in details if c[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
    return (view,), [parts]


def matrix():
    cases = plans()
    for d in DOMAINS:
        statements = [compile_comparison(p, binding(d)) for p in cases[d]]
        require(all(screen(sql, d) is None for sql in statements))
        for seed in range(13):
            visible, _ = population(d, seed)
            for i, sql in enumerate(statements):
                yield d, seed, i, sql, group_oracle.answer(d, i, visible)


def replay(events):
    stream = iter(events)
    first = next(stream)
    seen = set()
    require(first["schema"] == "memory" and len(first["audit"]) == 1)
    verify_event(first["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    cells = []
    for d, seed, i, sql, expected in matrix():
        if (d, seed) not in active:
            snapshot(next(stream), d, seed, seen, True, fixture=population)
            active.add((d, seed))
        item = next(stream)
        require(item["domain"] == d and item["seed"] == seed)
        result = inspect(item, sql, seen, expected)
        cells.append(
            dict(
                domain=d,
                seed=seed,
                index=i,
                expected=expected,
                observed=item["rows"],
                verdict=result["verdict"],
            )
        )
    require(len(cells) == 156 and len(active) == 39 and next(stream, None) is None)
    return dict(cells=cells, events=len(seen))


def audit():
    path = Path(__file__).resolve().parents[3] / "docs/trials/T-001/group-controls/controls.jsonl"
    raw = path.read_text(encoding="utf-8")
    require(_sha(raw) == "6ac4642de0cac05ea1e81635f2b513b7863db8e7684c7f1bf365c263952a651c")
    return replay(map(json.loads, raw.splitlines()))
