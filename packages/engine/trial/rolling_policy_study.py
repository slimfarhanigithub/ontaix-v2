"""Audit authored rolling operations against all prior figures and new independent inputs."""

from functools import lru_cache

from ontaix_engine.analytics.eligible_window import compile_eligible_window
from trial import wide_transfer_study as earlier
from trial.contributor_study import bank
from trial.holdout_policy import screen as previous
from trial.integer_policy import screen as current
from trial.postgres_load import _check, _sha
from trial.related_fixture import install, scoped
from trial.rolling_eligibility import DOMAINS, SEEDS, controls, expected, fixture, policies, sqlite, targets
from trial.rolling_inputs import population
from trial.suggestion_catalog import compact
from trial.typed_requests import TYPES


def screen(sql: str, d: int) -> str | None:
    return (current if d == 40 else previous)(sql, d)


@lru_cache
def inputs(d: int, s: int) -> tuple[tuple, list]:
    if s in earlier.SEEDS:
        _check(d == 34)
        return earlier.fixture(d, s)
    r = bank(d).release(d)
    setup = install(
        r.table,
        r.fields,
        TYPES,
        population(d, s),
        scoped(r.fields[7], r.permitted_areas),
        81000 + 100 * d + s,
    )
    return (fixture(d, s),), [setup]


def populations():
    for s in earlier.SEEDS:
        yield 34, s, inputs
    for d in DOMAINS:
        for s in SEEDS:
            yield d, s, inputs


@lru_cache
def goals(d: int, s: int) -> dict:
    if s in SEEDS:
        return targets(d, s)
    src, _ = inputs(d, s)
    item = controls(d)["volume"]
    result = {}
    for policy in policies:
        got = expected(item, src[-1], policy)
        _check(got == sqlite(item, src[-1], eligible=policy))
        if policy == "observed":
            _check(got == earlier.targets(d, s)[5])
        result["volume", policy] = got
    return result


@lru_cache
def statements(d: int) -> dict:
    r = bank(d).release(d)
    result = {}
    for k, item in controls(d).items():
        for policy in policies:
            sql = compile_eligible_window(dict(item, eligible=policy), r)
            _check(screen(sql, d) is None)
            result[k, policy] = sql
    return result


def plans(d: int, s: int) -> dict:
    return {f"{k}-{p}": (statements(d)[k, p], (k, p)) for k, p in goals(d, s)}


def fingerprint() -> str:
    data = [
        (d, s, fn(d, s), list(plans(d, s).items()), list(goals(d, s).items())) for d, s, fn in populations()
    ]
    _check(len(data) == 63)
    return _sha(compact(([(d, controls(d)) for d in DOMAINS], data)))
