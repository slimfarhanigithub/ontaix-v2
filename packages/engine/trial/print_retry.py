"""Pair both registered suggestions for each eligible rejected draft."""

from __future__ import annotations

import json
import re

from ontaix_engine.validation import validate_drafted_sql
from trial import print_holdout as study
from trial.event_correction import _no_plan
from trial.meter_requests import templates
from trial.meter_score import check_call
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

EVENTS = "6bfcf12bf799d5b6630f69da8bbead5026ac20258f48afdff71c1978dfebc5b2"
FEEDBACK = "Your previous SQL tried an unapproved self-join. Try again without a self-join."
HINT = (
    "For one event use ROW_NUMBER() partitioned by entity with every requested ordering key. "
    "Apply restrictions before or after selection as asked. "
    "For all ties use a partition-wide MIN or MAX date. "
    "For totals over qualifying entities compute a partition-wide condition and retain every requested "
    "line of those entities."
)


def eligible(job: dict, reply: dict) -> bool:
    if not job["id"].startswith("A"):
        return False
    sql = reply.get("proposal", reply).get("sql")
    if not sql:
        return False
    check = validate_drafted_sql(sql.strip().rstrip(";"), study.RELEASE)
    if check.ok or not any(
        re.fullmatch(r"join (memory\.ops\.print_lines)\.\w+ = \1\.\w+ is not an approved relationship", e)
        for e in check.errors
    ):
        return False
    _check(study.proposal(job, reply, _no_plan) == {"failed": "rejected"})
    return True


def schedule() -> list[dict]:
    protocol = study.verified("protocol.md", study.PLAN)
    _check(all("> " + s + "\n" in protocol for s in (FEEDBACK, HINT)))
    events = [json.loads(line) for line in study.verified("events.jsonl", EVENTS).splitlines()]
    jobs = []
    for i, (job, start, end) in enumerate(zip(study.schedule(), events[::2], events[1::2], strict=True)):
        check_call(start, end, job, i, study.native_body)
        if eligible(job, end["reply"]):
            first_sha = _sha(compact(end["reply"]))
            pair = ("plain", "guided") if len(jobs) % 4 == 0 else ("guided", "plain")
            for policy in pair:
                question = job["question"] + " " + FEEDBACK
                if policy == "guided":
                    question += " " + HINT
                jobs.append(dict(job, origin=i, first_sha=first_sha, policy=policy, question=question))
    _check(len(jobs) <= 192)
    return jobs


def render() -> list[dict]:
    bodies = templates(
        schedule(),
        "SELECT count(*) FROM memory.ops.print_lines",
        study.native_body,
        study.peer_job,
        study.validate,
    )
    _check(_sha(compact(bodies)) == "8334b07c4675e464d44c3cda4e6a8ee48f153476f324c2b780f3e9b1f0a191fb")
    return bodies
