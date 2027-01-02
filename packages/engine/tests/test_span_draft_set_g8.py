"""Set G8: eleven questions on months between two days and the last day of a month, by the builder
of the route, written with their references before any of them was drafted and before the route
was run on them.

Whole months with the month-end rule stated (n months later keeps the day of the month or is the
last day of a shorter month), whole months reached only on the same day of the month, calendar
months, and the last days of a month. Three questions ask for whole months and say nothing of a
month without the day (`SILENT`); each has a second reference for the other rule (`OTHER`).
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _listed(table: str, column: str, values: tuple[str, ...]) -> str:
    return f"(SELECT * FROM {table} WHERE {column} IN ({','.join(repr(v) for v in values)}))"


def _part(day: str, part: str) -> str:
    return f"CAST(STRFTIME('{part}', {day}) AS INTEGER)"


def _length(day: str) -> str:
    y, m = _part(day, "%Y"), _part(day, "%m")
    leap = f"(({y} % 4 = 0 AND {y} % 100 <> 0) OR {y} % 400 = 0)"
    return (
        f"(CASE WHEN {m} = 2 THEN CASE WHEN {leap} THEN 29 ELSE 28 END "
        f"WHEN {m} IN (4, 6, 9, 11) THEN 30 ELSE 31 END)"
    )


def _span(a: str, b: str) -> str:
    return f"(({_part(b, '%Y')} * 12 + {_part(b, '%m')}) - ({_part(a, '%Y')} * 12 + {_part(a, '%m')}))"


def _clamped(a: str, b: str) -> str:
    """Whole months: reached on the same day of the month, or on the last day of a shorter month."""
    da, db = _part(a, "%d"), _part(b, "%d")
    return f"(CASE WHEN {da} <= {db} OR {db} = {_length(b)} THEN {_span(a, b)} ELSE {_span(a, b)} - 1 END)"


def _day(a: str, b: str) -> str:
    """Whole months reached only on the same day of the month."""
    return f"(CASE WHEN {_part(a, '%d')} <= {_part(b, '%d')} THEN {_span(a, b)} ELSE {_span(a, b)} - 1 END)"


_HIRES = (
    "(SELECT h.*, a.signed_day FROM portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON "
    "a.agreement_id = h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND a.customer_segment IN "
    "('Construction','Events','Farming','Municipal'))"
)
_OPS = (
    "(SELECT o.*, w.request_day FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)
_MOVES = (
    "(SELECT m.*, s.booking_day FROM portable_82_container_movements m JOIN portable_82_shipments s ON "
    "s.shipment_id = m.shipment_id WHERE m.terminal IN ('Quay','Railhead','Depot') AND s.trade_lane IN "
    "('Atlantic','Pacific','Baltic','Coastal'))"
)
_VISITS = (
    "(SELECT v.*, c.start_day FROM portable_92_service_visits v JOIN portable_92_service_contracts c ON "
    "c.contract_id = v.contract_id WHERE v.depot IN ('Kestrel','Osprey','Heron') AND c.sales_region IN "
    "('Highlands','Lowlands','Coast','Islands'))"
)
_DYES = _listed("portable_51_dye_treatments", "dye_house", ("Amber", "Madder", "Lichen", "Flax"))
_CHECKS = _listed(
    "portable_53_instrument_checks", "network_name", ("Dune", "Marsh", "Ridge", "Prairie", "Estuary")
)
_TESTS = _listed("portable_91_lab_tests", "clinic", ("Northside", "Riverside", "Hillcrest", "Oldtown"))
_ROOMS = _listed("portable_81_room_inspections", "wing", ("Garden", "Tower", "Lakeside", "Annex"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_FIRST_SCAN = f"(SELECT MIN(y.scan_day) FROM {_SCANS} AS y WHERE y.parcel_id = x.parcel_id)"


def _after(source: str, start: str, day: str, test: str, months) -> str:
    """The months from a start day to the day of each row of `test` on or after it, added up."""
    return f"SELECT COALESCE(SUM({months(start, day)}), 0) FROM {source} WHERE {test} AND {day} >= {start}"


def _spans(source: str, thing: str, day: str, months, figure: str = "SUM") -> str:
    """The months from the first to the last day of each thing, then their sum or largest."""
    inner = f"(SELECT MIN({day}) AS a, MAX({day}) AS b FROM {source} GROUP BY {thing})"
    return f"SELECT COALESCE({figure}({months('a', 'b')}), 0) FROM {inner}"


SET_G8: tuple[Case, ...] = (
    Case(
        "G8-1",
        "rental",
        "calc",
        "For every Damaged hire, count the whole months from its agreement's signing day to the hire day, "
        "and add these up. The date n months after the signing day keeps its day of the month, or is the "
        "last day of the month when that month is shorter (31 January plus one month is 28 February). Hires "
        "dated before their signing day take no part.",
        "",
        _after(_HIRES, "signed_day", "hire_day", "condition_code = 'D'", _clamped),
    ),
    Case(
        "G8-2",
        "maintenance",
        "calc",
        "For every Completed operation, count the whole months from its work order's request day to the "
        "operation day, a whole month being reached only on the same day of the month as the request day, "
        "so that a request on 31 January reaches no whole month in February. Add these up; operations dated "
        "before their request day take no part.",
        "",
        _after(_OPS, "request_day", "operation_day", "outcome_code = 'C'", _day),
    ),
    Case(
        "G8-3",
        "freight",
        "calc",
        "For every Delivered movement, count the calendar months from the month of its shipment's booking "
        "day to the month of the movement day, so that 28 March to 2 April is 1, and add these up. Movements "
        "dated before their booking day take no part.",
        "",
        _after(_MOVES, "booking_day", "movement_day", "stage_code = 'D'", lambda a, b: _span(a, b)),
    ),
    Case(
        "G8-4",
        "service",
        "calc",
        "For every Resolved visit, how many whole months had passed since its contract's start day? Add "
        "these up; visits dated before their start day take no part.",
        "",
        _after(_VISITS, "start_day", "visit_day", "outcome_code = 'R'", _clamped),
    ),
    Case(
        "G8-5",
        "textile",
        "calc",
        "For each fabric batch, count the whole months from its first to its last treatment day, n months "
        "after the first day keeping its day of the month or being the last day of a shorter month. What "
        "is the total over all batches?",
        "",
        _spans(_DYES, "batch_id", "treatment_day", _clamped),
    ),
    Case(
        "G8-6",
        "weather",
        "calc",
        "For each weather station, count the calendar months from the month of its first check to the month "
        "of its last check. What is the largest of these numbers?",
        "",
        _spans(_CHECKS, "station_id", "check_day", lambda a, b: _span(a, b), "MAX"),
    ),
    Case(
        "G8-7",
        "clinic",
        "calc",
        "For each patient, how many whole months lie between their first and their last lab test? Give the "
        "total over all patients.",
        "",
        _spans(_TESTS, "patient_id", "test_day", _clamped),
    ),
    Case(
        "G8-8",
        "hotel",
        "calc",
        "How many room inspections took place on the last day of their month?",
        "",
        f"SELECT COUNT(*) FROM {_ROOMS} WHERE {_part('inspection_day', '%d')} = {_length('inspection_day')}",
    ),
    Case(
        "G8-9",
        "library",
        "calc",
        "How many loans fell within the last three days of their month, that is on the last day of the "
        "month or on one of the two days before it?",
        "",
        f"SELECT COUNT(*) FROM {_LOANS} WHERE {_part('loan_day', '%d')} >= {_length('loan_day')} - 2",
    ),
    Case(
        "G8-10",
        "rental",
        "calc",
        "On average, how many whole months after its agreement's signing day did a Worn hire take place, "
        "rounded down? Hires dated before their signing day take no part; answer 0 if there is none.",
        "",
        f"SELECT COALESCE(CAST(AVG({_clamped('signed_day', 'hire_day')}) AS INTEGER), 0) FROM {_HIRES} WHERE "
        "condition_code = 'W' AND hire_day >= signed_day",
    ),
    Case(
        "G8-11",
        "parcel",
        "calc",
        "How many scans took place in a later calendar month than the first scan of their parcel?",
        "",
        f"SELECT COUNT(*) FROM {_SCANS} AS x WHERE {_span(_FIRST_SCAN, 'x.scan_day')} > 0",
    ),
)
SILENT = ("G8-4", "G8-7", "G8-10")
OTHER: dict[str, str] = {
    "G8-4": _after(_VISITS, "start_day", "visit_day", "outcome_code = 'R'", _day),
    "G8-7": _spans(_TESTS, "patient_id", "test_day", _day),
    "G8-10": f"SELECT COALESCE(CAST(AVG({_day('signed_day', 'hire_day')}) AS INTEGER), 0) "
    f"FROM {_HIRES} WHERE "
    "condition_code = 'W' AND hire_day >= signed_day",
}
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "7440acb1d9d20c77c04ba83ed5f538c2201e90c43aab1e3e08d7c26e0fcc7867"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G8)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g8_holds_eleven_calculations_with_references() -> None:
    assert len(SET_G8) == 11 and len({c.key for c in SET_G8}) == 11
    assert set(OTHER) == set(SILENT)


def test_set_g8_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_spans_every_stated_question_is_exact_and_every_silent_one_refused() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="spans")
    for case in SET_G8:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in SILENT:
            assert found.kind != "sql", case.key
        else:
            assert found.kind == "sql" and found.compiled is not None, case.key
            assert judge(found.compiled.sql, case) == "exact", case.key
