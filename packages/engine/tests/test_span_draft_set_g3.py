"""Set G3: twenty-two questions that pick a group by a largest or smallest figure over the records
that meet a condition, by the builder of the route, written with their references before any of
them was drafted and before the reader of the rule `groups` was run on them.

The pick is over places, regions or the things the rows belong to; by a total, a count or an
average; the largest or the smallest, the first N, or the highest minus the second highest or the
lowest; ties go to a name or to an identifier; the pick is the answer itself or a filter for a
later step. Seven questions say that only the groups with a matching record take part
(`MATCHED`), seven that every group takes part and one without a matching record counts as 0
(`EVERY`), and eight say neither (`SILENT`). A silent question has two references, one per
reading (`OTHER` holds the reading that counts every group): a figure for it is acceptable only
where both give it on every population. G3-22 says what is answered when nothing matches at all,
the only data on which its two readings differ, so both of its references give the same figures.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

_ROOMS = "(SELECT * FROM portable_81_room_inspections WHERE wing IN ('Garden','Tower','Lakeside','Annex'))"
_WINGS = (
    "(SELECT 'Garden' AS p UNION ALL SELECT 'Tower' UNION ALL SELECT 'Lakeside' UNION ALL SELECT 'Annex')"
)
_TESTS = (
    "(SELECT * FROM portable_91_lab_tests WHERE clinic IN ('Northside','Riverside','Hillcrest','Oldtown'))"
)
_CLINICS = (
    "(SELECT 'Northside' AS p UNION ALL SELECT 'Riverside' UNION ALL SELECT 'Hillcrest' UNION ALL "
    "SELECT 'Oldtown')"
)
_SCANS = "(SELECT * FROM portable_93_parcel_scans WHERE hub IN ('Ashford','Brixham','Corby','Dunmore'))"
_LOANS = "(SELECT * FROM portable_94_book_loans WHERE branch IN ('Central','Harbour','Hillside','Station'))"
_BRANCHES = (
    "(SELECT 'Central' AS p UNION ALL SELECT 'Harbour' UNION ALL SELECT 'Hillside' UNION ALL "
    "SELECT 'Station')"
)
_CHECKS = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
_OPS = (
    "(SELECT o.*, w.service_region, w.authorised_cents, w.request_day FROM "
    "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
    "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_ORDERS = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_SERVICE_REGIONS = (
    "(SELECT 'Iron Valley' AS p UNION ALL SELECT 'Basin' UNION ALL SELECT 'Orchard' UNION ALL SELECT 'Heath')"
)
_HIRES = (
    "(SELECT h.*, a.customer_segment, a.credit_limit_cents, a.signed_day FROM portable_95_equipment_hires h "
    "JOIN portable_95_hire_agreements a ON a.agreement_id = h.agreement_id WHERE h.yard IN "
    "('Quarry','Wharf','Mill') AND a.customer_segment IN ('Construction','Events','Farming','Municipal'))"
)
_AGREEMENTS = (
    "(SELECT * FROM portable_95_hire_agreements WHERE customer_segment IN "
    "('Construction','Events','Farming','Municipal'))"
)
_MOVES = (
    "(SELECT m.*, s.trade_lane, s.insured_cents, s.booking_day FROM portable_82_container_movements m "
    "JOIN portable_82_shipments s ON s.shipment_id = m.shipment_id WHERE m.terminal IN "
    "('Quay','Railhead','Depot') AND s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal'))"
)
_LANES = (
    "(SELECT 'Atlantic' AS p UNION ALL SELECT 'Pacific' UNION ALL SELECT 'Baltic' UNION ALL SELECT 'Coastal')"
)
_YEAR = "request_day BETWEEN '2025-01-01' AND '2025-12-31'"

# Wings by the total repair cost of their Major issue inspections, then the inspections of the wing.
_WING_MATCHED = (
    f"WITH pick AS (SELECT wing AS k FROM {_ROOMS} WHERE result_code = 'J' GROUP BY wing "
    "ORDER BY SUM(repair_cost_cents) DESC, wing ASC LIMIT 1) "
    f"SELECT COUNT(*) FROM {_ROOMS} WHERE wing = (SELECT k FROM pick)"
)
_WING_EVERY = (
    f"WITH pick AS (SELECT w.p AS k FROM {_WINGS} w ORDER BY COALESCE((SELECT SUM(repair_cost_cents) FROM "
    f"{_ROOMS} x WHERE x.wing = w.p AND x.result_code = 'J'), 0) DESC, w.p ASC LIMIT 1) "
    f"SELECT COUNT(*) FROM {_ROOMS} WHERE wing = (SELECT k FROM pick)"
)
# The smallest number of Abnormal tests of one clinic.
_CLINIC_MATCHED = (
    f"SELECT COALESCE(MIN(n), 0) FROM (SELECT COUNT(*) AS n FROM {_TESTS} WHERE result_code = 'A' "
    "GROUP BY clinic)"
)
_CLINIC_EVERY = (
    f"SELECT MIN(n) FROM (SELECT (SELECT COUNT(*) FROM {_TESTS} x WHERE x.clinic = c.p AND "
    f"x.result_code = 'A') AS n FROM {_CLINICS} c)"
)
# Service regions by their work orders of 2025, then all work orders or operations of the region.
_REGION_AVERAGE = (
    f"WITH pick AS (SELECT service_region AS k FROM {_ORDERS} WHERE {_YEAR} GROUP BY service_region "
    "ORDER BY AVG(authorised_cents) DESC, service_region ASC LIMIT 1) "
    f"SELECT COUNT(*) FROM {_OPS} WHERE outcome_code = 'C' AND service_region = (SELECT k FROM pick)"
)
_REGION_COUNT_MATCHED = (
    f"WITH pick AS (SELECT service_region AS k FROM {_ORDERS} WHERE {_YEAR} GROUP BY service_region "
    "ORDER BY COUNT(*) DESC, service_region ASC LIMIT 1) "
    f"SELECT COALESCE(SUM(authorised_cents), 0) FROM {_ORDERS} WHERE service_region = (SELECT k FROM pick)"
)
_REGION_COUNT_EVERY = (
    f"WITH pick AS (SELECT r.p AS k FROM {_SERVICE_REGIONS} r ORDER BY (SELECT COUNT(*) FROM {_ORDERS} x "
    f"WHERE x.service_region = r.p AND x.{_YEAR}) DESC, r.p ASC LIMIT 1) "
    f"SELECT COALESCE(SUM(authorised_cents), 0) FROM {_ORDERS} WHERE service_region = (SELECT k FROM pick)"
)
# Hire agreements by the damage of their Damaged hires, then the credit limit of the agreement.
_AGREEMENT_MATCHED = (
    f"WITH pick AS (SELECT agreement_id AS k FROM {_HIRES} WHERE condition_code = 'D' GROUP BY agreement_id "
    "ORDER BY SUM(damage_cents) DESC, agreement_id ASC LIMIT 1) "
    f"SELECT COALESCE((SELECT credit_limit_cents FROM {_AGREEMENTS} WHERE agreement_id = "
    "(SELECT k FROM pick)), 0)"
)
_AGREEMENT_EVERY = (
    f"WITH pick AS (SELECT a.agreement_id AS k FROM {_AGREEMENTS} a ORDER BY COALESCE((SELECT "
    f"SUM(damage_cents) FROM {_HIRES} x WHERE x.agreement_id = a.agreement_id AND "
    "x.condition_code = 'D'), 0) "
    "DESC, a.agreement_id ASC LIMIT 1) "
    f"SELECT COALESCE((SELECT credit_limit_cents FROM {_AGREEMENTS} WHERE agreement_id = "
    "(SELECT k FROM pick)), 0)"
)
# The three parcels with the most Returned scans, then the weight of all their scans.
_PARCELS_MATCHED = (
    f"WITH pick AS (SELECT parcel_id AS k FROM {_SCANS} WHERE status_code = 'R' GROUP BY parcel_id "
    "ORDER BY COUNT(*) DESC, parcel_id ASC LIMIT 3) "
    f"SELECT COALESCE(SUM(weight_grams), 0) FROM {_SCANS} WHERE parcel_id IN (SELECT k FROM pick)"
)
_PARCELS_EVERY = (
    f"WITH pick AS (SELECT parcel_id AS k FROM {_SCANS} GROUP BY parcel_id "
    "ORDER BY SUM(CASE WHEN status_code = 'R' THEN 1 ELSE 0 END) DESC, parcel_id ASC LIMIT 3) "
    f"SELECT COALESCE(SUM(weight_grams), 0) FROM {_SCANS} WHERE parcel_id IN (SELECT k FROM pick)"
)
# Branches by the smallest total fine of their Overdue loans, then the fines of all their loans.
_BRANCH_MATCHED = (
    f"WITH pick AS (SELECT branch AS k FROM {_LOANS} WHERE status_code = 'O' GROUP BY branch "
    "ORDER BY SUM(fine_cents) ASC, branch ASC LIMIT 1) "
    f"SELECT COALESCE(SUM(fine_cents), 0) FROM {_LOANS} WHERE branch = (SELECT k FROM pick)"
)
_BRANCH_EVERY = (
    f"WITH pick AS (SELECT b.p AS k FROM {_BRANCHES} b ORDER BY COALESCE((SELECT SUM(fine_cents) FROM "
    f"{_LOANS} x WHERE x.branch = b.p AND x.status_code = 'O'), 0) ASC, b.p ASC LIMIT 1) "
    f"SELECT COALESCE(SUM(fine_cents), 0) FROM {_LOANS} WHERE branch = (SELECT k FROM pick)"
)
# Trade lanes by their number of Held movements.
_LANES_MATCHED = (
    f"WITH c AS (SELECT COUNT(*) AS n FROM {_MOVES} WHERE stage_code = 'H' GROUP BY trade_lane) "
    "SELECT COALESCE((SELECT n FROM c ORDER BY n DESC LIMIT 1), 0) - "
    "COALESCE((SELECT n FROM c ORDER BY n DESC LIMIT 1 OFFSET 1), 0)"
)
_LANES_SPREAD_MATCHED = (
    f"WITH c AS (SELECT COUNT(*) AS n FROM {_MOVES} WHERE stage_code = 'H' GROUP BY trade_lane) "
    "SELECT COALESCE(MAX(n) - MIN(n), 0) FROM c"
)
_LANES_SPREAD_EVERY = (
    f"WITH c AS (SELECT (SELECT COUNT(*) FROM {_MOVES} x WHERE x.trade_lane = l.p AND x.stage_code = 'H') "
    f"AS n FROM {_LANES} l) SELECT MAX(n) - MIN(n) FROM c"
)
# The station with the most Drift checks, then the readings of all its checks; 0 without any Drift check.
_STATION_MATCHED = (
    f"WITH pick AS (SELECT station_id AS k FROM {_CHECKS} WHERE diagnosis_code = 'D' GROUP BY station_id "
    "ORDER BY COUNT(*) DESC, station_id ASC LIMIT 1) "
    f"SELECT COALESCE(SUM(reading_count), 0) FROM {_CHECKS} WHERE station_id = (SELECT k FROM pick)"
)
_STATION_EVERY = (
    f"WITH pick AS (SELECT station_id AS k FROM {_CHECKS} GROUP BY station_id "
    "ORDER BY SUM(CASE WHEN diagnosis_code = 'D' THEN 1 ELSE 0 END) DESC, station_id ASC LIMIT 1) "
    f"SELECT CASE WHEN EXISTS (SELECT 1 FROM {_CHECKS} WHERE diagnosis_code = 'D') THEN "
    f"COALESCE((SELECT SUM(reading_count) FROM {_CHECKS} WHERE station_id = (SELECT k FROM pick)), 0) "
    "ELSE 0 END"
)

SET_G3: tuple[Case, ...] = (
    Case(
        "G3-1",
        "hotel",
        "calc",
        "Counting only wings with at least one Major issue inspection, which wing has the largest total "
        "repair cost over its Major issue inspections? A tie goes to the wing whose name comes first "
        "alphabetically. How many inspections, whatever their result, did that wing record? Answer 0 if "
        "no inspection anywhere was a Major issue.",
        "",
        _WING_MATCHED,
    ),
    Case(
        "G3-2",
        "hotel",
        "calc",
        "Take all four wings, a wing without any Major issue inspection counting as 0, and find the one "
        "whose Major issue inspections add up to the largest repair cost; ties go to the wing first in "
        "alphabetical order. How many inspections of any result did that wing record?",
        "",
        _WING_EVERY,
    ),
    Case(
        "G3-3",
        "hotel",
        "calc",
        "Which wing has the largest total repair cost over its Major issue inspections, ties going to the "
        "wing whose name is first alphabetically? How many inspections of any result did that wing record?",
        "",
        _WING_MATCHED,
    ),
    Case(
        "G3-4",
        "clinic",
        "calc",
        "Among the clinics that ran at least one Abnormal test, what is the smallest number of Abnormal "
        "tests run by a single clinic? Answer 0 if no clinic ran an Abnormal test.",
        "",
        _CLINIC_MATCHED,
    ),
    Case(
        "G3-5",
        "clinic",
        "calc",
        "Over the four clinics, a clinic with no Abnormal test counting as 0, what is the smallest number "
        "of Abnormal tests run by a single clinic?",
        "",
        _CLINIC_EVERY,
    ),
    Case(
        "G3-6",
        "clinic",
        "calc",
        "What is the smallest number of Abnormal tests run by a single clinic?",
        "",
        _CLINIC_MATCHED,
    ),
    Case(
        "G3-7",
        "maintenance",
        "calc",
        "Only service regions with a work order requested in 2025 take part: pick the region whose work "
        "orders requested in 2025 have the highest average authorised amount, each work order counted "
        "once and negative amounts as written, ties to the region first alphabetically. How many "
        "Completed operations are there on that region's work orders, whatever year a work order was "
        "requested? Answer 0 if no work order was requested in 2025.",
        "",
        _REGION_AVERAGE,
    ),
    Case(
        "G3-8",
        "maintenance",
        "calc",
        "Consider each of the four service regions; a region with no work order requested in 2025 still "
        "takes part with a count of 0. Which region had the most work orders requested in 2025, ties to "
        "the region first alphabetically? Give the total authorised amount, in cents and negative amounts "
        "as written, of all that region's work orders of any year.",
        "",
        _REGION_COUNT_EVERY,
    ),
    Case(
        "G3-9",
        "maintenance",
        "calc",
        "Which service region had the most work orders requested in 2025, ties to the region first "
        "alphabetically? Give the total authorised amount, in cents and negative amounts as written, of "
        "all that region's work orders of any year.",
        "",
        _REGION_COUNT_MATCHED,
    ),
    Case(
        "G3-10",
        "rental",
        "calc",
        "Among hire agreements that have at least one Damaged hire, take the agreement whose Damaged hires "
        "add up to the largest damage amount, damage credits included as written, ties to the lowest "
        "agreement id. What is that agreement's credit limit in cents? Answer 0 if no hire is Damaged.",
        "",
        _AGREEMENT_MATCHED,
    ),
    Case(
        "G3-11",
        "rental",
        "calc",
        "Every hire agreement takes part, an agreement with no Damaged hire counting as 0: which "
        "agreement's Damaged hires add up to the largest damage amount, damage credits included as "
        "written, ties to the lowest agreement id? Give that agreement's credit limit in cents.",
        "",
        _AGREEMENT_EVERY,
    ),
    Case(
        "G3-12",
        "rental",
        "calc",
        "Which hire agreement's Damaged hires add up to the largest damage amount, damage credits included "
        "as written, ties to the lowest agreement id? Give that agreement's credit limit in cents.",
        "",
        _AGREEMENT_MATCHED,
    ),
    Case(
        "G3-13",
        "parcel",
        "calc",
        "Among parcels with at least one Returned scan, take the three with the most Returned scans, ties "
        "to the lower parcel id, or all of them if fewer than three qualify. What is the total weight in "
        "grams over every scan of those parcels, whatever its status?",
        "",
        _PARCELS_MATCHED,
    ),
    Case(
        "G3-14",
        "parcel",
        "calc",
        "Rank every parcel that has any scan by its number of Returned scans, a parcel with no Returned "
        "scan counting as 0, ties to the lower parcel id, and take the first three. What is the total "
        "weight in grams over every scan of those three parcels, whatever its status?",
        "",
        _PARCELS_EVERY,
    ),
    Case(
        "G3-15",
        "parcel",
        "calc",
        "Which three parcels have the most Returned scans, ties to the lower parcel id? What is the total "
        "weight in grams over every scan of those parcels, whatever its status?",
        "",
        _PARCELS_MATCHED,
    ),
    Case(
        "G3-16",
        "library",
        "calc",
        "Of the branches with at least one Overdue loan, take the branch whose Overdue loans carry the "
        "smallest total fine, fines as written, ties to the branch first alphabetically. What is the total "
        "fine, in cents, of all loans of that branch, whatever their status? Answer 0 if no loan is Overdue.",
        "",
        _BRANCH_MATCHED,
    ),
    Case(
        "G3-17",
        "library",
        "calc",
        "Of all four branches, counting a branch without any Overdue loan as 0, take the one whose Overdue "
        "loans carry the smallest total fine, fines as written, ties to the branch first alphabetically. "
        "What is the total fine, in cents, of all loans of that branch, whatever their status?",
        "",
        _BRANCH_EVERY,
    ),
    Case(
        "G3-18",
        "library",
        "calc",
        "Which branch's Overdue loans carry the smallest total fine, fines as written, ties to the branch "
        "first alphabetically? What is the total fine, in cents, of all loans of that branch, whatever "
        "their status?",
        "",
        _BRANCH_MATCHED,
    ),
    Case(
        "G3-19",
        "freight",
        "calc",
        "Among trade lanes with at least one Held movement, what is the highest number of Held movements "
        "on one lane minus the second highest? If only one lane has a Held movement the second highest is "
        "0, and if no lane has one the answer is 0.",
        "",
        _LANES_MATCHED,
    ),
    Case(
        "G3-20",
        "freight",
        "calc",
        "For each of the four trade lanes, count its Held movements, a lane with none counting as 0. What "
        "is the highest of these four counts minus the lowest?",
        "",
        _LANES_SPREAD_EVERY,
    ),
    Case(
        "G3-21",
        "freight",
        "calc",
        "What is the highest number of Held movements on one trade lane minus the lowest?",
        "",
        _LANES_SPREAD_MATCHED,
    ),
    Case(
        "G3-22",
        "weather",
        "calc",
        "First find the weather station with the most Drift checks, ties to the lowest station id. How many "
        "readings in total were logged on its checks of any diagnosis? If no check anywhere is a Drift "
        "check, answer 0.",
        "",
        _STATION_MATCHED,
    ),
)
MATCHED = ("G3-1", "G3-4", "G3-7", "G3-10", "G3-13", "G3-16", "G3-19")
EVERY = ("G3-2", "G3-5", "G3-8", "G3-11", "G3-14", "G3-17", "G3-20")
SILENT = ("G3-3", "G3-6", "G3-9", "G3-12", "G3-15", "G3-18", "G3-21", "G3-22")
# The reference of a silent question that counts every group, one without a matching record as 0.
OTHER: dict[str, str] = {
    "G3-3": _WING_EVERY,
    "G3-6": _CLINIC_EVERY,
    "G3-9": _REGION_COUNT_EVERY,
    "G3-12": _AGREEMENT_EVERY,
    "G3-15": _PARCELS_EVERY,
    "G3-18": _BRANCH_EVERY,
    "G3-21": _LANES_SPREAD_EVERY,
    "G3-22": _STATION_EVERY,
}
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "4e66434dec0ea171f4d95f0388008a400a8e4b7ca281c832b7f88d21eb68dcda"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G3)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g3_holds_twenty_two_calculations_with_references() -> None:
    assert len(SET_G3) == 22 and len({c.key for c in SET_G3}) == 22
    assert all(c.kind == "calc" and c.reference for c in SET_G3)
    assert sorted((*MATCHED, *EVERY, *SILENT)) == sorted(c.key for c in SET_G3)
    assert set(OTHER) == set(SILENT)


def test_set_g3_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def _outcomes(naming: str) -> dict:
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming=naming)  # type: ignore[arg-type]
    found = {}
    for case in SET_G3:
        r = RELEASES[case.release]
        found[case.key] = path.outcome(case.question, path.model(path.request(case.question, r)), r)
    return found


def test_under_the_request_groups_no_silent_question_gives_a_figure() -> None:
    from tests.span_draft_sets import judge

    found = _outcomes("groups")
    for case in SET_G3:
        outcome = found[case.key]
        if case.key in SILENT:
            assert outcome.kind == "refused", case.key
            assert any(w.startswith("groups: ") for w in outcome.reasons), case.key
            continue
        assert outcome.kind == "sql" and outcome.compiled is not None and not outcome.turned, case.key
        assert judge(outcome.compiled.sql, case) == "exact", case.key


def test_under_the_request_remains_four_silent_questions_gave_a_figure_of_one_reading() -> None:
    from tests.span_draft_sets import truth
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_staged_eval import detail, execute, parent, run

    found = _outcomes("remains")
    admitted = sorted(key for key in SILENT if found[key].kind == "sql")
    assert admitted == ["G3-12", "G3-15", "G3-22", "G3-3", "G3-9"]
    # A Basin work order of 2024 and none of 2025: no region has a work order of 2025, so the
    # reading of the groups with a record picks none (0) and the other picks Basin (500).
    no_2025 = ([detail(1, "2024-03-02", "C", "Pulley", 5, 100)], [parent(1, "2024-03-01", 500, "Basin")])
    for key in admitted:
        case = next(c for c in SET_G3 if c.key == key)
        compiled = found[key].compiled
        assert compiled is not None
        r = RELEASES[case.release]
        populations = [rows for rows, _ in truth(case)] + ([no_2025] if key == "G3-9" else [])
        differs = sum(
            execute(compiled.sql, r, details, parents) != run(OTHER[key], r, details, parents)
            for details, parents in populations
        )
        # The statement gives the figure of the reading of the groups with a record; the other
        # reading gives another figure on some population, except for G3-22, where the two are
        # the same figure.
        assert all(
            execute(compiled.sql, r, details, parents) == run(case.reference, r, details, parents)
            for details, parents in populations
        ), key
        assert (differs > 0) == (key != "G3-22"), key
