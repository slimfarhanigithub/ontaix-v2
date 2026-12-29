"""Transfer fixed symbolic calculations to additional visible populations."""

from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache

from trial import feedback_requests, feedback_score, ledger_requests, ledger_score, note_controls
from trial.composed_score import inspect
from trial.feedback_population import population
from trial.feedback_requests import verified
from trial.ledger_data import DOMAINS, SEEDS, inputs
from trial.ledger_truth import compare
from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.typed_audit import check_calls
from trial.typed_requests import release
from trial.typed_stats import _timings

TRANSFER = "8e941551f9e76d424e3d6403507a52409530573bc62d67283ca8f664fe6c2665"
PROTOCOL = "9c152bed8700a75d8af10a5839806fd8b315d4521f4f3a1534b35c913697955e"


def schedule(*, controls: bool = False) -> list[tuple[dict, dict]]:
    verified("transfer.md", PROTOCOL)
    jobs = ledger_requests.schedule()
    calls = list(ledger_score.records("calls.jsonl", ledger_score.CALLS))
    original = check_calls(calls, jobs, [])
    changes = feedback_requests.schedule()
    records = list(feedback_score.records("calls.jsonl", feedback_score.CALLS))
    revisions = check_calls(records, changes, feedback_requests.render())
    changed = {q["id"]: end["reply"] for q, end in zip(changes, revisions, strict=True)}
    retained = []
    for job, end in zip(jobs, original, strict=True):
        if job["arm"] == "composed":
            _check(("failed" in end["reply"]) == (job["id"] in changed))
            retained.append((job, changed.get(job["id"], end["reply"])))
    _check(len(retained) == 64)
    if controls:
        plans = json.loads(
            verified("authored.json", "b6113c644ea48636154ed7ead1a73f2a4c08c7177188d751b2ec2879cef36bf5")
        )
        _check(set(plans) == {j["id"] for j, r in retained if "failed" in r})
        return [(j, {"calculation": plans[j["id"]]}) for j, _ in retained if j["id"] in plans]
    return retained


@lru_cache
def source(d: int, k: int) -> tuple[list[tuple], tuple]:
    _check(d in DOMAINS and k in range(4 + len(SEEDS)))
    rows = sorted(population(d, k)) if k < 4 else inputs(d, SEEDS[k - 4])
    return rows, compare(d, rows)


def statements(d: int, k: int) -> tuple[str, str, str, str]:
    return note_controls.release_statements(d, 10 * d + k, source(d, k)[0])


def report(*, controls: bool = False) -> dict:
    if controls:
        stream = feedback_score.records(
            "authored.jsonl", "ca23fbcdb2f628f3bb41bad4f2cb7120e424893e3bceff974c785d6cbe352c32"
        )
    else:
        stream = feedback_score.records("transfer.jsonl", TRANSFER)
    seen: set[str] = set()
    schema = next(stream)
    _check(schema["schema"] == "memory")
    (evt,) = schema["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    shots = schedule(controls=controls)
    populations = 4 + len(SEEDS) if controls else 4
    reads = []
    counts = Counter()
    misses = []
    constants = {}
    size = 0
    for d in DOMAINS:
        for i in (31,) if d == 26 else (9, 18):
            vals = [source(d, k)[1][i] for k in range(4)]
            _check(len(set(vals)) > 1)
            constants[f"{d}-{i:02}"] = vals
        for k in range(populations):
            rows, expected = source(d, k)
            size += len(rows)
            setup = next(stream)
            _check(setup["domain"] == d and setup["k"] == k and setup["source"] == _sha(_strict(rows)))
            events = iter(setup["audit"])
            sql, create, select, view = statements(d, k)
            _statement(events, seen, sql, create)
            _statement(events, seen, select, view)
            _statement(events, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",))
            _check(next(events, None) is None)
            for job, reply in shots:
                if job["domain"] != d:
                    continue
                rec = next(stream)
                _check(rec["id"] == job["id"] and rec["k"] == k)
                target = expected[int(job["id"].split("-")[1])]
                missing = isinstance(target, str)
                draft = inspect(rec, job, reply, missing, seen)
                if missing:
                    _check("gap" in draft and not rec["audit"])
                    counts["unavailable"] += 1
                elif "sql" not in draft:
                    counts[draft["failed"]] += 1
                else:
                    reads.append(rec["audit"][-1]["ns"] / 1e6)
                    if rec["rows"] == [[target]] and type(rec["rows"][0][0]) is int:
                        counts["exact"] += 1
                    else:
                        counts["wrong"] += 1
                        misses.append(dict(id=job["id"], k=k, want=target, got=rec["rows"]))
    _check(next(stream, None) is None and counts.total() == len(shots) * populations)
    return dict(
        events=len(seen),
        rows=size,
        counts=dict(counts),
        prior_constants=constants,
        read_ms=_timings(reads),
        misses=misses,
    )


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, allow_nan=False))
