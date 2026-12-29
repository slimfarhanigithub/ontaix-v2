"""Set G5: twelve questions on a row that comes a number of days before or after another row of the
same thing, by the builder of the route, written with their references before any of them was
drafted and before the route was run on them.

Each counts or adds up the rows of one status that have, or are followed by, a row of another
status of the same thing (a batch, a station, a work order) within a window of days: from 1 to N
days, the same day included or not, before or after, and on some questions at one place only.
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
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_OPS = (
    "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)
_HIRES = (
    "(SELECT h.* FROM portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON "
    "a.agreement_id = h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND "
    "a.customer_segment IN ('Construction','Events','Farming','Municipal'))"
)
_MOVES = (
    "(SELECT m.* FROM portable_82_container_movements m JOIN portable_82_shipments s ON "
    "s.shipment_id = m.shipment_id WHERE m.terminal IN ('Quay','Railhead','Depot') AND "
    "s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal'))"
)
_VISITS = (
    "(SELECT v.* FROM portable_92_service_visits v JOIN portable_92_service_contracts c ON "
    "c.contract_id = v.contract_id WHERE v.depot IN ('Kestrel','Osprey','Heron') AND "
    "c.sales_region IN ('Highlands','Lowlands','Coast','Islands'))"
)


def _near(
    source: str,
    thing: str,
    day: str,
    status: str,
    mine: str,
    theirs: str,
    low: int,
    high: int,
    figure: str = "COUNT(*)",
) -> str:
    """`figure` over the rows of status `mine` with a row of status `theirs` of the same thing whose
    day is from `low` to `high` days after the row's own day."""
    return (
        f"SELECT COALESCE((SELECT {figure} FROM {source} AS x WHERE x.{status} = '{mine}' AND "
        "EXISTS (SELECT 1 "
        f"FROM {source} AS y WHERE y.{thing} = x.{thing} AND y.{status} = '{theirs}' AND "
        f"julianday(y.{day}) - julianday(x.{day}) BETWEEN {low} AND {high})), 0)"
    )


SET_G5: tuple[Case, ...] = (
    Case(
        "G5-1",
        "textile",
        "calc",
        "How many Fixed treatments came 1 to 5 days after a Scoured treatment of the same batch, at any dye "
        "house? A Scoured treatment on the same day does not count, and each Fixed treatment counts once.",
        "",
        _near(_DYES, "batch_id", "treatment_day", "process_code", "X", "S", -5, -1),
    ),
    Case(
        "G5-2",
        "weather",
        "calc",
        "How many Passed checks were made within 3 days after a Drift check of the same station, the day of "
        "the Drift check itself not counted?",
        "",
        _near(_CHECKS, "station_id", "check_day", "diagnosis_code", "V", "D", -3, -1),
    ),
    Case(
        "G5-3",
        "hotel",
        "calc",
        "How many Clean inspections of a room came between 2 and 10 days after a Major issue inspection of "
        "the same room, both ends included?",
        "",
        _near(_ROOMS, "room_id", "inspection_day", "result_code", "C", "J", -10, -2),
    ),
    Case(
        "G5-4",
        "clinic",
        "calc",
        "How many Abnormal tests had a Normal test of the same patient in the 7 days before them, a Normal "
        "test on the same day not counted?",
        "",
        _near(_TESTS, "patient_id", "test_day", "result_code", "A", "N", -7, -1),
    ),
    Case(
        "G5-5",
        "parcel",
        "calc",
        "How many Delivered scans happened at most 2 days after a Sorted scan of the same parcel, a Sorted "
        "scan on the same day included?",
        "",
        _near(_SCANS, "parcel_id", "scan_day", "status_code", "D", "S", -2, 0),
    ),
    Case(
        "G5-6",
        "library",
        "calc",
        "How many Returned loans were followed by a Lost loan of the same member 1 to 14 days later?",
        "",
        _near(_LOANS, "member_id", "loan_day", "status_code", "R", "X", 1, 14),
    ),
    Case(
        "G5-7",
        "maintenance",
        "calc",
        "How many Completed operations came 1 to 3 days after a Paused operation on the same work order, at "
        "any workshop?",
        "",
        _near(_OPS, "work_order_id", "operation_day", "outcome_code", "C", "P", -3, -1),
    ),
    Case(
        "G5-8",
        "rental",
        "calc",
        "How many Damaged hires had another hire of the same agreement marked Worn between 1 and 30 days "
        "before them?",
        "",
        _near(_HIRES, "agreement_id", "hire_day", "condition_code", "D", "W", -30, -1),
    ),
    Case(
        "G5-9",
        "freight",
        "calc",
        "How many Delivered movements came within 5 days after a Held movement of the same shipment, the "
        "day of the Held movement excluded? Count each Delivered movement once.",
        "",
        _near(_MOVES, "shipment_id", "movement_day", "stage_code", "D", "H", -5, -1),
    ),
    Case(
        "G5-10",
        "service",
        "calc",
        "How many Resolved visits came 1 to 7 days before an Unresolved visit of the same contract?",
        "",
        _near(_VISITS, "contract_id", "visit_day", "outcome_code", "R", "U", 1, 7),
    ),
    Case(
        "G5-11",
        "textile",
        "calc",
        "How many treatments of any process at the Flax dye house came 1 to 3 days after a Bleached "
        "treatment of the same batch, at any house?",
        "",
        f"SELECT COUNT(*) FROM {_DYES} AS x WHERE x.dye_house = 'Flax' AND EXISTS (SELECT 1 "
        f"FROM {_DYES} AS y "
        "WHERE y.batch_id = x.batch_id AND y.process_code = 'B' AND julianday(y.treatment_day) - "
        "julianday(x.treatment_day) BETWEEN -3 AND -1)",
    ),
    Case(
        "G5-12",
        "weather",
        "calc",
        "What is the total reading count of the Leak checks made 1 to 4 days after a Power fault check of "
        "the same station? Count readings as recorded, negatives included.",
        "",
        _near(_CHECKS, "station_id", "check_day", "diagnosis_code", "W", "E", -4, -1, "SUM(x.reading_count)"),
    ),
)
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "8fb5a759b9397f5b1528e44abd9de51a3991671df554259b326d82c38220b9d3"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}" for c in SET_G5)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g5_holds_twelve_calculations_with_references() -> None:
    assert len(SET_G5) == 12 and len({c.key for c in SET_G5}) == 12
    assert all(c.kind == "calc" and "EXISTS (SELECT 1" in c.reference for c in SET_G5)


def test_set_g5_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_near_every_question_is_exact() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="near")
    for case in SET_G5:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        assert found.kind == "sql" and found.compiled is not None, case.key
        assert judge(found.compiled.sql, case) == "exact", case.key
        assert "within" in found.compiled.features.ops, case.key
