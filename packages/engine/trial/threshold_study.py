"""Replay selected historical weighted rates under the same guards on new data."""

from __future__ import annotations

from functools import lru_cache

from trial.integer_budget import audit
from trial.integer_policy import prepare, screen
from trial.integer_reference import answers
from trial.integer_requests import PAIRED
from trial.integer_score import CALLS, manifest, records
from trial.integer_truth import sqlite_answers
from trial.postgres_load import _check
from trial.thresholds import fixture

SELECTED = {38: (1,), 39: (1, 6), 40: (5,)}


@lru_cache
def expected(d: int, seed: int, *, previous=False) -> tuple[int, ...]:
    from trial.integer_truth import fixture as old_fixture

    inputs, _ = (old_fixture if previous else fixture)(d, seed)
    ref = answers(d, inputs[0] if d in PAIRED else [], inputs[-1])
    _check(len(ref) == 9 and ref == sqlite_answers(d, inputs) and all(type(n) is int for n in ref))
    return tuple(ref)


def proposals(*, peers=False):
    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=peers)
    items = []
    for job, end in jobs:
        d = job["domain"]
        question = int(job["id"][-2:])
        if question not in SELECTED[d] or job["repeat"]:
            continue
        draft = prepare(job, end, False, lambda _: None)
        sql = draft["sql"]
        _check(sql == end["final_sql"] and screen(sql, d) is None)
        items.append((d, question, job["arm"], sql))
    _check(len(items) == len(set(t[:3] for t in items)) == 12)
    return items
