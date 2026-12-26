"""Offline audit of the two-ledger holdout. Saved model SQL is never executed."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from trial import composed_reader, composed_score, typed_reader
from trial.ledger_data import DOMAINS, EXCLUDED, SEEDS, inputs, statements
from trial.ledger_diagnostics import CODES
from trial.ledger_requests import ARMS, native, render, schedule, verified
from trial.ledger_truth import answers
from trial.meter_score import verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.typed_audit import check_calls, gap_result, verify_read
from trial.typed_data import metadata
from trial.typed_requests import release
from trial.typed_stats import metrics

SETUP = "844ad8ffef7dcc30327dd6ae8786d0725d7606b96d4297f9b55c1edd26b5475b"
CALLS = "fb36f31c70f2a2c8bf6db652ff2fdef7c3d8cebb45cdd39396bd4173212911a6"
READS = "ba5b0dd0946853ab718cb2fd5603780e78d56fb152c48577d98bf075191bf645"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def audit_spend(events: list[dict], *, size: int = 256, limit: float = 2.0) -> tuple[float, float]:
    """Bound incremental spend, including a full token reservation per outstanding request."""
    pending: set[int] = set()
    settled: set[int] = set()
    paid = peak = 0.0
    reserve = (5000 * 2.187685 + 1200 * 10.938426) / 1e6
    for event in events:
        i = event["index"]
        if event["action"] == "start":
            _check(i not in pending and i not in settled)
            pending.add(i)
            _check(len(pending) <= 8)
        else:
            _check(event["action"] == "end" and i in pending and not event.get("uncertain"))
            pending.remove(i)
            settled.add(i)
            n, cached, output = (event[k] for k in ("input", "cached", "output"))
            _check(0 <= cached <= n <= 5000 and 0 < output <= 1200)
            paid += ((n - cached) * 2.187685 + cached * 0.218769 + output * 10.938426) / 1e6
        peak = max(peak, paid + len(pending) * reserve)
        _check(peak <= limit)
    _check(not pending and settled == set(range(size)))
    return paid, peak


def fixture(row: dict, d: int, seed: int, seen: set[str], initial: bool) -> None:
    _check(row["seed"] == seed and row["domain"] == d)
    _check(row["source"] == _sha(_strict(inputs(d, seed))))
    stream = iter(row["audit"])
    tables, joined, view = statements(d, seed)
    if initial:
        for query, ctas in tables:
            _statement(stream, seen, query, ctas)
    _statement(stream, seen, joined, view)
    _statement(stream, seen, metadata(d), catalogs=("memory",))
    _statement(stream, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",) * len(tables))
    _check(next(stream, None) is None)


def prepare(job: dict, reply: dict, unavailable: bool, plan: typed_reader.Plan) -> dict:
    evaluator = composed_reader.evaluate if job["arm"] == "composed" else typed_reader.evaluate
    return evaluator(job, reply, unavailable, plan)


def grade(job: dict, end: dict, drafts: list[dict], obs: list[dict]) -> dict:
    want = answers(job)
    _check(len(obs) == len(drafts) == len(SEEDS) and all(t == drafts[0] for t in drafts))
    if "unsupported" in drafts[0]:
        result = "unsupported_operation"
    elif isinstance(want, str):
        result = (
            "false_acceptance" if "calculation" in end["reply"] else gap_result(end["reply"], drafts[0], want)
        )
    else:
        result = verdict(job["id"], drafts[0], [r["rows"] for r in obs], want)
    reads = [r["audit"][-1]["ns"] / 1e6 for r in obs if "sql" in drafts[0]]
    excluded = want == EXCLUDED[job["domain"]].lower()
    return dict(
        job,
        verdict=result,
        metrics=end,
        read_ms=reads,
        supported=isinstance(want, list),
        excluded=excluded,
        strict=None,
    )


def replay(*, peers: bool = True) -> tuple[list[dict], int]:
    seen: set[str] = set()
    jobs = schedule()
    calls = list(records("calls.jsonl", CALLS))
    ends = check_calls(calls, jobs, render() if peers else [])
    audit_spend(calls)
    for end in ends:
        if "failed" in end["reply"]:
            _check(end["category"] in CODES)
        else:
            _check(end["category"] is None)
    if not peers:
        from trial.suggestion_catalog import compact

        for start in calls:
            if start["action"] == "start" and start["arm"] == "composed":
                job = jobs[start["index"]]
                _check(start["prompt_sha256"] == _sha(compact(native(job))))
    setup = records("setup.jsonl", SETUP)
    row = next(setup)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    reads = records("reads.jsonl", READS)
    records_by_job: list[list[dict]] = [[] for _ in jobs]
    decisions: list[list[dict]] = [[] for _ in jobs]
    for d in DOMAINS:
        for seed in SEEDS:
            fixture(next(setup), d, seed, seen, True)
            fixture(next(reads), d, seed, seen, False)
            for i, job in enumerate(jobs):
                if job["domain"] != d:
                    continue
                rec = next(reads)
                _check(rec["seed"] == seed and rec["index"] == i)
                verify = composed_score.inspect if job["arm"] == "composed" else verify_read
                draft = verify(rec, job, ends[i]["reply"], isinstance(answers(job), str), seen)
                records_by_job[i].append(rec)
                decisions[i].append(draft)
    _check(next(setup, None) is None and next(reads, None) is None)
    return [grade(job, ends[i], decisions[i], records_by_job[i]) for i, job in enumerate(jobs)], len(seen)


def report(scores: list[dict], events: int) -> dict:
    paths = {}
    counts = Counter(s["id"] for s in scores if s["supported"] and len(s["read_ms"]) == len(SEEDS))
    for arm in ARMS:
        group = [s for s in scores if s["arm"] == arm]
        _check(len(group) == 64 and sum(s["supported"] for s in group) == 50)
        values = metrics([dict(s, family="unclassified") for s in group], arm)
        for key in ("strict", "strict_correct", "families"):
            values.pop(key)
        paths[arm] = values
        values["categories"] = dict(
            Counter(s["metrics"]["category"] for s in group if s["metrics"]["category"] is not None)
        )
        for label, excluded in (("locations", True), ("absent_facts", False)):
            cases = [s for s in group if not s["supported"] and s["excluded"] == excluded]
            _check(len(cases) == (2 if excluded else 12))
            values[label] = dict(Counter(s["verdict"] for s in cases))
        values["shared"] = dict(Counter(s["verdict"] for s in group if counts[s["id"]] == len(ARMS)))
        values["outcomes"] = {s["id"]: s["verdict"] for s in group}
    cost = sum(x["eur"] for x in paths.values())
    _check(0 < cost <= 2)
    return dict(events=events, estimates=cost, paths=paths)


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
