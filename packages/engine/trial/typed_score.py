"""Offline accounting of both studies. Never executes saved query text."""

from __future__ import annotations

import json
from collections import Counter

from trial import typed_challenge as extra
from trial.postgres_load import _check
from trial.typed_audit import audit_domain, check_calls, fixture, records, replay
from trial.typed_data import inputs
from trial.typed_requests import ARMS, SEEDS
from trial.typed_stats import intervals, metrics

SETUP = "ff4795b98a16ecad288ff2a7566484eb79752a62fbed65be5d91fc36f86e6e1a"
CALLS = "6a90c43966a4c5cab4020fa8cbb06b4ba209ca2f6a0ded85185cee7ff3c6dbf1"
READS = "4ec9cb08ab1055b7dcf4fda72b4dcf0ec7ac4f2d0fed63242cebd349d8284d82"


def follow_up() -> tuple[list[dict], int]:
    seen: set[str] = set()
    setup = records("extra-setup.jsonl", SETUP)
    jobs = extra.schedule()
    ends = check_calls(list(records("extra-calls.jsonl", CALLS)), jobs, extra.render())
    reads = records("extra-reads.jsonl", READS)
    scores = []
    for d in range(20, 24):
        for seed in SEEDS:
            fixture(next(setup), d, seed, seen, True)
        scores.extend(audit_domain(d, reads, seen, ends, jobs))
    _check(next(setup, None) is None and next(reads, None) is None)
    return scores, len(seen)


def common(scores: list[dict]) -> dict:
    answered = Counter(s["id"] for s in scores if s["supported"] and len(s["read_ms"]) == 3)
    return {
        arm: dict(Counter(s["verdict"] for s in scores if s["arm"] == arm and answered[s["id"]] == 4))
        for arm in ARMS
    }


def summarize(scores: list[dict], events: int, arms: tuple[str, ...]) -> dict:
    results = {arm: metrics(scores, arm) for arm in arms}
    domains = {s["domain"] for s in scores}
    return dict(
        events=events,
        source_rows=sum(len(inputs(d, seed)) for d in domains for seed in SEEDS),
        estimates=sum(m["eur"] for m in results.values()),
        paths=results,
    )


def extra_report() -> dict:
    scores, events = follow_up()
    result = summarize(scores, events, ("typed", "guided"))
    _check(result["estimates"] <= 3)
    wins = [
        {s["id"] for s in scores if s["arm"] == arm and s["verdict"] == "correct" and s["strict"]}
        for arm in ("typed", "guided")
    ]
    result["strict_gains"] = sorted(wins[1] - wins[0])
    result["strict_losses"] = sorted(wins[0] - wins[1])
    return result


if __name__ == "__main__":
    scores, events = replay(templates=True)
    main = summarize(scores, events, ARMS)
    main["intervals"] = intervals(scores)
    main["shared_reads"] = common(scores)
    stress = extra_report()
    _check(main["estimates"] + stress["estimates"] <= 12)
    print(json.dumps(dict(primary=main, followup=stress), sort_keys=True, allow_nan=False))
