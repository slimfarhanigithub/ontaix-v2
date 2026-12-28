"""Audit the fixed-width study offline. No database or provider calls."""

from __future__ import annotations

import json
from itertools import product

from trial.postgres_load import _check, _sha, _strict
from trial.profile_transfer import ARMS, SOURCES
from trial.profile_width import ROOT, schedule
from trial.transfer_score import reconcile, summary
from trial.width_reference import FIELDS, LEVELS, SIZES, WIDTHS, reference

PIN = "a85dc79b1574605469c03ba63a9ca1368985a86a925b5d2eecf23a7d0e8d63a6"


def load() -> list[dict]:
    raw = (ROOT / "measurements.jsonl").read_text(encoding="utf-8")
    _check(_sha(raw) == PIN)
    return list(map(json.loads, raw.splitlines()))


def fields(job: dict) -> dict[str, int]:
    values = reference(job["size"], job["width"], job["level"])
    limit = 8 if job["kind"] == "inventory" else 2 + job["level"]
    return {name: len(values[i]) for i, (name, _) in enumerate(FIELDS[:limit])}


def audit(events: list[dict]) -> list[dict]:
    jobs = schedule()
    _check(len(events) == 1422 and len(jobs) == 474)
    return reconcile(events, jobs, PIN, fields)


def measurements(rows: list[dict]) -> dict:
    _check(len(rows) == 6 and [r["iteration"] for r in rows] == list(range(6)))
    return dict(summary(rows), phase_peak=max(r["phase_peak"] for r in rows))


def failures(base: dict, candidate: dict, wins: int) -> list[str]:
    reasons = {
        "time": candidate["total"] >= base["total"],
        "wins": wins < 4,
        "work": candidate["work"] >= base["work"],
        "bytes": candidate["traffic"] > base["traffic"] - base["uncertain"],
        "read_peak": candidate["memory"] > base["memory"],
        "all_peak": candidate["phase_peak"] > base["phase_peak"],
    }
    return [k for k, failed in reasons.items() if failed]


def compare(records: list[dict]) -> list[dict]:
    timed = [r for r in records if r["kind"] == "timed"]
    _check(len(timed) == 432)
    result = []
    for db, n, w, level in product(SOURCES, SIZES, WIDTHS, LEVELS):
        case = [r for r in timed if (r["source"], r["size"], r["width"], r["level"]) == (db, n, w, level)]
        _check(len(case) == 18)
        baseline = [r for r in case if r["arm"] == "current"]
        base = measurements(baseline)
        for arm in ARMS[1:]:
            experiment = [r for r in case if r["arm"] == arm]
            candidate = measurements(experiment)
            wins = sum(y["total"] < x["total"] for x, y in zip(baseline, experiment, strict=True))
            result.append(
                dict(
                    source=db,
                    size=n,
                    width=w,
                    level=level,
                    arm=arm,
                    base=base,
                    candidate=candidate,
                    wins=wins,
                    failures=failures(base, candidate, wins),
                )
            )
    return result


def qualifies(cells: list[dict], arm: str, level: int) -> bool:
    _check(arm in ARMS[1:] and level in LEVELS)
    selected = [r for r in cells if r["arm"] == arm and r["level"] == level]
    keys = {(r["source"], r["size"], r["width"]) for r in selected}
    return (
        len(selected) == len(keys)
        and keys == set(product(SOURCES, SIZES, WIDTHS))
        and all(not r["failures"] for r in selected)
    )


if __name__ == "__main__":
    data = audit(load())
    cells = compare(data)
    for cell in cells:
        print(_strict(cell))
    print("Passing cells", sum(not c["failures"] for c in cells))
    print("Eligible", [(a, level) for a, level in product(ARMS[1:], LEVELS) if qualifies(cells, a, level)])
    print(
        "Missed and spurious predictions",
        sum(len(r["missed"]) for r in data),
        sum(len(r["spurious"]) for r in data),
    )
