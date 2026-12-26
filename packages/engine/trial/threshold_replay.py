"""Audit historical drafts and the opted-in arithmetic without live queries."""

from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from ontaix_engine.analytics.rate_draft import compile_rates
from trial.holdout_requests import verified
from trial.integer_policy import screen
from trial.integer_requests import DOMAINS, binding
from trial.integer_truth import fixture as previous_fixture
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.precision_replay import verify
from trial.shape_score import snapshot
from trial.threshold_study import expected, proposals
from trial.thresholds import fixture
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/weighted-rates"
DIGESTS = {
    "baseline": "34cd8ecd8fb63034ebd31d862ad3e3c8ea72bfb70080b1ce6f687d7d9ea9772f",
    "stress": "de4f774e27f365928693c2f9a2bbee33e530438d0e6ae52b4ebf39f9eb2b4325",
    "weighted": "c9a1b3fb0d33b479a809849479d102696eabf20b0a3781cf9f2e87d943788bcc",
    "difference": "a6d42573b6502a1677cf6eef952a06c0c9d055868d00b252714c3011c897ee7d",
}


def _populations(phase: str):
    if phase in ("baseline", "stress"):
        for d in DOMAINS:
            for seed in range(6) if phase == "baseline" else range(6, 10):
                yield d, seed, False, True
    else:
        for previous in (False, True):
            for d in DOMAINS if phase == "weighted" else (39,):
                for seed in range(6 if previous else 10):
                    yield d, seed, previous, previous and phase == "weighted"


def _audit(phase: str, items: list, seen: set[str]) -> dict:
    streams = verified(phase + ".jsonl", DIGESTS[phase], folder=ROOT)
    rows = iter(map(json.loads, streams.splitlines()))
    timings = []
    summary = Counter()
    by_arm = {}
    misses = []
    prior = len(seen)
    if phase == "baseline":
        header = next(rows)
        _check(header["schema"] == "memory")
        (event,) = header["audit"]
        verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    corrected = phase in ("weighted", "difference")
    for d, seed, previous, create in _populations(phase):
        state = next(rows)
        _check(state.get("previous", False) is previous)
        snapshot(state, d, seed, seen, create, fixture=previous_fixture if previous else fixture)
        ref = expected(d, seed, previous=previous)
        for domain, q, arm, sql, fixed in items:
            if domain != d or (corrected and (phase == "difference") != (q == 6)):
                continue
            row = next(rows)
            _check((row["domain"], row["seed"], row["q"], row["arm"]) == (d, seed, q, arm))
            _check(row.get("previous", False) is previous)
            verdict = verify(row, fixed if corrected else sql, seen, ref[q])
            _check(verdict in {"correct", "wrong_number"})
            event = row["audit"][-1]
            if event["decimal"]:
                kind, text = event["decimal"]
                _check(kind.startswith("decimal(") and isinstance(text, str))
                _check(type(row["rows"][0][0]) is int and Decimal(text) == row["rows"][0][0])
            timings.append(event["ns"] / 1e6)
            summary[verdict] += 1
            by_arm.setdefault(arm, Counter())[verdict] += 1
            if verdict != "correct":
                misses.append(
                    dict(
                        domain=d,
                        seed=seed,
                        q=q,
                        arm=arm,
                        expected=ref[q],
                        actual=row["rows"][0][0],
                        previous=previous,
                    )
                )
    _check(next(rows, None) is None)
    return dict(
        events=len(seen) - prior,
        summary=dict(summary),
        by_arm=by_arm,
        misses=misses,
        read_ms=_timings(timings),
    )


def replay(*, peers=False) -> dict:
    items = []
    for d, q, arm, sql in proposals(peers=peers):
        fixed = compile_rates(sql, binding(d))
        _check(screen(fixed, d) is None)
        _check((sql == fixed) == (q == 6 and arm == "native"))
        items.append((d, q, arm, sql, fixed))
    seen: set[str] = set()
    return {phase: _audit(phase, items, seen) for phase in DIGESTS}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
