"""Offline audit of the blind comparison. Saved model SQL is never executed."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from trial.blind_data import DOMAINS, SEEDS, inputs, statements
from trial.blind_requests import ARMS, native, render, schedule, verified
from trial.blind_truth import answers
from trial.meter_score import verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.typed_audit import check_calls, gap_result, verify_read
from trial.typed_data import metadata
from trial.typed_requests import release
from trial.typed_stats import metrics

CALLS = "b84b837f151e8712ab86e7708b2a4e5654200468d5852e1efeda8c2bc0cd938b"
SETUP = "05c4a213b2fc50db1301e0b6a2e20035ed7365bc02348e69b225a627b5345a61"
READS = "b24ea9e76347906c736df979dc43a64b3792a4b275d1d4b9234e346c56026caa"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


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


def grade(job: dict, end: dict, drafts: list[dict], obs: list[dict]) -> dict:
    want = answers(job)
    _check(len(obs) == len(drafts) == len(SEEDS) and all(t == drafts[0] for t in drafts))
    if isinstance(want, str):
        result = gap_result(end["reply"], drafts[0], want)
    else:
        result = verdict(job["id"], drafts[0], [r["rows"] for r in obs], want)
    reads = [r["audit"][-1]["ns"] / 1e6 for r in obs if "sql" in drafts[0]]
    return dict(
        job, verdict=result, metrics=end, read_ms=reads, supported=isinstance(want, list), strict=None
    )


def replay(*, peers: bool = True) -> tuple[list[dict], int]:
    seen: set[str] = set()
    jobs = schedule()
    calls = list(records("calls.jsonl", CALLS))
    ends = check_calls(calls, jobs, render() if peers else [])
    if not peers:
        from trial.suggestion_catalog import compact

        for start in calls:
            if start["action"] == "start" and start["arm"] == "guided":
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
                draft = verify_read(rec, job, ends[i]["reply"], isinstance(answers(job), str), seen)
                records_by_job[i].append(rec)
                decisions[i].append(draft)
    _check(next(setup, None) is None and next(reads, None) is None)
    return [grade(job, ends[i], decisions[i], records_by_job[i]) for i, job in enumerate(jobs)], len(seen)


def report(scores: list[dict], events: int) -> dict:
    paths = {}
    counts = Counter(s["id"] for s in scores if s["supported"] and len(s["read_ms"]) == len(SEEDS))
    for arm in ARMS:
        group = [s for s in scores if s["arm"] == arm]
        _check(len(group) == 52 and sum(s["supported"] for s in group) == 40)
        values = metrics([dict(s, family="unclassified") for s in group], arm)
        for key in ("strict", "strict_correct", "families"):
            values.pop(key)
        paths[arm] = values
        values["shared"] = dict(Counter(s["verdict"] for s in group if counts[s["id"]] == len(ARMS)))
        values["outcomes"] = {s["id"]: s["verdict"] for s in group}
    cost = sum(x["eur"] for x in paths.values())
    _check(0 < cost <= 2)
    return dict(events=events, estimates=cost, paths=paths)


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
