"""Audit ranking controls from frozen SQL and independently generated references."""

from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from ontaix_engine.analytics.precise_draft import integer_cell
from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.precision_replay import verify
from trial.rank_study import fingerprint, plans, populations, references
from trial.shape_score import snapshot
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/group-ranking"
INPUTS = "7ed1412528ab3aab1455e6a47facb6e6ea2392d663d3159ad8777f2da5d45da3"
ARCHIVE = "24b96b75795eb8f84c5418436836ef262d5997ca34232d23dd2a863e83344eea"


def replay() -> dict:
    _check(fingerprint() == INPUTS)
    rows = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    header = next(rows)
    _check(header["schema"] == "memory")
    (evt,) = header["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    legacy = []
    banks = {}
    timings = []
    unique = Counter()
    for bank, fixture, d, seed in populations():
        state = next(rows)
        _check(state["bank"] == bank)
        snapshot(state, d, seed, seen, True, fixture=fixture)
        targets, differences = references(bank, d, seed)
        if differences:
            legacy.append(dict(bank=bank, domain=d, seed=seed, sqlite_and_exact=differences))
        summary = banks.setdefault(bank, dict(populations=0, summary=Counter(), cases={}))
        summary["populations"] += 1
        for key, sql in plans(d).items():
            row = next(rows)
            _check((row["bank"], row["domain"], row["seed"], row["key"]) == (bank, d, seed, key))
            verdict = verify(row, sql, seen, targets[key])
            event = row["audit"][-1]
            if len(row["audit"]) == 3:
                timings.append(event["ns"] / 1e6)
                if event["decimal"]:
                    kind, text = event["decimal"]
                    _check(kind.startswith("decimal(") and isinstance(text, str))
                    _check(type(row["rows"][0][0]) is int and Decimal(text) == row["rows"][0][0])
                if verdict in ("wrong_number", "correct"):
                    _check((integer_cell(row["rows"]) == targets[key]) == (verdict == "correct"))
            unique[key] += 1
            summary["summary"][verdict] += 1
            summary["cases"].setdefault(key, []).append(
                dict(
                    seed=seed,
                    expected=targets[key],
                    actual=row["rows"],
                    verdict=verdict,
                    error=event["error"],
                )
            )
    _check(next(rows, None) is None)
    _check(len(unique) == 15 and set(unique.values()) == {22})
    return dict(banks=banks, legacy=legacy, events=len(seen), read_ms=_timings(timings))


if __name__ == "__main__":
    print(json.dumps(replay(), allow_nan=False, sort_keys=True))
