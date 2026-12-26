"""Recompile the complete integer bank and register each changed statement."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.wide_sums import draft_sum_report
from ontaix_engine.models.draft import DraftedQuery
from trial import integer_supplement as supplement
from trial import integer_transfer as stress
from trial.concise_requests import own
from trial.integer_policy import screen
from trial.integer_requests import DOMAINS, binding, opportunities
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.rank_preflight import Guard
from trial.suggestion_catalog import compact


def populations():
    yield from stress.populations()
    yield from supplement.populations()


def targets(d: int, seed: int) -> tuple:
    source = supplement if seed in supplement.SEEDS else stress
    return source.targets(d, seed)


@lru_cache
def versions() -> dict[str, str]:
    result = {}
    for job, record in zip(opportunities(), stress.attempts(), strict=True):
        d = record.domain
        _check(job["id"] == record.key[:5] and job["arm"] == record.arm and job["repeat"] == record.repeat)
        if not record.proposed:
            continue
        # Always start from the retained SQL, before earlier percentage
        # compilation. Never infer the contents of a missing draft.
        gate = Guard(d)
        model = Replay(
            own(dict(job, arm="native"), weekly=True), dict(answerable=True, sql=record.proposed, missing=[])
        )
        final = draft_sum_report(job["question"], binding(d), model, gate)
        _check(model.used and final.attempts == 1 and isinstance(final, DraftedQuery))
        if not isinstance(final, DraftedQuery):
            raise ValueError("Unexpected refusal")
        _check(gate.plans == [final.sql] and not final.executed_by_engine and screen(final.sql, d) is None)
        _check(record.revised is not None and record.key not in result)
        result[record.key] = final.sql
    _check(len(result) == 84)
    return result


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    compiled = versions()
    return {
        a.key: (compiled[a.key], a.position)
        for a in stress.attempts()
        if a.domain == d and a.proposed and compiled[a.key] != a.revised
    }


def fingerprint() -> str:
    data = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(data) == len({(d, s) for d, s, *_ in data}) == 107)
    return _sha(
        compact((stress.attempts(), versions(), [(d, list(plans(d).items())) for d in DOMAINS], data))
    )
