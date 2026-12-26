"""Calendar edge cases on the seven released schemas with original row visibility."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.contributor_study import bank
from trial.entity_study import populations as earlier
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

EXTRA = range(50, 57)


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(s in EXTRA)
    study = bank(d)
    r = study.release(d)
    areas = r.permitted_areas
    excluded = study.spec(d)["excluded"]
    rng = Random(8163 * d + s)
    rows = []
    monday = date(2032, 12, 27)
    _check(monday.weekday() == 0)

    def add(entity, area, offset, quantity, net, *, hidden=False):
        note = rng.choice([None, "HOLD", "other", ""])
        day = (monday + timedelta(days=offset)).isoformat()
        site = excluded[-1] if hidden else areas[area]
        rows.append(
            (
                len(rows) + 1,
                entity,
                day,
                rng.choice(r.states)[1],
                quantity,
                net,
                note,
                site,
                is_flag(note, r.definition),
            )
        )

    if s == 50:
        # Two half-weeks in different groups must not be joined.
        add(10, 0, 0, 11, 100)
        add(11, 1, 6, 2, 0)
        add(10, 0, 12, 7, -90)
    elif s == 51:
        # The week crosses a year. A second event on a day keeps
        # the denominator unchanged. A zero total is still active.
        add(10, 0, 0, 4, 0)
        add(10, 0, 1, 8, 7)
        add(11, 0, 1, 2, -4)
        add(10, 0, 5, 11, 1)
        add(11, 0, 6, 15, 0)
        add(11, 0, 6, 3, 1)
    elif s == 52:
        # Exact equality at a negative mean, then a different week.
        add(10, 1, 4, 6, -3)
        add(10, 1, 5, 4, -4)
        add(10, 1, 6, 4, -2)
        add(10, 1, 7, 3, -2)
        add(10, 1, 13, 9, -3)
    elif s in (53, 54):
        # A single unit decides the comparison. The larger case
        # exceeds signed BIGINT in cross products but not in totals.
        amount = 2**53 if s == 53 else 11 * 10**17
        for offset in range(7):
            add(10, 0, offset, offset + 1, amount + (offset == 2))
    elif s == 55:
        # A small fractional difference survives only final comparison.
        add(10, 0, 2, 6, 2)
        add(10, 0, 3, 5, 1)
        add(10, 0, 4, 4, 1)
        add(11, 0, 5, 4, 1)
    else:
        for _ in range(360):
            add(
                rng.randrange(10, 28),
                rng.randrange(len(areas)),
                rng.randint(-35, 28),
                rng.randrange(0, 20),
                rng.randint(-100, 100),
            )
    add(10, 0, 6, 999999, 999999, hidden=True)
    number = 17000 + d * 100 + s
    if d in study.PAIRED:
        b = study.linked(d)
        zones = b.permitted_zones
        parents = [(k, "2032-01-03", k - 14, zones[k % len(zones)]) for k in range(10, 30)]
        parents.append((801, "2032-01-03", 0, excluded[0]))
        add(801, 0, 0, 999999, 999999)
        add(999, 0, 5, 999999, 999999)
        rng.shuffle(rows)
        visible = project(b, parents, rows)
        parts = commands(b, parents, rows, number)
    else:
        rng.shuffle(rows)
        visible = (sorted(row for row in rows if row[7] in areas),)
        parts = [install(r.table, r.fields, TYPES, rows, scoped(r.fields[7], areas), number * 2)]
    _check(bool(visible[-1]) and all(x[4] < 999999 for x in visible[-1]))
    return visible, parts


def populations():
    yield from earlier()
    for d in range(34, 41):
        for s in EXTRA:
            yield d, s, fixture
