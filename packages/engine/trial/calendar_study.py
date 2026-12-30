"""Replay the scoped archive on calendar boundaries, near ties and signed amounts."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.exact_means import draft_mean_report
from ontaix_engine.models.draft import DraftedQuery
from trial import mean_inputs, week_inputs, week_reference
from trial.concise_requests import own
from trial.holdout_policy import screen
from trial.holdout_requests import DOMAINS, Scoped, binding, opportunities
from trial.holdout_truth import REFS
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_reference import exact_answers
from trial.transfer_study import Attempt, Run
from trial.transfer_study import attempts as archived
from trial.week_study import controls

SEEDS = (*week_inputs.EXTRA, *mean_inputs.EXTRA)


def fixture(d: int, seed: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and seed in SEEDS)
    source = week_inputs if seed in week_inputs.EXTRA else mean_inputs
    return source.fixture(d, seed)


@lru_cache
def targets(d: int, seed: int) -> tuple:
    data, _ = fixture(d, seed)
    python = REFS[d](*data)
    sqlite = list(exact_answers(d, data))
    if d == 36:
        # Keep the older query as a diagnostic only. Its cross products
        # can exceed SQLite's integer range on these inputs.
        plan = controls()["weekend"]
        rows = data[-1]
        sqlite[14] = week_reference.sqlite(rows, plan)
        _check(sqlite[14] == week_reference.python(rows, plan))
    _check(len(sqlite) == 20 and sum(type(v) is int for v in sqlite) == 16)
    _check(all(type(x) is type(y) and x == y for x, y in zip(python, sqlite, strict=True)))
    return tuple(sqlite)


def compile_sql(job: dict, sql: str) -> str | None:
    d = job["domain"]
    _check(screen(sql, d) is None)
    plans: list[str] = []

    class Record(Scoped):
        def plan(self, sql):
            plans.append(sql)
            return None

    model = Replay(own(job, weekly=True), dict(answerable=True, sql=sql, missing=[]))
    result = draft_mean_report(job["question"], binding(d), model, Record(d))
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
    for a in archived():
        job = jobs[f"{a.domain}-{a.position:02}"]
        _check(job["domain"] == a.domain and bool(a.proposed) == (a.status == "sql"))
        candidate = compile_sql(job, a.proposed) if a.proposed else None
        result.append(a._replace(revised=candidate))
    _check(len(result) == len({a.key for a in result}) == 264)
    return tuple(result)


@lru_cache
def entries() -> tuple[Run, ...]:
    runs = []
    for a in attempts():
        if a.proposed:
            runs.append(Run(a, True, a.proposed))
            if a.revised and a.revised != a.proposed:
                runs.append(Run(a, False, a.revised))
    _check(len(runs) == len({r.key for r in runs}))
    return tuple(runs)


def fingerprint() -> str:
    inputs = [(d, s, fixture(d, s), targets(d, s)) for d in DOMAINS for s in SEEDS]
    _check(len(inputs) == len({(d, s) for d, s, *_ in inputs}) == 76)
    return _sha(compact((attempts(), entries(), inputs)))
