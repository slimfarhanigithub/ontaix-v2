"""Audit the local model comparison without an inference runtime, peer environment or database."""

from __future__ import annotations

import json
import re

from trial.holdout_requests import verified
from trial.integer_policy import screen
from trial.integer_truth import fixture
from trial.local_answers import measure
from trial.local_assessment import summary
from trial.local_generation import ROOT, schedule
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect


def audit(records: list[dict], observations: list[dict]) -> dict:
    jobs = schedule()
    _check(len(records) == len(jobs))
    for n, (r, j) in enumerate(zip(records, jobs, strict=True)):
        _check(all(r.get(k) == j[k] for k in ("arm", "domain", "index", "repeat")))
        _check(re.fullmatch(r"[a-f0-9]{64}", r["request"]) is not None)
        if n == 0:
            _check(
                r["error"] == "capture_failure"
                and r["kind"] == "error"
                and r["tokens"] is None
                and r["elapsed_ns"] is None
                and r["attempted"] is None
                and r["digest"] is None
            )
        elif r["error"] is not None:
            _check(r["kind"] == "error" and r["error"] != "capture_failure" and r["attempted"] is None)
            _check(type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
        else:
            _check(r["error"] is None and type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
            _check(re.fullmatch(r"[a-f0-9]{64}", r["digest"]) is not None)
            if r["kind"] != "incomplete":
                _check(r["digest"] == r["text_sha"] and r["finish"] == "stop")
            inputs, outputs = r["tokens"]
            _check(0 < inputs <= 8192 - 512 and 0 <= outputs <= 512)
        if r["kind"] == "sql":
            _check(r["attempted"] is True and screen(r["sql"], r["domain"]) is None and r["missing"] == [])
        else:
            _check(r["sql"] is None)
        _check((r["kind"] == "gap") == bool(r["missing"]))

    stream = iter(observations)
    seen = set()
    active = []
    actual_reads = []
    if observations:
        setup = next(stream)
        _check(setup["schema"] == "memory")
        (event,) = setup["audit"]
        verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")

    def read(d, seed, sql):
        if not active or active[-1] != (d, seed):
            snapshot(next(stream), d, seed, seen, True, fixture=fixture)
            active.append((d, seed))
        item = next(stream)
        _check(item["domain"] == d and item["seed"] == seed)
        info = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(info["verdict"])
        if error != "plan":
            actual_reads.append(item["audit"][-1]["ns"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    cases = measure(records, read)
    _check(next(stream, None) is None and bool(observations) == bool(active))
    result = summary(records, cases)
    result.update(
        cases=cases, populations=len(active), audited_events=len(seen), answer_reads=len(actual_reads)
    )
    return result


def replay(decisions_sha: str, observations_sha: str) -> dict:
    def rows(name, pin):
        return list(map(json.loads, verified(name, pin, folder=ROOT).splitlines()))

    return audit(rows("decisions.jsonl", decisions_sha), rows("controls.jsonl", observations_sha))


if __name__ == "__main__":
    report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    actual = replay(report["decisions_sha256"], report["observations_sha256"])
    _check(compact(actual) == compact(report["score"]))
    print(actual["arms"])
