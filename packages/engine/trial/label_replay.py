"""Audit pre-planning outcomes and verified counts on authorized scoped releases."""

from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from ontaix_engine.analytics.scoped_labels import checked_labels
from trial.holdout_requests import verified
from trial.integer_policy import screen
from trial.integer_requests import binding, freeze
from trial.label_controls import cases
from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha
from trial.precision_replay import verify
from trial.rank_study import populations
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/scoped-labels"
INPUTS = "247bfa3fdd6894104030657ac890bcd2db58545544d73e74064e3fa2519c536b"
ARCHIVE = "f244a090cd422a15839622b0822ff03ce64c9ffe77498f1062a003f1acae8f4d"


@lru_cache
def decisions(d: int, original: str) -> tuple[str | None, str | None]:
    previous = screen(original, d)
    _check(previous in (None, "closed_value"))
    sql = checked_labels(original, binding(d))
    if sql is not None:
        _check(screen(sql, d) is None and checked_labels(sql, binding(d)) == sql)
    return previous, sql


def fingerprint() -> str:
    freeze()
    records = []
    for bank, fixture, d, seed in populations():
        inputs = fixture(d, seed)
        items = [(c, decisions(d, c.sql)) for c in cases(d, inputs[0])]
        records.append((bank, d, seed, inputs, items))
    return _sha(compact(records))


def replay() -> dict:
    _check(fingerprint() == INPUTS)
    rows = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    header = next(rows)
    _check(header["schema"] == "memory")
    (evt,) = header["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    outcomes = Counter()
    banks = {}
    timings = []
    templates = {}
    for bank, fixture, d, seed in populations():
        state = next(rows)
        _check(state["bank"] == bank)
        snapshot(state, d, seed, seen, True, fixture=fixture)
        data, _ = fixture(d, seed)
        counts = banks.setdefault(bank, Counter())
        for case in cases(d, data):
            row = next(rows)
            _check((row["bank"], row["domain"], row["seed"], row["key"]) == (bank, d, seed, case.name))
            legacy, sql = decisions(d, case.sql)
            expected = case.expected
            before = "blocked" if legacy else "accepted"
            group = "invalid" if expected is None else "valid"
            if sql is None:
                _check(row["audit"] == [] and row["rows"] is None)
                verdict = "blocked"
            else:
                if expected is None:
                    raise ValueError("An invalid label reached planning")
                verdict = verify(row, sql, seen, expected)
                if len(row["audit"]) == 3:
                    timings.append(row["audit"][-1]["ns"] / 1e6)
            key = f"{group}_{before}_to_{verdict}"
            counts[key] += 1
            outcomes[key] += 1
            info = dict(group=group, before=before, original=_sha(case.sql), final=_sha(sql) if sql else None)
            _check(templates.setdefault(case.name, info) == info)
    _check(next(rows, None) is None and len(templates) == 56)
    return dict(
        banks=banks, summary=outcomes, templates=templates, events=len(seen), read_ms=_timings(timings)
    )


if __name__ == "__main__":
    print(json.dumps(replay(), allow_nan=False, sort_keys=True))
