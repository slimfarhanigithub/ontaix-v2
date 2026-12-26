"""Audit entity ranking on retained, transfer and adversarial inputs."""

from __future__ import annotations

import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from trial.entity_study import fingerprint, old, plans, populations, targets
from trial.holdout_requests import verified
from trial.integer_score import numeric
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.precision_replay import verify
from trial.shape_score import snapshot
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/entity-ranking"
PIN = "f9c38e7af1fdb617a3523bcf0e0c0dccfdbc72b6a8ec3c44a67a896b0c5ca673"
ARCHIVE = "f95cb485947c56186e793e5daf05d4c98eed6a72b842ff42ae40161134edbaed"


def replay() -> dict:
    _check(fingerprint() == PIN)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    header = next(stream)
    _check(header["schema"] == "memory")
    (evt,) = header["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    summary = Counter()
    timings = []
    history = {}
    for d, seed, fixture in populations():
        state = next(stream)
        family = "boundary" if seed >= 6 else "previous" if d in old.DOMAINS else "recent"
        _check(state["bank"] == family)
        snapshot(state, d, seed, seen, True, fixture=fixture)
        expected = targets(d, seed)
        cases = history.setdefault(str(d), {})
        for name, sql in plans(d).items():
            row = next(stream)
            _check((row["bank"], row["domain"], row["seed"], row["key"]) == (family, d, seed, name))
            result = verify(row, sql, seen, expected[name])
            event = row["audit"][-1]
            if result not in ("planner", "read_error"):
                _check(result == numeric(row["rows"], expected[name]))
                if event["decimal"]:
                    kind, text = event["decimal"]
                    _check(bool(re.fullmatch(r"decimal\(\d+,\s*\d+\)", kind)) and type(text) is str)
                    value = row["rows"][0][0]
                    _check(type(value) is int and Decimal(text).is_finite() and Decimal(text) == value)
            if len(row["audit"]) == 3:
                timings.append(event["ns"] / 1e6)
            summary[result] += 1
            cases.setdefault(name, []).append(
                dict(
                    seed=seed,
                    expected=expected[name],
                    actual=row["rows"],
                    verdict=result,
                    error=event["error"],
                )
            )
    _check(next(stream, None) is None)
    return dict(cases=history, events=len(seen), read_ms=_timings(timings), summary=summary)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
