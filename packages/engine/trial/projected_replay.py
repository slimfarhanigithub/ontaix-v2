"""Audit projected percentage controls without model or database access."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.projected_study import SEEDS, controls, fingerprint, fixture, target
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/projected-percentages"
PIN = "47358a482d05d8ce510b77f83281dccf2faaad2505b444ddf81eb999c91be32f"
ARCHIVE = "4f57a69a59aa2658ca755df446621d69327704bbba24ed7a46d137214c71fe22"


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
    for seed in SEEDS:
        snapshot(next(stream), 34, seed, seen, True, fixture=fixture)
        truth = target(seed)
        for key, (sql, index) in controls().items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (34, seed, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, truth[index])
            cases.setdefault(key, []).append(dict(point, seed=seed, expected=truth[index]))
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    verdicts = {k: Counter(v["verdict"] for v in rows) for k, rows in cases.items()}
    return dict(events=len(seen), read_ms=_timings(times), summary=verdicts, cases=cases)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
