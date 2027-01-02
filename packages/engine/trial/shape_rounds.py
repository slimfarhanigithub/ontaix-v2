"""Verify the exact order, revision eligibility and call accounting of the shape study."""

from __future__ import annotations

import re

from trial import shape_requests as study
from trial.ledger_score import audit_spend
from trial.postgres_load import _check, _sha
from trial.shape_policy import screen
from trial.suggestion_catalog import compact
from trial.typed_audit import check_calls


def checked(job: dict, end: dict, *, hints=study.hints, screen=screen) -> None:
    reply = end["reply"]
    hint = end["hint"]
    _check(len(reply) == 1 and type(end["attempted"]) is bool and type(end["no_content"]) is bool)
    if "parent" in job:
        _check(hint is None)
    if "failed" in reply or "rejected" in reply:
        if end["no_content"]:
            _check("failed" in reply and hint is None and not end["attempted"])
        else:
            _check(re.fullmatch("[0-9a-f]{64}", end["rejected_sha256"]) is not None)
        if "rejected" in reply:
            code = reply["rejected"]
            _check(job["arm"] != "composed" and end["attempted"])
            _check(
                code in ("scope_or_binding", "result") or (code == "contradiction" and job["arm"] == "native")
            )
            _check(hint == ("result" if code == "result" and "parent" not in job else None))
        elif hint is not None:
            _check(job["arm"] == "composed" and hint in hints(job))
    else:
        _check("rejected_sha256" not in end and hint is None and not end["no_content"])
        sql = reply.get("proposal", reply).get("sql")
        _check(end["attempted"] == ("calculation" in reply or bool(sql)))
        if "sql" in reply or reply.get("proposal", {}).get("answerable") is True:
            _check(isinstance(sql, str) and bool(sql.strip()))
        if sql:
            _check(screen(sql, job["domain"]) is None)
            if job["arm"] == "native":
                _check(reply["proposal"]["answerable"] is True)


def verify(calls: list[dict], jobs: list[dict], *, peers: bool, api=study, screen=screen) -> list[dict]:
    api.freeze()
    bodies = api.render(jobs) if peers else []
    if peers:
        _check(_sha(compact(bodies[: len(api.schedule())])) == api.FIRST)
    ends = check_calls(calls, jobs, bodies, local=api.own)
    for job, end in zip(jobs, ends, strict=True):
        checked(job, end, hints=api.hints, screen=screen)
    if not peers:
        for record in calls:
            if record["action"] == "start" and record["arm"] == "composed":
                _check(record["prompt_sha256"] == _sha(compact(api.own(jobs[record["index"]]))))
    return ends


def revisions(jobs: list[dict], ends: list[dict], *, hints=study.hints) -> list[dict]:
    extra = []
    for i, (job, end) in enumerate(zip(jobs, ends, strict=True)):
        _check(end["index"] == i and "parent" not in job)
        if end["hint"] is not None:
            _check(end["hint"] in hints(job))
            extra.append(dict(job, parent=i, hint=end["hint"]))
    return extra


def verify_templates(jobs: list[dict], *, api=study) -> list[dict]:
    api.freeze()
    bodies = api.render(jobs)
    initial = api.schedule()
    n = len(initial)
    _check(n <= len(jobs) == len(bodies) <= 2 * n and jobs[:n] == initial)
    _check(_sha(compact(bodies[:n])) == api.FIRST)
    possible = api.variants(initial)
    drafts = api.render(possible)
    _check(_sha(compact(drafts)) == api.VARIANTS)

    def key(j):
        return j["id"], j["arm"], j["hint"], j.get("effort")

    eligible = {key(j): body for j, body in zip(possible, drafts, strict=True)}
    _check(len(eligible) == len(possible))
    for j, b in zip(jobs[n:], bodies[n:], strict=True):
        _check(b == eligible[key(j)])
    return bodies


def rounds(
    calls: list[dict],
    *,
    peers: bool,
    api=study,
    screen=screen,
    prior: float = 7.206394302514,
    limit: float = 2.0,
) -> tuple[list, list, dict]:
    jobs = api.schedule()
    n = len(jobs)
    initial = verify(calls[: 2 * n], jobs, peers=False, api=api, screen=screen)
    extra = revisions(jobs, initial, hints=api.hints)
    all_jobs = jobs + extra
    ends = verify(calls, all_jobs, peers=peers, api=api, screen=screen)
    if peers:
        verify_templates(all_jobs, api=api)
    paid, peak = audit_spend(calls, size=len(all_jobs), limit=limit)
    _check(peak <= limit and prior + peak <= 12)
    first = list(zip(jobs, initial, strict=True))
    final = first.copy()
    for j, e in zip(extra, ends[n:], strict=True):
        final[j["parent"]] = j, e
    return first, final, dict(requests=len(all_jobs), eur=paid, peak=peak)
