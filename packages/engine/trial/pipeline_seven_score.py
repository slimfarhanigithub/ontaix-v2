"""Grade the hosted comparison against the two references, with the admission of this comparison.

The grading is the one of the earlier comparisons: a calculation earns its point only with the
exact integer on all eight primary populations, a named refusal only on a question whose fact
is missing and only without an attempt, and every admitted original calculation meets one
witness population. What differs is what a record holds: up to three calls, their token counts
and their time, and a statement admitted by `pipeline_seven_admission.screen`.
"""

from __future__ import annotations

import re
from time import perf_counter_ns

from ontaix_engine.analytics.precise_draft import integer_cell
from trial import pipeline_seven_admission as admission
from trial import pipeline_seven_model as hosted
from trial.end_score import classify
from trial.end_to_end import ARMS, require
from trial.local_answers import _PRIORITY, Execute
from trial.paired_screen import evaluate
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.portable_replay import order
from trial.portable_requests import _ordered
from trial.portable_score import pairs, scores
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.span_draft_model import EUR_PER_INPUT_TOKEN, EUR_PER_OUTPUT_TOKEN
from trial.suggestion_catalog import compact

_REQUIRED = set(
    "elapsed_ns error kind attempted tokens sql missing digest text_sha finish request calls requests".split()
)
_KINDS = ("sql", "gap", "blocked", "invalid", "incomplete", "error")


def _digest(value: object) -> bool:
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value) is not None


