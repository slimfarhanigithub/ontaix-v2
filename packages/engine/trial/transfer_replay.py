"""Reproduce the entire four-domain transfer audit offline, including withheld requests."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

from trial.holdout_requests import ARMS, verified
from trial.holdout_score import consistency
from trial.integer_score import numeric
from trial.meter_score import DISTRIBUTED, VALIDATE, verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_study import (
    DOMAINS,
    SEEDS,
    Attempt,
    Run,
    attempts,
    entries,
    fingerprint,
    fixture,
    targets,
)
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/four-domain-transfer"
PIN = "4ee9d992d3686e43708abd81bfe1ffdf7e9112f49ffe8fb3b75463bee999d30b"
ARCHIVE = "be6610f35e80b2467e3fb57c396427ffc08517c99b3421b7ee6d16551ade019b"


def inspect(row: dict, sql: str, seen: set[str], expected: int) -> dict:
    events = iter(row["audit"])
    rows = row["rows"]
    for prefix in (VALIDATE, DISTRIBUTED):
        plan = next(events)
        verify_event(plan, seen, prefix + sql, error=plan["error"])
        if plan["error"]:
            _check(rows is None and next(events, None) is None)
            return dict(verdict="planner", error=plan["error"], rows=None, read_ms=None)
    read = next(events)
    _check(next(events, None) is None)
    _check(set(read["inputs"]) <= {"memory"} and (read["inputs"] or read["error"]))
    verify_event(read, seen, sql, catalogs=tuple(read["inputs"]), error=read["error"])
    if read["error"]:
        _check(
            rows == []
            and read["error"]
            in (
                "DIVISION_BY_ZERO",
                "NUMERIC_VALUE_OUT_OF_RANGE",
                "INVALID_CAST_ARGUMENT",
                "INVALID_FUNCTION_ARGUMENT",
            )
        )
    if read["decimal"]:
        kind, raw = read["decimal"]
        _check(bool(re.fullmatch(r"decimal\(\d+,\s*\d+\)", kind)) and type(raw) is str)
        [[value]] = rows
        _check(type(value) is int and Decimal(raw).is_finite() and Decimal(raw) == value)
    verdict = "read_error" if read["error"] else numeric(rows, expected)
    return dict(verdict=verdict, error=read["error"], rows=rows, read_ms=read["ns"] / 1e6)


def evaluate(a: Attempt, controls: dict, phase: str, *, seeds=SEEDS, reference=targets) -> dict:
    _check(phase in ("archived", "candidate") and bool(seeds))
    expected = [reference(a.domain, s)[a.position] for s in seeds]
    supported = all(type(n) is int for n in expected)
    _check(supported or (len(set(expected)) == 1 and type(expected[0]) is str))
    status = a.status
    readings = []
    if status == "sql":
        _check(supported)
        if phase == "candidate" and not a.revised:
            status = "blocked"
        else:
            suffix = "-candidate" if phase == "candidate" and a.proposed != a.revised else "-archived"
            readings = controls[a.key + suffix]
            _check(len(readings) == len(seeds))
            flags = {r["verdict"] for r in readings}
            status = next(
                v for v in ("wrong_number", "shape", "null", "read_error", "planner", "correct") if v in flags
            )
    return dict(
        id=f"{a.domain}-{a.position:02}",
        arm=a.arm,
        repeat=a.repeat,
        supported=supported,
        expected=expected,
        verdict=status,
        checks=[r["verdict"] for r in readings] or [status] * len(seeds),
        errors=[r["error"] for r in readings],
        values=[r["rows"] for r in readings],
        read_ms=[r["read_ms"] for r in readings if r["read_ms"] is not None],
    )


def summarize(rows: list[dict], *, seeds=SEEDS) -> dict:
    primary = [r for r in rows if not r["repeat"] and r["supported"]]
    repeated = [r for r in rows if r["repeat"]]
    gaps = [r for r in rows if not r["supported"]]
    _check((len(primary), len(repeated), len(gaps)) == (64, 8, 16))
    return dict(
        first=Counter(r["verdict"] for r in primary),
        repeat=Counter(r["verdict"] for r in repeated),
        unsupported=Counter(r["verdict"] for r in gaps),
        first_cells=Counter(v for r in primary for v in r["checks"]),
        repeat_cells=Counter(v for r in repeated for v in r["checks"]),
        stability=consistency(
            [dict(r, skip=False) for r in primary], [dict(r, skip=False) for r in repeated], seeds=seeds
        ),
        read_ms=_timings([v for r in rows for v in r["read_ms"]]),
    )


def reconcile(
    archive: str,
    *,
    seeds: tuple[int, ...],
    inputs: Callable[[int, int], tuple],
    reference: Callable[[int, int], tuple],
    register: tuple[Attempt, ...],
    runs: tuple[Run, ...],
) -> dict:
    """Check every observation in order against one pinned four-domain study."""
    _check(len(set(seeds)) == len(seeds) > 0)
    _check(len({a.key for a in register}) == len(register) == 264)
    _check(len({r.key for r in runs}) == len(runs))
    stream = iter(map(json.loads, archive.splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    controls: dict[str, list] = {}
    times = []
    for d in DOMAINS:
        for seed in seeds:
            snapshot(next(stream), d, seed, seen, True, fixture=inputs)
            for run in runs:
                if run.attempt.domain != d:
                    continue
                row = next(stream)
                _check(
                    (row["domain"], row["seed"], row["key"]) == (d, seed, run.key)
                    and not row.get("interrupted")
                )
                want = reference(d, seed)[run.attempt.position]
                _check(type(want) is int)
                point = inspect(row, run.sql, seen, want)
                controls.setdefault(run.key, []).append(point)
                if point["read_ms"] is not None:
                    times.append(point["read_ms"])
    _check(next(stream, None) is None)
    cases: dict[str, dict] = {}
    summary = {}
    for phase in ("archived", "candidate"):
        for a in register:
            result = evaluate(a, controls, phase, seeds=seeds, reference=reference)
            cases.setdefault(a.key, {})[phase] = result
        summary[phase] = {
            arm: summarize([c[phase] for c in cases.values() if c[phase]["arm"] == arm], seeds=seeds)
            for arm in ARMS
        }
    return dict(
        events=len(seen),
        controls=sum(map(len, controls.values())),
        read_ms=_timings(times),
        observed=Counter(r["verdict"] for reads in controls.values() for r in reads),
        summary=summary,
        cases=cases,
    )


def replay() -> dict:
    _check(fingerprint() == PIN)
    return reconcile(
        verified("controls.jsonl", ARCHIVE, folder=ROOT),
        seeds=SEEDS,
        inputs=fixture,
        reference=targets,
        register=attempts(),
        runs=entries(),
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
