"""Grade the locked five-way study using two independent references and trusted audited reads."""

from __future__ import annotations

import re
from collections import Counter
from statistics import median

from trial.end_to_end import ARMS, require, schedule
from trial.integer_policy import screen
from trial.integer_truth import DOMAINS, SEEDS, fixture, verify_inputs
from trial.local_answers import _PRIORITY, Execute, _observe
from trial.meter_score import verify_event
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect


def correct_gap(missing: list[str], names: list[str]) -> bool:
    def term(s):
        return " ".join(re.sub(r"[_\-`'()\".]", " ", s.casefold()).split())

    options = "|".join(re.escape(term(n)) for n in names)
    syntax = rf"(?:the )?(?:{options})(?: field| column| data)?"
    pattern = (
        rf"(?:(?:missing|unavailable|no)(?: field| column)?:? {syntax}|{syntax}"
        r"(?: (?:is )?(?:unavailable|missing|not (?:available|provided|present|recorded))"
        r"(?: (?:in|from) (?:the )?(?:data|catalog|schema))?)?)"
    )
    return bool(missing and names) and all(
        t.isprintable() and not re.search(r"[0-9]", t) and re.fullmatch(pattern, term(t)) is not None
        for t in missing
    )


def classify(r: dict, names: list[str]) -> dict:
    case = {k: r[k] for k in ("domain", "index", "repeat", "arm", "kind", "attempted")}
    status = r["kind"]
    if r["index"] == 4:
        if r["attempted"] or status == "sql" or r["sql"] is not None:
            status = "false_acceptance"
        elif status == "gap":
            status = "correct_gap" if correct_gap(r["missing"], names) else "wrong_gap"
    elif status == "gap":
        status = "false_refusal"
    return dict(case, status=status, missing=r["missing"], populations=[])


def rollup(cells: list[dict]) -> str:
    require(tuple(c["seed"] for c in cells) == SEEDS)
    return next(s for s in _PRIORITY if any(c["status"] == s for c in cells))


