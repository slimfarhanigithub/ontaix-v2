"""Sparse and wide signed inputs for scoped parcel and bicycle events."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.related_fixture import install, scoped
from trial.typed_requests import TYPES

EXTRA = range(120, 126)
_MAX = 2**63 - 1
_HIDDEN = 8_666_666_666_666_666_667


def _rows(d: int, s: int) -> list[tuple]:
    _check(d in (34, 40) and s in EXTRA)
    study = bank(d)
    source = study.release(d)
    areas = sorted(source.permitted_areas)
    last = len(areas) - 1
    excluded = study.spec(d)["excluded"][-1]
    rng = Random(9781 * d + s)
    rows = []

    def add(member, area, quantity, cents):
        site = excluded if area is None else areas[area]
        day = (date(2024, 2, 28) + timedelta(days=area or 0)).isoformat()
        state = rng.choice(source.states)[1]
        rows.append((len(rows) + 1, member, day, state, quantity, cents, "observed", site, False))

    def fill(other_than):
        for area in range(len(areas)):
            if area not in other_than:
                add(10, area, _MAX, area - 1)

    if s == 121:
        # Both signed literals have representable magnitudes. Place them
        # at opposite ends of the alphabetically sorted area list.
        sign = 1 if d == 34 else -1
        add(10, 0, 1, sign * _MAX)
        add(10, last, 1, -sign * _MAX)
        fill((0, last))
    elif s == 122:
        # Adjacent locations straddle zero at the signed distance limit.
        add(10, 1, 1, -(2**62))
        add(10, 2, 1, 2**62 - 1)
        fill((1, 2))
    elif s == 123:
        # Reach the minimum signed subtotal in two rows on the same day.
        low = 0 if d == 34 else 1
        add(10, low, 1, -_MAX)
        add(10, low, 1, -1)
        add(10, low + 2, 1, 2**62)
        fill((low, low + 2))
    elif s == 124:
        # Two tightly clustered members at opposite ends of the range.
        for area in range(len(areas)):
            adjustment = -1 if area == 1 else 2 * int(area == last)
            add(10, area, 2, -(_MAX - 1000) + adjustment)
            add(11, area, 2, _MAX - 1000 + int(area == 1) - int(area == 0))
    elif s == 125:
        # Unequal denominators leave a half unit at the signed boundary.
        add(10, 0, 1, -(2**62))
        add(10, last - 1, 2, _MAX)
        fill((0, last - 1))

    # Seed 120 deliberately contains only the excluded location.
    add(10, None, 9_000_001, _HIDDEN)
    rng.shuffle(rows)
    return rows


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    rows = _rows(d, s)
    source = bank(d).release(d)
    areas = source.permitted_areas
    visible = (sorted(row for row in rows if row[7] in areas),)
    _check(len(visible[0]) == len(rows) - 1 and all(row[5] != _HIDDEN for row in visible[0]))
    number = 2 * (44000 + 100 * d + s)
    commands = [install(source.table, source.fields, TYPES, rows, scoped(source.fields[7], areas), number)]
    return visible, commands
