"""Verify the exact order, revision eligibility and call accounting of the shape study."""

from __future__ import annotations

import re

from trial.ledger_score import audit_spend
from trial.postgres_load import _check, _sha
from trial.shape_policy import screen
from trial.shape_requests import FIRST, VARIANTS, freeze, hints, own, render, schedule, variants
from trial.suggestion_catalog import compact
from trial.typed_audit import check_calls


def checked(job: dict, end: dict) -> None:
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


def verify(calls: list[dict], jobs: list[dict], *, peers: bool) -> list[dict]:
    freeze()
    bodies = render(jobs) if peers else []
    if peers:
        _check(_sha(compact(bodies[:320])) == FIRST)
    ends = check_calls(calls, jobs, bodies, local=own)
    for job, end in zip(jobs, ends, strict=True):
        checked(job, end)
    if not peers:
        for record in calls:
            if record["action"] == "start" and record["arm"] == "composed":
                _check(record["prompt_sha256"] == _sha(compact(own(jobs[record["index"]]))))
    return ends


def revisions(jobs: list[dict], ends: list[dict]) -> list[dict]:
    extra = []
    for i, (job, end) in enumerate(zip(jobs, ends, strict=True)):
        _check(end["index"] == i and "parent" not in job)
        if end["hint"] is not None:
            _check(end["hint"] in hints(job))
            extra.append(dict(job, parent=i, hint=end["hint"]))
    return extra


def verify_templates(jobs: list[dict]) -> list[dict]:
    freeze()
    bodies = render(jobs)
    _check(320 <= len(jobs) == len(bodies) <= 640 and _sha(compact(bodies[:320])) == FIRST)
    possible = variants(jobs[:320])
    drafts = render(possible)
    _check(_sha(compact(drafts)) == VARIANTS)
    eligible = {(j["id"], j["arm"], j["hint"]): body for j, body in zip(possible, drafts, strict=True)}
    for j, b in zip(jobs[320:], bodies[320:], strict=True):
        _check(b == eligible[j["id"], j["arm"], j["hint"]])
    return bodies


def rounds(calls: list[dict], *, peers: bool) -> tuple[list, list, dict]:
    jobs = schedule()
    initial = verify(calls[:640], jobs, peers=False)
    extra = revisions(jobs, initial)
    all_jobs = jobs + extra
    ends = verify(calls, all_jobs, peers=peers)
    if peers:
        verify_templates(all_jobs)
    paid, peak = audit_spend(calls, size=len(all_jobs))
    _check(peak <= 2.0 and 7.206394302514 + peak <= 12)
    first = list(zip(jobs, initial, strict=True))
    final = first.copy()
    for j, e in zip(extra, ends[320:], strict=True):
        final[j["parent"]] = j, e
    return first, final, dict(requests=len(all_jobs), eur=paid, peak=peak)
