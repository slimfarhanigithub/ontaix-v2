"""Audit original Trino planning errors and every supported conditional aggregate."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.filter_study import SEEDS, controls, fingerprint, fixture, targets
from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/filtered-windows"
PIN = "761c571e31355c766723bafb25f49a013515e7febfabea08bbd02eb93055cc04"
ARCHIVE = "af6d3393cf38513a78666cf68c6e1a1f7fde902eb62a079c76881dc845fbbf3e"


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
    for d, seeds in SEEDS.items():
        statements = controls(d)
        for seed in seeds:
            snapshot(next(stream), d, seed, seen, True, fixture=fixture)
            truth = targets(d, seed)
            for key, (sql, index) in statements.items():
                row = next(stream)
                _check(
                    (row["domain"], row["seed"], row["key"]) == (d, seed, key) and not row.get("interrupted")
                )
                point = inspect(row, sql, seen, truth[index])
                cases.setdefault(f"{d}-{key}", []).append(dict(point, seed=seed, expected=truth[index]))
                if point["read_ms"] is not None:
                    times.append(point["read_ms"])
            if d == 36:
                # The historical response was discarded. Never invent a
                # SQL draft or mark an absent observation as an execution.
                cases.setdefault("36-llamaindex", []).append(
                    dict(
                        seed=seed,
                        expected=truth["original"],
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
