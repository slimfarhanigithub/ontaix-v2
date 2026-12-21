"""Scoped parcel and meter events for exact comparisons of large integer products."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.holdout_requests import release, spec
from trial.postgres_load import _check
from trial.related_fixture import install, scoped
from trial.typed_requests import TYPES

EXTRA = range(80, 88)


def _rows(d: int, s: int) -> list[tuple]:
    _check(d in (34, 36) and s in EXTRA)
    source = release(d)
    areas = source.permitted_areas
    excluded = spec(d)["excluded"][-1]
    rng = Random(9211 * d + s)
    rows = []

    def add(member, area, offset, quantity, amount):
        day = (date(2024, 2, 29) + timedelta(days=offset)).isoformat()
        site = excluded if area is None else areas[area]
        state = rng.choice(source.states)[1]
        rows.append((len(rows) + 1, member, day, state, quantity, amount, "observed", site, False))

    if s == 80:
        # A singleton, a negative-only location and a zero-amount month.
        add(10, 0, 0, 3, 91)
        add(10, 1, 0, 2, -91)
        add(10, 0, 1, 5, 0)
    elif s == 81:
        # Equal amounts have different quantities. Entity and date order
        # disagree with event order at the boundary.
        for i in range(4 if d == 34 else 5):
            add(20 - i, 0, (0, -1, 0, -2, -1)[i], (2, 5, 11, 23, 47)[i], 19)
        if d == 36:
            add(20, 0, 1, 0, 19)
        add(20, 0, 2, 17, -19)
        add(20, 1, 0, 7, 19)
    elif s in (82, 83, 84):
        # Move the second amount by a cent either side of exact equality.
        # Leave space for the excluded event even in the raw positive total.
        unit = (2**63 - 1 - 1_000_100) // (4 if d == 34 else 5)
        delta = s - 83
        first, second = (2 * unit - 2, unit + 2) if d == 34 else (2 * unit + 1, 2 * unit - 1)
        add(10, 0, -2, 17, first)
        add(11, 0, 0, 2, second + delta)
        add(12, 0, -1, 43, unit)
        add(11, 0, 1, 31, -7)
    elif s == 85:
        # Opposite signs one cent apart in magnitude, then adjacent large
        # positives in another location.
        add(13, 0, -4, 9, 2**62)
        add(13, 0, 0, 7, 1 - 2**62)
        add(15, 0, -1, 6, 3)
        add(13, 1, 1, 5, 2**61 - 1_000_000)
        add(15, 1, 2, 2, 2**61 - 999_999)
    elif s == 86:
        unit = 2**53
        if d == 34:
            # The largest amount has the last ID. The tie spans two months.
            for i, qty in enumerate((5, 11, 29, 61)):
                add(10, 0, i - 1, qty, unit + int(i == 3))
        else:
            # Reuse meters across months, years and depots. Include a split
            # charge with a partial reversal and a fully cancelled meter.
            add(10, 0, 1, 7, 4 * unit + 3)
            add(10, 0, 5, 0, -4)
            add(11, 0, 1, 9, unit)
            add(10, 0, 0, 2, -unit)
            add(10, 0, -365, 4, 11)
            add(10, 1, 1, 6, 25)
            add(11, 1, 3, 3, 47)
            add(11, 1, 5, 8, -47)
    else:
        for _ in range(360):
            add(
                rng.randrange(10, 28),
                rng.randrange(len(areas)),
                rng.randint(-38, 70),
                rng.randrange(20),
                rng.randint(-8, 12),
            )

    add(10, None, 0, 999999, 999999)
    rng.shuffle(rows)
    return rows


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    rows = _rows(d, s)
    source = release(d)
    areas = source.permitted_areas
    visible = (sorted(row for row in rows if row[7] in areas),)
    _check(len(visible[0]) == len(rows) - 1 and all(row[4] < 999999 for row in visible[0]))
    number = 2 * (41000 + 100 * d + s)
    commands = [install(source.table, source.fields, TYPES, rows, scoped(source.fields[7], areas), number)]
    return visible, commands
