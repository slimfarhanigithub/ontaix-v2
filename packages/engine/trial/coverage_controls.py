"""Authored controls for the five observed wrong values. Never used by the planner."""

from __future__ import annotations

from random import Random

from ontaix_engine.analytics.calculation import compile_calculation
from ontaix_engine.analytics.related import compile_related
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.shape_data import SEEDS, fixture
from trial.shape_requests import linked, release
from trial.shape_truth import archive, repair, sqlite_answers
from trial.typed_literal import materialize
from trial.typed_requests import TYPES

EXTRA = (14009, 15017, 16033, 17041)
KEYS = {30: (20, 31, 34, 38), 31: (11,)}


def controls() -> dict:
    checked = ["eq", "status", ["state", "K"]]
    maple = ["eq", "area", ["place", "Maple"]]
    ranked = ["window", ["entity"], {"v0": ["row", "asc"]}]
    negative = ["count_if", ["lt", "cents", 0]]
    return {
        20: dict(
            steps=[
                ["filter", checked],
                ["window", ["area", "day"], {"v0": ["row_by", ["units", "desc"], ["id", "asc"]]}],
                ["filter", ["and", ["eq", "v0", 1], ["null", "note"]]],
            ],
            result=["sum", "cents"],
        ),
        31: dict(
            steps=[
                ranked,
                ["window", ["entity"], {"v1": ["min", ["if", ["and", checked, ["not", "flag"]], "v0"]]}],
                ["window", ["entity"], {"v2": ["max", ["if", ["eq", "v0", "v1"], "area"]]}],
                ["filter", ["and", ["lt", "v0", "v1"], ["eq", "area", "v2"]]],
            ],
            result=["sum", "units"],
        ),
        34: dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {
                        "v0": ["max", ["if", "flag", "day"]],
                        "v1": ["max", "day"],
                        "v2": ["max", ["if", checked, "day"]],
                    },
                ]
            ],
            result=["count_if", ["and", ["gt", "v1", "v0"], ["or", ["null", "v2"], ["le", "v2", "v0"]]]],
        ),
        38: dict(
            steps=[
                ranked,
                [
                    "group",
                    ["entity"],
                    {"v1": ["max", ["if", maple, "v0"]], "v2": ["min", ["if", ["not", maple], "v0"]]},
                ],
            ],
            result=["count_if", ["lt", "v1", "v2"]],
        ),
        # Count eligible opposite-sign matches by inclusion and exclusion.
        11: dict(
            grain="detail",
            steps=[
                ["derive", {"v0": ["if", ["lt", "cents", 0], ["mul", "cents", -1], "cents"]}],
                ["window", ["entity", "v0"], {"v1": negative}],
                ["window", ["entity", "v0", "area"], {"v2": negative}],
                ["window", ["entity", "v0", "day"], {"v3": negative}],
                ["window", ["entity", "v0", "area", "day"], {"v4": negative}],
                ["filter", ["and", ["gt", "cents", 0], ["gt", ["add", "v1", "v4"], ["add", "v2", "v3"]]]],
            ],
            result=["distinct", "entity"],
        ),
    }


def statement(d: int, plan: dict) -> str:
    _check(d in KEYS)
    return materialize(compile_calculation(plan, release(d)) if d == 30 else compile_related(plan, linked()))


def archive_sample(seed: int) -> tuple[tuple, list]:
    r = release(30)
    rng = Random(seed)
    rows = []
    for entity in range(1, 1 + 14 * (EXTRA.index(seed) + 1)):
        # Same-day predecessors, a tied high quantity, empty vs absent
        # annotations, and activity following the last hold.
        for day, code, pages, note, room in [
            (1, "C", rng.randrange(1, 31), "", "Maple"),
            (1, "K", 35, None if entity % 3 else "", "Maple"),
            (1, "K", 35, "", "Maple"),
            (1, "R", 41, "HOLD", "Slate"),
            (2, "C", 11, None, "Maple" if entity % 2 else "Slate"),
            (3, "K" if entity % 4 == 0 else "R", 7, "HOLD" if entity % 5 == 0 else None, "Juniper"),
            (4, "K", 100, "HOLD", "Onyx"),
        ]:
            rows.append(
                (
                    len(rows) + 1,
                    entity,
                    f"2024-02-{day + 26:02}" if day < 4 else "2024-03-01",
                    code,
                    pages,
                    rng.randrange(-999, 1000),
                    note,
                    room,
                    note == "HOLD",
                )
            )
    rng.shuffle(rows)
    visible = sorted(row for row in rows if row[7] in r.permitted_areas)
    parts = install(
        r.table, r.fields, TYPES, rows, scoped(r.fields[7], r.permitted_areas), 900 + EXTRA.index(seed)
    )
    return (visible,), [parts]


def sample(d: int, seed: int) -> tuple[tuple, list]:
    if seed in SEEDS:
        return fixture(d, seed)
    _check(d in KEYS and seed in EXTRA)
    if d == 30:
        return archive_sample(seed)
    rng = Random(seed)
    parents, details = [], []
    for i in range(1, 1 + 12 * (EXTRA.index(seed) + 1)):
        parents.append((i, "2025-01-03", 100 * i, "Central" if i % 11 else "Coast"))
        amount = rng.randint(1, 1800)
        # Exact match, same day only, same bay only, unequal magnitude, no
        # opposite sign, invisible match, and overlap on both keys.
        cases = [(1, 0, amount), (2, 1, -amount)]
        k = i % 7
        if k == 1:
            cases[1] = (1, 1, -amount)
        if k == 2:
            cases[1] = (2, 0, -amount)
        if k == 3:
            cases[1] = (2, 1, -amount - 1)
        if k == 4:
            cases[1] = (2, 1, amount)
        if k == 5:
            cases[1] = (2, 3, -amount)
        if k == 6:
            cases.extend([(1, 0, -amount), (1, 1, -amount), (2, 0, -amount)])
        for day, bay, cost in cases:
            details.append(
                (
                    len(details) + 1,
                    i,
                    f"2025-01-{day:02}",
                    "T",
                    2,
                    cost,
                    None,
                    ("Copper", "Steel", "Zinc", "Tin")[bay],
                    True,
                )
            )
    rng.shuffle(parents)
    rng.shuffle(details)
    return project(linked(), parents, details), commands(linked(), parents, details, 500 + EXTRA.index(seed))


def reference(d: int, seed: int, keys: tuple[int, ...]) -> dict[int, int]:
    visible, _ = sample(d, seed)
    a = archive(*visible) if d == 30 else repair(*visible)
    b = sqlite_answers(d, visible)
    _check(a == b)
    return {i: a[i] for i in keys}
