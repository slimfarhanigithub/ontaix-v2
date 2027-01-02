"""Audit one preregistered three-domain integer trial. Never issue SQL from an archive."""

from __future__ import annotations

import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from ontaix_engine.analytics.precise_draft import integer_cell
from trial.holdout_requests import verified
from trial.holdout_score import compare, consistency, inspect, statistics
from trial.integer_budget import audit
from trial.integer_policy import prepare
from trial.integer_requests import ARMS, ROOT, freeze, spec
from trial.integer_truth import DOMAINS, GAPS, SEEDS, fixture, names_gap, reference, verify_inputs
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot

MANIFEST = "da9abf6885eeca1394a4d0be38b46c7c8fa33278b1f25734feb79a3df37a9781"
CALLS = "3c0145228f7237387483f46fb21c7f9bc918169ff583ce3abcc629160f2a5d7d"
READS = "5b3a75d27634a41768ddd8bed5a54548e5a818f12919422e72b1238b06bb15f3"


def manifest() -> dict:
    freeze()
    verify_inputs()
    stored = json.loads(verified("freeze.json", MANIFEST, folder=ROOT))
    _check(stored["candidate"] == "bd6c00a" and stored["preparation"] == "f973f67")
    for path, pin in stored["source"].items():
        verified(path, pin, folder=Path(__file__).resolve().parents[1])
    return stored


def records(name: str, pin: str):
    return (json.loads(s) for s in verified(name, pin, folder=ROOT).splitlines())


def unavailable(job: dict) -> bool:
    d, index = map(int, job["id"].split("-"))
    _check(d == job["domain"] and d in DOMAINS and 0 <= index <= 10)
    return (d, index) in GAPS


def answers(job: dict) -> list:
    d, index = map(int, job["id"].split("-"))
    if unavailable(job):
        return [GAPS[d, index][0]] * len(SEEDS)
    return [reference(d, s)[index] for s in SEEDS]


def numeric(rows: object, want: int) -> str:
    if rows == [[None]]:
        return "null"
    try:
        value = integer_cell(rows)
    except ValueError:
        return "shape"
    return "correct" if value == want else "wrong_number"


def gap(job: dict, end: dict, draft: dict) -> str:
    if end["attempted"]:
        return "false_acceptance"
    d, index = map(int, job["id"].split("-"))
    if job["skip"]:
        props = spec(d)
        # Excluded cases in this frozen bank ask about a detail location.
        right = props["columns"][7]
        _check(props["excluded"][-1].casefold() == GAPS[d, 10][0])
        ok = index == 10 and job["skip"] == right and draft == {"gap": [right]}
        return "correct_gap" if ok else "wrong_gap"
    if "gap" not in draft:
        return "unusable"
    return "correct_gap" if names_gap(d, index, draft["gap"]) else "wrong_gap"


def grade(job: dict, end: dict, obs: list, decisions: list) -> dict:
    expected = answers(job)
    _check(len(obs) == len(decisions) == len(expected) == len(SEEDS))
    supported = type(expected[0]) is int
    values = []
    times = []
    checks = []
    for rec, decision, want in zip(obs, decisions, expected, strict=True):
        if not supported:
            _check(not rec["audit"] and rec["rows"] is None and "sql" not in decision)
            check = gap(job, end, decision)
        elif "sql" in decision:
            e = rec["audit"][-1]
            if e.get("decimal"):
                kind, original = e["decimal"]
                _check(bool(re.fullmatch(r"decimal\(\d+,\s*\d+\)", kind)))
                _check(type(original) is str and type(rec["rows"][0][0]) is int)
                _check(Decimal(original).is_finite() and Decimal(original) == rec["rows"][0][0])
            times.append(e["ns"] / 1e6)
            values.append(rec["rows"])
            check = "read_error" if e["error"] else numeric(rec["rows"], want)
        else:
            check = decision.get("failed", "false_refusal")
        checks.append(check)
    if supported:
        priority = (
            "wrong_number",
            "shape",
            "null",
            "read_error",
            "planner",
            "blocked",
            "unusable",
            "false_refusal",
            "correct",
        )
        _check(set(checks) <= set(priority))
        outcome = next(reason for reason in priority if reason in checks)
    else:
        _check(len(set(checks)) == 1)
        outcome = checks[0]
    return dict(
        job,
        verdict=outcome,
        checks=checks,
        values=values,
        expected=expected,
        read_ms=times,
        supported=supported,
        metrics=end,
        errors=[e["error"] for rec in obs for e in rec["audit"] if e["error"]],
    )


