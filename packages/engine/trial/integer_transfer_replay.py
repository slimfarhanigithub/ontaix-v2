"""Verify every registered opportunity, scoped event and transferred integer result."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial.holdout_requests import verified
from trial.holdout_score import consistency
from trial.integer_requests import ARMS, DOMAINS
from trial.integer_transfer import COMMON, WIDE, attempts, fingerprint, plans, populations, targets
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import evaluate, inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/integer-transfer"
PIN = "8613bbe47241d381129cb96c07017addd2258d2ca0100a3a9ef581ee1b2f9418"
ARCHIVE = "b84b8209752badde8be854fbba7f42b81942403ba20e9609985f9c8d57aa0287"


def summarize(arm: str, phase: str, controls: dict, *, by_domain: dict, reference) -> dict:
    primary = []
    repeats = []
    gaps = {}
    stable = {}
    for d in DOMAINS:
        seeds = by_domain[d]
        items = [a for a in attempts() if a.arm == arm and a.domain == d]
        cases = {
            k: [r for r in rows if r["seed"] in seeds]
            for k, rows in controls.items()
            if k.startswith(f"{d}-")
        }
        rows = [dict(evaluate(a, cases, phase, seeds=seeds, reference=reference), skip=False) for a in items]
        first = [r for r in rows if r["supported"] and not r["repeat"]]
        again = [r for r in rows if r["repeat"]]
        _check(len(first) == 9 and len(again) == 1 and len(rows) == 12)
        stable[str(d)] = consistency(first, again, seeds=seeds)
        gaps.update({r["id"]: r["verdict"] for r in rows if not r["supported"]})
        primary.extend(first)
        repeats.extend(again)
    _check(len(gaps) == 6)

    def totals(rows):
        return dict(
            attempts={r["id"]: r["verdict"] for r in rows},
            verdicts=Counter(r["verdict"] for r in rows),
            cells=Counter(c for r in rows for c in r["checks"]),
            read_ms=_timings([t for r in rows for t in r["read_ms"]]),
        )

    return dict(first=totals(primary), repeats=totals(repeats), gaps=gaps, stability=stable)


def reconcile(archive: str, registered, reference, groups: dict) -> dict:
    stream = iter(map(json.loads, archive.splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    cases: dict[str, list] = {}
    times = []
    for d, s, fn in registered:
        snapshot(next(stream), d, s, seen, True, fixture=fn)
        answer = reference(d, s)
        for key, (sql, index) in plans(d).items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key) and not row.get("interrupted"))
            expected = answer[index]
            point = inspect(row, sql, seen, expected)
            cases.setdefault(key, []).append(dict(point, seed=s, expected=expected))
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    comparison = {}
    for name, by_domain in groups.items():
        comparison[name] = {
            phase: {
                arm: summarize(arm, phase, cases, by_domain=by_domain, reference=reference) for arm in ARMS
            }
            for phase in ("archived", "candidate")
        }
    return dict(events=len(seen), read_ms=_timings(times), cases=cases, comparison=comparison)


def replay() -> dict:
    _check(fingerprint() == PIN)
    _check((ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    groups = {
        "full": {d: COMMON + WIDE if d == 40 else COMMON for d in DOMAINS},
        "common": {d: COMMON for d in DOMAINS},
    }
    return reconcile(verified("controls.jsonl", ARCHIVE, folder=ROOT), populations(), targets, groups)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
