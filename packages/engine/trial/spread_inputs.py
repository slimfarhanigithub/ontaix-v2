"""Scoped meter jobs with signed charges, uneven durations and close rates."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.holdout_data import _chunks
from trial.holdout_requests import release, spec
from trial.postgres_load import _check
from trial.related_fixture import install, scoped
from trial.typed_requests import TYPES

EXTRA = range(90, 106)
_MAX = 2**63 - 1
_HIDDEN = 9_111_111_111_111_111_111


def _rows(d: int, s: int) -> list[tuple]:
    _check(d == 36 and s in EXTRA)
    source = release(d)
    areas = source.permitted_areas
    excluded = spec(d)["excluded"][-1]
    rng = Random(9347 * d + s)
    rows = []

    def add(meter, area, offset, minutes, cents):
        day = (date(2024, 12, 31) + timedelta(days=offset)).isoformat()
        site = excluded if area is None else areas[area]
        state = rng.choice(source.states)[1]
        rows.append((len(rows) + 1, meter, day, state, minutes, cents, "observed", site, False))

    if s == 90:
        # Each meter has positive minutes at just one visible depot.
        add(10, 0, 0, 6, -17)
        add(10, 1, 0, 0, 91)
        add(11, 1, 1, 7, 17)
        add(11, 2, 1, 0, -89)
    elif s == 91:
        # Equal negative rates, with two jobs on the same day at one depot.
        add(10, 0, 0, 3, -2)
        add(10, 1, 1, 1, 1)
        add(10, 1, 1, 5, -5)
        add(10, 2, 2, 12, -8)
        add(10, 1, 1, 0, 1_000_003)
    elif s in (92, 93, 94):
        # Vary one cent around a half at nearly the largest possible duration.
        unit = _MAX // 200
        add(10, 0, 0, 5, 0)
        add(10, 1, 1, 100 * unit, 91 * unit)
        add(10, 1, 1, 100 * unit, 94 * unit + (s - 93))
    elif s in (95, 96, 97):
        # Repeat the one-cent perturbation far below zero, with unequal weights.
        rate = -(3 * 2**52)
        add(10, 0, -3, 599, 599 * rate)
        add(10, 1, 2, 600, 600 * rate - 9 - (s - 96))
        add(10, 0, -3, 0, 10**17)
    elif s == 98:
        # Neighboring denominators straddle a half at a large positive rate.
        rate = 2**55 + 1
        add(10, 0, 0, 199, 199 * rate + 1)
        add(10, 1, 1, 200, 200 * rate)
        add(11, 0, 0, 201, 201 * rate - 1)
        add(11, 2, 1, 200, 200 * rate)
    elif s == 99:
        # Opposite signs near the limit for the scaled distance.
        add(10, 0, -1, 100, _MAX // 2)
        add(10, 1, 0, 100, -(_MAX // 2))
        add(10, 2, 1, 7, 0)
    elif s == 100:
        # Large charges nearly cancel. The duration reaches the signed limit.
        add(10, 0, 0, _MAX // 2, _MAX)
        add(10, 0, 0, _MAX // 2 + 1, 1 - _MAX)
        add(10, 1, 1, _MAX - 1, -(_MAX // 200))
        add(10, 2, 2, _MAX - 2, 0)
    elif s == 101:
        # Uneven minutes, a reversal, and a high rate at a lone depot.
        add(10, 0, 0, 1, 17)
        add(10, 0, 0, 99, -19)
        add(10, 1, 1, 33, -47)
        add(10, 2, 1, 4, 3)
        add(10, 2, 1, 0, -800_000)
        add(42, 0, 1, 1, 10**12)
        add(42, 1, 2, 0, -(10**12))
    elif s == 102:
        # Tied distances at very different levels across three depots.
        for meter, rate in ((10, -1200), (11, 77)):
            add(meter, 0, 0, 7, 7 * rate + 1)
            add(meter, 1, 1, 23, 23 * rate + 4)
            add(meter, 2, 2, 17, 17 * rate + 2)
    elif s in (103, 104):
        # A one-minute change on either side of the midpoint separates two
        # non-integral rates by just under or just over a half hundredth.
        unit = _MAX // 40_000
        minutes = 200 * unit - 1
        add(10, 0, 0, minutes, unit)
        add(10, 1, 1, 200 * minutes + (-1 if s == 103 else 1), 1)
    else:
        for _ in range(480):
            add(
                rng.randrange(10, 28),
                rng.randrange(len(areas)),
                rng.randint(-40, 60),
                rng.choice((0, 1, rng.randint(2, 300))),
                rng.randint(-10_000, 10_000),
            )

    add(10, None, 0, 7_000_001, _HIDDEN)
    rng.shuffle(rows)
    return rows


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    rows = _rows(d, s)
    source = release(d)
    areas = source.permitted_areas
    visible = (sorted(row for row in rows if row[7] in areas),)
    _check(len(visible[0]) == len(rows) - 1 and all(row[5] != _HIDDEN for row in visible[0]))
    number = 2 * (42000 + 100 * d + s)
    parts = install(source.table, source.fields, TYPES, rows, scoped(source.fields[7], areas), number)
    commands = [_chunks(d, rows, number, parts)]
    return visible, commands
