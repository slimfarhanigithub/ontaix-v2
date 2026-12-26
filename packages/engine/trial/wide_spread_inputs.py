"""Scoped parcel and bicycle events across four or five locations."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.related_fixture import install, scoped
from trial.typed_requests import TYPES

EXTRA = range(110, 118)
_MAX = 2**63 - 1
_HIDDEN = 8_777_777_777_777_777_777


def _rows(d: int, s: int) -> list[tuple]:
    _check(d in (34, 40) and s in EXTRA)
    study = bank(d)
    source = study.release(d)
    areas = sorted(source.permitted_areas)
    last = len(areas) - 1
    excluded = study.spec(d)["excluded"][-1]
    rng = Random(9541 * d + s)
    rows = []

    def add(member, area, offset, quantity, cents):
        day = (date(2024, 2, 29) + timedelta(days=offset)).isoformat()
        site = excluded if area is None else areas[area]
        state = rng.choice(source.states)[1]
        rows.append((len(rows) + 1, member, day, state, quantity, cents, "observed", site, False))

    if s == 110:
        # A second location for this member exists only outside the scope.
        add(10, 1, 0, 7, 45 if d == 34 else -97)
    elif s in (111, 112, 113):
        # Two units apart at a common denominator of four times the scale.
        # Rotate the nonadjacent extrema in alphabetical location order.
        scale, low, high = {111: (1, 0, last), 112: (100, last, 1), 113: (10_000, last - 1, 0)}[s]
        quantity = 4 * scale
        center = {111: 0, 112: 2**45, 113: -(2**45)}[s]
        if d == 40:
            center = -center
        for area in range(len(areas)):
            shift = -1 if area == low else int(area == high)
            add(10, area, area - 1, quantity, quantity * center + shift)
        add(10, high, high - 1, 0, -1_000_003)
        add(11, low, -1, 5, 10**12)
    elif s in (114, 115):
        # One unit either side of a multiple of the first denominator.
        # Both signed fractions have remainders, even at the larger scale.
        factor = 2 if d == 34 else 20_000
        unit = _MAX // (factor * factor)
        first = factor * unit - 1
        second = factor * first + (-1 if s == 114 else 1)
        sign = 1 if (s == 114) == (d == 34) else -1
        add(10, 0, -1, first, sign * unit)
        add(10, last, 1, second, sign)
        for area in range(1, last):
            add(10, area, 0, 2 * factor, sign)
    elif s == 116:
        # Opposite extremes and two jobs on the same day. The latter nearly
        # cancel in cents while filling the signed duration or quantity range.
        amount = _MAX // 2 - (d - 34)
        add(10, 0, -2, 10_000, amount)
        add(10, last, 2, 10_000, -amount)
        add(10, 1, 0, _MAX // 2, _MAX)
        add(10, 1, 0, _MAX // 2 + 1, 1 - _MAX)
        for area in range(2, last):
            add(10, area, 0, area, 0)
    else:
        for _ in range(420):
            add(
                rng.randrange(10, 23),
                rng.randrange(len(areas)),
                rng.randint(-16, 16),
                rng.randrange(18),
                rng.randint(-15_000, 15_000),
            )

    add(10, None, 0, 8_000_003, _HIDDEN)
    rng.shuffle(rows)
    return rows


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    rows = _rows(d, s)
    source = bank(d).release(d)
    areas = source.permitted_areas
    visible = (sorted(row for row in rows if row[7] in areas),)
    _check(len(visible[0]) == len(rows) - 1 and all(row[5] != _HIDDEN for row in visible[0]))
    number = 2 * (43000 + 100 * d + s)
    commands = [install(source.table, source.fields, TYPES, rows, scoped(source.fields[7], areas), number)]
    return visible, commands