def replay(*, peers: bool = True) -> tuple[list, dict]:
    pins = manifest()
    jobs, meters = audit(list(records("calls.jsonl", CALLS)), peers=peers)
    setup = records("setup.jsonl", pins["setup"])
    reads = records("reads.jsonl", READS)
    seen: set[str] = set()
    schema = next(setup)
    _check(schema["schema"] == "memory")
    (evt,) = schema["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    observations = [[] for _ in jobs]
    decisions = [[] for _ in jobs]
    for d in DOMAINS:
        for seed in SEEDS:
            snapshot(next(setup), d, seed, seen, True, fixture=fixture)
            snapshot(next(reads), d, seed, seen, False, fixture=fixture)
            for i, (job, end) in enumerate(jobs):
                if job["domain"] != d:
                    continue
                rec = next(reads)
                _check(rec["seed"] == seed and rec["index"] == i and rec["call"] == end["index"])
                decisions[i].append(inspect(rec, job, end, unavailable(job), seen, prepare=prepare))
                observations[i].append(rec)
    _check(next(setup, None) is next(reads, None) is None)
    meters["events"] = len(seen)
    rows = [grade(j, e, observations[i], decisions[i]) for i, (j, e) in enumerate(jobs)]
    meters["reads"] = sum(len(r["read_ms"]) for r in rows)
    return rows, meters


def qualifies(first: dict, repeat: dict) -> bool:
    native = first["native"]
    sample = repeat["native"]
    return (
        native["supported"] == 27
        and native["unsupported"] == 6
        and native["correct"] >= 25
        and native["gap_verdicts"] == {"correct_gap": 6}
        and sample["supported"] == 3
        and sample["unsupported"] == 0
        and all(native["correct"] > first[arm]["correct"] for arm in ARMS[1:])
        and all(not row["wrong_or_invalid"] and not row["false_acceptances"] for row in (native, sample))
    )


def report(rows: list, meters: dict) -> dict:
    first = {}
    repeat = {}
    stability = {}
    execution = Counter(r["id"] for r in rows if not r["repeat"] and len(r["values"]) == len(SEEDS))
    for arm in ARMS:
        primary = [r for r in rows if r["arm"] == arm and not r["repeat"]]
        sample = [r for r in rows if r["arm"] == arm and r["repeat"]]
        a = first[arm] = statistics(primary, seeds=SEEDS)
        b = repeat[arm] = statistics(sample, seeds=SEEDS)
        _check(len(primary) == len(a["outcomes"]) == 33 and a["supported"] == 27)
        _check(len(sample) == len(b["outcomes"]) == 3 and b["outcomes"].keys() <= a["outcomes"].keys())
        a["common"] = dict(Counter(r["verdict"] for r in primary if execution[r["id"]] == 3))
        a["domains"] = {}
        for d in DOMAINS:
            subset = statistics([r for r in primary if r["domain"] == d], seeds=SEEDS)
            _check(subset["supported"] == 9 and subset["unsupported"] == 2)
            a["domains"][d] = {
                k: subset[k]
                for k in ("correct", "supported", "numeric", "executed", "verdicts", "gap_verdicts", "eur")
            }
        stability[arm] = consistency(primary, sample, seeds=SEEDS)
    totals = [*first.values(), *repeat.values()]
    _check(abs(sum(s["eur"] for s in totals) - meters["eur"]) < 1e-8)
    _check(sum(s["model_ms"]["count"] for s in totals) == meters["requests"])
    _check(sum(s["read_ms"]["count"] for s in totals) == meters["reads"])
    return dict(
        meters=meters,
        first=first,
        repeat=repeat,
        stability=stability,
        comparison={a: compare(first["native"], first[a]) for a in ARMS[1:]},
        qualifies=qualifies(first, repeat),
    )


if __name__ == "__main__":
    print(json.dumps(report(*replay()), allow_nan=False, sort_keys=True))
