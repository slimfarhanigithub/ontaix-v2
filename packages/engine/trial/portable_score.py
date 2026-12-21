"""Grade the portable trial against two references. Replay never executes archived SQL."""

import json
import re
from collections import Counter
from time import perf_counter_ns

from ontaix_engine.analytics.precise_draft import integer_cell
from trial.end_score import classify, timings
from trial.end_to_end import ARMS, require
from trial.local_answers import _PRIORITY, Execute
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import DOMAINS, SEEDS, binding, population
from trial.portable_requests import _ordered
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

_REQUIRED = set("elapsed_ns error kind attempted tokens sql missing digest text_sha finish request".split())


def _digest(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value) is not None


def verify_records(jobs: list[dict], records: list[dict]) -> None:
    """Rebuild the order and match records before considering any answer labels."""
    require(len(jobs) == len(records) == 90)
    bank = [{k: j[k] for k in ("domain", "index", "question")} for j in jobs[:75:5]]
    require(compact(jobs) == compact(_ordered(bank)))
    first = {}
    for j, r in zip(jobs, records, strict=True):
        require(type(r) is dict and _REQUIRED <= set(r) and r.get("job") == _sha(compact(j)))
        for key in ("domain", "index", "repeat", "arm"):
            require(type(j[key]) is type(r.get(key)) and j[key] == r[key])
        require(_digest(r["request"]) and first.setdefault((j["arm"], j["id"]), r["request"]) == r["request"])
        kind = r["kind"]
        require(kind in ("sql", "gap", "blocked", "invalid", "incomplete", "error"))
        require(type(r["missing"]) is list and bool(r["missing"]) == (kind == "gap"))
        require(all(type(name) is str and name.strip() for name in r["missing"]))
        if kind == "sql":
            require(r["attempted"] is True and type(r["sql"]) is str)
            require(screen(r["sql"], binding(r["domain"])) is None)
        else:
            require(r["sql"] is None)
        if kind == "error":
            require(type(r["error"]) is str and r["error"] and r["attempted"] is None)
            require(all(r[k] is None for k in ("digest", "text_sha", "tokens", "finish")))
            ns = r["elapsed_ns"]
            require((ns is None and r["error"] == "lost_in_flight") or (type(ns) is int and ns > 0))
            require("guard_ns" not in r)
            continue
        require(type(r["attempted"]) is bool and r["error"] is None and _digest(r["digest"]))
        require(type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
        require(type(r["tokens"]) is list and len(r["tokens"]) == 2)
        a, b = r["tokens"]
        require(type(a) is int and type(b) is int and 0 < a <= 8192 - 512 and 0 <= b <= 512)
        require(type(r.get("guard_ns")) is int and r["guard_ns"] > 0)
        require(_digest(r["text_sha"]) or (kind == "incomplete" and r["text_sha"] is None))
        require(kind == "incomplete" or r["finish"] == "stop")


def locked(jobs: list[dict], order: list[str], raw: str, digest: str) -> list[dict]:
    """Bind the saved decision file to the pre-inference request order for offline replay."""
    require(_sha(raw) == digest)
    records = list(map(json.loads, raw.splitlines()))
    verify_records(jobs, records)
    require([r["request"] for r in records] == order)
    return records


def _observe(cell, d, sql, execute: Execute):
    if reason := screen(sql, binding(d)):
        cell.update(status="blocked", error=reason)
        return
    start = perf_counter_ns()
    try:
        rows, elapsed, error = execute(d, cell["seed"], sql)
    except TimeoutError:
        cell.update(status="timeout", error="timeout", elapsed_ns=perf_counter_ns() - start)
        return
    require(type(elapsed) is int and elapsed >= 0 and error in (None, "plan", "read", "timeout"))
    cell.update(elapsed_ns=elapsed, error=error)
    if error or rows == [[None]]:
        cell["status"] = error or "null"
        return
    try:
        value = integer_cell(rows)
    except ValueError:
        cell["status"] = "shape"
    else:
        cell.update(observed=value, status="correct" if value == cell["expected"] else "wrong_number")


def measure(jobs, records, gaps, answers, execute: Execute):
    """Execute only admitted numerical proposals via the caller's audited read path."""
    verify_records(jobs, records)
    require(set(gaps) == set(map(str, DOMAINS)))
    for names in gaps.values():
        require(type(names) is list and names and all(type(n) is str and n.strip() for n in names))
    require(set(answers) == {(d, i, s) for d in DOMAINS for i in range(4) for s in SEEDS})
    for key, pair in answers.items():
        require(all(type(n) is int for n in key) and type(pair) in (tuple, list) and len(pair) == 2)
        require(type(pair[0]) is type(pair[1]) is int and pair[0] == pair[1])
    cases = [classify(r, gaps[str(r["domain"])]) for r in records]
    for d in DOMAINS:
        for seed in SEEDS:
            for r, case in zip(records, cases, strict=True):
                if r["domain"] != d or r["index"] == 4:
                    continue
                expected = answers[d, r["index"], seed][0]
                cell = dict(seed=seed, expected=expected, observed=None, status=case["status"])
                cell.update(error=None, elapsed_ns=None)
                if case["status"] == "sql":
                    _observe(cell, d, r["sql"], execute)
                case["populations"].append(cell)
    for case in cases:
        cells = case["populations"]
        require(tuple(p["seed"] for p in cells) == (() if case["index"] == 4 else SEEDS))
        if case["status"] == "sql":
            statuses = {p["status"] for p in cells}
            case["status"] = next(s for s in _PRIORITY if s in statuses)
    return cases


def _reads(cells):
    return sum(c["elapsed_ns"] is not None and c["status"] not in ("plan", "timeout") for c in cells)


def scores(cases, records):
    result = {}
    for arm in ARMS:
        rows = [(c, r) for c, r in zip(cases, records, strict=True) if c["arm"] == arm]
        original = {(c["domain"], c["index"]): (c, r) for c, r in rows if not c["repeat"]}
        repeats = [(c, r) for c, r in rows if c["repeat"]]
        require(len(original) == 15 and len(repeats) == 3)
        counts = Counter(c["status"] for c, _ in original.values())
        first = [p for c, _ in original.values() for p in c["populations"]]
        cells = [p for c, _ in rows for p in c["populations"]]
        require(len(first) == 96 and len(cells) == 120)
        text = same = both = 0
        for c, r in repeats:
            prior, record = original[c["domain"], c["index"]]
            text += int(bool(r["text_sha"]) and r["text_sha"] == record["text_sha"])
            values = [p["observed"] for p in c["populations"]]
            previous = [p["observed"] for p in prior["populations"]]
            same += int(c["status"] == prior["status"] and values == previous)
            both += int(c["status"] == prior["status"] == "correct")
        result[arm] = dict(
            correct=counts["correct"] + counts["correct_gap"],
            numbers=counts["correct"],
            refusals=counts["correct_gap"],
            first_status=dict(counts),
            wrong_cells=sum(p["status"] == "wrong_number" for p in first),
            admitted_on_missing=sum(c["index"] == 4 and r["kind"] == "sql" for c, r in original.values()),
            actual_reads=_reads(cells),
            primary_reads=_reads(first),
            # Timeouts lose credit. A timeout without an audited read stage
            # cannot establish whether a read was issued. Report separately.
            unresolved_timeouts=sum(p["status"] == "timeout" for p in cells),
            rewritten=sum(bool(r.get("rewritten")) for _, r in original.values()),
            repeat_text=text,
            repeat_status_and_values=same,
            correct_twice=both,
            inference=timings(r["elapsed_ns"] for _, r in rows),
            assessment=timings(r.get("guard_ns") for _, r in rows),
            planning_and_read=timings(p["elapsed_ns"] for p in cells),
            input_tokens=sum(r["tokens"][0] for _, r in rows if r["tokens"]),
            output_tokens=sum(r["tokens"][1] for _, r in rows if r["tokens"]),
            unmeasured=sum(r["tokens"] is None for _, r in rows),
        )
    return result


def pairs(cases):
    wins = {arm: set() for arm in ARMS}
    for c in cases:
        if not c["repeat"] and c["status"] in ("correct", "correct_gap"):
            wins[c["arm"]].add((c["domain"], c["index"]))
    native, result = wins.pop("native"), {}
    for arm, peer in wins.items():
        counts = dict(native_only=len(native - peer), peer_only=len(peer - native))
        result[arm] = dict(counts, both=len(native & peer), neither=15 - len(native | peer))
    return result


def replay(jobs, records, gaps, answers, observations) -> dict:
    events = iter(observations)
    seen, active, reads = set(), [], []

    def take() -> dict:
        row = next(events, None)
        if not isinstance(row, dict):
            raise ValueError("Missing audit record")
        return row

    if observations:
        setup = take()
        require(setup["schema"] == "memory")
        (event,) = setup["audit"]
        verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")

    def execute(domain, seed, sql):
        if not active or active[-1] != (domain, seed):
            require((domain, seed) not in active)
            snapshot(take(), domain, seed, seen, True, fixture=population)
            active.append((domain, seed))
        item = take()
        require(item["domain"] == domain and item["seed"] == seed)
        checked = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(checked["verdict"])
        if error != "plan":
            reads.append(item["audit"][-1]["ns"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    cases = measure(jobs, records, gaps, answers, execute)
    require(not list(events) and bool(observations) == bool(active))
    arms = scores(cases, records)
    require(len(reads) == sum(a["actual_reads"] for a in arms.values()))
    counts = dict(actual_reads=len(reads), events=len(seen), populations=len(active))
    return dict(counts, arms=arms, pairs=pairs(cases), cases=cases)
