"""Set G7: ten questions that round an average or a share of amounts that can be below 0, by the
builder of the route, written with their references before any of them was drafted and before the
route was run on them.

Six say how a value below 0 is rounded (towards the lower number, towards zero, halves away from
zero); four do not (`SILENT`), and each of those has a reference for a second defensible reading
(`OTHER`): rounded down as towards zero, halves up as towards the higher number, rounded up as
away from zero.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _listed(table: str, column: str, values: tuple[str, ...]) -> str:
    return f"(SELECT * FROM {table} WHERE {column} IN ({','.join(repr(v) for v in values)}))"


_DYES = _listed("portable_51_dye_treatments", "dye_house", ("Amber", "Madder", "Lichen", "Flax"))
_CHECKS = _listed(
    "portable_53_instrument_checks", "network_name", ("Dune", "Marsh", "Ridge", "Prairie", "Estuary")
)
_ROOMS = _listed("portable_81_room_inspections", "wing", ("Garden", "Tower", "Lakeside", "Annex"))
_TESTS = _listed("portable_91_lab_tests", "clinic", ("Northside", "Riverside", "Hillcrest", "Oldtown"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_OPS = (
    "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)


def _trunc(x: str) -> str:
    return f"CAST({x} AS INTEGER)"


def _floor(x: str) -> str:
    return (
        f"(CASE WHEN {x} < CAST({x} AS INTEGER) THEN CAST({x} AS INTEGER) - 1 ELSE CAST({x} AS INTEGER) END)"
    )


def _ceil(x: str) -> str:
    return (
        f"(CASE WHEN {x} > CAST({x} AS INTEGER) THEN CAST({x} AS INTEGER) + 1 ELSE CAST({x} AS INTEGER) END)"
    )


def _away(x: str) -> str:
    """Up in size: towards the higher number above 0, towards the lower below it."""
    return f"(CASE WHEN {x} >= 0 THEN {_ceil(x)} ELSE {_floor(x)} END)"


def _half_away(x: str) -> str:
    return f"(CASE WHEN {x} >= 0 THEN CAST({x} + 0.5 AS INTEGER) ELSE CAST({x} - 0.5 AS INTEGER) END)"


def _half_up(x: str) -> str:
    return _floor(f"({x} + 0.5)")


def _average(rounding, source: str, value: str, test: str) -> str:
    x = f"(SELECT AVG(CAST({value} AS REAL)) FROM {source} WHERE {test})"
    return f"SELECT COALESCE({rounding(x)}, 0)"


def _share(rounding, source: str, value: str, test: str) -> str:
    part = f"(SELECT SUM(CASE WHEN {test} THEN {value} ELSE 0 END) FROM {source})"
    whole = f"(SELECT SUM({value}) FROM {source})"
    x = f"(100.0 * {part} / {whole})"
    return f"SELECT COALESCE(CASE WHEN {whole} = 0 THEN 0 ELSE {rounding(x)} END, 0)"


SET_G7: tuple[Case, ...] = (
    Case(
        "G7-1",
        "textile",
        "calc",
        "What is the average dye cost in cents per Bleached treatment, rounded down to a "
        "whole cent? Answer 0 "
        "if there is none.",
        "",
        _average(_floor, _DYES, "dye_cost_cents", "process_code = 'B'"),
    ),
    Case(
        "G7-2",
        "textile",
        "calc",
        "What is the average dye cost in cents per Bleached treatment, rounded down to a whole cent, towards "
        "the lower number when the average is negative? Answer 0 if there is none.",
        "",
        _average(_floor, _DYES, "dye_cost_cents", "process_code = 'B'"),
    ),
    Case(
        "G7-3",
        "textile",
        "calc",
        "What is the average dye cost in cents per Fixed treatment, rounded towards zero to a whole cent? "
        "Answer 0 if there is none.",
        "",
        _average(_trunc, _DYES, "dye_cost_cents", "process_code = 'X'"),
    ),
    Case(
        "G7-4",
        "weather",
        "calc",
        "What is the average adjustment in cents per Drift check, rounded to the nearest whole cent with "
        "halves rounded up? Answer 0 if there is none.",
        "",
        _average(_half_away, _CHECKS, "adjustment_cents", "diagnosis_code = 'D'"),
    ),
    Case(
        "G7-5",
        "weather",
        "calc",
        "What is the average adjustment in cents per Leak check, rounded to the nearest "
        "whole cent with halves "
        "away from zero, a negative average included? Answer 0 if there is none.",
        "",
        _average(_half_away, _CHECKS, "adjustment_cents", "diagnosis_code = 'W'"),
    ),
    Case(
        "G7-6",
        "hotel",
        "calc",
        "What is the average repair cost in cents per Minor issue inspection, rounded down "
        "to a whole cent? A "
        "negative average is rounded down to the lower whole number. Answer 0 if there is none.",
        "",
        _average(_floor, _ROOMS, "repair_cost_cents", "result_code = 'M'"),
    ),
    Case(
        "G7-7",
        "clinic",
        "calc",
        "What share of all fee cents came from Abnormal tests, as a whole percent rounded "
        "down? Fees count as "
        "written, and the answer is 0 if the fees add up to 0.",
        "",
        _share(_floor, _TESTS, "fee_cents", "result_code = 'A'"),
    ),
    Case(
        "G7-8",
        "maintenance",
        "calc",
        "What is the average charge in cents per Completed operation, rounded towards zero to a whole cent? "
        "Answer 0 if there is none.",
        "",
        _average(_trunc, _OPS, "charge_cents", "outcome_code = 'C'"),
    ),
    Case(
        "G7-9",
        "library",
        "calc",
        "What is the average fine in cents per Lost loan, rounded up to a whole cent? "
        "Answer 0 if there is none.",
        "",
        _average(_ceil, _LOANS, "fine_cents", "status_code = 'X'"),
    ),
    Case(
        "G7-10",
        "parcel",
        "calc",
        "What is the average surcharge in cents per Returned scan, rounded up to the higher whole cent, also "
        "when the average is negative? Answer 0 if there is none.",
        "",
        _average(_ceil, _SCANS, "surcharge_cents", "status_code = 'R'"),
    ),
)
SILENT = ("G7-1", "G7-4", "G7-7", "G7-9")
OTHER: dict[str, str] = {
    "G7-1": _average(_trunc, _DYES, "dye_cost_cents", "process_code = 'B'"),
    "G7-4": _average(_half_up, _CHECKS, "adjustment_cents", "diagnosis_code = 'D'"),
    "G7-7": _share(_trunc, _TESTS, "fee_cents", "result_code = 'A'"),
    "G7-9": _average(_away, _LOANS, "fine_cents", "status_code = 'X'"),
}
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "a8bcbc757ae886e894baa7e995a8fe4b6b9c53a470a266d6fbaf4ccb8c448b61"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G7)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g7_holds_ten_calculations_with_references() -> None:
    assert len(SET_G7) == 10 and len({c.key for c in SET_G7}) == 10
    assert set(OTHER) == set(SILENT)


def test_set_g7_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_safe_every_stated_question_is_exact_and_every_silent_one_refused() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="safe")
    for case in SET_G7:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in SILENT:
            assert found.kind == "refused" and found.reasons[0].startswith("negative: "), case.key
        else:
            assert found.kind == "sql" and found.compiled is not None, case.key
            assert judge(found.compiled.sql, case) == "exact", case.key
