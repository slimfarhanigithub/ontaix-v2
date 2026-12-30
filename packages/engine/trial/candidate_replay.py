"""Audit transfer to new populations with no live credentials or queries."""

from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from trial.candidate_study import BANKS, entries, fingerprint, targets
from trial.holdout_requests import verified
from trial.integer_requests import ARMS, DOMAINS
from trial.integer_score import numeric
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.precision_replay import verify
from trial.shape_score import snapshot
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/candidate-adapter"
PIN = "9285163a8d62109edcfe572bea410293749659bf83efd79f325f99ba9fc98e1e"
ARCHIVE = "9fa5d05ca9c98bc70c6497618576f4fd44df5ebdc5532c379003ec0f7e3b5661"


def _summary(arm: str, data: dict) -> dict:
    all_items = [p for p in entries() if p.arm == arm]
    first = [p for p in all_items if not p.repeat and not p.before]
    repeats = [p for p in all_items if p.repeat and not p.before]
    expected = {f"{d}-{i:02}" for d in DOMAINS for i in range(9)}
    absent = sorted(expected - {q.key[:5] for q in first})
    _check(len(absent) + len(first) == 27 and len(repeats) == 3)

    def totals(items):
        scores = {}
        reads = Counter()
        times = []
        for q in items:
            rows = data[q.key]
            _check(len(rows) == 6)
            labels = [r["verdict"] for r in rows]
            scores[q.key] = all(label == "correct" for label in labels)
            reads.update(labels)
            times.extend(r["read_ns"] / 1e6 for r in rows if r["read_ns"] is not None)
        return dict(
            all_six=sum(scores.values()),
            statements=len(items),
            verdicts=reads,
            missed=[k for k, v in scores.items() if not v],
            read_ms=_timings(times),
        )

    stable = {}
    for q in repeats:

        def values(key):
            return [(r["verdict"], r["actual"]) for r in data[key]]

        stable[q.key] = values(q.key) == values(q.key.removesuffix("-repeat") + "-first")

    comparisons = Counter()
    for q in all_items:
        if q.before:
            for a, b in zip(data[q.key], data[q.key.removesuffix("-prior")], strict=True):
                _check(a["expected"] == b["expected"])
                comparisons[a["verdict"] + "_to_" + b["verdict"]] += 1

    return dict(
        first=totals(first),
        repeats=totals(repeats),
        repeat_equal=stable,
        eligible=27,
        without_retained_sql=absent,
        paired_changes=comparisons,
    )


def replay() -> dict:
    _check(fingerprint() == PIN)
    rows = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    header = next(rows)
    _check(header["schema"] == "memory")
    (evt,) = header["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    banks = {}
    elapsed = []
    for bank, fixture in BANKS.items():
        data: dict[str, list] = {}
        for d in DOMAINS:
            plans = [p for p in entries() if p.domain == d]
            for seed in range(6):
                state = next(rows)
                _check(state["bank"] == bank)
                snapshot(state, d, seed, seen, True, fixture=fixture)
                truth = targets(bank, d, seed)
                for q in plans:
                    row = next(rows)
                    _check((row["bank"], row["domain"], row["seed"], row["key"]) == (bank, d, seed, q.key))
                    target = truth[q.position]
                    verdict = verify(row, q.sql, seen, target)
                    if verdict not in ("planner", "read_error"):
                        _check(numeric(row["rows"], target) == verdict)
                    event = row["audit"][-1]
                    ns = None
                    if len(row["audit"]) == 3:
                        ns = event["ns"]
                        elapsed.append(ns / 1e6)
                        if event["decimal"]:
                            kind, text = event["decimal"]
                            _check(kind.startswith("decimal(") and isinstance(text, str))
                            _check(type(row["rows"][0][0]) is int and Decimal(text) == row["rows"][0][0])
                    data.setdefault(q.key, []).append(
                        dict(
                            seed=seed,
                            expected=target,
                            actual=row["rows"],
                            error=event["error"],
                            verdict=verdict,
                            read_ns=ns,
                        )
                    )
        banks[bank] = dict(arms={arm: _summary(arm, data) for arm in ARMS}, cases=data)
    _check(next(rows, None) is None)
    return dict(banks=banks, events=len(seen), read_ms=_timings(elapsed))


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
