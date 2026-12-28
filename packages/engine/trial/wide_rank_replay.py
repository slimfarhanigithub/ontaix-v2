"""Audit both ranking compilers against the same approved visible data."""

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
from trial.wide_rank_study import fingerprint, plans, populations, targets

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/wide-rankings"
PIN = "cda7d927b15bab5999b765bb6b418a1e21f40cd1b856a9d5295097a20ae54103"
ARCHIVE = "20d051871fc5c9dc2e143aa8196b0470da0f3bd940bee27a4df4d423def777e3"


def replay() -> dict:
    _check(fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    cases: dict[str, dict] = {}
    times = []
    observed: Counter[str] = Counter()
    for bank, d, s, fn in populations():
        state = next(stream)
        _check(state["bank"] == bank)
        snapshot(state, d, s, seen, True, fixture=fn)
        answer = targets(bank, d, s)
        for key, (sql, index) in plans(d).items():
            row = next(stream)
            _check(
                (row["bank"], row["domain"], row["seed"], row["key"]) == (bank, d, s, key)
                and not row.get("interrupted")
            )
            point = inspect(row, sql, seen, answer[index])
            observed[point["verdict"]] += 1
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
            phase = key.removeprefix(index + "-")
            case = cases.setdefault(f"{bank}-{d}-{s}-{index}", dict(expected=answer[index]))
            _check(phase in ("archived", "candidate") and phase not in case)
            case[phase] = point
    _check(next(stream, None) is None and len(cases) == 785)
    summary = {}
    for phase in ("archived", "candidate"):
        points = [pair[phase] for pair in cases.values()]
        summary[phase] = dict(
            verdicts=Counter(p["verdict"] for p in points),
            read_ms=_timings([p["read_ms"] for p in points if p["read_ms"] is not None]),
        )
    return dict(
        events=len(seen),
        controls=sum(observed.values()),
        read_ms=_timings(times),
        observed=observed,
        cases=cases,
        summary=summary,
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