def verify_records(jobs: list[dict], records: list[dict]):
    require(len(jobs) == len(records) == 90)
    first = {}
    for j, r in zip(jobs, records, strict=True):
        require(r["job"] == _sha(compact(j)))
        require(all(j[k] == r[k] for k in ("domain", "index", "repeat", "arm")))
        require(re.fullmatch(r"[a-f0-9]{64}", r["request"]) is not None)
        require(first.setdefault((j["arm"], j["id"]), r["request"]) == r["request"])
        require(r["kind"] in {"sql", "gap", "blocked", "invalid", "incomplete", "error"})
        if r["kind"] == "error":
            require(bool(r["error"]) and r["attempted"] is None)
        else:
            require(type(r["attempted"]) is bool and r["error"] is None)
            require(type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
            a, b = r["tokens"]
            require(0 < a <= 8192 - 512 and 0 <= b <= 512)
            if r["kind"] != "incomplete":
                require(r["finish"] == "stop")
        require(bool(r["missing"]) == (r["kind"] == "gap"))
        if r["kind"] == "sql":
            require(r["attempted"] and screen(r["sql"], r["domain"]) is None)
        else:
            require(r["sql"] is None)


def measure(bank, records, gaps, answers, execute: Execute):
    verify_records(schedule(bank), records)
    verify_inputs()
    require(set(gaps) == set(map(str, DOMAINS)))
    require(set(answers) == {(d, i, s) for d in DOMAINS for s in SEEDS for i in range(4)})
    require(all(type(x) is int and type(y) is int and x == y for x, y in answers.values()))
    cases = [classify(r, gaps[str(r["domain"])]) for r in records]
    for d in DOMAINS:
        for seed in SEEDS:
            for r, c in zip(records, cases, strict=True):
                if r["domain"] != d or r["index"] == 4:
                    continue
                cell = dict(
                    seed=seed,
                    expected=answers[d, r["index"], seed][0],
                    observed=None,
                    status=c["status"],
                    error=None,
                    elapsed_ns=None,
                )
                if c["status"] == "sql":
                    _observe(cell, d, r["sql"], execute)
                c["populations"].append(cell)
    for c in cases:
        if c["status"] == "sql":
            c["status"] = rollup(c["populations"])
    return cases


def timings(ns):
    ms = sorted(t / 1_000_000 for t in ns if t is not None)
    if not ms:
        return None
    return dict(n=len(ms), median_ms=round(median(ms), 2), p95_ms=round(ms[(95 * len(ms) - 1) // 100], 2))


def scores(cases, records):
    arms = {}
    for arm in ARMS:
        all_pairs = [(c, r) for c, r in zip(cases, records, strict=True) if c["arm"] == arm]
        original = {(c["domain"], c["index"]): (c, r) for c, r in all_pairs if not c["repeat"]}
        repeat = [(c, r) for c, r in all_pairs if c["repeat"]]
        require(len(original) == 15 and len(repeat) == 3)
        primary = list(original.values())
        stats = Counter(c["status"] for c, _ in primary)
        cells = [p for c, _ in primary for p in c["populations"]]
        stable_text = both = stable_result = 0
        for c, r in repeat:
            case, record = original[c["domain"], c["index"]]
            stable_text += int(bool(r["text_sha"]) and r["text_sha"] == record["text_sha"])
            stable_result += int(
                case["status"] == c["status"]
                and [p["observed"] for p in case["populations"]] == [p["observed"] for p in c["populations"]]
            )
            both += int(case["status"] == c["status"] == "correct")
        all_cells = [p for c, _ in all_pairs for p in c["populations"]]
        require(len(cells) == 72 and len(all_cells) == 90)
        arms[arm] = dict(
            correct=stats["correct"] + stats["correct_gap"],
            numbers=stats["correct"],
            refusals=stats["correct_gap"],
            first_status=dict(stats),
            wrong_cells=sum(p["status"] == "wrong_number" for p in cells),
            admitted_on_missing=sum(c["index"] == 4 and r["kind"] == "sql" for c, r in primary),
            actual_reads=sum(
                p["elapsed_ns"] is not None and p["status"] not in ("plan", "timeout") for p in all_cells
            ),
            primary_reads=sum(
                p["elapsed_ns"] is not None and p["status"] not in ("plan", "timeout") for p in cells
            ),
            rewritten=sum(bool(r.get("rewritten")) for c, r in primary),
            repeat_text=stable_text,
            repeat_status_and_values=stable_result,
            correct_twice=both,
            inference=timings(r["elapsed_ns"] for c, r in all_pairs),
            assessment=timings(r.get("guard_ns") for c, r in all_pairs),
            planning_and_read=timings(p["elapsed_ns"] for p in all_cells),
            input_tokens=sum(r["tokens"][0] for _, r in all_pairs if r["tokens"]),
            output_tokens=sum(r["tokens"][1] for _, r in all_pairs if r["tokens"]),
            unmeasured=sum(r["tokens"] is None for _, r in all_pairs),
        )
    return arms


def replay(bank, records, gaps, answers, observations):
    events = iter(observations)
    seen = set()
    active = []
    reads = []
    if observations:
        setup = next(events)
        require(setup["schema"] == "memory")
        (event,) = setup["audit"]
        verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")

    def execute(domain, seed, sql):
        if not active or active[-1] != (domain, seed):
            require((domain, seed) not in active)
            snapshot(next(events), domain, seed, seen, True, fixture=fixture)
            active.append((domain, seed))
        item = next(events)
        require(item["domain"] == domain and item["seed"] == seed)
        checked = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(checked["verdict"])
        if error != "plan":
            reads.append(item["audit"][-1]["ns"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    cases = measure(bank, records, gaps, answers, execute)
    require(next(events, None) is None and bool(observations) == bool(active))
    arms = scores(cases, records)
    require(len(reads) == sum(a["actual_reads"] for a in arms.values()))
    return dict(arms=arms, actual_reads=len(reads), events=len(seen), populations=len(active), cases=cases)
