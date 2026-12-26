"""Audit the new extreme amounts separately from the original question bank."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import ARMS, verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.sum_boundary_study import SEEDS, attempts, fingerprint, plans, populations, targets
from trial.transfer_replay import evaluate, inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/sum-boundaries"
PIN = "e17eca842f80ca43ae25c887b5a89dc8f29d69ea5680ef8a1785e0da6acf59cb"
ARCHIVE = "e7f6e21efa8160a1f86264b256523d267c854921702b50c6f748e737ea1901b5"


def replay() -> dict:
    _check(fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    controls: dict[str, list] = {}
    times = []
    for d, s, fn in populations():
        snapshot(next(stream), d, s, seen, True, fixture=fn)
        answer = targets(d, s)
        for key, (sql, index) in plans(d).items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, answer[index])
            controls.setdefault(key, []).append(point)
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    comparison = {}
    cases: dict[str, dict] = {}
    for phase in ("archived", "candidate"):
        summary = comparison[phase] = {}
        for arm in ARMS:
            records = []
            for a in attempts():
                if a.arm != arm:
                    continue
                result = evaluate(a, controls, phase, seeds=SEEDS, reference=targets)
                cases.setdefault(a.key, {})[phase] = result
                records.append(result)
            _check(len(records) == 5 and all(r["supported"] and not r["repeat"] for r in records))
            summary[arm] = dict(
                verdicts=Counter(r["verdict"] for r in records),
                cells=Counter(c for r in records for c in r["checks"]),
                read_ms=_timings([t for r in records for t in r["read_ms"]]),
            )
    return dict(
        events=len(seen),
        controls=sum(map(len, controls.values())),
        read_ms=_timings(times),
        observed=Counter(p["verdict"] for readings in controls.values() for p in readings),
        cases=cases,
        summary=comparison,
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
