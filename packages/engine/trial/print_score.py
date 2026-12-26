"""Audit without running model calls or executing any saved proposal."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from statistics import median

import sqlglot
from sqlglot import exp

from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.models.catalog import TableRef
from trial import print_holdout as study
from trial import print_retry as retry
from trial.correction_score import cost
from trial.meter_order import ARMS
from trial.meter_score import DISTRIBUTED, VALIDATE, check_call, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.press_math import direct
from trial.press_sqlite import sqlite_answers
from trial.print_edges import CASES, edge_rows
from trial.print_holdout import REF, SEEDS, allowed, inputs, install_sql, metadata_sql, verified
from trial.print_reference import reference, terms
from trial.service_score import _statement
from trial.trino_source import _CORRECTABLE

EDGES = "10eb7b157526b1a935d8556a9444fee0cf17b7f818d9368cf6414415f51f193d"
SETUP = "e307aee87774f82882470dc5432142419607e60b77e87a4c9fee8131f714fd22"
OBSERVED = "b8adbfa308c1e5b1aaf27ecea58b912a8ba668aa683127f6732b0112963460f3"
RETRIES = "f4635c0122e93e820f741409db1f233e6811f5db3bf36e87892e9f6daef45803"
CORRECTED = "616e618a9fa4e228b17b73011852de378e948c25534ec4b5e8ccf29235398f09"


def _check_fixture(seed: int, ref: TableRef, stream: Iterator[dict], seen: set[str], initial: bool) -> str:
    body, ctas, select, view, fetch = install_sql(seed, ref)
    if initial:
        _statement(stream, seen, body, ctas)
    _statement(stream, seen, select, view)
    for sql in (metadata_sql(ref), fetch):
        _statement(stream, seen, sql, catalogs=(ref.source,))
    return _sha(_strict(sorted(inputs(seed, ref))))


def verify_setup(seen: set[str]) -> None:
    setup = iter(json.loads(line) for line in verified("setup.jsonl", SETUP).splitlines())
    for ref in (REF,):
        item = next(setup)
        _check(item["schema"] == ref.source)
        (event,) = item["audit"]
        verify_event(event, seen, f"CREATE SCHEMA {ref.source}.ops", "t001_setup")
    for seed in SEEDS:
        for ref in (REF,):
            item = next(setup)
            stream = iter(item["audit"])
            _check(item["seed"] == seed and item["table"] == ref.qualified)
            _check(item["source"] == _check_fixture(seed, ref, stream, seen, True))
            _check(next(stream, None) is None)
    _check(next(setup, None) is None and len(seen) == 37)


def verify_read(rec: dict, job: dict, reply: dict, seen: set[str]) -> None:
    stream = iter(rec["audit"])

    def plan(sql: str) -> str | None:
        for prefix in (VALIDATE, DISTRIBUTED):
            item = next(stream)
            error = item["error"]
            _check(error is None or error in _CORRECTABLE | {"NOT_SUPPORTED"})
            verify_event(item, seen, prefix + sql, error=error)
            if error:
                return "planner"
        return None

    draft = study.proposal(job, reply, plan)
    _check(_strict(draft) == _strict(rec["draft"]))
    if "sql" in draft:
        sql = draft["sql"]
        _check(allowed(sql) and job["id"].startswith("A"))
        tree = sqlglot.parse_one(sql, read="trino")
        logical = logical_tables(tree)
        sources = tuple(sorted(t.catalog for t in tree.find_all(exp.Table) if id(t) not in logical))
        verify_event(next(stream), seen, sql, catalogs=sources)
    else:
        _check(rec["rows"] is None)
    _check(next(stream, None) is None)


def series(file: str, pin: str) -> list[dict]:
    return [json.loads(line) for line in verified(file, pin).splitlines()]


def read_run(
    seen: set[str], answers: dict[str, list[int]], gaps: dict[str, str], *, correction: bool, templates: bool
) -> list[dict]:
    if correction:
        jobs = retry.schedule()
        events = series("retries.jsonl", RETRIES)
        stream = iter(series("corrected.jsonl", CORRECTED))
        body = study.native_body
        rendered = retry.render() if templates else []
    else:
        jobs = study.schedule()
        events = series("events.jsonl", retry.EVENTS)
        stream = iter(series("observed.jsonl", OBSERVED))
        body = study.native_body
        rendered = study.render() if templates else []
        hashes = [s["prompt_sha256"] for s in events[::2]]
        _check(len(hashes) == 120 and hashes[:60] == hashes[:59:-1] and len(set(hashes)) == 60)
    if templates:
        for req, start in zip(rendered, events[::2], strict=True):
            _check(_sha(_strict(req)) == start["prompt_sha256"])
    for i, (job, start, end) in enumerate(zip(jobs, events[::2], events[1::2], strict=True)):
        check_call(start, end, job, i, body)
        if correction:
            _check(all(start[k] == job[k] for k in ("policy", "origin", "first_sha")))
    groups: list[list[dict]] = [[] for _ in jobs]
    for seed in SEEDS:
        rec = next(stream)
        audit = iter(rec["audit"])
        digest = _check_fixture(seed, REF, audit, seen, False)
        _check(
            rec["seed"] == seed and rec["checked"] == {REF.qualified: digest} and next(audit, None) is None
        )
        for i, job in enumerate(jobs):
            rec = next(stream)
            _check(rec["index"] == i and rec["seed"] == seed)
            verify_read(rec, job, events[2 * i + 1]["reply"], seen)
            groups[i].append(rec)
    _check(next(stream, None) is None)
    scores = []
    for job, end, records in zip(jobs, events[1::2], groups, strict=True):
        draft = records[0]["draft"]
        _check(all(_strict(r["draft"]) == _strict(draft) for r in records))
        key = job["id"]
        result = [r["rows"] for r in records]
        label = verdict(key, draft, result, answers.get(key, []), terms=gaps)
        reply = end["reply"]
        if key in gaps and reply.get("proposal", reply).get("sql"):
            _check(not any(r["audit"] for r in records))
            label = "false_acceptance"
        reads = [r["audit"][-1]["ns"] / 1e6 for r in records if "sql" in draft]
        scores.append(dict(job, verdict=label, read_ms=reads, metrics=end, draft=draft, results=result))
    return scores


def replay(*, templates: bool = False) -> tuple[list[dict], list[dict], int]:
    seen: set[str] = set()
    verify_setup(seen)
    answers, gaps = reference(), terms()
    first = read_run(seen, answers, gaps, correction=False, templates=templates)
    second = read_run(seen, answers, gaps, correction=True, templates=templates)
    _check(cost(first, "metrics") <= 3.00 and cost(second, "metrics") <= 4.70)
    return first, second, len(seen)


def verify_edges(first: list[dict], seen: set[str]) -> list[float]:
    """Keep these post-hoc diagnostics outside the three-population scores."""
    stream = iter(series("edges.jsonl", EDGES))
    rates = [(i, r) for i, r in enumerate(first) if r["id"] in {"A15", "A16"} and "sql" in r["draft"]]
    _check(len(rates) == 8 and all(r["verdict"] == "correct" for _, r in rates))
    times = []
    for seed, expected in CASES.items():
        data = edge_rows(seed)
        truth = direct(data)
        _check(truth == sqlite_answers(data) and truth["A15"] == truth["A16"] == expected)
        setup = next(stream)
        audit = iter(setup["audit"])
        digest = _check_fixture(seed, REF, audit, seen, True)
        _check(setup["seed"] == seed and setup["source"] == digest and next(audit, None) is None)
        for i, job in rates:
            rec = next(stream)
            _check(rec["seed"] == seed and rec["index"] == i and rec["draft"] == job["draft"])
            verify_read(rec, job, job["metrics"]["reply"], seen)
            _check(_strict(rec["rows"]) == _strict([[expected]]))
            times.append(rec["audit"][-1]["ns"] / 1e6)
    _check(next(stream, None) is None)
    return times


def combine(first: list[dict], second: list[dict], policy: str) -> list[dict]:
    """Reuse the original observation exactly once for each deployed path."""
    _check(policy in ("first", "plain", "guided"))
    replacements = {s["origin"]: s for s in second if s["policy"] == policy}
    _check(policy == "first" or len(replacements) * 2 == len(second))
    result = []
    for i, base in enumerate(first):
        final = replacements.get(i, base)
        _check(all(base[k] == final[k] for k in ("arm", "id", "order")))
        calls = [base["metrics"]]
        if final is not base:
            _check(base["verdict"] == "rejected" and not base["read_ms"])
            calls.append(final["metrics"])
        result.append(dict(final, calls=calls))
    _check(set(replacements) <= set(range(len(first))))
    return result


def compare(plain: list[dict], guided: list[dict]) -> dict:
    gains = []
    harms = []
    for a, b in zip(plain, guided, strict=True):
        _check(all(a[k] == b[k] for k in ("arm", "id", "order")))
        if a["verdict"] == b["verdict"]:
            continue
        key = (a["id"], a["order"])
        if b["verdict"] == "correct":
            gains.append(key)
        if a["verdict"] in ("correct", "correct_gap") or b["verdict"] in (
            "shape",
            "wrong_number",
            "false_refusal",
            "false_acceptance",
        ):
            harms.append(key)
    advance = (
        not harms
        and len(gains) >= 3
        and len({k for k, _ in gains}) >= 2
        and {o for _, o in gains} == {"forward", "reverse"}
    )
    return dict(gains=gains, harms=harms, advance=advance)


def common_positions(second: list[dict]) -> set[tuple[str, str]]:
    groups: dict[tuple[str, str], set[str]] = {}
    for s in second:
        groups.setdefault((s["id"], s["order"]), set()).add(s["arm"])
    return {k for k, arms in groups.items() if arms == set(ARMS)}


def metrics(group: list[dict]) -> dict:
    times = [sum(c["ns"] for c in s["calls"]) / 1e6 for s in group]
    reads = [t for s in group for t in s["read_ms"]]
    usage = [{"metrics": c} for s in group for c in s["calls"]]
    return dict(
        counts=dict(Counter(s["verdict"] for s in group)),
        http_ms=[median(times), max(times)],
        select_ms=[median(reads), max(reads)] if reads else None,
        reads=len(reads),
        calls=len(usage),
        tokens=[sum(m["metrics"][k] for m in usage) for k in ("input", "cached", "output")],
        eur=cost(usage, "metrics"),
    )


if __name__ == "__main__":
    first, second, events = replay(templates=True)
    extra = set()
    times = verify_edges(first, extra)
    print("Separate rate checks", len(extra), "events, median and max SELECT ms", median(times), max(times))
    joint = common_positions(second)
    print("Unique events", events, "actual estimated EUR", cost(first + second, "metrics"))
    print("Joint", sorted(joint))
    for arm in ARMS:
        paths = {}
        for policy in ("first", "plain", "guided"):
            sample = [s for s in combine(first, second, policy) if s["arm"] == arm]
            paths[policy] = sample
            paired = [s for s in sample if (s["id"], s["order"]) in joint]
            print(arm, policy, metrics(sample), Counter(s["verdict"] for s in paired))
        print(arm, compare(paths["plain"], paths["guided"]))