def verify_records(jobs: list[dict], records: list[dict]) -> None:
    """Rebuild the order and match the records before any answer label is considered."""
    require(len(jobs) == len(records) == 90)
    bank = [{k: j[k] for k in ("domain", "index", "question")} for j in jobs[:75:5]]
    require(compact(jobs) == compact(_ordered(bank)))
    first: dict[tuple[str, str], str] = {}
    for j, r in zip(jobs, records, strict=True):
        require(type(r) is dict and _REQUIRED <= set(r) and r.get("job") == _sha(compact(j)))
        for key in ("domain", "index", "repeat", "arm"):
            require(type(j[key]) is type(r.get(key)) and j[key] == r[key])
        require(_digest(r["request"]) and first.setdefault((j["arm"], j["id"]), r["request"]) == r["request"])
        kind, calls = r["kind"], r["calls"]
        require(kind in _KINDS)
        require(type(calls) is int and 0 <= calls <= hosted.CALLS)
        require(type(r["requests"]) is list and len(r["requests"]) == calls)
        require(all(_digest(pin) for pin in r["requests"]) and r["requests"][:1] in ([], [r["request"]]))
        require(type(r["missing"]) is list and bool(r["missing"]) == (kind == "gap"))
        require(all(type(name) is str and name.strip() for name in r["missing"]))
        if kind == "sql":
            require(r["attempted"] is True and type(r["sql"]) is str)
            require(admission.screen(r["sql"], binding(r["domain"])) is None)
        else:
            require(r["sql"] is None)
        if calls:
            require(_counted(r["tokens"], calls) is not None)
        else:
            require(r["tokens"] is None and r["elapsed_ns"] is None)
        if kind == "error":
            require(type(r["error"]) is str and r["error"] and r["attempted"] in (None, True))
            require(all(r[k] is None for k in ("digest", "text_sha", "finish")))
            require("guard_ns" not in r)
            continue
        # Only a position that holds a cut reply can leave its attempt unknown.
        require(type(r["attempted"]) is bool or (r["attempted"] is None and kind == "incomplete"))
        require(r["error"] is None and _digest(r["digest"]))
        require(calls >= 1 and type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
        require((_counted(r["tokens"], calls) or (0, 0))[0] > 0)
        require(type(r.get("guard_ns")) is int and r["guard_ns"] > 0)
        require(_digest(r["text_sha"]) or (kind == "incomplete" and r["text_sha"] is None))


def _counted(tokens: object, calls: int) -> tuple[int, int] | None:
    """The input and output tokens of a record, within the cap of its calls; None for any other value."""
    if type(tokens) is not list or len(tokens) != 2:
        return None
    first, second = tokens
    if type(first) is not int or type(second) is not int or first < 0 or second < 0:
        return None
    return (first, second) if second <= calls * hosted.TOKENS else None


def locked(jobs: list[dict], order_pins: list[str], raw: str, digest: str) -> list[dict]:
    """Bind the saved decision file to the registered first requests for offline replay."""
    import json

    require(_sha(raw) == digest)
    records = list(map(json.loads, raw.splitlines()))
    verify_records(jobs, records)
    require([r["request"] for r in records] == order_pins)
    return records


def observe(cell: dict, d: int, sql: str, execute: Execute) -> None:
    """Read one admitted statement on one population through the caller's read path."""
    if reason := admission.screen(sql, binding(d)):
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


def measure(jobs: list[dict], records: list[dict], gaps: dict, answers: dict, execute: Execute) -> list[dict]:
    """Read only admitted calculations, on every primary population, and classify each position."""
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
                    observe(cell, d, r["sql"], execute)
                case["populations"].append(cell)
    for case in cases:
        cells = case["populations"]
        require(tuple(p["seed"] for p in cells) == (() if case["index"] == 4 else SEEDS))
        if case["status"] == "sql":
            statuses = {p["status"] for p in cells}
            case["status"] = next(s for s in _PRIORITY if s in statuses)
    return cases


def additional(rows: list[dict], extra: dict, execute: Execute) -> list[dict]:
    """Challenge each admitted original calculation once on its witness population, never a
    repeated or a missing-fact question."""
    require(set(extra) == {(d, i, COUNTER) for d in DOMAINS for i in range(4)})
    require(all(type(a) is type(b) is int and a == b != 0 for a, b in extra.values()))
    cells = []
    for d, seed, i, row in order(rows, True):
        cell = dict(
            domain=d,
            index=row["index"],
            arm=row["arm"],
            position=i,
            seed=seed,
            expected=extra[d, row["index"], seed][0],
            observed=None,
            elapsed_ns=None,
            error=None,
        )
        observe(cell, d, row["sql"], execute)
        cells.append(cell)
    return cells


def grade(jobs, rows, gaps, answers, extra, execute: Execute) -> tuple[dict, dict]:
    """Both scoring passes through one read path: the primary populations, then the witnesses."""
    cases = measure(jobs, rows, gaps, answers, execute)
    primary = dict(arms=scores(cases, rows), pairs=pairs(cases), cases=cases)
    return primary, dict(cells=additional(rows, extra, execute))


def euros(tokens: list[int] | None) -> float:
    """What the reported tokens of a record cost."""
    if not tokens:
        return 0.0
    return tokens[0] * EUR_PER_INPUT_TOKEN + tokens[1] * EUR_PER_OUTPUT_TOKEN


def table(rows: list[dict], primary: dict, extra: dict) -> dict:
    """The figures of each configuration: the outcome over the 15 original questions, the
    wrong figures over every read, and the calls, tokens, euros and seconds of all 18 positions."""
    verdict = evaluate(primary, extra)
    out = {}
    for arm in ARMS:
        part = [r for r in rows if r["arm"] == arm]
        first = [r for r in part if not r["repeat"]]
        cases = [c for c in primary["cases"] if c["arm"] == arm]
        cells = [p for c in cases for p in c["populations"]] + [c for c in extra["cells"] if c["arm"] == arm]
        require(len(part) == 18 and len(first) == 15)
        found = verdict["arms"][arm]
        tokens = [r["tokens"] for r in part if r["tokens"]]
        out[arm] = dict(
            correct=found["correct"],
            correct_with_witness=found["including_witness"],
            wrong_figures=found["wrong_figures"],
            attempts_on_missing=found["false_acceptances"],
            unknown_on_missing=found["unknown_attempts"],
            refusals=sum(r["kind"] == "gap" for r in first),
            correct_refusals=primary["arms"][arm]["refusals"],
            invalid=sum(r["kind"] == "invalid" for r in first),
            blocked=sum(r["kind"] == "blocked" for r in first),
            incomplete=sum(r["kind"] == "incomplete" for r in first),
            errors=sum(r["kind"] == "error" for r in first),
            unread_cells=sum(p["status"] in ("plan", "read", "timeout") for p in cells),
            cells_without_figure=sum(p["status"] in ("shape", "null") for p in cells),
            calls=sum(r["calls"] for r in part),
            input_tokens=sum(t[0] for t in tokens),
            output_tokens=sum(t[1] for t in tokens),
            euros=round(sum(euros(t) for t in tokens), 4),
            seconds=round(sum(r["elapsed_ns"] or 0 for r in part) / 1e9, 1),
        )
    return dict(arms=out, criteria=verdict["criteria"], qualifies=verdict["qualifies"])
