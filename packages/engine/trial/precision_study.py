"""Evaluate preserved drafts and separately authored controls on synthetic releases."""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

from ontaix_engine.analytics.ranked_window import compile_window
from trial.holdout_data import DOMAINS, SEEDS
from trial.holdout_data import fixture as previous
from trial.holdout_policy import screen
from trial.holdout_requests import release
from trial.holdout_score import CALLS, manifest, records
from trial.holdout_truth import parcels, reference, sqlite_answers
from trial.postgres_load import _check, _sha
from trial.precision_examples import EXAMPLES
from trial.precision_inputs import population
from trial.related_fixture import install, scoped
from trial.suggestion_catalog import compact
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

EXTRA = range(5, 16)
WINDOW = dict(
    group="area",
    days=3,
    score="quantity",
    score_codes=["L", "C"],
    value="cents",
    value_codes=["I", "R"],
    best="max",
    tie="earliest",
)
ENTITY = dict(
    group="entity",
    days=7,
    score="cents",
    score_codes=[],
    value="count",
    value_codes=["I", "L"],
    best="min",
    tie="latest",
)
DAILY = dict(
    group="area",
    days=1,
    score="count",
    score_codes=["R"],
    value="quantity",
    value_codes=[],
    best="max",
    tie="latest",
)


def inputs():
    for d in DOMAINS:
        for seed in SEEDS:
            yield d, seed
    for seed in EXTRA:
        yield 34, seed


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    if seed in SEEDS:
        return previous(d, seed)
    _check(d == 34 and seed in EXTRA)
    r = release(d)
    rows = sorted(population(seed - 5))
    _check(len({row[0] for row in rows}) == len(rows))
    for key, entity, day, code, units, cents, note, area, flag in rows:
        _check(type(key) is type(entity) is type(units) is type(cents) is int)
        _check(units >= 0 and day == date.fromisoformat(day).isoformat())
        _check(area in r.permitted_areas and code in dict(r.states).values())
        _check(flag is is_flag(note, r.definition))
    hidden = (0, 1, "2025-01-01", "C", 500, 999999, None, "Excluded", False)
    _check(hidden[7] not in r.permitted_areas)
    parts = install(
        r.table, r.fields, TYPES, [*rows, hidden], scoped(r.fields[7], r.permitted_areas), 8100 + seed
    )
    return (rows,), [parts]


@lru_cache
def retained() -> dict[str, str]:
    manifest()
    calls = list(records("calls.jsonl", CALLS))
    ends = {e["index"]: e for e in calls if e["action"] == "end"}
    stored = {}
    for job in calls:
        if job["action"] != "start" or job["arm"] != "native" or job["id"] not in ("34-04", "34-05"):
            continue
        key = job["id"] + ("-repeat" if job["repeat"] else "")
        _check(key not in stored)
        stored[key] = ends[job["index"]]["reply"]["proposal"]["sql"]
    _check(set(stored) == {"34-04", "34-04-repeat", "34-05"})
    return stored


@lru_cache
def controls(d: int, extra: bool, *, corrected: bool = True) -> dict[str, str]:
    statements = {}
    if not extra:
        statements = {k: v.strip() for k, v in sorted(EXAMPLES.items()) if k.startswith(f"{d}-")}
        # The first coordinator stopped on the reserved CTE name during validation.
        if corrected and "37-17" in statements:
            statements["37-17"] = statements["37-17"].replace("overlaps", "branch_counts")
    if d == 34:
        for key, sql in retained().items():
            statements[key + "/raw"] = sql
            if key.startswith("34-04"):
                # Preserve the superseded percentage formulas and their failures.
                archive = (
                    Path(__file__).resolve().parents[3]
                    / "docs/trials/T-001/precise-integers/first-ratios.json"
                )
                text = archive.read_text(encoding="utf-8")
                _check(_sha(text) == "1a817ca5c1be45da7505bf24a923ad9cc4d51b2d5403dc8e10447da07b26e6d1")
                updated = json.loads(text)[key + "/compiled"]
                _check(updated != sql)
                statements[key + "/compiled"] = updated
        statements["34-05/window"] = compile_window(WINDOW, release(34))
        if extra:
            statements["entity"] = compile_window(ENTITY, release(34))
            statements["daily"] = compile_window(DAILY, release(34))
    _check(bool(statements) and all(screen(sql, d) is None for sql in statements.values()))
    return statements


def variants(rows: list[tuple]) -> tuple[int, int]:
    # Brute force without SQL window functions. Prefer later endpoints on ties.
    units = 0
    count = 0
    for parcel in {r[1] for r in rows}:
        part = [r for r in rows if r[1] == parcel]
        candidates = []
        for end in {date.fromisoformat(r[2]) for r in part}:
            frame = [r for r in part if 0 <= (end - date.fromisoformat(r[2])).days < 7]
            candidates.append(
                (sum(r[5] for r in frame), -end.toordinal(), sum(r[3] in ("I", "L") for r in frame))
            )
        count += min(candidates)[2]
    for hub in {r[7] for r in rows}:
        part = [r for r in rows if r[7] == hub]
        candidates = []
        for day in {r[2] for r in part}:
            same = [r for r in part if r[2] == day]
            candidates.append((sum(r[3] == "R" for r in same), day, sum(r[4] for r in same)))
        units += max(candidates)[2]
    return count, units


@lru_cache
def expected(d: int, seed: int) -> dict[str, int]:
    other = {}
    if seed in EXTRA:
        args, _ = fixture(d, seed)
        truth = parcels(*args)
        _check(truth[4:6] == sqlite_answers(d, args)[4:6])
        a, b = variants(args[0])
        other = {"entity": a, "daily": b}
    else:
        truth = reference(d, seed)
    result = {k: other[k] if k in other else truth[int(k[3:5])] for k in controls(d, seed in EXTRA)}
    _check(all(type(v) is int for v in result.values()))
    return result


def frozen(*, corrected: bool = True) -> str:
    return _sha(
        compact(
            [
                dict(
                    domain=d,
                    seed=s,
                    fixture=fixture(d, s),
                    queries=controls(d, s in EXTRA, corrected=corrected),
                    expected=expected(d, s),
                )
                for d, s in inputs()
            ]
        )
    )
