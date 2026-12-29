"""Separate twelve-population supplement with varied, bounded business inputs."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from trial import bicycle_stress_bank, district_cases, kiln_stress_bank
from trial.bicycle_truth import answers as bicycle
from trial.integer_reference import answers
from trial.integer_requests import DOMAINS, PAIRED, linked, release
from trial.integer_transfer import attempts, plans
from trial.integer_truth import GAPS, sqlite_answers
from trial.postgres_load import _check, _sha
from trial.related_fixture import commands, install, project, scoped
from trial.suggestion_catalog import compact
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

SEEDS = tuple(range(130, 142))
SOURCES = {38: kiln_stress_bank.population, 39: district_cases.population, 40: bicycle_stress_bank.population}


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and s in SEEDS)
    parents, details = SOURCES[d](s)
    _check((parents, details) == SOURCES[d](s))
    current = release(d)
    _check(0 < len(details) <= 420 and len({r[0] for r in details}) == len(details))
    _check(any(r[7] not in current.permitted_areas for r in details))
    for k, entity, day, code, units, cents, note, area, flag in details:
        _check(type(k) is type(entity) is int and k > 0)
        _check(date.fromisoformat(day).isoformat() == day and code in dict(current.states).values())
        _check(type(units) is type(cents) is int and 0 <= units <= 1000 and abs(cents) <= 99999)
        _check(type(area) is str and (note is None or type(note) is str))
        _check(flag is is_flag(note, current.definition))
    number = 51000 + 100 * d + s
    if d in PAIRED:
        b = linked(d)
        _check(all(type(row[2]) is int and abs(row[2]) <= 99999 for row in parents))
        visible = project(b, parents, details)
        all_ids = {p[0] for p in parents}
        authorized = {p[0] for p in visible[0]}
        _check(authorized < all_ids)
        _check(any(row[1] not in all_ids and row[7] in current.permitted_areas for row in details))
        _check(any(row[1] in all_ids - authorized and row[7] in current.permitted_areas for row in details))
        return visible, commands(b, parents, details, number)
    _check(not parents)
    visible = (sorted(r for r in details if r[7] in current.permitted_areas),)
    setup = install(
        current.table,
        current.fields,
        TYPES,
        details,
        scoped(current.fields[7], current.permitted_areas),
        number * 2,
    )
    return visible, [setup]


def populations():
    for d in DOMAINS:
        for seed in SEEDS:
            yield d, seed, fixture


@lru_cache
def targets(d: int, seed: int) -> tuple:
    data, _ = fixture(d, seed)
    result = answers(d, data[0] if d in PAIRED else [], data[-1])
    _check(len(result) == 9 and all(type(v) is int for v in result))
    _check(result == sqlite_answers(d, data))
    if d == 40:
        _check(tuple(result) == bicycle(data[-1]))
    return (*result, GAPS[d, 9][0], GAPS[d, 10][0])


def fingerprint() -> str:
    data = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(data) == 36)
    return _sha(compact((attempts(), [(d, list(plans(d).items())) for d in DOMAINS], data)))
