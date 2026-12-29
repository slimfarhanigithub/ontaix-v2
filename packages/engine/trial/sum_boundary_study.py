"""Evaluate all three archived approaches on the five affected numerical tasks."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from trial.holdout_requests import DOMAINS, PAIRED, linked, release
from trial.holdout_truth import REFS
from trial.postgres_load import _check, _sha
from trial.related_fixture import commands, install, project, scoped
from trial.suggestion_catalog import compact
from trial.sum_scope_controls import population
from trial.sum_scope_reference import answers
from trial.transfer_study import Attempt
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES
from trial.wide_transfer_study import attempts as all_attempts
from trial.wide_transfer_study import runs

SEEDS = tuple(range(150, 162))
QUESTIONS = {34: (0, 11), 35: (17,), 36: (0,), 37: (8,)}


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and s in SEEDS)
    parents, details = population(d, s)
    _check((parents, details) == population(d, s))
    current = release(d)
    _check(0 < len(details) <= 420 and len({r[0] for r in details}) == len(details))
    _check(any(r[7] not in current.permitted_areas for r in details))
    for k, entity, day, code, units, cents, note, area, flag in details:
        _check(type(k) is type(entity) is int and k > 0)
        _check(date.fromisoformat(day).isoformat() == day and code in dict(current.states).values())
        _check(type(units) is type(cents) is int and 0 <= units < 2**63 and abs(cents) < 2**63)
        _check(type(area) is str and (note is None or type(note) is str))
        _check(flag is is_flag(note, current.definition))
    number = 52000 + 100 * d + s
    if d in PAIRED:
        b = linked(d)
        _check(all(type(row[2]) is int and abs(row[2]) < 2**63 for row in parents))
        visible = project(b, parents, details)
        all_ids = {p[0] for p in parents}
        authorized = {p[0] for p in visible[0]}
        _check(authorized < all_ids and bool(authorized - {row[1] for row in visible[-1]}))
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
def targets(d: int, seed: int) -> dict[int, int]:
    data, _ = fixture(d, seed)
    original = REFS[d](*data)
    result = answers(d, data[0] if d in PAIRED else [], data[-1])
    _check(set(result) == set(QUESTIONS[d]))
    _check(all(type(v) is type(original[k]) is int and original[k] == v for k, v in result.items()))
    return result


@lru_cache
def attempts() -> tuple[Attempt, ...]:
    records = all_attempts()
    _check(
        {(a.domain, a.position) for a in records if a.proposed != a.revised}
        == {(d, i) for d in DOMAINS for i in QUESTIONS[d]}
    )
    selected = tuple(a for a in records if a.position in QUESTIONS[a.domain])
    _check(len(selected) == 15 and all(not a.repeat for a in selected))
    return selected


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    return {
        r.key: (r.sql, r.attempt.position)
        for r in runs()
        if r.attempt.domain == d and r.attempt in attempts()
    }


def fingerprint() -> str:
    data = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(data) == 48)
    return _sha(compact((attempts(), [(d, list(plans(d).items())) for d in DOMAINS], data)))
