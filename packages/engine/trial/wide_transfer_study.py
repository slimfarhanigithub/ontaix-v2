"""Audit the two opt-in paths against all 264 archived opportunities."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.exact_spreads import draft_spread_report
from ontaix_engine.analytics.wide_sums import draft_sum_report
from ontaix_engine.models.draft import DraftedQuery
from trial import calendar_study, holdout_truth, transfer_study
from trial.concise_requests import own
from trial.holdout_policy import screen
from trial.holdout_requests import DOMAINS, Scoped, binding, opportunities
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_study import Attempt, Run


def _compile(job: dict, sql: str, *, wide: bool) -> str | None:
    d = job["domain"]
    _check(screen(sql, d) is None)
    plans = []

    class Record(Scoped):
        def plan(self, sql):
            plans.append(sql)
            return None

    model = Replay(own(job, weekly=True), dict(answerable=True, sql=sql, missing=[]))
    fn = draft_sum_report if wide else draft_spread_report
    result = fn(job["question"], binding(d), model, Record(d))
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(plans == [result.sql] and not result.executed_by_engine)
        return result.sql if screen(result.sql, d) is None else None
    _check(not plans and result.failed)
    return None


@lru_cache
def attempts() -> tuple[Attempt, ...]:
    jobs = {j["id"]: j for j in opportunities() if j["arm"] == "native" and not j["repeat"]}
    _check(len(jobs) == 80)
    result = []
    for a in transfer_study.attempts():
        job = jobs[a.key[:5]]
        _check(job["domain"] == a.domain and bool(a.proposed) == (a.status == "sql"))
        before = after = None
        if a.proposed:
            before = _compile(job, a.proposed, wide=False)
            after = _compile(job, a.proposed, wide=True)
        result.append(a._replace(proposed=before, revised=after))
    _check(len(result) == len({a.key for a in result}) == 264)
    return tuple(result)


@lru_cache
def runs() -> tuple[Run, ...]:
    items = []
    for a in attempts():
        if a.proposed:
            items.append(Run(a, True, a.proposed))
            if a.revised and a.proposed != a.revised:
                items.append(Run(a, False, a.revised))
    _check(len(items) == len({r.key for r in items}))
    return tuple(items)


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    return {r.key: (r.sql, r.attempt.position) for r in runs() if r.attempt.domain == d}


SEEDS = (*holdout_truth.SEEDS, *transfer_study.SEEDS, *calendar_study.SEEDS)


def fixture(d: int, s: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and s in SEEDS)
    if s in holdout_truth.SEEDS:
        return holdout_truth.fixture(d, s)
    if s in transfer_study.SEEDS:
        return transfer_study.fixture(d, s)
    return calendar_study.fixture(d, s)


def populations():
    for d in DOMAINS:
        for s in SEEDS:
            yield d, s, fixture


@lru_cache
def targets(d: int, s: int) -> tuple:
    _check(d in DOMAINS and s in SEEDS)
    if s in holdout_truth.SEEDS:
        return holdout_truth.reference(d, s)
    if s in transfer_study.SEEDS:
        return transfer_study.targets(d, s)
    return calendar_study.targets(d, s)


def fingerprint() -> str:
    data = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(data) == len({(d, s) for d, s, *_ in data}) == 108)
    _check(all(a.status != "sql" or (a.proposed and a.revised) for a in attempts()))
    return _sha(compact((attempts(), runs(), data)))
