"""One replay of every preserved integer draft over 71 additional populations."""

from __future__ import annotations

from functools import lru_cache

from ontaix_engine.analytics.exact_spreads import draft_spread_report
from ontaix_engine.models.draft import DraftedQuery
from trial import mean_inputs, spread_boundaries, week_inputs, wide_spread_inputs
from trial.bicycle_truth import answers as bicycle
from trial.concise_requests import own
from trial.integer_budget import audit
from trial.integer_policy import prepare, screen
from trial.integer_reference import answers
from trial.integer_requests import DOMAINS, PAIRED, binding, release
from trial.integer_score import CALLS, gap, manifest, records, unavailable
from trial.integer_truth import GAPS, sqlite_answers
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.rank_preflight import Guard
from trial.suggestion_catalog import compact
from trial.transfer_study import Attempt, Run
from trial.typed_reference import is_flag

COMMON = (*week_inputs.EXTRA, *mean_inputs.EXTRA)
WIDE = (*wide_spread_inputs.EXTRA, *spread_boundaries.EXTRA)


def populations():
    for d in DOMAINS:
        sources = [week_inputs, mean_inputs]
        if d == 40:
            sources.extend((wide_spread_inputs, spread_boundaries))
        for module in sources:
            for seed in module.EXTRA:
                yield d, seed, module.fixture


@lru_cache
def targets(d: int, seed: int) -> tuple:
    fixture = next((f for domain, s, f in populations() if (domain, s) == (d, seed)), None)
    if fixture is None:
        raise ValueError("Unregistered population")
    src, _ = fixture(d, seed)
    data = src[-1]
    approved = release(d)
    _check(len({r[0] for r in data}) == len(data))
    _check(all(r[7] in approved.permitted_areas and r[8] is is_flag(r[6], approved.definition) for r in data))
    primary = tuple(answers(d, src[0] if d in PAIRED else [], data))
    other = bicycle(data) if d == 40 else tuple(sqlite_answers(d, src))
    _check(len(primary) == 9 and primary == other and all(type(v) is int for v in primary + other))
    return (*primary, GAPS[d, 9][0], GAPS[d, 10][0])


def candidate(job: dict, sql: str) -> str | None:
    # Feed only the previously screened final SQL to the new compiler.
    # This cannot recover an unavailable reply or test model selection.
    d = job["domain"]
    context = Guard(d)
    proposal = dict(answerable=True, sql=sql, missing=[])
    model = Replay(own(dict(job, arm="native"), weekly=True), proposal)
    result = draft_spread_report(job["question"], binding(d), model, context)
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(context.plans == [result.sql] and not result.executed_by_engine)
        return result.sql if screen(result.sql, d) is None else None
    _check(not context.plans and result.failed)
    return None


@lru_cache
def attempts() -> tuple[Attempt, ...]:
    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=False)
    result = []
    for job, event in jobs:
        d, pos = map(int, job["id"].split("-"))
        missing = unavailable(job)
        before = prepare(job, event, missing, lambda _: None)
        original = before.get("sql")
        after = None
        if missing:
            _check(original is None)
            status = gap(job, event, before)
        elif original is None:
            status = before.get("failed", "false_refusal")
        else:
            _check(screen(original, d) is None and event["attempted"])
            status = "sql"
            after = candidate(job, original)
        result.append(Attempt(d, pos, job["arm"], job["repeat"], status, original, after))
    _check(len(result) == len({item.key for item in result}) == 108)
    return tuple(result)


@lru_cache
def plans(d: int) -> dict[str, tuple[str, int]]:
    _check(d in DOMAINS)
    result = {}
    for item in attempts():
        if item.domain == d and item.proposed:
            for before, sql in ((True, item.proposed), (False, item.revised)):
                if sql and (before or sql != item.proposed):
                    key = Run(item, before, sql).key
                    _check(key not in result)
                    result[key] = (sql, item.position)
    return result


def fingerprint() -> str:
    targets_and_inputs = [(d, s, f(d, s), targets(d, s)) for d, s, f in populations()]
    _check(len(targets_and_inputs) == len({(d, s) for d, s, *_ in targets_and_inputs}) == 71)
    return _sha(compact((attempts(), [(d, list(plans(d).items())) for d in DOMAINS], targets_and_inputs)))
