"""Evaluate preserved numerical proposals on additional synthetic populations."""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from ontaix_engine.analytics.rate_draft import compile_rates
from trial.candidate_inputs import fixture as fresh
from trial.integer_budget import audit
from trial.integer_policy import screen
from trial.integer_reference import answers
from trial.integer_requests import DOMAINS, PAIRED, binding
from trial.integer_score import CALLS, manifest, records
from trial.integer_truth import sqlite_answers
from trial.postgres_load import _check, _sha
from trial.rank_inputs import fixture as ranking
from trial.rank_study import references
from trial.suggestion_catalog import compact

BANKS = {"fresh": fresh, "ranking": ranking}


class Entry(NamedTuple):
    domain: int
    position: int
    arm: str
    repeat: bool
    before: bool
    sql: str

    @property
    def key(self) -> str:
        suffix = "-repeat" if self.repeat else "-first"
        return f"{self.domain}-{self.position:02}-{self.arm}" + suffix + ("-prior" if self.before else "")


@lru_cache
def entries() -> tuple[Entry, ...]:
    """The offline transport test separately verifies equality to these compiled drafts."""
    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=False)
    result = []
    for job, event in jobs:
        if "final_sql" not in event:
            continue
        d, index = map(int, job["id"].split("-"))
        _check(d == job["domain"] and 0 <= index < 9 and not job["skip"])
        original = event["final_sql"]
        final = compile_rates(original, binding(d))
        _check(screen(original, d) is None and screen(final, d) is None)
        control = Entry(d, index, job["arm"], job["repeat"], False, final)
        result.append(control)
        if original != final:
            result.append(control._replace(sql=original, before=True))
    _check(len(result) == len({item.key for item in result}) == 98)
    return tuple(result)


@lru_cache
def targets(bank: str, d: int, seed: int) -> tuple[int, ...]:
    _check(bank in BANKS and d in DOMAINS and 0 <= seed < 6)
    data, _ = BANKS[bank](d, seed)
    ref = answers(d, data[0] if d in PAIRED else [], data[-1])
    other = sqlite_answers(d, data)
    if bank == "ranking":
        # The prior SQLite cross products overflow on two boundary inputs.
        # Use the exact independent references for the ranking operation.
        exact, differences = references(bank, d, seed)
        _check(set(differences) <= {f"{d}-03"})
        other = list(other)
        other[3] = exact[f"{d}-03"]
    _check(len(ref) == 9 and tuple(ref) == tuple(other) and all(type(n) is int for n in ref))
    return tuple(ref)


def fingerprint() -> str:
    inputs = [
        (bank, d, s, fn(d, s), targets(bank, d, s))
        for bank, fn in BANKS.items()
        for d in DOMAINS
        for s in range(6)
    ]
    return _sha(compact((entries(), inputs)))
