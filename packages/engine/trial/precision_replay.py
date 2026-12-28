"""Audit all predeclared SQL controls, including failures, without running any query in Trino."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ontaix_engine.analytics.precise_draft import integer_cell
from trial import precision_ratios as ratios
from trial.holdout_score import numeric
from trial.meter_score import DISTRIBUTED, VALIDATE, verify_event
from trial.postgres_load import _check, _sha
from trial.precision_study import EXTRA, controls, expected, fixture, frozen, inputs
from trial.service_score import _statement
from trial.shape_score import snapshot
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/precise-integers"
CONTROL = "b761607611b79ddb3461d025f968ef89d7bf9e3f6026239578c0efee3f7ced2a"
CORRECTED = "4b0ba7ad5ad262da84061881928adc21f24cb20ef1516a25ddc084de0ea266d0"
BREAK = "11ef2fa5e0f37cd43e02c58fa614ec76a89fcdfe6113761184d03cbe4078dc7f"
LOG = "e36c5343c5f23c8f6943438722288a7f69b4d794060701a8201597b84d909a51"


def verify(row: dict, sql: str, seen: set[str], target: int) -> str:
    audit = iter(row["audit"])
    for prefix in (VALIDATE, DISTRIBUTED):
        event = next(audit)
        verify_event(event, seen, prefix + sql, error=event["error"])
        if event["error"]:
            _check(next(audit, None) is None and row["rows"] is None)
            return "planner"
    event = next(audit)
    _check(set(event["inputs"]) == {"memory"} and next(audit, None) is None)
    verify_event(event, seen, sql, catalogs=tuple(event["inputs"]), error=event["error"])
    if event["error"]:
        _check(row["rows"] == [])
        return "read_error"
    label = numeric(row["rows"], target)
    if label in ("correct", "wrong_number"):
        _check((integer_cell(row["rows"]) == target) == (label == "correct"))
    return label


def _round(corrected: bool, seen: set[str], *, rates: bool = False) -> dict:
    if rates:
        _check(
            corrected
            and ratios.frozen() == "34473fe6afc919f9e764ce9cdc25bcb87623bbfa74ecb41c51c7cc7b76b1f736"
        )
        file, pin = "ratios.jsonl", "bb399f686417531ddfd573c173b2d718ab43f3d74c2e7d426e9a246bd66be025"
    else:
        _check(frozen(corrected=corrected) == (CORRECTED if corrected else CONTROL))
        file, pin = ("controls.jsonl", LOG) if corrected else ("interrupted.jsonl", BREAK)
    text = (ROOT / file).read_text(encoding="utf-8")
    _check(_sha(text) == pin)
    records = iter(json.loads(s) for s in text.splitlines())
    setup = next(records)
    _check(setup["schema"] == "memory")
    prior = len(seen)
    (schema,) = setup["audit"]
    verify_event(schema, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    grouped = {}
    times = []
    summary = Counter()
    for d, s in ratios.inputs() if rates else inputs():
        # Both raw tables were installed before either authorized view.
        row = next(records)
        events = iter(row["audit"])
        for statements in fixture(d, s)[1]:
            for sql, prefix in statements[:-3]:
                _statement(events, seen, sql, prefix)
        snapshot(dict(row, audit=list(events)), d, s, seen, False, fixture=fixture)
        targets = ratios.targets(d, s) if rates else expected(d, s)
        queries = ratios.controls(d, s in EXTRA) if rates else controls(d, s in EXTRA, corrected=corrected)
        for key, sql in queries.items():
            row = next(records)
            if not corrected and (d, s, key) == (37, 0, "37-17"):
                _check(row == dict(domain=37, seed=0, key=key, interrupted=True, audit=[]))
                _check(next(records, None) is None)
                return dict(
                    events=len(seen) - prior,
                    timings_ms=_timings(times),
                    summary=dict(summary),
                    items=grouped,
                    stopped=row,
                )
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key))
            verdict = verify(row, sql, seen, targets[key])
            summary[verdict] += 1
            if len(row["audit"]) == 3:
                times.append(row["audit"][-1]["ns"] / 1e6)
            dest = grouped.setdefault(key, dict(correct=0, results=[]))
            dest["correct"] += int(verdict == "correct")
            dest["results"].append(
                dict(
                    seed=s,
                    verdict=verdict,
                    want=targets[key],
                    actual=row["rows"],
                    error=row["audit"][-1]["error"],
                )
            )
    _check(next(records, None) is None)
    _check(corrected)
    return dict(events=len(seen) - prior, timings_ms=_timings(times), summary=dict(summary), items=grouped)


def replay() -> dict:
    seen: set[str] = set()
    return dict(
        interrupted=_round(False, seen), followup=_round(True, seen), rates=_round(True, seen, rates=True)
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
