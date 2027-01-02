"""Audit one fixed-effort opportunity per job and an independent stability pass."""

from __future__ import annotations

import re
from collections.abc import Iterator

from trial import integer_requests as study
from trial.effort_rounds import check_efforts
from trial.holdout_policy import prechecked
from trial.integer_policy import checked
from trial.ledger_score import audit_spend
from trial.postgres_load import _check
from trial.typed_audit import check_calls

PRIOR = 10.300925710897
LIMIT = 0.84


def batches(jobs: list[dict]) -> Iterator[list[int]]:
    cut = sum(not j["repeat"] for j in jobs)
    _check(all(j["repeat"] == (i >= cut) for i, j in enumerate(jobs)))
    _check((cut, len(jobs)) == (93, 102))
    for a, b, width in [(0, 84, 4), (84, 92, 2), (92, cut, 1), (cut, 99, 2), (99, len(jobs), 1)]:
        for first in range(a, b, width):
            yield list(range(first, min(first + width, b)))


def audit(calls: list[dict], *, peers: bool) -> tuple[list, dict]:
    study.freeze()
    jobs = study.schedule()
    bodies = study.verify_templates(jobs) if peers else []
    ends = check_calls(calls, jobs, bodies, local=study.own)
    check_efforts(calls, jobs)
    ledger = iter(calls)
    for indices in batches(jobs):
        for action in ("start", "end"):
            group = [next(ledger) for _ in indices]
            _check(sorted(r["index"] for r in group) == indices)
            _check(all(r["action"] == action and r["repeat"] == jobs[r["index"]]["repeat"] for r in group))
    _check(next(ledger, None) is None)
    for j, end in zip(jobs, ends, strict=True):
        _check(re.fullmatch(r"[a-f0-9]{64}", end["response_sha256"]) is not None)
        checked(j, end)
    paid, peak = audit_spend(calls, size=len(jobs), limit=LIMIT)
    _check(PRIOR + peak <= 12 - 0.85)
    complete = []
    index = 0
    for j in study.opportunities():
        if j["skip"]:
            end = prechecked(j)
        else:
            _check(j == jobs[index])
            end = ends[index]
            index += 1
        complete.append((j, end))
    _check(index == len(jobs))
    return complete, dict(
        requests=index, prechecked=len(complete) - index, eur=paid, peak=peak, series_eur=PRIOR + paid
    )
