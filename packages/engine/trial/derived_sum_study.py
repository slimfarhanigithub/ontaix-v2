"""Recheck both complete registers, comparing every accepted statement through the same gate."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.derived_sums import draft_derived_report
from ontaix_engine.models.draft import DraftedQuery
from trial import holdout_requests, integer_requests, integer_transfer, transfer_study
from trial import sum_boundary_study as boundaries
from trial import wide_sum_study as integers
from trial import wide_transfer_study as transfer
from trial.concise_requests import own
from trial.holdout_policy import screen
from trial.integer_policy import screen as integer_screen
from trial.meter_reader import Replay
from trial.meter_requests import Source
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_study import Attempt


def _compile(a: Attempt, job: dict) -> str:
    d = a.domain
    bank = integer_requests if d in integer_requests.DOMAINS else holdout_requests
    check = integer_screen if bank is integer_requests else screen
    plans = []

    class Gate(Source):
        def __init__(self, domain):
            self.scope = bank.Scoped(domain)

        def tables(self, refs):
            return self.scope.tables(refs)

        def plan(self, sql):
            plans.append(sql)

    _check(job["id"] == a.key[:5] and job["domain"] == d and a.proposed is not None)
    model = Replay(own(job, weekly=True), dict(answerable=True, sql=a.proposed, missing=[]))
    out = draft_derived_report(job["question"], bank.binding(d), model, Gate(d))
    _check(model.used and out.attempts == 1)
    if not isinstance(out, DraftedQuery):
        raise ValueError("New refusal")
    _check(plans == [out.sql] and not out.executed_by_engine and check(out.sql, d) is None)
    return out.sql


@lru_cache
def attempts() -> tuple[Attempt, ...]:
    jobs = {
        j["id"]: j
        for bank in (holdout_requests, integer_requests)
        for j in bank.opportunities()
        if j["arm"] == "native" and not j["repeat"]
    }
    before = {a.key: a.revised for a in transfer.attempts() if a.proposed}
    before.update(integers.versions())
    _check(len(before) == 221)
    result = []
    for a in (*transfer_study.attempts(), *integer_transfer.attempts()):
        old = new = None
        if a.proposed:
            old = before[a.key]
            new = _compile(a, jobs[a.key[:5]])
            _check(bool(old) and (a.domain in holdout_requests.DOMAINS or new == old))
        result.append(a._replace(proposed=old, revised=new))
    _check(len(result) == len({x.key for x in result}) == 372)
    return tuple(result)


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    result = {}
    for a in attempts():
        if a.domain == d and a.proposed and a.revised and a.proposed != a.revised:
            result[a.key + "-archived"] = (a.proposed, a.position)
            result[a.key + "-candidate"] = (a.revised, a.position)
    return result


def populations():
    for bank in (transfer, boundaries):
        for d, s, fn in bank.populations():
            if plans(d):
                yield d, s, fn


def targets(d: int, s: int):
    return (boundaries if s in boundaries.SEEDS else transfer).targets(d, s)


@lru_cache
def fingerprint() -> str:
    data = [(d, s, fn(d, s), targets(d, s)) for d, s, fn in populations()]
    _check(len(data) == len({(d, s) for d, s, *_ in data}) == 117)
    return _sha(compact((attempts(), [list(plans(d).items()) for d in holdout_requests.DOMAINS], data)))
