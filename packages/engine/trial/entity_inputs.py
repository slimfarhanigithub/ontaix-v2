"""Synthetic ranking boundaries. Excluded categories and orphans never enter the answers."""

from __future__ import annotations

from functools import lru_cache
from random import Random

from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    _check(seed in (6, 7, 8))
    study = bank(d)
    r = study.release(d)
    codes = [v for _, v in r.states]
    areas = r.permitted_areas
    excluded = study.spec(d)["excluded"]
    mark = {"blank": "\t ", "absent": None, "marker": "HOLD", "line": "line\nHOLD"}[r.definition]
    rng = Random(6258 * d + seed)
    data = []

    def add(member: int, group: int, code: int, units: int, cents: int, flag: bool, *, hidden: bool = False):
        note = mark if flag else "observed"
        location = excluded[-1] if hidden else areas[group % len(areas)]
        state = codes[code % len(codes)]
        _check(flag == is_flag(note, r.definition))
        data.append((1000 + len(data), member, "2032-02-29", state, units, cents, note, location, flag))

    if seed == 6:
        # Gaps after ties and a split at the cutoff. The smallest ID among
        # the tied entities has the later event ID. One member has no eligible rows.
        for member, units in [(18, 10), (12, 10), (16, 8), (10, 8), (13, 7), (15, 0)]:
            add(member, 0, 0, units, member - 14, False)
            add(member, 1, 1, 0, 2 * member, True)
        add(14, 0, 0, 500, 600, True)
        add(18, 0, 0, 0, -13, False)
    elif seed == 7:
        # Repeated wins and a marker in only the winning category, then
        # a non-winning category with a marker and a genuine score of zero.
        for member in range(10, 19):
            for i in range(3):
                add(member, i, i, 10 if member < 12 else (i + member) % 5, member * (-1) ** i, False)
        add(17, 2, 2, 11, -200, False)
        add(17, 2, 2, 0, 1, True)
        add(15, 1, 0, 17, 0, False)
        add(15, 0, 1, 0, 4, True)
        add(15, 2, 0, 0, -4, False)
    else:
        # Neighbours above binary64's consecutive-integer range. The
        # highest ID can win by a unit. Signed totals cross zero.
        for member in range(10, 34):
            for i in range(3):
                size = 2**53 + (member - 10) // 2
                charge = (size if i == 0 else -size) if i < 2 else member - 23
                add(member, i, i, size, charge, i == 1)
            if member % 2:
                add(member, 0, 0, 1, 1, False)
    add(10, 0, 0, 2**60, 2**60, True, hidden=True)
    number = 12000 + d * 10 + seed
    if d in study.PAIRED:
        b = study.linked(d)
        zones = b.permitted_zones
        parents = [(k, "2032-01-03", k - 14, zones[k % len(zones)]) for k in range(10, 35)]
        parents.append((801, "2032-01-03", 0, excluded[0]))
        add(801, 0, 0, 2**60, 2**60, False)
        add(999, 0, 0, 2**60, 2**60, False)
        rng.shuffle(data)
        visible = project(b, parents, data)
        parts = commands(b, parents, data, number)
    else:
        rng.shuffle(data)
        visible = (sorted(row for row in data if row[7] in areas),)
        parts = [install(r.table, r.fields, TYPES, data, scoped(r.fields[7], areas), number * 2)]
    _check(bool(visible[-1]) and all(10 <= row[1] < 34 and row[4] < 2**60 for row in visible[-1]))
    return visible, parts
