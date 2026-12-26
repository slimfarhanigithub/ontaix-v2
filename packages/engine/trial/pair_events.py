"""Visible synthetic events and independent references for the bounded pair operator."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from itertools import combinations

from trial.postgres_load import _check
from trial.related_fixture import install, scoped
from trial.shape_data import SEEDS, _chunks, fixture
from trial.shape_requests import release
from trial.shape_truth import reference
from trial.typed_requests import TYPES

A, B, C, D = "2024-02-28", "2024-02-29", "2024-03-01", "2025-02-28"
L, H = -(2**63), 2**63 - 1
CASES = (
    ([], 1, 0),
    ([(A, "X", 7), (A, "X", 7), (B, "X", 7)], 1, 0),
    ([(A, "X", 1), (A, "X", 1), (A, "X", 2), (A, "Y", 1), (A, "Y", 2), (A, "Y", 2)], 2, 0),
    ([(C, "Y", H), (A, "X", L), (C, "Y", L), (A, "X", H), (C, "Y", H)], 2, 1),
    ([(A, "X", 1), (A, "Y", 2), (B, "Y", 1), (B, "X", 2)], 1, 0),
    ([(A, "X", L), (A, "X", 0), (A, "X", H), (A, "X", -1), (A, "X", H)], 1, 6),
    (
        [
            (A, "X", 1),
            (A, "X", 2),
            (A, "X", 3),
            (B, "Y", 1),
            (B, "Y", 2),
            (B, "Y", 3),
            (D, "X", 1),
            (D, "X", 2),
            (D, "Y", 3),
        ],
        3,
        1,
    ),
    (
        [
            (C, "Z", 3),
            (A, "X", 1),
            (B, "Y", 3),
            (A, "X", 2),
            (B, "Y", 2),
            (B, "Y", 1),
            (C, "Z", 2),
            (A, "X", 1),
        ],
        2,
        2,
    ),
)
# Day and room groups are disjoint here. No large input needs a reference join.
BOUNDARIES = (
    ((200,), 0, 19900),
    ((201,), 0, None),
    ((154, 196, 195, 20, 3, 2), 0, 50000),
    ((154, 196, 196), 0, None),
    ((2,), 9998, 1),
    ((2,), 9999, None),
)
SAMPLES = tuple(range(len(CASES) + len(BOUNDARIES))) + SEEDS


def brute(events: list, k: int) -> int:
    visits = defaultdict(set)
    for day, place, entity in events:
        visits[entity].add((day, place))
    return sum(len({day for day, _ in visits[a] & visits[b]}) >= k for a, b in combinations(visits, 2))


def oracle(events: list, k: int) -> int:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE visits(day TEXT, loc TEXT, entity INTEGER)")
        db.executemany("INSERT INTO visits VALUES (?,?,?)", events)
        [(value,)] = db.execute(
            """WITH v AS (SELECT DISTINCT day,loc,entity FROM visits)
            SELECT COUNT(*) FROM (SELECT a.entity,b.entity FROM v a JOIN v b
              ON a.day=b.day AND a.loc=b.loc AND a.entity<b.entity
              GROUP BY a.entity,b.entity HAVING COUNT(DISTINCT a.day)>=?)""",
            (k,),
        ).fetchall()
        return value


def sample(key: int) -> tuple[int, tuple, list, list[tuple[dict, int | None]]]:
    _check(key in SAMPLES)
    if key in SEEDS:
        inputs, cmds = fixture(31, key)
        rows = [(row[2], row[7], row[1]) for row in inputs[1]]
        options = []
        for k in (1, 2, 3):
            expect = oracle(rows, k)
            _check(brute(rows, k) == expect)
            if k == 2:
                _check(expect == reference(31, key)[32])
            options.append((dict(grain="detail", result=["shared_days", k]), expect))
        subset = [(row[2], row[7], row[1]) for row in inputs[1] if row[3] == "T"]
        _check(oracle(subset, 2) == brute(subset, 2))
        options.append(
            (
                dict(
                    grain="detail",
                    steps=[["filter", ["eq", "status", ["state", "T"]]]],
                    result=["shared_days", 2],
                ),
                oracle(subset, 2),
            )
        )
        return 31, inputs, cmds, options
    if key < len(CASES):
        events, k, expected = CASES[key]
        _check(brute(events, k) == oracle(events, k) == expected)
    else:
        sizes, duplicate, expected = BOUNDARIES[key - len(CASES)]
        k = 1
        events = []
        for i, size in enumerate(sizes):
            day = f"2025-03-{i + 1:02}"
            events.extend((day, "X", 1000 * i + j) for j in range(size))
        events.extend([events[0]] * duplicate)
        numerical = brute(events, k)
        _check(numerical == oracle(events, k))
        if expected is not None:
            _check(expected == numerical)
    r = release(30)
    locations = dict(zip("XYZ", r.permitted_areas, strict=True))
    visible = [
        (i, entity, day, "C", 1, 100, None, locations[loc], False)
        for i, (day, loc, entity) in enumerate(events, 1)
    ]
    raw = visible + [
        (20001, 55, A, "K", 1, 100, None, "Onyx", False),
        (20002, 56, A, "K", 1, 100, None, "Onyx", False),
    ]
    group = install(r.table, r.fields, TYPES, raw, scoped(r.fields[7], r.permitted_areas), 700 + key)
    return 30, (visible,), [_chunks(30, raw, 700 + key, group)], [(dict(result=["shared_days", k]), expected)]
