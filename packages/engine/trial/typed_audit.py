"""Audit typed event trials without provider access or execution of saved drafts."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator

from ontaix_engine.analytics import Selection
from trial.meter_score import DISTRIBUTED, VALIDATE, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.suggestion_catalog import compact
from trial.typed_data import inputs, metadata, statements
from trial.typed_reader import evaluate
from trial.typed_requests import SEEDS, native_body, render, schedule, verified
from trial.typed_truth import equivalent, label, reference

CALLS = "2ff10397a7943e6b830dd41f9d591df4d215fa96df9cb905ef66f0fa7b0e0590"
SETUP = "01040dcfd668059bf1cd86fef7e04a0c2f093f6556e808bcb9387b1375122e2c"
READS = "79a24570e9bb25144a15e219e36bb9fdacc5598cad77aed12903fbd30df687ae"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def calls(templates: bool = False) -> list[dict]:
    events = list(records("calls.jsonl", CALLS))
    jobs = schedule()
    return check_calls(events, jobs, render() if templates else [])


def check_calls(events: list[dict], jobs: list[dict], bodies: list[dict], *, local=native_body) -> list[dict]:
    _check(not bodies or len(bodies) == len(jobs))
    _check(len(events) == len(jobs) * 2)
    starts = sorted([r for r in events if r["action"] == "start"], key=lambda r: r["index"])
    ends = sorted([r for r in events if r["action"] == "end"], key=lambda r: r["index"])
    for i, (job, start, end) in enumerate(zip(jobs, starts, ends, strict=True)):
        _check(
            start["index"] == end["index"] == i and start["id"] == job["id"] and start["arm"] == job["arm"]
        )
        _check(end["status"] == 200 and end["model"] == "gpt-6-sol-2026-09-22" and not end.get("uncertain"))
        _check(all(type(end[k]) is int for k in ("input", "output", "ns", "cached")))
        _check(0 < end["output"] <= 1200 and 0 <= end["cached"] <= end["input"] <= 5000 and end["ns"] > 0)
        if bodies or job["arm"] in {"typed", "native"}:
            body = bodies[i] if bodies else local(job)
            _check(start["prompt_sha256"] == _sha(compact(body)))
    return ends


def fixture(record: dict, d: int, seed: int, seen: set[str], initial: bool) -> None:
    _check(record["domain"] == d and record["seed"] == seed)
    _check(record["source"] == _sha(_strict(sorted(inputs(d, seed)))))
    stream = iter(record["audit"])
    body, ctas, select, view, fetch = statements(d, seed)
    if initial:
        _statement(stream, seen, body, ctas)
    _statement(stream, seen, select, view)
    for sql in (metadata(d), fetch):
        _statement(stream, seen, sql, catalogs=("memory",))
    _check(next(stream, None) is None)


def source_setup(seen: set[str]) -> None:
    stream = records("setup.jsonl", SETUP)
    row = next(stream)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    for d in range(20):
        for seed in SEEDS:
            fixture(next(stream), d, seed, seen, True)
    _check(next(stream, None) is None and len(seen) == 721)


def verify_read(rec: dict, job: dict, reply: dict, unavailable: bool, seen: set[str]) -> dict:
    stream = iter(rec["audit"])

    def plan(sql):
        for prefix in (VALIDATE, DISTRIBUTED):
            event = next(stream)
            verify_event(event, seen, prefix + sql, error=event["error"])
            if event["error"]:
                return "planner"
        return None

    outcome = evaluate(job, reply, unavailable, plan)
    _check(_sha(compact(outcome)) == rec["draft"])
    if "sql" in outcome:
        _check(not unavailable)
        event = next(stream)
        _check(event["inputs"] and set(event["inputs"]) == {"memory"})
        verify_event(event, seen, outcome["sql"], catalogs=tuple(event["inputs"]))
    else:
        _check(rec["rows"] is None)
    if unavailable:
        _check(not rec["audit"])
    _check(next(stream, None) is None)
    return outcome


def gap_result(reply: dict, draft: dict, term: str) -> str:
    if "selection" in reply or reply.get("proposal", reply).get("sql"):
        return "false_acceptance"
    if "gap" not in draft:
        return "unusable"
    names = " ".join(draft["gap"])
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", names).replace("_", " ")
    if term == "child":
        plural = "children"
    elif term.endswith(("sh", "ch", "s", "x", "z")):
        plural = term + "es"
    elif re.search("[^aeiou]y$", term):
        plural = term[:-1] + "ies"
    else:
        plural = term + "s"
    found = any(re.search(rf"\b{re.escape(noun)}\b", words, re.I) for noun in (term, plural))
    return "correct_gap" if found else "wrong_gap"


def grade(job: dict, end: dict, drafts: list[dict], reads: list[dict], expected: list[int]) -> dict:
    truth = label(job)
    missing = isinstance(truth, str)
    _check(all(d == drafts[0] for d in drafts))
    rows = [r["rows"] for r in reads]
    reply = end["reply"]
    strict = None
    if missing:
        result = gap_result(reply, drafts[0], truth)
        family = "unavailable"
    else:
        result = verdict(job["id"], drafts[0], rows, expected)
        family = truth[0]
        if job["arm"] in {"typed", "guided"}:
            strict = "selection" in reply and equivalent(
                job["domain"], truth, Selection.model_validate(reply["selection"])
            )
    times = [r["audit"][-1]["ns"] / 1e6 for r in reads if "sql" in drafts[0]]
    return dict(
        job, metrics=end, verdict=result, supported=not missing, read_ms=times, strict=strict, family=family
    )


def audit_domain(
    d: int, stream: Iterator[dict], seen: set[str], ends: list[dict], jobs: list[dict]
) -> list[dict]:
    size = 120 if d < 20 else 80
    offset = (d if d < 20 else d - 20) * size
    groups: list[list[dict]] = [[] for _ in range(size)]
    drafts: list[list[dict]] = [[] for _ in range(size)]
    expected = []
    for seed in SEEDS:
        fixture(next(stream), d, seed, seen, False)
        expected.append(reference(d, seed))
        for j in range(size):
            item = next(stream)
            i = offset + j
            _check(item["seed"] == seed and item["index"] == i and jobs[i]["domain"] == d)
            missing = isinstance(label(jobs[i]), str)
            drafts[j].append(verify_read(item, jobs[i], ends[i]["reply"], missing, seen))
            groups[j].append(item)
    scores = []
    for j in range(size):
        i = offset + j
        pos = int(jobs[i]["id"].split("-")[1])
        values = [a[pos] for a in expected if pos in a]
        scores.append(grade(jobs[i], ends[i], drafts[j], groups[j], values))
    return scores


def replay(templates: bool = False) -> tuple[list[dict], int]:
    seen: set[str] = set()
    source_setup(seen)
    ends = calls(templates)
    jobs = schedule()
    stream = records("reads.jsonl", READS)
    scores = []
    for d in range(20):
        scores.extend(audit_domain(d, stream, seen, ends, jobs))
    _check(next(stream, None) is None)
    return scores, len(seen)
