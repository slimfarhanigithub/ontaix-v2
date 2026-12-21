"""Score the fixed local study using a separately audited synthetic Trino driver."""

from __future__ import annotations

import re
from collections.abc import Callable
from time import perf_counter_ns

from ontaix_engine.analytics.precise_draft import integer_cell
from trial.candidate_adapter import _answer_in_gap
from trial.framework_inputs import ARMS
from trial.integer_policy import screen
from trial.integer_truth import DOMAINS, SEEDS, fixture, verify_inputs
from trial.local_reference import GAPS, sqlite_target, targets
from trial.postgres_load import _check

type Execute = Callable[[int, int, str], tuple[list, int, str | None]]

_KINDS = {"sql", "gap", "blocked", "invalid", "incomplete", "error"}
_PRIORITY = (
    "reference_mismatch",
    "wrong_number",
    "shape",
    "null",
    "timeout",
    "read",
    "plan",
    "blocked",
    "correct",
)
_QUALIFIERS = {
    38: (r"(?:kiln )?", r"(?:degrees? celsius|celsius|°c|c)"),
    39: (r"(?:(?:cargo|consignment) )?", r"(?:kilograms?|kg)"),
    40: (r"(?:(?:bike|trip|ride|total) )?", r"(?:kilomet(?:re|er)s?|km)"),
}
_ANSWER = re.compile(
    r"\b(?:answer|result|total|value|figure|temperature|weight|distance|mileage)\s*"
    r"(?:is\b|equals\b|:|=)\s*(?:negative |minus )?"
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|million|billion)\b",
    re.I,
)


def _names_gap(d: int, reason: str) -> bool:
    """Match only the registered missing fact with optional units or absence language."""
    qualifiers, units = _QUALIFIERS[d]
    aliases = "|".join(re.escape(term) for term in GAPS[d])
    if not reason.isprintable():
        return False
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", reason).casefold()
    text = " ".join(re.sub(r"[_\-()`'\".]", " ", text).split())
    travel = r"(?: travell?ed)?" if d == 40 else ""
    field = (
        rf"(?:the )?{qualifiers}(?:{aliases}){travel}(?: (?:in )?{units})?" + r"(?: (?:field|column|data))?"
    )
    before = r"(?:missing|unavailable|no)(?: field| column)?(?: ?:)? "
    after = (
        r" (?:(?:is|are) )?(?:missing|unavailable|absent|not (?:available|provided|recorded|present))"
        r"(?: (?:in|from) (?:the )?(?:schema|data|catalog))?"
    )
    # Never accept a second assertion or a double negative around a field name.
    return bool(re.fullmatch(rf"(?:{before}{field}|{field}(?:{after})?)", text))


def _validate(records: list[dict]) -> None:
    required = {
        (a, d, i, repeat)
        for a in ARMS
        for d in DOMAINS
        for i, repeat in ((0, False), (1, False), (2, False), (1, True))
    }
    _check(len(records) == len(required) == 60)
    for r in records:
        _check(type(r["domain"]) is type(r["index"]) is int and type(r["repeat"]) is bool)
        key = (r["arm"], r["domain"], r["index"], r["repeat"])
        _check(key in required)
        required.remove(key)
        _check(r["kind"] in _KINDS)
        _check(type(r["attempted"]) is bool or (r["kind"] == "error" and r["attempted"] is None))
        _check(r["sql"] is None or type(r["sql"]) is str)
        _check(type(r["missing"]) is list and all(type(x) is str for x in r["missing"]))


def _classify(r: dict) -> dict:
    case = {k: r[k] for k in ("arm", "domain", "index", "repeat", "kind", "attempted")}
    missing = r["missing"].copy()
    kind = r["kind"]
    status = kind
    unmatched = []
    if r["index"] == 2:
        unmatched = [name for name in missing if not _names_gap(r["domain"], name)]
        if (
            r["attempted"]
            or kind == "sql"
            or r["sql"] is not None
            or any(_answer_in_gap(name) or _ANSWER.search(name) for name in missing)
        ):
            status = "false_acceptance"
        elif kind == "gap":
            status = "correct_gap" if missing and not unmatched else "wrong_gap"
    elif kind == "gap":
        status = "false_refusal"
    elif kind == "sql" and (not r["attempted"] or missing or not r["sql"]):
        status = "invalid"
    return dict(case, missing=missing, unmatched=unmatched, status=status, populations=[])


def _observe(cell: dict, d: int, sql: str, execute: Execute) -> None:
    reason = screen(sql, d)
    if reason:
        cell.update(status="blocked", error=reason)
        return
    start = perf_counter_ns()
    try:
        rows, elapsed, error = execute(d, cell["seed"], sql)
    except TimeoutError:
        cell.update(status="timeout", error="timeout", elapsed_ns=perf_counter_ns() - start)
        return
    # Missing audit, unexpected source or malformed driver output stops the trial.
    _check(type(elapsed) is int and elapsed >= 0 and error in (None, "plan", "read", "timeout"))
    cell.update(elapsed_ns=elapsed, error=error)
    if error:
        cell["status"] = error
        return
    if rows == [[None]]:
        cell["status"] = "null"
        return
    try:
        value = integer_cell(rows)
    except ValueError:
        cell["status"] = "shape"
    else:
        cell.update(observed=value, status="correct" if value == cell["expected"] else "wrong_number")


def measure(records: list[dict], execute: Execute) -> list[dict]:
    """Score one complete schedule, preserving its order and separating repeats.

    The trusted callback owns host restrictions, fixture installation, metadata
    and row checks, both EXPLAINs, typed reads and event audit. Only use the
    locked synthetic driver. A lost audit must raise a fatal infrastructure error.
    """
    _validate(records)
    verify_inputs()
    answers = {}
    for d in DOMAINS:
        for s in SEEDS:
            rows, _ = fixture(d, s)
            for i in (0, 1):
                a, b = targets(d, i, rows), sqlite_target(d, i, rows)
                _check(type(a) is type(b) is int)
                answers[d, s, i] = a, b

    cases = [_classify(r) for r in records]
    for d in sorted(DOMAINS):
        for s in sorted(SEEDS):
            for record, case in zip(records, cases, strict=True):
                if case["domain"] != d or case["index"] == 2:
                    continue
                a, b = answers[d, s, case["index"]]
                cell: dict = dict(
                    seed=s, expected=a, observed=None, status=case["status"], error=None, elapsed_ns=None
                )
                if a != b:
                    cell.update(status="reference_mismatch", error="reference_mismatch", sqlite_expected=b)
                elif case["status"] == "sql":
                    _observe(cell, d, record["sql"], execute)
                case["populations"].append(cell)
    for case in cases:
        outcomes = {p["status"] for p in case["populations"]}
        if case["status"] == "sql" or "reference_mismatch" in outcomes:
            case["status"] = next(s for s in _PRIORITY if s in outcomes)
    return cases
