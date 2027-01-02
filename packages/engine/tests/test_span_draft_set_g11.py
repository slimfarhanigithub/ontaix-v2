"""Set G11: twelve questions of three families, by the builder of the route, written with their
references before any of them was drafted.

The rank of one named place or region among every listed one by a total; rows within a span that
starts or ends some years or months after a day of the row's own thing, with the rule for a day of
the month that the month reached lacks stated; and a year of a written range picked by a total,
every year of the range taking part, then a figure within that year.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _listed(table: str, column: str, values: tuple[str, ...]) -> str:
    return f"(SELECT * FROM {table} WHERE {column} IN ({','.join(repr(v) for v in values)}))"


def _later(day: str, months: int, rule: str) -> str:
    """The day some months after a day, in SQLite: a day of the month that the month reached lacks
    goes to its last day ("end") or to the first day of the next month ("next")."""
    first = f"date({day}, 'start of month', '{months:+d} months')"
    length = f"CAST(strftime('%d', date({first}, '+1 month', '-1 day')) AS INTEGER)"
    wanted = f"CAST(strftime('%d', {day}) AS INTEGER)"
    lacks = f"date({first}, '+1 month', '-1 day')" if rule == "end" else f"date({first}, '+1 month')"
    kept = f"date({first}, '+' || ({wanted} - 1) || ' days')"
    return f"(CASE WHEN {wanted} <= {length} THEN {kept} ELSE {lacks} END)"


_DYES = _listed("portable_51_dye_treatments", "dye_house", ("Amber", "Madder", "Lichen", "Flax"))
_ROOMS = _listed("portable_81_room_inspections", "wing", ("Garden", "Tower", "Lakeside", "Annex"))
_TESTS = _listed("portable_91_lab_tests", "clinic", ("Northside", "Riverside", "Hillcrest", "Oldtown"))
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_CONTRACTS = _listed(
    "portable_92_service_contracts", "sales_region", ("Highlands", "Lowlands", "Coast", "Islands")
)
_VISITS = (
    "(SELECT v.*, c.start_day FROM portable_92_service_visits v JOIN portable_92_service_contracts c ON "
    "c.contract_id = v.contract_id WHERE v.depot IN ('Kestrel','Osprey','Heron') AND "
    "c.sales_region IN ('Highlands','Lowlands','Coast','Islands'))"
)
_HIRES = (
    "(SELECT h.*, a.signed_day, a.customer_segment FROM portable_95_equipment_hires h JOIN "
    "portable_95_hire_agreements a ON a.agreement_id = h.agreement_id WHERE "
    "h.yard IN ('Quarry','Wharf','Mill') AND "
    "a.customer_segment IN ('Construction','Events','Farming','Municipal'))"
)
_OPS = (
    "(SELECT o.*, w.request_day FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)


def _rank(totals: str, named: str, higher: bool = True) -> str:
    """One plus the number of listed groups with a strictly higher (or lower) total."""
    cmp = ">" if higher else "<"
    return (
        f"WITH t AS ({totals}) SELECT 1 + (SELECT COUNT(*) FROM t AS o WHERE o.v {cmp} "
        f"(SELECT v FROM t WHERE g = '{named}'))"
    )


def _years(low: int, high: int) -> str:
    return " UNION ALL ".join(f"SELECT {y} AS y" for y in range(low, high + 1))


SET_G11: tuple[Case, ...] = (
    Case(
        "G11-1",
        "textile",
        "calc",
        "Rank the four dye houses Amber, Madder, Lichen and Flax by the signed total dye cost in cents of "
        "their Bleached treatments, highest first. What rank does Lichen hold? A house's rank is one plus "
        "the number of houses with a strictly higher total, so tied houses share a rank. Every one of the "
        "four houses takes part, and a house with no Bleached treatment takes part with a total of 0.",
        "",
        _rank(
            "SELECT h.g, COALESCE((SELECT SUM(dye_cost_cents) FROM "
            + _DYES
            + " AS x WHERE x.dye_house = h.g AND x.process_code = 'B'), 0) AS v FROM (SELECT 'Amber' AS g "
            "UNION ALL SELECT 'Madder' UNION ALL SELECT 'Lichen' UNION ALL SELECT 'Flax') AS h",
            "Lichen",
        ),
    ),
    Case(
        "G11-2",
        "service",
        "calc",
        "Rank the four sales regions Highlands, Lowlands, Coast and Islands by the number of Unresolved "
        "visits of their service contracts, fewest first. What rank does Coast hold? A region's rank is one "
        "plus the number of regions with strictly fewer such visits, so tied regions share a rank. Every "
        "region takes part, and a region with no Unresolved visit takes part with 0 visits.",
        "",
        _rank(
            "SELECT r.g, (SELECT COUNT(*) FROM "
            + _VISITS
            + " AS x JOIN portable_92_service_contracts c ON c.contract_id = x.contract_id WHERE "
            "c.sales_region = r.g AND x.outcome_code = 'U') AS v FROM (SELECT 'Highlands' AS g UNION ALL "
            "SELECT 'Lowlands' UNION ALL SELECT 'Coast' UNION ALL SELECT 'Islands') AS r",
            "Coast",
            higher=False,
        ),
    ),
    Case(
        "G11-3",
        "service",
        "calc",
        "The first contract year of a service contract runs from its start day up to and including the day "
        "before its first anniversary. The anniversary falls on the same month and day number one year "
        "later; for a contract that started on 29 February, the anniversary in a year with no 29 February "
        "is 1 March. What is the signed total invoice in cents of the visits made during the first "
        "contract year of their own contract? Visits before the start day or on or after the anniversary "
        "do not count, and an empty total is 0.",
        "",
        f"SELECT COALESCE(SUM(invoice_cents), 0) FROM {_VISITS} AS x WHERE x.visit_day >= x.start_day AND "
        f"x.visit_day < {_later('x.start_day', 12, 'next')}",
    ),
    Case(
        "G11-4",
        "rental",
        "calc",
        "The third month of a hire agreement runs from the day two months after its signed day up to and "
        "including the day before the day three months after it. A day some months after the signed day "
        "keeps its day of the month; where that month is shorter, it is the last day of that month (31 "
        "January plus one month is 28 or 29 February). How many hires fall in the third month of their own "
        "agreement?",
        "",
        f"SELECT COUNT(*) FROM {_HIRES} AS x WHERE x.hire_day >= {_later('x.signed_day', 2, 'end')} AND "
        f"x.hire_day < {_later('x.signed_day', 3, 'end')}",
    ),
    Case(
        "G11-5",
        "maintenance",
        "calc",
        "How many Completed operations were carried out on or after the first anniversary of their own work "
        "order's request day? The anniversary falls on the same month and day number one year later; for a "
        "request made on 29 February, the anniversary is 28 February in a year with no 29 February.",
        "",
        f"SELECT COUNT(*) FROM {_OPS} AS x WHERE x.outcome_code = 'C' AND x.operation_day >= "
        f"{_later('x.request_day', 12, 'end')}",
    ),
    Case(
        "G11-6",
        "parcel",
        "calc",
        "First find the calendar year, from 2020 through 2026, with the largest signed total weight in "
        "grams of Returned scans at all four hubs; a year with no Returned scan has a total of 0, and if two "
        "or more years share the largest total, take the earliest of them. Then, within that year, how "
        "many scans were made at the Ashford hub?",
        "",
        f"WITH t AS (SELECT y, COALESCE((SELECT SUM(weight_grams) FROM {_SCANS} AS x WHERE "
        f"x.status_code = 'R' AND CAST(strftime('%Y', x.scan_day) AS INTEGER) = y), 0) AS v "
        f"FROM ({_years(2020, 2026)})), "
        "p AS (SELECT y FROM t ORDER BY v DESC, y ASC LIMIT 1) "
        f"SELECT COUNT(*) FROM {_SCANS} AS x WHERE x.hub = 'Ashford' AND "
        "CAST(strftime('%Y', x.scan_day) AS INTEGER) = (SELECT y FROM p)",
    ),
    Case(
        "G11-7",
        "library",
        "calc",
        "For each calendar year from 2021 to 2026, compare the number of loans at the Central branch with "
        "the number of loans at the Harbour branch. In how many of these six years did Central have strictly "
        "more loans than Harbour? Every one of the six years takes part; a branch with no loan in a year has "
        "0 loans that year, and a year where the two are equal does not count.",
        "",
        f"SELECT COUNT(*) FROM ({_years(2021, 2026)}) AS t WHERE (SELECT COUNT(*) FROM {_LOANS} AS x WHERE "
        "x.branch = 'Central' AND CAST(strftime('%Y', x.loan_day) AS INTEGER) = t.y) > (SELECT COUNT(*) FROM "
        f"{_LOANS} AS x WHERE x.branch = 'Harbour' AND CAST(strftime('%Y', x.loan_day) AS INTEGER) = t.y)",
    ),
    Case(
        "G11-8",
        "hotel",
        "calc",
        "First find the calendar year, from 2022 to 2026, with the most Major issue inspections in all "
        "wings; a year with none has 0, and if two or more years share the most, take the latest of them. "
        "Then how many distinct rooms were inspected, with any result, in that year?",
        "",
        f"WITH t AS (SELECT y, (SELECT COUNT(*) FROM {_ROOMS} AS x WHERE x.result_code = 'J' AND "
        f"CAST(strftime('%Y', x.inspection_day) AS INTEGER) = y) AS v FROM ({_years(2022, 2026)})), "
        "p AS (SELECT y FROM t ORDER BY v DESC, y DESC LIMIT 1) "
        f"SELECT COUNT(DISTINCT room_id) FROM {_ROOMS} AS x WHERE "
        "CAST(strftime('%Y', x.inspection_day) AS INTEGER) = (SELECT y FROM p)",
    ),
    Case(
        "G11-9",
        "clinic",
        "calc",
        "For each patient, take the day of the patient's first lab test. How many tests were made strictly "
        "after that day and on or before the day six months after it? The day six months after keeps its "
        "day of the month; where that month is shorter, it is the last day of that month.",
        "",
        f"WITH f AS (SELECT patient_id, MIN(test_day) AS d FROM {_TESTS} GROUP BY patient_id) "
        f"SELECT COUNT(*) FROM {_TESTS} AS x JOIN f ON f.patient_id = x.patient_id WHERE x.test_day > f.d "
        f"AND x.test_day <= {_later('f.d', 6, 'end')}",
    ),
    Case(
        "G11-10",
        "textile",
        "calc",
        "For each fabric batch, take the day of its last treatment. Add up the fabric metres, negative "
        "metres counted as written, of the batch's treatments made on or after the day one year before that "
        "last day, the last day itself included. The day one year before keeps its month and day number; for "
        "a last day of 29 February, it is 28 February of the year before. What is the total over all "
        "batches?",
        "",
        f"WITH f AS (SELECT batch_id, MAX(treatment_day) AS d FROM {_DYES} GROUP BY batch_id) "
        f"SELECT COALESCE(SUM(x.fabric_metres), 0) FROM {_DYES} AS x JOIN f ON f.batch_id = x.batch_id "
        f"WHERE x.treatment_day >= {_later('f.d', -12, 'end')} AND x.treatment_day <= f.d",
    ),
    Case(
        "G11-11",
        "rental",
        "calc",
        "Rank the four customer segments Construction, Events, Farming and Municipal by the signed total "
        "damage in cents of their Damaged hires, highest first. What rank does Events hold? A segment's rank "
        "is one plus the number of segments with a strictly higher total, so tied segments share a rank. "
        "Every segment takes part, and one with no Damaged hire takes part with a total of 0.",
        "",
        _rank(
            "SELECT s.g, COALESCE((SELECT SUM(damage_cents) FROM "
            + _HIRES
            + " AS x WHERE x.customer_segment = s.g AND x.condition_code = 'D'), 0) AS v FROM (SELECT "
            "'Construction' AS g UNION ALL SELECT 'Events' UNION ALL SELECT 'Farming' UNION ALL SELECT "
            "'Municipal') AS s",
            "Events",
        ),
    ),
    Case(
        "G11-12",
        "maintenance",
        "calc",
        "How many work orders have at least one operation on or after the day 18 months after the work "
        "order's request day? The day 18 months after keeps its day of the month; where that month has no "
        "such day, it is the first day of the next month.",
        "",
        f"SELECT COUNT(DISTINCT x.work_order_id) FROM {_OPS} AS x WHERE x.operation_day >= "
        f"{_later('x.request_day', 18, 'next')}",
    ),
)
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "d6e49e93ca77f69187a05446037567873be31605f1962c68266c34bb9965a8ed"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}" for c in SET_G11)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g11_holds_twelve_calculations_with_references() -> None:
    assert len(SET_G11) == 12 and len({c.key for c in SET_G11}) == 12


def test_set_g11_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN
