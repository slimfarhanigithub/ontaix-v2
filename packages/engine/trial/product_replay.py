"""Replay comparisons of integer products, including the complete earlier regression."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.product_study import fingerprint, plans, populations, signs, targets
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/integer-products"
PIN = "6142b7a67483cfde4a5a46c025e0aef227a78d50c8cc823f36309819a2c6a8b4"
ARCHIVE = "3c2aedd341499874ff164ca3a3cd96c3dc92b0121859d1f397ff2e2e91780045"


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
        values = signs(d, seed)
        for key, sql in statements.items():
            expected = values.get(key, truth)
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, seed, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, expected)
            cases.setdefault(f"{d}-{key}" if key in values else key, []).append(
                dict(point, seed=seed, expected=expected)
            )
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
        if d == 36:
            cases.setdefault("36-11-native-first", []).append(
                dict(
                    seed=seed,
                    expected=truth,
                    verdict="blocked",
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
