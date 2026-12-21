"""Replay comparisons of exact means, including the complete earlier regression."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.mean_study import fingerprint, plans, populations, targets
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/exact-mean-comparisons"
PIN = "589867f50cc8ba88e1982912e09f1f85b1bbe25900fc547b29e9dc9d7f58217b"
ARCHIVE = "8f1fe09be60244c5767a315c1d1414675864a9c596b6aa5f7eacc723bfda09a1"


def replay() -> dict:
    _check(fingerprint() == PIN)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    cases: dict[str, list] = {}
    times = []
    for d, seed, fixture in populations():
        statements = plans(d)
        snapshot(next(stream), d, seed, seen, True, fixture=fixture)
        truth = targets(d, seed)
        for key, (sql, index) in statements.items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, seed, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, truth[index])
            cases.setdefault(key if key.startswith("36-14-") else f"{d}-{key}", []).append(
                dict(point, seed=seed, expected=truth[index])
            )
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
        if d == 36:
            cases.setdefault("36-14-native-first", []).append(
                dict(
                    seed=seed,
                    expected=truth["lower"],
                    verdict="false_refusal",
                    rows=None,
                    read_ms=None,
                    error=None,
                )
            )
    _check(next(stream, None) is None)
    verdicts = {k: Counter(v["verdict"] for v in rows) for k, rows in cases.items()}
    return dict(events=len(seen), read_ms=_timings(times), summary=verdicts, cases=cases)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
