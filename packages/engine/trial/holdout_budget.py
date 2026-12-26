"""Audit one fixed-effort opportunity per job and an independent stability pass."""

from __future__ import annotations

import re
from collections.abc import Iterator

from trial import holdout_requests as study
from trial.effort_rounds import check_efforts
from trial.holdout_policy import prechecked, screen
from trial.ledger_score import audit_spend
from trial.postgres_load import _check
from trial.typed_audit import check_calls

PRIOR = 8.809017642701
LIMIT = 1.55


def batches(jobs: list[dict]) -> Iterator[list[int]]:
    cut = sum(not j["repeat"] for j in jobs)
    _check(all(j["repeat"] == (i >= cut) for i, j in enumerate(jobs)))
    pivot = min(200, cut)
    for a, b, width in [(0, pivot, 8), (pivot, cut, 4), (cut, len(jobs), 2)]:
        for first in range(a, b, width):
            yield list(range(first, min(first + width, b)))


def checked(job: dict, end: dict) -> None:
    reply = end["reply"]
    _check(len(reply) == 1 and type(end["attempted"]) is bool and type(end["no_content"]) is bool)
    if "failed" in reply or "rejected" in reply:
        if end["no_content"]:
            _check("failed" in reply and not end["attempted"] and "rejected_sha256" not in end)
        else:
            _check(re.fullmatch("[0-9a-f]{64}", end["rejected_sha256"]) is not None)
        if "rejected" in reply:
            _check(
                end["attempted"]
                and reply["rejected"] in ("scope_or_binding", "result", "contradiction", "closed_value")
            )
        return
    _check("rejected_sha256" not in end and not end["no_content"])
    sql = reply.get("proposal", reply).get("sql")
    _check(end["attempted"] == bool(sql))
    if sql:
        _check(isinstance(sql, str) and bool(sql.strip()) and screen(sql, job["domain"]) is None)
        if job["arm"] == "native":
            _check(reply["proposal"]["answerable"] is True)
    elif "proposal" in reply:
        _check(reply["proposal"].get("answerable") is False)
    else:
        _check("gap" in reply)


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
        checked(j, end)
    paid, peak = audit_spend(calls, size=len(jobs), limit=LIMIT)
    _check(PRIOR + peak <= 12)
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
