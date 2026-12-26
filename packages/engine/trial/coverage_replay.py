"""Audit authored controls and retrospectively measure static vetoes. No query execution."""

from __future__ import annotations

import json
from pathlib import Path

from ontaix_engine.analytics.review_planner import propose, review
from trial import composed_score, coverage_controls, coverage_extra, guided_score, ledger_score, shape_score
from trial.coverage_controls import EXTRA, SEEDS, reference, sample, statement
from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.shape_requests import linked, schedule
from trial.suggestion_catalog import compact
from trial.typed_literal import materialize
from trial.typed_requests import release
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/coverage-controls"
PIN = "29447242e1eff82d1332eee0d0466b997637355e96dda88695364184ae6fa657"


EXTRA_PIN = "2faaae647c8938bfa4bd3c0704df5c887efd60e7ec6ee9edce78ea64e099f7bc"


def audit(*, additional: bool = False) -> dict:
    suite = coverage_extra if additional else coverage_controls
    name = "additional.jsonl" if additional else "observations.jsonl"
    raw = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(raw) == (EXTRA_PIN if additional else PIN))
    stream = iter(json.loads(r) for r in raw.splitlines())
    row = next(stream)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    seen: set[str] = set()
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    questions = {j["id"]: j["question"] for j in schedule()}
    values: dict[str, list[int]] = {}
    times = []
    plans = suite.controls()
    for d, keys in suite.KEYS.items():
        statements = {key: statement(d, plans[key]) for key in keys}
        r = linked() if d == 31 else release(d)
        for key in keys:
            q = questions[f"{d}-{key:02}"]
            payload = compact(plans[key])
            answer = propose(q, r, lambda _, payload=payload: payload)
            if answer.query is None:
                raise ValueError("A control was refused")
            _check(answer.calls == 1 and materialize(answer.query) == statements[key])
        for seed in SEEDS + EXTRA:
            inputs, commands = sample(d, seed)
            row = next(stream)
            _check(row["domain"] == d and row["seed"] == seed and row["source"] == _sha(_strict(inputs)))
            events = iter(row["audit"])
            for i, parts in enumerate(commands):
                for stmt, extra in parts[:-2]:
                    _statement(events, seen, stmt, extra)
                _statement(events, seen, *parts[-2], catalogs=("memory",))
                _statement(events, seen, *parts[-1], catalogs=("memory",) * (len(parts) - 3 + i))
            _check(next(events, None) is None)
            expected = reference(d, seed, keys)
            for key in keys:
                rec = next(stream)
                _check(rec["domain"] == d and rec["seed"] == seed and rec["key"] == key)
                events = iter(rec["audit"])
                sources = rec["audit"][-1]["inputs"]
                _check(bool(sources) and set(sources) == {"memory"})
                _statement(events, seen, statements[key], catalogs=tuple(sources))
                _check(next(events, None) is None)
                _check(rec["rows"] == [[expected[key]]] and type(rec["rows"][0][0]) is int)
                values.setdefault(f"{d}-{key:02}", []).append(expected[key])
                times.append(rec["audit"][-1]["ns"] / 1e6)
    _check(next(stream, None) is None and len(times) == (48 if additional else 40))
    return dict(events=len(seen), values=values, ms=_timings(times))


def measure(scores: list[dict]) -> dict:
    cases = [s for s in scores if s["supported"]]
    eligible = [s for s in cases if s["verdict"] in ("correct", "wrong_number", "shape")]
    flags = {}
    retained = []
    misses = []
    for s in eligible:
        r = linked() if s["domain"] == 31 else release(s["domain"])
        plan = s["metrics"]["reply"]["calculation"]
        reply, hint = review(s["question"], r, compact(plan))
        if hint:
            _check(reply == {"failed": "coverage"})
            flags[s["id"]] = dict(hint=hint, original=s["verdict"])
        else:
            _check(reply == {"calculation": plan})
            (retained if s["verdict"] == "correct" else misses).append(s["id"])
    exact = sum(s["verdict"] == "correct" for s in cases)
    return dict(
        total=len(cases),
        executed=len(eligible),
        correct=exact,
        lost_correct=exact - len(retained),
        flagged=flags,
        missed=misses,
    )


def report() -> dict:
    result = {"authored": audit()}
    original, _, final, _ = guided_score.replay(peers=False)
    initial, completed, _ = shape_score.replay(peers=False)
    ledger, _ = ledger_score.replay(peers=False)
    for name, rows in [
        ("shape_first", initial),
        ("shape_final", completed),
        ("guided_a", original),
        ("guided_b", final),
        ("ledger", ledger),
    ]:
        result[name] = measure([r for r in rows if r["arm"] == "composed"])
    _, model, _ = composed_score.replay()
    result["composable"] = measure(model)
    return result


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, sort_keys=True))
