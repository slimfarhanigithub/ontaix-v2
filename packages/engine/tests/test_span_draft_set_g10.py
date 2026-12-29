"""Set G10: twelve ordered and nested questions, by the builder of the route, written with their
references before any of them was drafted and before the comparison of draft 47 was changed.

Each orders the rows of one thing (a batch, a station, a room) by day and identifier, or nests an
aggregate per thing inside one per group: a running total and the rows after it reaches a bound, a
middle row, the rows after a marked row, a longest run, a comparison with the row before, a gap
between consecutive rows, a position, and a thing or group compared with an average of its kind.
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
_VISITS = (
    "(SELECT v.* FROM portable_92_service_visits v JOIN portable_92_service_contracts c ON "
    "c.contract_id = v.contract_id WHERE v.depot IN ('Kestrel','Osprey','Heron') AND "
    "c.sales_region IN ('Highlands','Lowlands','Coast','Islands'))"
)


def _ordered(source: str, thing: str, day: str, ident: str, extra: str = "") -> str:
    """The rows of each thing with their position, their running values and their count."""
    window = f"PARTITION BY {thing} ORDER BY {day}, {ident}"
    return (
        f"(SELECT x.*, ROW_NUMBER() OVER ({window}) AS pos, COUNT(*) OVER (PARTITION BY {thing}) AS n"
        f"{extra.format(window=window)} FROM {source} AS x)"
    )


SET_G10: tuple[Case, ...] = (
    Case(
        "G10-1",
        "textile",
        "calc",
        "For each fabric batch, put its treatments in order of treatment day, treatments on the same day in "
        "order of their treatment id, and keep a running total of fabric metres, negative metres counted as "
        "written. Count the treatments that come after the first one at which the running total reaches 100 "
        "metres or more, and add these counts over all batches. A batch whose running total never reaches "
        "100 adds nothing.",
        "",
        "WITH r AS "
        + _ordered(
            _DYES, "batch_id", "treatment_day", "treatment_id", ", SUM(fabric_metres) OVER ({window}) AS run"
        )
        + ", f AS (SELECT batch_id, MIN(pos) AS k FROM r WHERE run >= 100 GROUP BY batch_id) "
        "SELECT COUNT(*) FROM r JOIN f ON f.batch_id = r.batch_id WHERE r.pos > f.k",
    ),
    Case(
        "G10-2",
        "weather",
        "calc",
        "For each weather station, put its checks in order of check day, checks on the same day in order of "
        "their check id, and take the reading count of the middle check; when a station has an "
        "even number of "
        "checks, take the earlier of the two middle checks. What is the total of these reading "
        "counts over all "
        "stations?",
        "",
        "WITH r AS "
        + _ordered(_CHECKS, "station_id", "check_day", "check_id")
        + " SELECT COALESCE(SUM(reading_count), 0) FROM r WHERE pos = (n + 1) / 2",
    ),
    Case(
        "G10-3",
        "hotel",
        "calc",
        "For each room, put its inspections in order of inspection day, then inspection id. How many "
        "inspections come after the room's first Major issue inspection in this order, added over all rooms? "
        "A room without a Major issue inspection adds nothing.",
        "",
        "WITH r AS "
        + _ordered(_ROOMS, "room_id", "inspection_day", "inspection_id")
        + ", f AS (SELECT room_id, MIN(pos) AS k FROM r WHERE result_code = 'J' GROUP BY room_id) "
        "SELECT COUNT(*) FROM r JOIN f ON f.room_id = r.room_id WHERE r.pos > f.k",
    ),
    Case(
        "G10-4",
        "clinic",
        "calc",
        "For each patient, put the lab tests in order of test day, then test id, and find the longest run of "
        "Abnormal tests that follow one another in this order with no other test between them. What is the "
        "longest such run over all patients? Answer 0 if there is no Abnormal test.",
        "",
        "WITH r AS "
        + _ordered(_TESTS, "patient_id", "test_day", "test_id")
        + ", a AS (SELECT patient_id, pos - ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY pos) AS grp "
        "FROM r WHERE result_code = 'A') "
        "SELECT COALESCE(MAX(c), 0) FROM (SELECT COUNT(*) AS c FROM a GROUP BY patient_id, grp)",
    ),
    Case(
        "G10-5",
        "parcel",
        "calc",
        "For each parcel, put its scans in order of scan day, then scan id. How many scans "
        "weigh strictly more "
        "grams than the scan just before them in this order, counted over all parcels? A parcel's first scan "
        "has no scan before it and does not count.",
        "",
        "WITH r AS "
        + _ordered(_SCANS, "parcel_id", "scan_day", "scan_id", ", LAG(weight_grams) OVER ({window}) AS prev")
        + " SELECT COUNT(*) FROM r WHERE prev IS NOT NULL AND weight_grams > prev",
    ),
    Case(
        "G10-6",
        "library",
        "calc",
        "For each member, put the loans in order of loan day, then loan id, and take the number of days from "
        "each loan to the next one of the same member, the later day minus the earlier. What is the largest "
        "of these gaps over all members? Answer 0 if no member has two loans.",
        "",
        "WITH r AS "
        + _ordered(_LOANS, "member_id", "loan_day", "loan_id", ", LEAD(loan_day) OVER ({window}) AS nxt")
        + " SELECT COALESCE(MAX(CAST(julianday(nxt) - julianday(loan_day) AS INTEGER)), 0) FROM r "
        "WHERE nxt IS NOT NULL",
    ),
    Case(
        "G10-7",
        "maintenance",
        "calc",
        "For each work order, put its operations in order of operation day, then operation id, and keep a "
        "running total of their charges, negative charges counted as written. How many work orders have a "
        "running total that is below 0 at some point in this order?",
        "",
        "WITH r AS "
        + _ordered(
            _OPS,
            "work_order_id",
            "operation_day",
            "operation_id",
            ", SUM(charge_cents) OVER ({window}) AS run",
        )
        + " SELECT COUNT(DISTINCT work_order_id) FROM r WHERE run < 0",
    ),
    Case(
        "G10-8",
        "rental",
        "calc",
        "For each hire agreement, put its hires in order of hire day, then hire id, numbering them from 1. "
        "For the agreements with at least one Damaged hire, take the number of the first "
        "Damaged hire, and add "
        "these numbers over those agreements.",
        "",
        "WITH r AS "
        + _ordered(_HIRES, "agreement_id", "hire_day", "hire_id")
        + " SELECT COALESCE(SUM(k), 0) FROM (SELECT MIN(pos) AS k FROM r WHERE condition_code = 'D' "
        "GROUP BY agreement_id)",
    ),
    Case(
        "G10-9",
        "service",
        "calc",
        "For each service contract, work out the average number of parts over all its visits, exactly and "
        "without rounding. How many visits used strictly more parts than the average of their own contract?",
        "",
        f"SELECT COUNT(*) FROM {_VISITS} AS x WHERE x.parts_count * (SELECT COUNT(*) FROM {_VISITS} AS y "
        f"WHERE y.contract_id = x.contract_id) > (SELECT SUM(y.parts_count) FROM {_VISITS} AS y "
        "WHERE y.contract_id = x.contract_id)",
    ),
    Case(
        "G10-10",
        "textile",
        "calc",
        "Add up the fabric metres of each batch over all its treatments, negative metres counted as written. "
        "How many batches have a total strictly above the average of these batch totals, the average taken "
        "exactly over every batch with a treatment?",
        "",
        f"WITH t AS (SELECT batch_id, SUM(fabric_metres) AS s FROM {_DYES} GROUP BY batch_id) "
        "SELECT COUNT(*) FROM t WHERE s * (SELECT COUNT(*) FROM t) > (SELECT SUM(s) FROM t)",
    ),
    Case(
        "G10-11",
        "weather",
        "calc",
        "For each weather station, put its checks in order of check day, then check id. How many stations "
        "have a Drift check as their second check in this order? A station with a single check "
        "does not count.",
        "",
        "WITH r AS "
        + _ordered(_CHECKS, "station_id", "check_day", "check_id")
        + " SELECT COUNT(*) FROM r WHERE pos = 2 AND diagnosis_code = 'D'",
    ),
    Case(
        "G10-12",
        "clinic",
        "calc",
        "For each patient, put the lab tests in order of test day, then test id. How many tests "
        "come strictly "
        "before the patient's last Normal test in this order, counted over all patients? A patient without a "
        "Normal test adds nothing.",
        "",
        "WITH r AS "
        + _ordered(_TESTS, "patient_id", "test_day", "test_id")
        + ", f AS (SELECT patient_id, MAX(pos) AS k FROM r WHERE result_code = 'N' GROUP BY patient_id) "
        "SELECT COUNT(*) FROM r JOIN f ON f.patient_id = r.patient_id WHERE r.pos < f.k",
    ),
)
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "4ce5bc133d55be6f407f14c5a205f35ae37286956051186e4543e75512ea85f0"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}" for c in SET_G10)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g10_holds_twelve_calculations_with_references() -> None:
    assert len(SET_G10) == 12 and len({c.key for c in SET_G10}) == 12


def test_set_g10_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN
