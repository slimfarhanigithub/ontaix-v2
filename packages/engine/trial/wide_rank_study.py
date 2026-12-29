"""Preserve the previous area-rate controls and verify both compilers on visible rows."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from ontaix_engine.analytics.wide_ranking import compile_wide_rank
from trial import integer_supplement, integer_transfer, rank_study
from trial.integer_policy import screen
from trial.integer_requests import DOMAINS, PAIRED, binding, linked, release
from trial.large_rank_inputs import EXTRA, population
from trial.large_rank_reference import expected as sqlite
from trial.postgres_load import _check, _sha
from trial.rank_controls import controls as original
from trial.rank_reference import expected as python
from trial.rank_replay import INPUTS
from trial.related_fixture import commands, install, project, scoped
from trial.suggestion_catalog import compact
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES


@lru_cache
def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and s in EXTRA)
    parents, details = population(d, s)
    _check((parents, details) == population(d, s))
    current = release(d)
    _check(0 < len(details) <= 420 and len({r[0] for r in details}) == len(details))
    _check(any(r[7] not in current.permitted_areas for r in details))
    for k, entity, day, code, units, cents, note, area, flag in details:
        _check(type(k) is type(entity) is int and 0 < k < 2**63 and 0 < entity < 2**63)
        _check(date.fromisoformat(day).isoformat() == day and code in dict(current.states).values())
        _check(type(units) is type(cents) is int and 0 <= units < 2**63 and -(2**63) <= cents < 2**63)
        _check(type(area) is str and (note is None or type(note) is str))
        _check(flag is is_flag(note, current.definition))
    number = 71000 + 100 * d + s
    if d in PAIRED:
        b = linked(d)
        _check(
            all(
                type(row[2]) is int
                and -(2**63) <= row[2] < 2**63
                and type(row[0]) is int
                and 0 < row[0] < 2**63
                for row in parents
            )
        )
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
    for bank, fn, d, seed in rank_study.populations():
        yield bank, d, seed, fn
    for label, study in (("transfer", integer_transfer), ("bounded", integer_supplement)):
        for d, seed, fn in study.populations():
            yield label, d, seed, fn
    for d in DOMAINS:
        for seed in EXTRA:
            yield "wide", d, seed, fixture


def controls(d: int) -> dict[str, dict]:
    return {k: p for k, p in original(d).items() if p["kind"] == "area_rate"}


@lru_cache
def plans(d: int) -> dict[str, tuple[str, str]]:
    paired = {}
    for key, p in controls(d).items():
        old = rank_study.plans(d)[key]
        new = compile_wide_rank(p, binding(d))
        _check(screen(old, d) is None and screen(new, d) is None and old != new)
        paired[key + "-archived"] = (old, key)
        paired[key + "-candidate"] = (new, key)
    return paired


@lru_cache
def targets(bank: str, d: int, s: int) -> dict[str, int]:
    (fn,) = [f for name, domain, seed, f in populations() if (name, domain, seed) == (bank, d, s)]
    inputs, _ = fn(d, s)
    _check(all(row[7] in release(d).permitted_areas and row[4] >= 0 for row in inputs[-1]))
    result = {}
    for key, p in controls(d).items():
        expected = python(p, inputs)
        other = sqlite(p, inputs)
        _check(type(expected) is type(other) is int and expected == other)
        if bank in rank_study.BANKS:
            _check(expected == rank_study.references(bank, d, s)[0][key])
        result[key] = expected
    return result


def fingerprint() -> str:
    _check(rank_study.fingerprint() == INPUTS)
    data = [(bank, d, s, fn(d, s), targets(bank, d, s)) for bank, d, s, fn in populations()]
    _check(len(data) == len({t[:3] for t in data}) == 209)
    return _sha(compact(([(d, controls(d), plans(d)) for d in DOMAINS], data)))
