"""Reconcile the exact spread candidate with every prior attempt and additional control."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.exact_spread_study import fingerprint, plans, populations, targets
from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/exact-rate-spreads"
PIN = "397d52c1049b50d04df2cffeb4fa7ddfc784527fcbff262f502479129eba28be"
ARCHIVE = "e5cc042e678367c9e4ce0e4c9c398b34e6779bcaee99ce2a87bd91280ef1bb59"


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
        answers = targets(d, seed)
        for key, (sql, scale) in statements.items():
            expected = answers[scale]
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, seed, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, expected)
            if (
                not key.endswith("-before")
                and "AS BIGINT" not in sql.upper()
                and point["verdict"] == "correct"
            ):
                # A small integral DOUBLE could pass the cell test. Retain
                # positive evidence of exact DECIMAL output for this form.
                _check(bool(row["audit"][-1]["decimal"]))
            label = key if d == 36 else f"{d}-{key}"
            cases.setdefault(label, []).append(dict(point, seed=seed, scale=scale, expected=expected))
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    verdicts = {k: Counter(v["verdict"] for v in rows) for k, rows in cases.items()}
    return dict(events=len(seen), read_ms=_timings(times), summary=verdicts, cases=cases)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
