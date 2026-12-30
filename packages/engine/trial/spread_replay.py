"""Replay all rate-spread statements, including the complete earlier regression."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.spread_study import fingerprint, plans, populations, target
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/rate-spread"
PIN = "5d932a10174098cd9c60c92b379fa8bac310ebb5d677f6b027611dab5f3d4a81"
ARCHIVE = "f40bd646250a1820c178653f3577b28bf4832e62407c181a75f9a5348757ae33"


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
        expected = target(seed)
        for key, sql in statements.items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, seed, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, expected)
            cases.setdefault(key, []).append(dict(point, seed=seed, expected=expected))
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    verdicts = {k: Counter(v["verdict"] for v in rows) for k, rows in cases.items()}
    return dict(events=len(seen), read_ms=_timings(times), summary=verdicts, cases=cases)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
