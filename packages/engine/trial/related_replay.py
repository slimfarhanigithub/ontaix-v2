"""Verify the relationship controls, including scoped metadata, setup and every SELECT digest."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.related_controls import compile_controls, expected
from trial.related_fixture import SAMPLES, fixture
from trial.service_score import _statement
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/related-controls"
ARCHIVE = "b5e1f58b1cc071acedf71db6d5d53dc50cecec58be98243b52de0aafd99c4667"


def observations() -> Iterator[dict]:
    data = (ROOT / "observations.jsonl").read_text(encoding="utf-8")
    _check(_sha(data) == ARCHIVE)
    return (json.loads(row) for row in data.splitlines())


def setup(row: dict, inputs: tuple, commands: list, seen: set[str]) -> None:
    _check(row["source"] == _sha(_strict(inputs)))
    stream = iter(row["audit"])
    for j, parts in enumerate(commands):
        for i, (query, extra) in enumerate(parts):
            catalogs = () if extra else ("memory",) * (2 if i == 3 and j == 1 else 1)
            _statement(stream, seen, query, extra, catalogs)
    _check(next(stream, None) is None)


def replay(stream: Iterator[dict]) -> dict:
    seen: set[str] = set()
    first = next(stream)
    (event,) = first["audit"]
    _check(first["schema"] == "memory")
    verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    queries = compile_controls()
    counts = [0, 0]
    ms = []
    outcomes = {}
    correct = 0
    for k in SAMPLES:
        inputs, commands = fixture(k)
        wanted = expected(*inputs)
        _check(queries.keys() == wanted.keys())
        row = next(stream)
        _check(row["k"] == k)
        setup(row, inputs, commands, seen)
        for i, visible in enumerate(inputs):
            counts[i] += len(visible)
        for key, sql in queries.items():
            rec = next(stream)
            _check(rec["key"] == key and rec["k"] == k and len(rec["audit"]) == 3)
            _statement(iter(rec["audit"]), seen, sql, catalogs=("memory",) * (1 if key == "parents" else 3))
            [[value]] = rec["rows"]
            _check(type(value) is int)
            outcomes.setdefault(key, []).append(value)
            correct += value == wanted[key]
            ms.append(rec["audit"][-1]["ns"] / 1e6)
    _check(next(stream, None) is None)
    return dict(
        correct=correct,
        parents=counts[0],
        details=counts[1],
        events=len(seen),
        outcomes=outcomes,
        read_ms=_timings(ms),
    )


if __name__ == "__main__":
    print(json.dumps(replay(observations()), sort_keys=True, allow_nan=False))
