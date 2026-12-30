"""Replay the additional synthetic populations with both independent references."""

from __future__ import annotations

import json
from collections import defaultdict

from trial.blind_data import DOMAINS
from trial.blind_truth import compare
from trial.composed_pressure import install
from trial.composed_requests import ROOT, render, schedule
from trial.composed_score import CALLS, inspect, records, replay
from trial.postgres_load import _check, _sha, _strict
from trial.pressure_samples import examples
from trial.service_score import _statement
from trial.typed_audit import check_calls
from trial.typed_data import metadata
from trial.typed_requests import release

PROTOCOL = "c6e713f844880637fa3a644b51c9bb7fa594017b97c4e48d5362b19f66825b97"
OBSERVATIONS = "d1a39cd5dd6bd258ec7257a1f6638841e7d7983b35a8072f515c1f5d3c83e3ea"


def check_pressure() -> dict:
    _check(_sha((ROOT / "pressure-protocol.md").read_text(encoding="utf-8")) == PROTOCOL)
    seen: set[str] = set()
    _, scores, prior = replay(seen=seen)
    _check(len(seen) == prior)
    jobs = schedule()
    ends = check_calls(list(records("calls.jsonl", CALLS)), jobs, render())
    admitted = [i for i, s in enumerate(scores) if len(s["read_ms"]) == 3 and s["supported"]]
    _check(admitted == [i for i, end in enumerate(ends) if "calculation" in end["reply"]])
    original = {s["id"] for s in scores if s["verdict"] == "correct"}
    observations = records("pressure.jsonl", OBSERVATIONS)
    tests, rows, populations = 0, 0, 0
    misses: dict[str, list[int]] = defaultdict(list)
    for d in DOMAINS:
        ids = [i for i in admitted if jobs[i]["domain"] == d]
        _check(len(ids) == (20 if d == 24 else 13))
        for index, pop in enumerate(examples(d)):
            ref = compare(d, pop)
            populations += 1
            rows += len(pop)
            fixture = next(observations)
            _check(fixture["domain"] == d and fixture["index"] == index)
            _check(fixture["source"] == _sha(_strict(sorted(pop))))
            body, create, select, view = install(d, index)
            log = iter(fixture["audit"])
            _statement(log, seen, body, create)
            _statement(log, seen, select, view)
            _statement(log, seen, metadata(d), catalogs=("memory",))
            _statement(log, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",))
            _check(next(log, None) is None)
            for i in ids:
                job = jobs[i]
                row = next(observations)
                _check(row["domain"] == d and row["population"] == index and row["index"] == i)
                draft = inspect(row, job, ends[i]["reply"], False, seen)
                _check("sql" in draft)
                ((v,),) = row["rows"]
                want = ref[int(job["id"].split("-")[1])]
                _check(type(v) is int and type(want) is int)
                if v != want:
                    misses[job["id"]].append(index)
                tests += 1
    _check(tests == 284 and next(observations, None) is None)
    return dict(
        populations=populations,
        rows=rows,
        checks=tests,
        events=len(seen) - prior,
        matches=tests - sum(len(v) for v in misses.values()),
        mismatches=dict(misses),
        new_losses=sorted(original.intersection(misses)),
        retained=len(original.difference(misses)),
    )


if __name__ == "__main__":
    print(json.dumps(check_pressure(), sort_keys=True))
