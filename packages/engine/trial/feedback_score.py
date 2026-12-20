"""Replay the scoped text controls and the 15 known calculation revisions. No provider or SQL execution."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from trial import ledger_score, note_controls
from trial.composed_score import inspect
from trial.feedback_requests import render, schedule, verified
from trial.ledger_data import DOMAINS, SEEDS
from trial.ledger_diagnostics import CODES
from trial.ledger_truth import answers
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.service_score import _statement
from trial.typed_audit import check_calls
from trial.typed_stats import metrics

SETUP = "ffaae3a98106c4b4232f396b329feb2779bc12521cb61de5ed92dd9c481db65d"
CONTROLS = "afdc2a04cd7d96a9ecaaa0173e0e094661a985201fd769b5b32deb9e2593529b"
CALLS = "b6b5f4dd9ba9f5ec5eb44336c5d080d36094617e8ed05ec2ee6906d215cc2237"
READS = "81a06d85b15437f719aa0191a9f00f512788d6ab0cca1a29b39b6220124bd38e"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def check_dates() -> tuple[int, int]:
    seen: set[str] = set()
    log = records("dates.jsonl", "110329e9dc8a28fcc6fb2c8bf6f55967c5ab817956d1ad240b49e447ae9a2174")
    row = next(log)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    count = controls(seen, log, dates=True)
    return count, len(seen)


def controls(seen: set[str], log: Iterator[dict], *, dates: bool = False) -> int:
    checks = note_controls.intervals if dates else note_controls.checks
    total = 0
    for k in range(5):
        row = next(log)
        _check(row["control"] == k)
        stream = iter(row["audit"])
        src, create, select, view = note_controls.statements(k)
        _statement(stream, seen, src, create)
        _statement(stream, seen, select, view)
        for (sql, want), got in zip(checks(k), row["values"], strict=True):
            _statement(stream, seen, sql, catalogs=("memory",))
            _check(type(got) is int and got == want)
            total += 1
        _check(next(stream, None) is None)
    _check(next(log, None) is None and total == (15 if dates else 40))
    return total


def replay() -> tuple[list[dict], int, int, float, float]:
    seen: set[str] = set()
    jobs = schedule()
    calls = list(records("calls.jsonl", CALLS))
    ends = check_calls(calls, jobs, render())
    paid, peak = ledger_score.audit_spend(calls, size=len(jobs), limit=0.4)
    for end in ends:
        if "failed" in end["reply"]:
            _check(end["category"] in CODES)
        else:
            _check(end["category"] is None)
    setup = records("setup.jsonl", SETUP)
    row = next(setup)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    tested = controls(seen, records("controls.jsonl", CONTROLS))
    reads = records("reads.jsonl", READS)
    observations: list[list[dict]] = [[] for _ in jobs]
    decisions: list[list[dict]] = [[] for _ in jobs]
    for d in DOMAINS:
        for seed in SEEDS:
            ledger_score.fixture(next(setup), d, seed, seen, True)
            ledger_score.fixture(next(reads), d, seed, seen, False)
            for i, job in enumerate(jobs):
                if job["domain"] != d:
                    continue
                rec = next(reads)
                _check(rec["seed"] == seed and rec["index"] == i and isinstance(answers(job), list))
                draft = inspect(rec, job, ends[i]["reply"], False, seen)
                observations[i].append(rec)
                decisions[i].append(draft)
    _check(next(setup, None) is None and next(reads, None) is None)
    earlier = {
        event["id"]
        for name, pin in (("reads.jsonl", ledger_score.READS), ("setup.jsonl", ledger_score.SETUP))
        for record in ledger_score.records(name, pin)
        for event in record["audit"]
    }
    _check(seen.isdisjoint(earlier))
    scores = [ledger_score.grade(job, ends[i], decisions[i], observations[i]) for i, job in enumerate(jobs)]
    return scores, len(seen), tested, paid, peak


def report() -> dict:
    scores, events, tested, paid, peak = replay()
    previous, _ = ledger_score.replay(peers=False)
    initial = [s for s in previous if s["arm"] == "composed"]
    changed = {s["id"]: s for s in scores}
    _check(len(changed) == len(scores) == 15)
    _check(set(changed) == {s["id"] for s in initial if s["verdict"] == "unusable" and s["supported"]})
    final = [changed.get(s["id"], s) for s in initial]
    increment = metrics([dict(s, family="revision") for s in scores], "composed")
    _check(abs(increment["eur"] - paid) < 1e-10)
    total = metrics([dict(s, family="replay") for s in final], "composed")
    _check(total["supported"] == 50 and total["unsupported"] == 14 and len(initial) == 64)
    return dict(
        events=events,
        controls=tested,
        attempts=len(scores),
        initial_correct=sum(s["verdict"] == "correct" for s in initial),
        correct=total["correct"],
        supported=total["supported"],
        unavailable=total["unsupported"],
        false_acceptance=total["false_acceptance"],
        domains=total["domains"],
        outcomes={
            s["id"]: dict(stage=s["stage"], verdict=s["verdict"], rejection=s["metrics"]["category"])
            for s in scores
        },
        verdicts=increment["verdicts"],
        tokens=increment["tokens"],
        provider_ms=increment["provider_ms"],
        read_ms=increment["read_ms"],
        eur=paid,
        peak=peak,
        first_stages=dict(Counter(s["stage"] for s in scores)),
    )


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, allow_nan=False))
