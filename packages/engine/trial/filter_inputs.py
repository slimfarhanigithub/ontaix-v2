"""Visible histories including literal markers, ignored hidden rows and tied dates."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.entity_inputs import fixture as boundary
from trial.holdout_data import fixture as original
from trial.holdout_requests import release, spec
from trial.postgres_load import _check
from trial.projected_study import fixture as previous
from trial.related_fixture import install, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

EXTRA = range(40, 48)
SEEDS = {34: (*range(39), *EXTRA), 36: (*range(5), 6, 7, 8, *EXTRA)}


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(s in SEEDS[d])
    if s not in EXTRA:
        if d == 34:
            return previous(d, s)
        return (original if s < 5 else boundary)(d, s)
    r = release(d)
    sites = r.permitted_areas
    hidden = spec(d)["excluded"][0]
    _check(hidden not in sites)
    rng = Random(6200 * d + s)
    rows = []
    start = date(2032, 12, 30)

    def add(entity, delay, code, units, value, site, note=None):
        day = (start + timedelta(days=delay)).isoformat()
        rows.append((len(rows) + 1, entity, day, code, units, value, note, site, is_flag(note, r.definition)))

    # The hidden event would supply the missing first step or consume
    # a real match if scope were enforced only after the calculation.
    add(1, 0, "I" if d == 34 else "R", 1200, -555, hidden, "HOLD")
    if s == 40:
        pass
    elif s == 41:
        # Time ties must be decided by the event identifier.
        add(1, 0, "I" if d == 34 else "A", 5, 0, sites[0])
        add(1, 0, "R", 17, 0, sites[1], "HOLD")
    elif s == 42:
        if d == 34:
            add(1, 0, "I", 1, -1, sites[0])
            add(1, 0, "L", 99, 0, sites[1])
            add(1, 1, "R", 19, 0, sites[2])
        else:
            add(1, 0, "A", 6, 0, sites[0])
            add(1, 0, "S", 0, 0, sites[0])
            add(1, 1, "R", 20, 0, sites[2])
    elif s == 43:
        if d == 34:
            add(1, 3, "R", 24, 0, sites[0])
            add(1, 1, "I", 0, 0, sites[1])
            add(1, 2, "L", 31, -1, sites[2], "HOLD")
            add(2, 0, "R", 17, 0, sites[0])
        else:
            add(1, 2, "R", 1, 0, sites[2])
            add(1, 0, "A", 33, 0, sites[0])
            add(1, 0, "A", 8, 0, sites[1])
            add(1, 1, "R", 99, 0, sites[1])
    else:
        count, width, span = {44: (90, 2, 70), 45: (45, 9, 1), 46: (7, 75, 3), 47: (18, 35, 180)}[s]
        codes = "ICLLRR" if d == 34 else "AARSRR"
        for k in range(1, count + 1):
            for _ in range(rng.randint(1, width)):
                add(
                    k,
                    rng.randrange(span),
                    rng.choice(codes),
                    rng.randrange(100),
                    rng.randint(-8, 8),
                    rng.choice(sites),
                    rng.choice([None, "HOLD", "HOLDING", "x\nHOLD", "", None]),
                )
            add(k, 0, "I" if d == 34 else "S", 5000, -900, hidden)
    rng.shuffle(rows)
    visible = sorted(t for t in rows if t[7] in sites)
    _check(len(visible) < len(rows) and len({t[0] for t in rows}) == len(rows))
    commands = install(r.table, r.fields, TYPES, rows, scoped(r.fields[7], sites), 14000 + d * 100 + s)
    return (visible,), [commands]
