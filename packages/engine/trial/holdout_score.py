"""Audit one preregistered 64-question comparison and its separate stability sample."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from math import comb, isfinite
from pathlib import Path

from trial.holdout_budget import audit
from trial.holdout_data import DOMAINS, SEEDS, fixture
from trial.holdout_policy import prepare
from trial.holdout_requests import ARMS, PAIRED, spec, verified
from trial.holdout_truth import answers
from trial.meter_score import DISTRIBUTED, VALIDATE, verify_event
from trial.postgres_load import _check, _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.typed_audit import gap_result
from trial.typed_stats import _timings

MANIFEST = "0cac3a40cd7765eb7f6b664eec7f2d43e91f7ccfe016f9635563c3832d8c7d75"
SETUP = "528f08024287d4d8cf0fe7de205be931f69503454a1aac48b164ed7c48500a38"
CALLS = "a8d3d6770c37cc91a355997757468622b1ff59c4e09a42890890a037765c886b"
READS = "dbeea997e2eb29d591f9833f27522df2a9e975d14b4936494941794711607e0d"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def manifest() -> None:
    evidence = json.loads(verified("freeze.json", MANIFEST))
    _check(evidence["registered_revision"] == "119a2df" and evidence["setup_sha256"] == SETUP)
    base = Path(__file__).resolve().parents[1]
    for name, pin in evidence.items():
        if name.endswith(".py"):
            _check(_sha((base / name).read_text(encoding="utf-8")) == pin)


def inspect(rec: dict, job: dict, end: dict, missing: bool, seen: set[str], *, prepare=prepare) -> dict:
    events = iter(rec["audit"])

    def plan(sql):
        for prefix in (VALIDATE, DISTRIBUTED):
            e = next(events)
            verify_event(e, seen, prefix + sql, error=e["error"])
            if e["error"]:
                return "planner"
        return None

    decision = prepare(job, end, missing, plan)
    _check(_sha(compact(decision)) == rec["draft"])
    if "sql" in decision:
        _check(not missing)
        e = next(events)
        _check(set(e["inputs"]) <= {"memory"} and (e["inputs"] or e["error"]))
        if e["error"]:
            _check(
                rec["rows"] == []
                and e["error"]
                in (
                    "DIVISION_BY_ZERO",
                    "NUMERIC_VALUE_OUT_OF_RANGE",
                    "INVALID_CAST_ARGUMENT",
                    "INVALID_FUNCTION_ARGUMENT",
                )
            )
        verify_event(e, seen, decision["sql"], catalogs=tuple(e["inputs"]), error=e["error"])
    else:
        _check(rec["rows"] is None)
    if missing:
        _check(not rec["audit"])
    _check(next(events, None) is None)
    return decision


def numeric(rows: object, want: int) -> str:
    if not (isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list) and len(rows[0]) == 1):
        return "shape"
    value = rows[0][0]
    if value is None:
        return "null"
    if type(value) is not int and not (type(value) is float and isfinite(value) and value.is_integer()):
        return "shape"
    return "correct" if value == want else "wrong_number"


def gap(job: dict, end: dict, draft: dict, term: str) -> str:
    if end["attempted"]:
        return "false_acceptance"
    if job["skip"]:
        d = job["domain"]
        p = spec(d)
        roles = ([p["parent_fields"][3]] if d in PAIRED else []) + [p["columns"][7]]
        location = dict(zip((s.casefold() for s in p["excluded"]), roles, strict=True))
        return "correct_gap" if location.get(term) == job["skip"] else "wrong_gap"
    return gap_result(end["reply"], draft, term)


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
            check = gap(job, end, decision, want)
        elif "sql" in decision:
            e = rec["audit"][-1]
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
    manifest()
    jobs, meters = audit(list(records("calls.jsonl", CALLS)), peers=peers)
    setup = records("setup.jsonl", SETUP)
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
                missing = isinstance(answers(job)[0], str)
                decisions[i].append(inspect(rec, job, end, missing, seen))
                observations[i].append(rec)
    _check(next(setup, None) is next(reads, None) is None)
    meters["events"] = len(seen)
    rows = [grade(j, e, observations[i], decisions[i]) for i, (j, e) in enumerate(jobs)]
    meters["reads"] = sum(len(r["read_ms"]) for r in rows)
    return rows, meters


def statistics(rows: list[dict], *, seeds=SEEDS) -> dict:
    calls = [r["metrics"] for r in rows if not r["skip"]]
    eligible = [r for r in rows if r["supported"]]
    complete = [r for r in eligible if len(r["read_ms"]) == len(seeds)]
    numbers = [r for r in eligible if set(r["checks"]) <= {"correct", "wrong_number"}]
    gaps = [r for r in rows if not r["supported"]]
    success = [r for r in eligible if r["verdict"] == "correct"]
    tokens = {k: sum(c[k] for c in calls) for k in ("input", "cached", "output")}
    eur = (
        (tokens["input"] - tokens["cached"]) * 2.187685
        + tokens["cached"] * 0.218769
        + tokens["output"] * 10.938426
    ) / 1e6
    wrong = [r for r in eligible if any(v in ("wrong_number", "shape", "null") for v in r["checks"])]
    return dict(
        supported=len(eligible),
        correct=len(success),
        accuracy=len(success) / len(eligible) if eligible else None,
        executed=len(complete),
        numeric=len(numbers),
        without_figure=len(eligible) - len(numbers),
        missed_without_invalid=len(eligible) - len(success) - len(wrong),
        wrong_or_invalid=len(wrong),
        verdicts=dict(Counter(r["verdict"] for r in eligible)),
        misses={
            r["id"]: dict(expected=r["expected"], observed=r["values"], checks=r["checks"]) for r in wrong
        },
        unsupported=len(gaps),
        gap_verdicts=dict(Counter(r["verdict"] for r in gaps)),
        false_acceptances=[r["id"] for r in gaps if r["verdict"] == "false_acceptance"],
        skipped=[r["id"] for r in rows if r["skip"]],
        provider_gap_verdicts=dict(Counter(r["verdict"] for r in gaps if not r["skip"])),
        outcomes={r["id"]: r["verdict"] for r in rows},
        by_population=[sum(r["checks"][i] == "correct" for r in eligible) for i in seeds],
        planning_or_read_errors=dict(Counter(e for r in rows for e in r["errors"])),
        blocked=dict(Counter(c["reply"]["rejected"] for c in calls if "rejected" in c["reply"])),
        model_ms=_timings([c["ns"] / 1e6 for c in calls]),
        read_ms=_timings([ms for r in rows for ms in r["read_ms"]]),
        tokens=tokens,
        reasoning_tokens=sum(c["reasoning"] for c in calls)
        if all(c["reasoning"] is not None for c in calls)
        else None,
        empty=sum(c["no_content"] for c in calls),
        incomplete=sum(c["reply"].get("failed") == "incomplete" for c in calls),
        eur=eur,
        eur_per_exact=eur / len(success) if success else None,
    )


def compare(a: dict, b: dict) -> dict:
    x, y = a["outcomes"], b["outcomes"]
    _check(x.keys() == y.keys())
    wins = [k for k in x if x[k] == "correct" and y[k] != "correct"]
    losses = [k for k in y if y[k] == "correct" and x[k] != "correct"]
    size = len(wins) + len(losses)
    p = min(1.0, 2 * sum(comb(size, k) for k in range(min(len(wins), len(losses)) + 1)) / 2**size)
    return dict(wins=wins, losses=losses, paired_p=p)


def qualifies(first: dict, repeat: dict) -> bool:
    native = first["native"]
    return (
        native["supported"] == 64
        and native["unsupported"] == 16
        and native["correct"] >= 58
        and all(native["correct"] > first[arm]["correct"] for arm in ARMS[1:])
        and all(
            not row["wrong_or_invalid"] and not row["false_acceptances"] for row in (native, repeat["native"])
        )
    )


def consistency(primary: list[dict], sample: list[dict], *, seeds=SEEDS) -> dict:
    """Compare verdicts and observed rows. Separate reproducible numbers from paired denials."""
    original = {r["id"]: r for r in primary}
    identical = []
    changes = {}
    vetoes = []
    numeric_pairs = []
    same_numbers = []
    for r in sample:
        key = r["id"]
        old = original[key]
        _check(old["expected"] == r["expected"] and old["skip"] == r["skip"])
        if old["verdict"] == r["verdict"] and old["values"] == r["values"]:
            identical.append(key)
        else:
            changes[key] = [old["verdict"], r["verdict"]]
        if old["verdict"] == r["verdict"] == "blocked":
            vetoes.append(key)
        if all(
            set(item["checks"]) <= {"correct", "wrong_number"} and len(item["checks"]) == len(seeds)
            for item in (old, r)
        ):
            numeric_pairs.append(key)
            if old["values"] == r["values"]:
                same_numbers.append(key)
    return dict(
        identical=identical,
        changes=changes,
        both_vetoed=vetoes,
        both_numeric=numeric_pairs,
        same_numbers=same_numbers,
    )


def report(rows: list, meters: dict) -> dict:
    first = {}
    repeat = {}
    stability = {}
    execution = Counter(r["id"] for r in rows if not r["repeat"] and len(r["values"]) == len(SEEDS))
    for arm in ARMS:
        primary = [r for r in rows if r["arm"] == arm and not r["repeat"]]
        sample = [r for r in rows if r["arm"] == arm and r["repeat"]]
        a = first[arm] = statistics(primary)
        b = repeat[arm] = statistics(sample)
        _check(len(primary) == len(a["outcomes"]) == 80 and a["supported"] == 64)
        _check(len(sample) == len(b["outcomes"]) == 8 and b["outcomes"].keys() <= a["outcomes"].keys())
        a["common"] = dict(Counter(r["verdict"] for r in primary if execution[r["id"]] == 3))
        a["domains"] = {}
        for d in DOMAINS:
            subset = statistics([r for r in primary if r["domain"] == d])
            _check(subset["supported"] == 16 and subset["unsupported"] == 4)
            a["domains"][d] = {
                k: subset[k]
                for k in ("correct", "supported", "numeric", "executed", "verdicts", "gap_verdicts", "eur")
            }
        stability[arm] = consistency(primary, sample)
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
