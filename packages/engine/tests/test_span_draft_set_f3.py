"""Set F3: thirty-six questions by one author, frozen before the drafting route ran on them.

The author saw only a plain description of the textile, maintenance and weather tables (their
fields, states, places, regions and markers, and what none of them records), two reading
conventions for the references (a number of days is the difference of the dates unless the
question says in words that both end days count; a smallest value or an average over places or
regions is taken over those with a qualifying row unless the question asks for those with none or
names them), and an instruction: thirty calculations, ten per release, a third of them day spans
from the earliest to the latest date or between consecutive dates, the rest mixed, each with a
reference query, and six questions on a fact the data does not hold, two per release, in varied
voices. The author saw no question of another set, the route, its request, its rules or its plan
language. The text is kept word for word; `READING` holds how the author decided each reading.

`FROZEN`, a digest of every key, question and reference in order, was recorded before any
question was drafted. The route ran once on the set.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

SET_F3: tuple[Case, ...] = (
    Case(
        "F3-1",
        "textile",
        "calc",
        (
            "Quick one: for bleached treatments at the Madder dye house, how many days are there from "
            "the very first treatment day to the very last? Give 0 if Madder has no bleached "
            "treatment."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(treatment_day)) - julianday(MIN(treatment_day)) AS "
            "INTEGER), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Madder' AND process_code = 'B'"
        ),
    ),
    Case(
        "F3-2",
        "textile",
        "calc",
        (
            "Looking batch by batch at the days on which a batch was treated: what is the longest "
            "gap, in days, between two back-to-back treatment days of the same batch, across all "
            "batches? If no batch was treated on two different days, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CAST(julianday(d) - julianday(p) AS INTEGER)), 0) FROM (SELECT "
            "treatment_day AS d, LAG(treatment_day) OVER (PARTITION BY batch_id ORDER BY "
            "treatment_day) AS p FROM (SELECT DISTINCT batch_id, treatment_day FROM (SELECT * FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')))) "
            "WHERE p IS NOT NULL"
        ),
    ),
    Case(
        "F3-3",
        "textile",
        "calc",
        (
            "Considering only tinted treatments dated in 2025 (1 January to 31 December 2025 "
            "inclusive), how many calendar days lie between the earliest and the latest of them? 0 if "
            "there are none."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(treatment_day)) - julianday(MIN(treatment_day)) AS "
            "INTEGER), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax')) WHERE process_code = 'T' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "F3-4",
        "textile",
        "calc",
        (
            "Fixed treatments at the Flax house: how many days does the period from the first to the "
            "last of them cover, counting both the first and the last day? If Flax has no fixed "
            "treatment, 0."
        ),
        "",
        (
            "SELECT CASE WHEN COUNT(*) = 0 THEN 0 ELSE CAST(julianday(MAX(treatment_day)) - "
            "julianday(MIN(treatment_day)) AS INTEGER) + 1 END FROM (SELECT * FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
            "dye_house = 'Flax' AND process_code = 'X'"
        ),
    ),
    Case(
        "F3-5",
        "textile",
        "calc",
        "How many rinsed treatments at Amber carry a hold instruction?",
        "",
        (
            "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Amber' AND process_code = 'R' AND "
            "hold_instruction IN (1, '1', 'true', 'True', 'TRUE')"
        ),
    ),
    Case(
        "F3-6",
        "textile",
        "calc",
        (
            "Finance asks: what was the net dye cost in cents at Lichen for treatments dated in 2024, "
            "corrections and credits included? 0 if nothing."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM (SELECT * FROM portable_51_dye_treatments "
            "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Lichen' AND "
            "treatment_day BETWEEN '2024-01-01' AND '2024-12-31'"
        ),
    ),
    Case(
        "F3-7",
        "textile",
        "calc",
        ("How many fabric batches had at least one bleached treatment and at least one tinted treatment?"),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM (SELECT * FROM portable_51_dye_treatments "
            "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) GROUP BY batch_id HAVING "
            "SUM(process_code = 'B') > 0 AND SUM(process_code = 'T') > 0)"
        ),
    ),
    Case(
        "F3-8",
        "textile",
        "calc",
        (
            "Among the dye houses that scoured any fabric, what is the smallest total of scoured "
            "fabric metres a single house reached? 0 if no house scoured anything."
        ),
        "",
        (
            "SELECT COALESCE(MIN(m), 0) FROM (SELECT SUM(fabric_metres) AS m FROM (SELECT * FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
            "process_code = 'S' GROUP BY dye_house)"
        ),
    ),
    Case(
        "F3-9",
        "textile",
        "calc",
        (
            "What share of Lichen's treatments fell on a Saturday or a Sunday? Give it as a whole "
            "percentage, rounded; 0 if Lichen has no treatment."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(100.0 * SUM(strftime('%w', treatment_day) IN ('0','6')) / "
            "COUNT(*)) AS INTEGER), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Lichen'"
        ),
    ),
    Case(
        "F3-10",
        "textile",
        "calc",
        (
            "Net dye cost at Amber minus net dye cost at Madder, in cents, credits included. A house "
            "with no treatment counts as 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(dye_cost_cents) FROM (SELECT * FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
            "dye_house = 'Amber'), 0) - COALESCE((SELECT SUM(dye_cost_cents) FROM (SELECT * FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
            "dye_house = 'Madder'), 0)"
        ),
    ),
    Case(
        "F3-11",
        "maintenance",
        "calc",
        (
            "How many calendar days are there between the earliest and the latest request day of the "
            "Heath work orders? 0 if Heath has none."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(request_day)) - julianday(MIN(request_day)) AS "
            "INTEGER), 0) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath')) WHERE service_region = 'Heath'"
        ),
    ),
    Case(
        "F3-12",
        "maintenance",
        "calc",
        (
            "Within each work order, take its operations in date order. How many times was the wait "
            "from one operation to the next longer than 7 days?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT operation_day AS d, LAG(operation_day) OVER (PARTITION BY "
            "work_order_id ORDER BY operation_day) AS p FROM (SELECT o.*, w.service_region, "
            "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath'))) WHERE p IS NOT NULL AND CAST(julianday(d) - "
            "julianday(p) AS INTEGER) > 7"
        ),
    ),
    Case(
        "F3-13",
        "maintenance",
        "calc",
        (
            "1) Take the Piston workshop's operations dated 1 March 2025 to 31 August 2025, both days "
            "included. 2) List the distinct days on which they happened, in order. 3) What is the "
            "longest wait, in days, from one of those days to the next? 0 if there are fewer than two "
            "days."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CAST(julianday(d) - julianday(p) AS INTEGER)), 0) FROM (SELECT "
            "operation_day AS d, LAG(operation_day) OVER (ORDER BY operation_day) AS p FROM (SELECT "
            "DISTINCT operation_day FROM (SELECT o.*, w.service_region, w.authorised_cents, "
            "w.request_day FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w "
            "ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') "
            "AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) WHERE workshop = "
            "'Piston' AND operation_day BETWEEN '2025-03-01' AND '2025-08-31')) WHERE p IS NOT NULL"
        ),
    ),
    Case(
        "F3-14",
        "maintenance",
        "calc",
        "How many work orders have no operation recorded at any of the three workshops?",
        "",
        (
            "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')) w WHERE NOT EXISTS (SELECT 1 FROM (SELECT "
            "o.*, w2.service_region, w2.authorised_cents, w2.request_day FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w2 ON w2.work_order_id "
            "= o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w2.service_region IN ('Iron Valley','Basin','Orchard','Heath')) x WHERE x.work_order_id "
            "= w.work_order_id)"
        ),
    ),
    Case(
        "F3-15",
        "maintenance",
        "calc",
        (
            "Forwarded from the Orchard region lead: 'Can you tell me our net charge in cents on "
            "completed operations, credits netted off? 0 if none.'"
        ),
        "",
        (
            "SELECT COALESCE(SUM(charge_cents), 0) FROM (SELECT o.*, w.service_region, "
            "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath')) WHERE service_region = 'Orchard' AND outcome_code = "
            "'C'"
        ),
    ),
    Case(
        "F3-16",
        "maintenance",
        "calc",
        (
            "Per region, total the labour minutes of undocumented operations; then average those "
            "totals over the four service regions, a region with none counting as 0. Round to a whole "
            "number of minutes."
        ),
        "",
        (
            "SELECT CAST(ROUND(AVG(COALESCE(x.t, 0))) AS INTEGER) FROM (SELECT 'Iron Valley' AS r "
            "UNION ALL SELECT 'Basin' UNION ALL SELECT 'Orchard' UNION ALL SELECT 'Heath') g LEFT "
            "JOIN (SELECT service_region, SUM(labour_minutes) AS t FROM (SELECT o.*, "
            "w.service_region, w.authorised_cents, w.request_day FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
            "IN ('Iron Valley','Basin','Orchard','Heath')) WHERE undocumented = 1 GROUP BY "
            "service_region) x ON x.service_region = g.r"
        ),
    ),
    Case(
        "F3-17",
        "maintenance",
        "calc",
        (
            "Fewest cancelled operations at any workshop that cancelled something? Number only, 0 if "
            "nothing was ever cancelled."
        ),
        "",
        (
            "SELECT COALESCE(MIN(n), 0) FROM (SELECT COUNT(*) AS n FROM (SELECT o.*, "
            "w.service_region, w.authorised_cents, w.request_day FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
            "IN ('Iron Valley','Basin','Orchard','Heath')) WHERE outcome_code = 'K' GROUP BY "
            "workshop)"
        ),
    ),
    Case(
        "F3-18",
        "maintenance",
        "calc",
        (
            "Total authorised amount, in cents, of the Basin work orders requested in 2025, negative "
            "authorisations included. 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(authorised_cents), 0) FROM (SELECT * FROM portable_52_work_orders "
            "WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) WHERE service_region "
            "= 'Basin' AND request_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "F3-19",
        "maintenance",
        "calc",
        "How many paused operations at Spindle happened on a Monday?",
        "",
        (
            "SELECT COUNT(*) FROM (SELECT o.*, w.service_region, w.authorised_cents, w.request_day "
            "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) WHERE workshop = "
            "'Spindle' AND outcome_code = 'P' AND strftime('%w', operation_day) = '1'"
        ),
    ),
    Case(
        "F3-20",
        "maintenance",
        "calc",
        (
            "For completed operations, how many more labour minutes did Spindle log than Piston? "
            "Negative if Piston logged more; a workshop with none counts as 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(labour_minutes) FROM (SELECT o.*, w.service_region, "
            "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath')) WHERE workshop = 'Spindle' AND outcome_code = 'C'), "
            "0) - COALESCE((SELECT SUM(labour_minutes) FROM (SELECT o.*, w.service_region, "
            "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath')) WHERE workshop = 'Piston' AND outcome_code = 'C'), "
            "0)"
        ),
    ),
    Case(
        "F3-21",
        "weather",
        "calc",
        (
            "What is the span, in days, from the first to the last leak check in the Estuary network? "
            "0 if Estuary had no leak."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), "
            "0) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Estuary' AND "
            "diagnosis_code = 'W'"
        ),
    ),
    Case(
        "F3-22",
        "weather",
        "calc",
        (
            "For each weather station, put its check days in order. What is the largest gap in days "
            "between two consecutive check days of the same station, over all stations? 0 if no "
            "station was checked on two different days."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CAST(julianday(d) - julianday(p) AS INTEGER)), 0) FROM (SELECT "
            "check_day AS d, LAG(check_day) OVER (PARTITION BY station_id ORDER BY check_day) AS p "
            "FROM (SELECT DISTINCT station_id, check_day FROM (SELECT * FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')))) WHERE p IS NOT NULL"
        ),
    ),
    Case(
        "F3-23",
        "weather",
        "calc",
        (
            "Ridge network, checks from 1 January 2024 to 31 December 2024 inclusive. For each "
            "station, the gaps in days between its consecutive check days in that year; what is the "
            "average of all those gaps, rounded to a whole number? 0 if there is no gap."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(AVG(julianday(d) - julianday(p))) AS INTEGER), 0) FROM "
            "(SELECT check_day AS d, LAG(check_day) OVER (PARTITION BY station_id ORDER BY check_day) "
            "AS p FROM (SELECT DISTINCT station_id, check_day FROM (SELECT * FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Ridge' AND check_day "
            "BETWEEN '2024-01-01' AND '2024-12-31')) WHERE p IS NOT NULL"
        ),
    ),
    Case(
        "F3-24",
        "weather",
        "calc",
        "How many different stations have had at least one power fault?",
        "",
        (
            "SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE diagnosis_code "
            "= 'E'"
        ),
    ),
    Case(
        "F3-25",
        "weather",
        "calc",
        (
            "Net adjustment in cents across the Prairie network for checks in 2025, negative "
            "adjustments included. 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents), 0) FROM (SELECT * FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Prairie' AND "
            "check_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "F3-26",
        "weather",
        "calc",
        "Total readings taken during drift checks that were under an exact hold. 0 if none.",
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM (SELECT * FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE diagnosis_code "
            "= 'D' AND exact_hold = 1"
        ),
    ),
    Case(
        "F3-27",
        "weather",
        "calc",
        "Dune or Marsh, whichever had fewer signal-loss checks: how many did it have?",
        "",
        (
            "SELECT MIN((SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = "
            "'Dune' AND diagnosis_code = 'L'), (SELECT COUNT(*) FROM (SELECT * FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Marsh' AND "
            "diagnosis_code = 'L'))"
        ),
    ),
    Case(
        "F3-28",
        "weather",
        "calc",
        (
            "What percentage of the Marsh network's checks passed? Whole number, rounded; 0 if Marsh "
            "has no check."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(100.0 * SUM(diagnosis_code = 'V') / COUNT(*)) AS INTEGER), 0) "
            "FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Marsh'"
        ),
    ),
    Case(
        "F3-29",
        "weather",
        "calc",
        "How many stations had at least one drift check on their most recent check day?",
        "",
        (
            "SELECT COUNT(DISTINCT c.station_id) FROM (SELECT * FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c JOIN (SELECT "
            "station_id, MAX(check_day) AS m FROM (SELECT * FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) GROUP BY station_id) l ON "
            "l.station_id = c.station_id AND l.m = c.check_day WHERE c.diagnosis_code = 'D'"
        ),
    ),
    Case(
        "F3-30",
        "weather",
        "calc",
        (
            "On average, how many leak checks does a network that had a leak record? Round to a whole "
            "number; 0 if no network had a leak."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(AVG(n)) AS INTEGER), 0) FROM (SELECT COUNT(*) AS n FROM "
            "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE diagnosis_code = 'W' GROUP BY "
            "network_name)"
        ),
    ),
    Case(
        "F3-31",
        "textile",
        "absent",
        ("What was the average dye bath temperature, in degrees Celsius, of Amber's tinted treatments?"),
        "",
        "",
    ),
    Case(
        "F3-32",
        "textile",
        "absent",
        "Which dye suppliers delivered to Madder, and how much did each charge?",
        "",
        "",
    ),
    Case(
        "F3-33",
        "maintenance",
        "absent",
        "Which technician logged the most labour minutes at the Spindle workshop?",
        "",
        "",
    ),
    Case(
        "F3-34",
        "maintenance",
        "absent",
        "How much of Pulley's charges went on spare parts as opposed to labour?",
        "",
        "",
    ),
    Case(
        "F3-35",
        "weather",
        "absent",
        "What was the average wind speed in km/h measured by Dune stations during their checks?",
        "",
        "",
    ),
    Case(
        "F3-36",
        "weather",
        "absent",
        "At what time of day do most signal-loss checks take place?",
        "",
        "",
    ),
)

READING: dict[str, str] = {
    "F3-1": "From the first to the last day is the difference of the dates (convention 1).",
    "F3-2": (
        "Gap between consecutive distinct treatment days of a batch is the difference of the "
        "dates (convention 1), maximum over all batches."
    ),
    "F3-3": (
        "Inclusive belongs to the period filter only, so the span is the plain difference (convention 1)."
    ),
    "F3-4": "The question says both end days count, so the difference plus 1 (convention 1).",
    "F3-5": "A plain count of rinsed Amber rows with the hold instruction set.",
    "F3-6": "Net cost is the plain sum including negative rows, filtered to Lichen and 2024.",
    "F3-7": "Distinct batches holding both a B row and a T row.",
    "F3-8": "The smallest is over houses with a scoured row (convention 2, and the question says so).",
    "F3-9": "Weekend rows over all Lichen rows, times 100, rounded to a whole number.",
    "F3-10": "Difference of the two net sums, each 0 if the house has no row.",
    "F3-11": "Between the earliest and the latest is the difference of the dates (convention 1).",
    "F3-12": (
        "Each wait is the difference between consecutive operation dates of one work order "
        "(convention 1), counted when above 7."
    ),
    "F3-13": (
        "Both days included is about the filter; the wait between consecutive days is the "
        "difference (convention 1)."
    ),
    "F3-14": "Work orders of the four regions with no row in the operations base.",
    "F3-15": "Plain signed sum of charges of completed Orchard operations.",
    "F3-16": (
        "The question asks for regions with none as 0, so the average is over all four (convention 2)."
    ),
    "F3-17": "Fewest over workshops with a cancelled row (convention 2).",
    "F3-18": "Signed sum over work orders, once per work order, from the work-order base.",
    "F3-19": "Count of paused Spindle rows whose day is a Monday.",
    "F3-20": "Spindle total minus Piston total of completed labour minutes, each 0 if none.",
    "F3-21": "Span from the first to the last is the difference of the dates (convention 1).",
    "F3-22": (
        "Gap between consecutive distinct check days is the difference (convention 1), maximum over stations."
    ),
    "F3-23": (
        "Inclusive is about the period; each gap is the difference of consecutive days "
        "(convention 1), averaged and rounded."
    ),
    "F3-24": "Distinct stations with an E row.",
    "F3-25": "Signed sum of Prairie adjustments in 2025.",
    "F3-26": "Sum of reading_count over D rows with exact_hold set.",
    "F3-27": "Both networks are named, so one with none takes part as 0 (convention 2).",
    "F3-28": "Passed rows over all Marsh rows, times 100, rounded.",
    "F3-29": "Per station, its latest check day; count stations with a D row on that day.",
    "F3-30": "Average over networks with a leak row (convention 2, and the question says so).",
    "F3-31": "Temperature is not recorded.",
    "F3-32": "Suppliers are not recorded.",
    "F3-33": "Technicians are not recorded.",
    "F3-34": "Cost categories are not recorded.",
    "F3-35": "Wind speed and weather are not recorded.",
    "F3-36": "Time of day is not recorded.",
}

# The day spans: from the earliest to the latest date, then between consecutive dates.
SPANS = ("F3-1", "F3-3", "F3-4", "F3-11", "F3-21", "F3-2", "F3-12", "F3-13", "F3-22", "F3-23")

FROZEN = "bc494032a2290c08d39df5e1d4faa23c31b6005acc5259c1a953e827196f77b4"


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_F3:
        for part in (case.key, case.question, case.reference):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_f3_holds_thirty_calculations_and_six_absent_facts_on_three_releases() -> None:
    assert len(SET_F3) == 36 and len({c.key for c in SET_F3}) == 36
    for kind, count in (("calc", 10), ("absent", 2)):
        for release in ("textile", "maintenance", "weather"):
            assert sum(1 for c in SET_F3 if c.kind == kind and c.release == release) == count
    assert all(c.reference for c in SET_F3 if c.kind == "calc")
    assert not any(c.reference for c in SET_F3 if c.kind == "absent")
    assert len(SPANS) == 10 and all(c.kind == "calc" for c in SET_F3 if c.key in SPANS)


def test_set_f3_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
