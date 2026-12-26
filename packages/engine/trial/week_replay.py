"""Reproduce exact weekday and weekend controls, including every archived attempt."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings
from trial.week_study import fingerprint, plans, populations, targets

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/active-weeks"
PIN = "b782d7bebaaed52102e5a8ff390576ababff74c05c3ab43731db2bce7b4bd19a"
ARCHIVE = "d1f46d8cfe84eede395ed900d842278346c0a26c7a503879b912c82ce47cbcab"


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
                    expected=truth["weekend"],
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
