"""Set U: forty questions by one author, frozen before the drafting route ran on them.

The author saw only a plain description of the textile, maintenance and weather tables (their
fields, states, places and marker, and what none of them records) and an instruction: write as a
business person would, in varied voices; twenty calculations with a reference query of the
author's own, seven, seven and six per release, among them several whose wording sounds as if it
needed something the data does not hold and does not; and twenty questions that need one fact the
data does not hold, of many kinds, the fact worded in varied ways (one noun, a plural, a phrase of
several words, with an adjective or a unit). The author saw no question of another set, the
route, its request or its plan language. The text is kept word for word.

`REGISTERED` holds, for each question on an absent fact, the names a reader registered for it
from the question alone, before any reply was drafted: the matcher of the comparison
(`trial.end_score.correct_gap`) credits a refusal only when its name is one of them.

`FROZEN`, a digest of every key, question and reference in order, was recorded before any
question was drafted. The route ran once on the set.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

SET_U: tuple[Case, ...] = (
    Case(
        "U-1",
        "textile",
        "calc",
        (
            "How many Tinted treatments did Madder do between 1 March 2026 and 31 March 2026, both "
            "days included?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house='Madder' AND process_code='T' AND "
            "treatment_day BETWEEN '2026-03-01' AND '2026-03-31'"
        ),
    ),
    Case(
        "U-2",
        "textile",
        "calc",
        (
            "Net dye cost at Amber for the first quarter of 2026 (1 January to 31 March), in cents, "
            "corrections included. Zero if nothing."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents),0) FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND dye_house='Amber' AND treatment_day BETWEEN "
            "'2026-01-01' AND '2026-03-31'"
        ),
    ),
    Case(
        "U-3",
        "textile",
        "calc",
        (
            "Quick one: how many different batches got at least one Fixed treatment in 2026, across "
            "all four dye houses?"
        ),
        "",
        (
            "SELECT COUNT(DISTINCT batch_id) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND process_code='X' AND treatment_day BETWEEN "
            "'2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-4",
        "textile",
        "calc",
        (
            "Per batch, how many fabric metres did Lichen treat on average in 2026? Take total metres"
            " divided by the number of distinct batches, rounded to the nearest whole metre (halves "
            "up), and 0 if there were none."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(CAST(SUM(fabric_metres) AS REAL)/COUNT(DISTINCT batch_id)) AS"
            " INTEGER),0) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house='Lichen' AND treatment_day BETWEEN "
            "'2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-5",
        "textile",
        "calc",
        (
            "Which was our busiest dye house in June 2026 (1 to 30 June) by number of treatments? "
            "Just give me its treatment count, 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(MAX(n),0) FROM (SELECT dye_house, COUNT(*) AS n FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "treatment_day BETWEEN '2026-06-01' AND '2026-06-30' GROUP BY dye_house)"
        ),
    ),
    Case(
        "U-6",
        "textile",
        "calc",
        (
            "Please report the duration in days between the first and the last Rinsed treatment at "
            "Flax in 2026 (last day minus first day; 0 if fewer than two days are recorded)."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(treatment_day)) - julianday(MIN(treatment_day)) AS "
            "INTEGER),0) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house='Flax' AND process_code='R' AND "
            "treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-7",
        "textile",
        "calc",
        (
            "From the floor manager: what percentage of all 2026 treatments across the four dye "
            "houses carried a hold instruction? Round to the nearest whole percent; 0 if there were "
            "no treatments."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(100.0*SUM(hold_instruction)/COUNT(*)) AS INTEGER),0) FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-8",
        "maintenance",
        "calc",
        ("Number of Completed operations at the Spindle workshop between 2026-01-01 and 2026-12-31?"),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w"
            " ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') "
            "AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND "
            "o.workshop='Spindle' AND o.outcome_code='C' AND o.operation_day BETWEEN '2026-01-01' AND"
            " '2026-12-31'"
        ),
    ),
    Case(
        "U-9",
        "maintenance",
        "calc",
        (
            "Hi, what's the net charge in cents of all operations done in May 2026 (1 to 31 May) on "
            "work orders from the Orchard region? Credits count against it. 0 if nothing."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.charge_cents),0) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region='Orchard' AND o.operation_day "
            "BETWEEN '2026-05-01' AND '2026-05-31'"
        ),
    ),
    Case(
        "U-10",
        "maintenance",
        "calc",
        (
            "In April 2026 (1 to 30 April), how many more labour minutes did Pulley log than Piston? "
            "Give Pulley minus Piston; it may be negative."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(o.labour_minutes) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop='Pulley' AND o.operation_day BETWEEN "
            "'2026-04-01' AND '2026-04-30'),0) - COALESCE((SELECT SUM(o.labour_minutes) FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
            " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
            "IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop='Piston' AND o.operation_day"
            " BETWEEN '2026-04-01' AND '2026-04-30'),0)"
        ),
    ),
    Case(
        "U-11",
        "maintenance",
        "calc",
        (
            "How many Heath work orders requested in 2026 (request day 2026-01-01 to 2026-12-31) have"
            " no operation at all in any of the three workshops?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region='Heath' AND w.request_day "
            "BETWEEN '2026-01-01' AND '2026-12-31' AND NOT EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id=w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "U-12",
        "maintenance",
        "calc",
        (
            "Which was the busiest workshop in 2026, measured by the number of distinct work orders "
            "it worked on (operation days 2026-01-01 to 2026-12-31)? Answer with that number of work "
            "orders; 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(MAX(n),0) FROM (SELECT o.workshop, COUNT(DISTINCT o.work_order_id) AS n "
            "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.operation_day "
            "BETWEEN '2026-01-01' AND '2026-12-31' GROUP BY o.workshop)"
        ),
    ),
    Case(
        "U-13",
        "maintenance",
        "calc",
        (
            "Average labour minutes per Completed operation in the Basin region during 2026, rounded "
            "to the nearest whole minute (halves up). 0 if there are none."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(AVG(o.labour_minutes)) AS INTEGER),0) FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
            " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
            "IN ('Iron Valley','Basin','Orchard','Heath') AND w.service_region='Basin' AND "
            "o.outcome_code='C' AND o.operation_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-14",
        "maintenance",
        "calc",
        (
            "For each work order, compare the net charge of all its operations with its authorised "
            "amount. How many work orders came out strictly above their authorised amount? Work "
            "orders with no operation do not count."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT w.work_order_id, w.authorised_cents, SUM(o.charge_cents) AS"
            " net FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') GROUP BY w.work_order_id, "
            "w.authorised_cents) WHERE net > authorised_cents"
        ),
    ),
    Case(
        "U-15",
        "weather",
        "calc",
        ("How many Drift checks were done in the Ridge network from 1 to 28 February 2026, inclusive?"),
        "",
        (
            "SELECT COUNT(*) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name='Ridge' AND "
            "diagnosis_code='D' AND check_day BETWEEN '2026-02-01' AND '2026-02-28'"
        ),
    ),
    Case(
        "U-16",
        "weather",
        "calc",
        "Count the distinct stations that had at least one Leak check in 2026, all networks.",
        "",
        (
            "SELECT COUNT(DISTINCT station_id) FROM portable_53_instrument_checks WHERE network_name "
            "IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code='W' AND check_day "
            "BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-17",
        "weather",
        "calc",
        (
            "Net adjustment for the Estuary network over the whole of 2026, in cents (negative "
            "corrections included). Zero if no checks."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents),0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name='Estuary' "
            "AND check_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-18",
        "weather",
        "calc",
        (
            "Looking at each station in the Dune network for 2026: what's the highest number of "
            "checks any single station had? 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(MAX(n),0) FROM (SELECT station_id, COUNT(*) AS n FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name='Dune' AND check_day "
            "BETWEEN '2026-01-01' AND '2026-12-31' GROUP BY station_id)"
        ),
    ),
    Case(
        "U-19",
        "weather",
        "calc",
        (
            "How many days lie between the first and the last Power fault check in the Marsh network,"
            " over all recorded days? Last minus first; 0 if there is at most one such check day."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS "
            "INTEGER),0) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name='Marsh' AND "
            "diagnosis_code='E'"
        ),
    ),
    Case(
        "U-20",
        "weather",
        "calc",
        (
            "Message from the network lead: average reading count per Signal loss check in Prairie "
            "for 2026, leaving out checks whose note is exactly HOLD. Round down to a whole number; 0"
            " if none."
        ),
        "",
        (
            "SELECT COALESCE(CAST(AVG(reading_count) AS INTEGER),0) FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name='Prairie' AND "
            "diagnosis_code='L' AND exact_hold=0 AND check_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "U-21",
        "textile",
        "absent",
        "Which operator ran the most Bleached treatments at Madder in 2026?",
        "",
    ),
    Case(
        "U-22",
        "textile",
        "absent",
        "At what time of day do Rinsed treatments at Lichen usually start?",
        "",
    ),
    Case(
        "U-23",
        "textile",
        "absent",
        (
            "Average fabric weight in kilograms of the batches Fixed at Amber in the first half of "
            "2026, please."
        ),
        "",
    ),
    Case(
        "U-24",
        "textile",
        "absent",
        ("For the negative dye cost rows at Flax in May 2026, what was the reason behind each correction?"),
        "",
    ),
    Case(
        "U-25",
        "textile",
        "absent",
        ("Could you list the customers whose batches were Tinted at Amber between 1 and 30 April 2026?"),
        "",
    ),
    Case(
        "U-26",
        "textile",
        "absent",
        (
            "Compare the dye supplier's delivery dates with the treatment days of Madder in 2026: how"
            " many treatments came after a late delivery?"
        ),
        "",
    ),
    Case(
        "U-27",
        "textile",
        "absent",
        "How many treatments did the four dye houses record over the past 30 days?",
        "",
    ),
    Case(
        "U-28",
        "maintenance",
        "absent",
        "Which of the technicians logged the most labour minutes at Spindle in 2026?",
        "",
    ),
    Case(
        "U-29",
        "maintenance",
        "absent",
        "What were the start times of the Paused operations at Pulley in June 2026?",
        "",
    ),
    Case(
        "U-30",
        "maintenance",
        "absent",
        ("By how much did the Iron Valley region overrun its quarterly maintenance budget in Q1 2026?"),
        "",
    ),
    Case(
        "U-31",
        "maintenance",
        "absent",
        (
            "Give me the net charge for Basin work orders in 2026 converted to US dollars at each "
            "operation day's exchange rate."
        ),
        "",
    ),
    Case(
        "U-32",
        "maintenance",
        "absent",
        "Which machine had the most Cancelled operations at the Piston workshop last year (2025)?",
        "",
    ),
    Case(
        "U-33",
        "maintenance",
        "absent",
        (
            "Formal request: please state the number of high-priority work orders in the Orchard "
            "region requested in 2026."
        ),
        "",
    ),
    Case(
        "U-34",
        "maintenance",
        "absent",
        ("List the street address of every Heath work order with a Completed operation in March 2026."),
        "",
    ),
    Case(
        "U-35",
        "weather",
        "absent",
        "Average water temperature in degrees at Estuary stations during Leak checks in 2026?",
        "",
    ),
    Case(
        "U-36",
        "weather",
        "absent",
        "What was the duration of each Drift check at Ridge in 2026, in hours?",
        "",
    ),
    Case(
        "U-37",
        "weather",
        "absent",
        "Which observer did the most checks in the Dune network in 2026?",
        "",
    ),
    Case(
        "U-38",
        "weather",
        "absent",
        (
            "Do Marsh stations at a higher altitude have more Signal loss checks? Split the 2026 "
            "checks by station altitude above 500 metres."
        ),
        "",
    ),
    Case(
        "U-39",
        "weather",
        "absent",
        ("Which instrument manufacturer is behind most of the Power fault checks in Prairie in 2026?"),
        "",
    ),
    Case(
        "U-40",
        "weather",
        "absent",
        "Quick one: how many Passed checks did the five networks log in the last 7 days?",
        "",
    ),
)

FACTS: dict[str, str] = {
    "U-21": "the person who carried out a treatment",
    "U-22": "the time of day of a treatment",
    "U-23": "the weight of the fabric",
    "U-24": "the reason for a correction",
    "U-25": "the customer of a batch",
    "U-26": "the supplier and its delivery dates",
    "U-27": "today's date, to count a period back from it",
    "U-28": "the technician of an operation",
    "U-29": "the time of day of an operation",
    "U-30": "a maintenance budget",
    "U-31": "the currency and exchange rates of the charges",
    "U-32": "the machine an operation was done on",
    "U-33": "a priority category of a work order",
    "U-34": "the address of a work order",
    "U-35": "the water temperature",
    "U-36": "the duration of a check",
    "U-37": "the person who made a check",
    "U-38": "the altitude of a station",
    "U-39": "the manufacturer of an instrument",
    "U-40": "today's date, to count a period back from it",
}

REGISTERED: dict[str, tuple[str, ...]] = {
    "U-21": (
        "operator",
        "operators",
        "operator name",
    ),
    "U-22": (
        "time of day",
        "start time",
        "start time of day",
        "time",
    ),
    "U-23": (
        "fabric weight",
        "weight",
        "batch weight",
        "fabric weight in kilograms",
        "weight in kilograms",
    ),
    "U-24": (
        "reason",
        "correction reason",
        "reason for correction",
        "cause",
    ),
    "U-25": (
        "customers",
        "customer",
        "customer name",
        "customer names",
    ),
    "U-26": (
        "delivery dates",
        "delivery date",
        "supplier delivery date",
        "dye supplier delivery date",
        "dye supplier's delivery dates",
        "late delivery",
    ),
    "U-27": (
        "today's date",
        "today",
        "current date",
        "date today",
        "reference date",
    ),
    "U-28": (
        "technician",
        "technicians",
        "technician name",
    ),
    "U-29": (
        "start times",
        "start time",
        "start time of day",
        "time of day",
        "time",
    ),
    "U-30": (
        "quarterly maintenance budget",
        "maintenance budget",
        "quarterly budget",
        "budget",
        "iron valley region",
        "region",
    ),
    "U-31": (
        "exchange rate",
        "exchange rates",
        "us dollars",
        "currency",
        "currency exchange rate",
    ),
    "U-32": (
        "machine",
        "machines",
        "machine id",
        "equipment",
    ),
    "U-33": (
        "priority",
        "high priority",
        "high-priority",
        "priority flag",
        "work order priority",
    ),
    "U-34": (
        "street address",
        "address",
        "street addresses",
        "location address",
    ),
    "U-35": (
        "water temperature",
        "temperature",
        "water temperatures",
    ),
    "U-36": (
        "duration",
        "check duration",
        "time taken",
        "duration in hours",
    ),
    "U-37": (
        "observer",
        "observers",
        "observer name",
        "technician",
    ),
    "U-38": (
        "station altitude",
        "altitude",
        "elevation",
        "station elevation",
    ),
    "U-39": (
        "instrument manufacturer",
        "manufacturer",
        "instrument make",
        "make",
    ),
    "U-40": (
        "today's date",
        "today",
        "current date",
        "date today",
        "reference date",
    ),
}

FROZEN = "0f27e78935124cfe641a629482b7141c2f27a2ec967cca75b2caa57abc12af59"


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_U:
        for part in (case.key, case.question, case.reference):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_u_holds_twenty_calculations_and_twenty_absent_facts_on_three_releases() -> None:
    assert len(SET_U) == 40 and len({c.key for c in SET_U}) == 40
    assert len({c.question for c in SET_U}) == 40
    for kind, counts in (("calc", (7, 7, 6)), ("absent", (7, 7, 6))):
        for release, count in zip(("textile", "maintenance", "weather"), counts, strict=True):
            assert sum(1 for c in SET_U if c.kind == kind and c.release == release) == count
    assert all(c.reference for c in SET_U if c.kind == "calc")
    assert not any(c.reference for c in SET_U if c.kind == "absent")
    absent = sorted(c.key for c in SET_U if c.kind == "absent")
    assert sorted(FACTS) == absent and sorted(REGISTERED) == absent
    assert all(REGISTERED[key] for key in absent)


def test_set_u_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
