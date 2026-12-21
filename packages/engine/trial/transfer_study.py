"""Replay all preserved scoped drafts on additional data. Never invent discarded proposals."""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.models.draft import DraftedQuery
from trial.concise_requests import own
from trial.entity_inputs import fixture
from trial.holdout_policy import prepare, screen
from trial.holdout_requests import DOMAINS, Scoped, binding
from trial.holdout_score import CALLS, answers, audit, gap, manifest, records
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_reference import targets

SEEDS = (6, 7, 8)


class Attempt(NamedTuple):
    domain: int
    position: int
    arm: str
    repeat: bool
    status: str
    proposed: str | None
    revised: str | None

    @property
    def key(self) -> str:
        return f"{self.domain}-{self.position:02}-{self.arm}-" + ("repeat" if self.repeat else "first")


class Run(NamedTuple):
    attempt: Attempt
    before: bool
    sql: str

    @property
    def key(self) -> str:
        return self.attempt.key + ("-archived" if self.before else "-candidate")


def compile_proposal(job: dict, reply: dict) -> str | None:
    d = job["domain"]
    plans: list[str] = []

    class Record(Scoped):
        def plan(self, sql):
            plans.append(sql)
            return None

    # Only proposals already accepted by the common scope gate reach here.
    proposal = (
        reply["proposal"]
        if job["arm"] == "native"
        else dict(answerable=True, sql=reply["sql"].strip().rstrip(";"), missing=[])
    )
    model = Replay(own(dict(job, arm="native"), entity_ranks=True), proposal)
    result = draft_concise_report(job["question"], binding(d), model, Record(d), entity_ranks=True)
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(plans == [result.sql] and not result.executed_by_engine)
        return result.sql if screen(result.sql, d) is None else None
    _check(not plans and result.failed)
    return None


@lru_cache
def attempts() -> tuple[Attempt, ...]:
    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=False)
    result = []
    for job, event in jobs:
        d, pos = map(int, job["id"].split("-"))
        _check(d == job["domain"] and d in DOMAINS and 0 <= pos < 20)
        value = answers(job)[0]
        missing = type(value) is not int
        before = prepare(job, event, missing, lambda _: None)
        original = before.get("sql")
        candidate = None
        if missing:
            _check(original is None)
            status = gap(job, event, before, value)
        elif original is None:
            status = before.get("failed", "false_refusal")
        else:
            _check(screen(original, d) is None and event["attempted"])
            status = "sql"
            candidate = compile_proposal(job, event["reply"])
        result.append(Attempt(d, pos, job["arm"], job["repeat"], status, original, candidate))
    _check(len(result) == len({item.key for item in result}) == 264)
    return tuple(result)


@lru_cache
def entries() -> tuple[Run, ...]:
    result = []
    for item in attempts():
        if item.proposed:
            result.append(Run(item, True, item.proposed))
            if item.revised and item.proposed != item.revised:
                result.append(Run(item, False, item.revised))
    _check(len(result) == len({r.key for r in result}))
    return tuple(result)


def fingerprint() -> str:
    inputs = [(d, s, fixture(d, s), targets(d, s)) for d in DOMAINS for s in SEEDS]
    return _sha(compact((attempts(), entries(), inputs)))
