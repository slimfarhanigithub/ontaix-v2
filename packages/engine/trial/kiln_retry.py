"""Use the same rejection and first attempt for each pair of corrections."""

from __future__ import annotations

import json
import re

from ontaix_engine.validation import validate_drafted_sql
from trial import kiln_holdout as kiln
from trial.event_correction import _no_plan, paired_attempt
from trial.meter_reader import Plan
from trial.meter_score import check_call
from trial.postgres_load import _check, _sha
from trial.station_order import HINT
from trial.suggestion_catalog import compact

EVENTS = "21824c84fcef0b4046b0828a3d5d32c986ec0107cb11e3ac26683f3ca01b91e9"


def schedule() -> list[dict]:
    events = [json.loads(line) for line in kiln.verified("events.jsonl", EVENTS).splitlines()]
    jobs = []
    for i, (job, start, end) in enumerate(zip(kiln.schedule(), events[::2], events[1::2], strict=True)):
        check_call(start, end, job, i, kiln.native_body)
        if job["arm"] != "native" or not job["id"].startswith("A"):
            continue
        first = end["reply"].get("proposal", {})
        if not first.get("sql"):
            continue
        check = validate_drafted_sql(first["sql"].strip().rstrip(";"), kiln.RELEASE)
        if check.ok or not any(
            re.fullmatch(r"join (memory\.ops\.firings)\.\w+ = \1\.\w+ is not an approved relationship", e)
            for e in check.errors
        ):
            continue
        _check(kiln.proposal(job, end["reply"], _no_plan) == {"failed": "rejected"})
        row = dict(
            job,
            domain="kilns",
            origin=i,
            first=first,
            first_sha=_sha(compact(first)),
            prompt=start["prompt_sha256"],
        )
        pair = ("native", "ranked") if len(jobs) % 4 == 0 else ("ranked", "native")
        jobs.extend(dict(row, arm=arm) for arm in pair)
    _check(len(jobs) <= 56)
    return jobs


def attempt(job: dict, reply: dict | None, plan: Plan) -> tuple[dict, dict]:
    return paired_attempt(job, reply, plan, kiln.RELEASE, kiln.allowed)


def native_body(job: dict) -> dict:
    return attempt(job, None, _no_plan)[0]


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    return attempt(job, reply, plan)[1]


def render() -> list[dict]:
    bodies = [native_body(job) for job in schedule()]
    for a, b in zip(bodies[::2], bodies[1::2], strict=True):
        _check(a["messages"][1] == b["messages"][1])
        systems = sorted((r["messages"][0]["content"] for r in (a, b)), key=len)
        _check(systems[1] == systems[0] + "\n\n" + HINT)
    _check(_sha(compact(bodies)) == "ead27cf651f60c985ab9082447dad2cd8596b8d7598bca71a2a77cc493183a2f")
    return bodies
