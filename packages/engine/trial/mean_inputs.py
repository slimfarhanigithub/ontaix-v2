"""Near ties of grouped means under shared area and parent visibility rules."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_requests import TYPES
from trial.week_inputs import populations as earlier

EXTRA = range(60, 72)


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(s in EXTRA)
    b = bank(d)
    source = b.release(d)
    areas = source.permitted_areas
    excluded = b.spec(d)["excluded"]
    rng = Random(1700 * d + s)
    rows = []
    monday = date(2024, 2, 26)

    def add(member, site, offset, qty, cents):
        day = (monday + timedelta(days=offset)).isoformat()
        rows.append(
            (len(rows) + 1, member, day, rng.choice(source.states)[1], qty, cents, "observed", site, False)
        )

    if s < 68:
        # Moves the mean by a fraction of a unit. Each side has
        # more events than distinct dates.
        amount = (2**53 if s % 2 == 0 else 2**59) * (-1 if s in (62, 63, 66, 67) else 1)
        delta = 1 if s < 64 else -1
        for offset in (0, 1, 4, 5, 6):
            add(10, areas[0], offset, offset + 1, amount + (delta if offset == 4 else 0))
            if offset in (1, 5):
                add(10, areas[0], offset, 0, 0)
    elif s == 68:
        # Different record counts with the same per-day totals.
        for offset in (0, 5):
            add(10, areas[0], offset, 9, -7)
        add(10, areas[0], 5, 0, 0)
    elif s == 69:
        # No day group has two nonempty denominators.
        add(10, areas[0], 1, 2, -1)
        add(11, areas[1], 5, 13, 5)
    elif s == 70:
        for i in range(120):
            add(
                10 + i % 6,
                areas[i % len(areas)],
                rng.randint(-27, 40),
                rng.randrange(16),
                rng.randint(-12, 10),
            )
    else:
        for week in range(8):
            amount = (2**53 + week) * (-1 if week % 2 else 1)
            for offset in (0, 2, 3, 4, 5, 6):
                add(10, areas[0], 7 * week + offset, 2, amount + int(offset == 2))

    add(10, excluded[-1], 1, 999999, 999999)
    number = 26000 + d * 100 + s
    if d in b.PAIRED:
        linked = b.linked(d)
        zones = linked.permitted_zones
        parents = [(k, "2023-12-01", k - 14, zones[k % len(zones)]) for k in range(10, 16)]
        parents.append((801, "2023-12-01", 0, excluded[0]))
        add(801, areas[0], 1, 999999, 999999)
        add(999, areas[0], 5, 999999, 999999)
        rng.shuffle(rows)
        visible = project(linked, parents, rows)
        parts = commands(linked, parents, rows, number)
    else:
        rng.shuffle(rows)
        visible = (sorted(row for row in rows if row[7] in areas),)
        parts = [
            install(source.table, source.fields, TYPES, rows, scoped(source.fields[7], areas), number * 2)
        ]
    _check(bool(visible[-1]) and all(x[4] < 999999 for x in visible[-1]))
    return visible, parts


def populations():
    for d, s, fn in earlier():
        if d == 36 or 50 <= s <= 55:
            yield d, s, fn
    for d in range(34, 41):
        for s in EXTRA:
            yield d, s, fixture
