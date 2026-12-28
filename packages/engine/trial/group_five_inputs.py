"""Independent references for the conditional grouping comparison. No model access."""

from functools import lru_cache

from trial import group_five_python, group_five_sqlite, group_five_stress
from trial.end_to_end import require
from trial.group_controls import population as existing
from trial.integer_requests import DOMAINS, PAIRED, linked, release
from trial.integer_truth import SEEDS
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

SUPPLEMENT = tuple(range(6, 13))
DIAGNOSTIC = 13


@lru_cache
def population(d: int, seed: int):
    require(d in DOMAINS and type(seed) is int)
    if seed != DIAGNOSTIC:
        return existing(d, seed)
    # This additional nonzero input was commissioned after protocol registration but before inference.
    parents, details = group_five_stress.population(d)
    r = release(d)
    require(0 < len(details) <= 100 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    number = seed * 1000 + d
    if d in PAIRED:
        b = linked(d)
        require(any(row[3] not in b.permitted_zones for row in parents))
        return project(b, parents, details), commands(b, parents, details, number)
    require(not parents)
    visible = sorted(row for row in details if row[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
    return (visible,), [parts]


def targets(extra=False):
    values = {}
    for d in DOMAINS:
        for seed in (*SUPPLEMENT, DIAGNOSTIC) if extra else SEEDS:
            visible, _ = population(d, seed)
            for i in range(4):
                a = group_five_python.answer(d, i, visible)
                b = group_five_sqlite.answer(d, i, visible)
                require(type(a) is type(b) is int and a == b)
                values[d, i, seed] = (a, b)
    return values
