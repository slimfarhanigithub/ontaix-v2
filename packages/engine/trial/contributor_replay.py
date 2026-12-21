"""Audit minimum share results on retained and independently generated rows."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.contributor_study import fingerprint, old, plans, populations, targets
from trial.holdout_requests import verified
from trial.integer_score import numeric
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.precision_replay import verify
from trial.shape_score import snapshot
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/contributors"
PIN = "67c5262495a8f348154e315a5f57644462f9a7c21f65efc28a757fbcab68c344"
ARCHIVE = "0a9a6812fc9ad6018aa576590e7382a180ac93c34e82ab12478c74f6e85c7a4c"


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
        family = "previous" if d in old.DOMAINS else "recent"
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
                _check(result == numeric(row["rows"], expected[name]) and not event["decimal"])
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
