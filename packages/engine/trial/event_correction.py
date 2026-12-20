"""Second attempts on archived native rejections. Never import reference answers here."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.validation import validate_drafted_sql
from trial import locker_trial, meter_order, service_catalogs, station_order
from trial.meter_order import COMMON
from trial.meter_reader import Gate, Plan
from trial.meter_requests import parsed as parse_native
from trial.postgres_load import _check, _sha
from trial.station_order import HINT, wrap
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/visit-corrections"
PLAN = "6430c1bc4e698893463be073bb9e578f723432da0577d90c9ba698dac62c79fd"
DOMAINS = {
    "meters": meter_order,
    "stops": station_order,
    "lockers": locker_trial,
    "service": service_catalogs,
}
PINS = {
    "meters": "371d11a0b116240a3b8b7ba77e63b50e6eca8a09c8cd8ca98760e52c1dbcc128",
    "stops": "9c202b967282070f6e04c4fe1312a9d144dd4a94daef96284f61ae857f4cc6d3",
    "lockers": "4fd726164d34b0ebe2657d130e2e5db398737d97fea13bf6fed0f29ecf5c241f",
    "service": "760074d9c52188a3e86b0657b734d903d8fb9a1177524087e5cf1f76d1d115c7",
}


def verified(file: str, pin: str) -> str:
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    return text


def release(job: dict) -> Catalog:
    domain = job["domain"]
    if domain == "lockers":
        return locker_trial.release(job)
    return {
        "meters": meter_order.RELEASE,
        "stops": station_order.RELEASE,
        "service": service_catalogs.RELEASE,
    }[domain]


def originals(domain: str) -> list[dict]:
    module = DOMAINS[domain]
    return [json.loads(line) for line in module.verified("events.jsonl", PINS[domain]).splitlines()]


def schedule() -> list[dict]:
    verified("protocol.md", PLAN)
    jobs = []
    for domain, module in DOMAINS.items():
        events = originals(domain)
        for i, (job, start, end) in enumerate(zip(module.schedule(), events[::2], events[1::2], strict=True)):
            if job["arm"] != "native":
                continue
            _check(
                start["index"] == end["index"] == i and start["action"] == "start" and end["action"] == "end"
            )
            _check(all(start[k] == v for k, v in job.items() if k != "question"))
            first = end["reply"].get("proposal", {})
            if not first.get("sql"):
                continue
            row = dict(
                job,
                domain=domain,
                origin=i,
                first=first,
                first_sha=_sha(compact(first)),
                prompt=start["prompt_sha256"],
            )
            check = validate_drafted_sql(first["sql"].strip().rstrip(";"), release(row))
            if check.ok:
                continue
            _check(
                job["id"].startswith("A")
                and any(
                    re.fullmatch(r"join (\w+\.\w+\.\w+)\.\w+ = \1\.\w+ is not an approved relationship", e)
                    for e in check.errors
                )
            )
            pair = ("native", "ranked") if len(jobs) % 4 == 0 else ("ranked", "native")
            jobs.extend(dict(row, arm=arm) for arm in pair)
    _check(len(jobs) == 112)
    return jobs


class Recovery:
    """Let native generate both messages. Change the second system instruction only."""

    def __init__(self, job: dict, reply: dict | None):
        self.job, self.reply = job, reply
        self.calls = 0
        self.body: dict | None = None

    def complete_json(self, system: str, user: str) -> dict:
        self.calls += 1
        if self.calls == 2:
            system = wrap(system, self.job)
        body = dict(
            messages=[dict(role="system", content=system), dict(role="user", content=user)],
            response_format={"type": "json_object"},
        )
        if self.calls == 1:
            _check(_sha(compact(body)) == self.job["prompt"])
            _check(_sha(compact(self.job["first"])) == self.job["first_sha"])
            return self.job["first"]
        _check(self.calls == 2)
        self.body = body
        if self.reply is None or "failed" in self.reply:
            raise ChatModelError("No second proposal.")
        return self.reply["proposal"]


def attempt(job: dict, reply: dict | None, plan: Plan) -> tuple[dict, dict]:
    return paired_attempt(job, reply, plan, release(job), DOMAINS[job["domain"]].allowed)


def paired_attempt(
    job: dict, reply: dict | None, plan: Plan, catalog: Catalog, allowed: Callable[[str], bool]
) -> tuple[dict, dict]:
    model = Recovery(job, reply)

    class Check(Gate):
        def tables(self, refs):
            _check(refs == tuple(t.ref for t in catalog.tables))
            return list(catalog.tables)

        def plan(self, sql):
            _check(model.calls == 2)
            return super().plan(sql)

    gate = Check(False, plan, allowed)
    result = create_engine(model, gate, max_attempts=2, single_aggregate=True).draft_query(
        job["question"] + " " + COMMON, catalog
    )
    if gate.error is not None:
        raise gate.error
    if model.body is None or model.calls != 2 or result.attempts != 2:
        raise ValueError("A correction must follow rejection before planning.")
    if isinstance(result, DraftedQuery):
        _check(result.sql == gate.submitted and not result.executed_by_engine and not gate.failure)
        return model.body, dict(sql=result.sql)
    if result.failed:
        failed = "unusable" if reply is None or "failed" in reply else gate.failure or "rejected"
        return model.body, dict(failed=failed)
    return model.body, dict(gap=list(result.missing))


def _no_plan(sql: str) -> str:
    raise ValueError("No plans during capture.")


def native_body(job: dict) -> dict:
    return attempt(job, None, _no_plan)[0]


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    return attempt(job, reply, plan)[1]


def parsed(raw: str | None, job: dict) -> dict:
    return parse_native(raw, release(job))


def render() -> list[dict]:
    bodies = [native_body(job) for job in schedule()]
    for a, b in zip(bodies[::2], bodies[1::2], strict=True):
        _check(a["messages"][1] == b["messages"][1])
        systems = sorted((r["messages"][0]["content"] for r in (a, b)), key=len)
        _check(systems[1] == systems[0] + "\n\n" + HINT)
    _check(_sha(compact(bodies)) == "502af29708dff962fe0cc1b73f36ffa8907dbfdb8161894659e2cbb823ee80c0")
    return bodies
