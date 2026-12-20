"""Two-pass proposal accounting. Screen only the response and its authorized release."""

from __future__ import annotations

import re

from ontaix_engine.provider_json import decode_response
from trial import composed_reader, typed_reader
from trial.guided_policy import screen, sql_job
from trial.guided_requests import FIRST, freeze, own, render, revisions, schedule
from trial.ledger_diagnostics import CODES, category
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_audit import check_calls
from trial.typed_requests import release

ORIGINAL = "b28cf214fea7b84f1d5ebea51659aa72c4b5247ebdbe6bd63ea256c80464ce93"
CALLS = "868cefa2c63f13c04e6b85e05734e610d128a85494b93b765df07bbd67bd6a4c"
FIRST_PASS = "b6301e8876738c6eb8db2d2fe049434c53c39189d57175debb280197d35ed20f"


def capture(job: dict, reply: dict, raw: str | None) -> dict:
    saved, hint = screen(job, reply, raw)
    code = category(raw, job["arm"], reply, release(job["domain"]))
    attempted = "calculation" in reply or bool(reply.get("proposal", reply).get("sql"))
    if job["arm"] in ("composed", "native") and "failed" in reply and raw:
        try:
            obj = decode_response(raw)
            attempted = isinstance(obj, dict) and (
                (job["arm"] == "composed" and "result" in obj)
                or (isinstance(obj.get("sql"), str) and bool(obj["sql"].strip()))
            )
        except ValueError:
            pass
    record = dict(reply=saved, hint=None if "parent" in job else hint, category=code, attempted=attempted)
    if raw is not None and ("failed" in saved or "rejected" in saved):
        record["rejected_sha256"] = _sha(raw)
    return record


def prepare(job: dict, reply: dict, unavailable: bool, plan: typed_reader.Plan) -> dict:
    if "rejected" in reply:
        return {"failed": "blocked"}
    if job["arm"] == "composed":
        return composed_reader.evaluate(job, reply, unavailable, plan)
    return typed_reader.evaluate(sql_job(job), reply, unavailable, plan)


def checked(job: dict, end: dict) -> None:
    reply = end["reply"]
    hint = end["hint"]
    _check(len(reply) == 1 and type(end["attempted"]) is bool)
    if "rejected_sha256" in end:
        digest = end["rejected_sha256"]
        _check("failed" in reply or "rejected" in reply)
        _check(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest) is not None)
    if "failed" in reply:
        _check(end["category"] in CODES)
    else:
        _check(end["category"] is None)
        proposed = (
            "calculation" in reply or "rejected" in reply or bool(reply.get("proposal", reply).get("sql"))
        )
        _check(end["attempted"] == proposed)
    if "parent" in job:
        _check(hint is None)
    if job["arm"] == "composed":
        _check("rejected" not in reply)
        if hint is not None:
            _check("failed" in reply and hint == end["category"])
    else:
        if "rejected" in reply:
            _check(
                reply["rejected"] in ("scope_or_binding", "result")
                or (reply["rejected"] == "contradiction" and job["arm"] == "native")
            )
            expected = "result" if reply["rejected"] == "result" and "parent" not in job else None
            _check(hint == expected)
        else:
            _check(hint is None and screen(job, reply, None) == (reply, None))


def verify(calls: list[dict], jobs: list[dict], *, peers: bool) -> list[dict]:
    freeze()
    bodies = render(jobs) if peers else []
    if peers:
        _check(_sha(compact(bodies[:304])) == FIRST)
    ends = check_calls(calls, [sql_job(j) if j["arm"] == "native" else j for j in jobs], bodies)
    if not peers:
        for start in calls:
            if start["action"] == "start" and start["arm"] == "composed":
                _check(start["prompt_sha256"] == _sha(compact(own(jobs[start["index"]]))))
    missing = False
    for job, end in zip(jobs, ends, strict=True):
        checked(job, end)
        rejected = "rejected" in end["reply"] or "failed" in end["reply"]
        if rejected and end["category"] != "no_content" and "rejected_sha256" not in end:
            missing = True
    if missing:
        # Only the frozen A and B observations (including B before revisions)
        # predate per-rejection digests. Never extend this exception to a new run.
        digest = _sha("".join(compact(event) + "\n" for event in calls))
        _check(digest in (ORIGINAL, FIRST_PASS, CALLS))
    return ends


def assemble_rounds(calls: list[dict], *, peers: bool = True) -> tuple[list[dict], list[dict]]:
    jobs = schedule()
    first = verify(calls[: 2 * len(jobs)], jobs, peers=False)
    extra = revisions(jobs, first)
    _check(0 <= len(extra) <= len(jobs))
    jobs = jobs + extra
    return jobs, verify(calls, jobs, peers=peers)


def effective(jobs: list[dict], ends: list[dict]) -> list[tuple[dict, dict]]:
    result = list(zip(jobs[:304], ends[:304], strict=True))
    for job, end in zip(jobs[304:], ends[304:], strict=True):
        i = job["parent"]
        initial, old = result[i]
        _check(initial["arm"] == job["arm"] and initial["id"] == job["id"])
        _check(old["hint"] == job["hint"] and ("failed" in old["reply"] or "rejected" in old["reply"]))
        result[i] = job, end
    return result
