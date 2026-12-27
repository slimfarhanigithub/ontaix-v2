"""Set P: fifty-two questions by four authors, frozen before the drafting route ran on them.

Each author saw only a plain description of the textile, maintenance and weather fixtures (their
tables, fields, states, places and marker) and one instruction: write as a business person
would, with two or three stated conditions, a boundary statement, a tie rule or a default where
natural. No author saw a question of another set, the route or its plan language. Each wrote
thirteen questions: eleven calculations with a reference query of their own, and two that ask
casually for a fact the data does not hold. The text is kept word for word.

`FROZEN` is a digest of every key, question and reference in order; it was recorded before the
first run. The route ran once on the set with its chosen checks; `FIRST_RUN` holds that run as it
was, and nothing was changed for the set afterwards. `test_span_draft_path` replays it.

A reference is run on the eight generated populations of the breadth sets and on four dense ones
(`span_draft_sets.dense`). A plan is exact when it gives the reference's figure on every one.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

SET_P: tuple[Case, ...] = (
    Case(
        "P1-1",
        "textile",
        "calc",
        (
            "What was Madder's net dye spend in cents on tinting jobs from 1 March 2025 to 31 May "
            "2025, both days included? Only count treatments of at least 200 metres of fabric "
            "(exactly 200 counts). Credits are negative and reduce the total. If nothing matches, "
            "answer 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house = 'Madder' AND process_code = 'T' AND fabric_metres >= 200 AND "
            "treatment_day >= '2025-03-01' AND treatment_day <= '2025-05-31'"
        ),
    ),
    Case(
        "P1-2",
        "textile",
        "calc",
        (
            "Which of our four dye houses ran the most treatments in 2025? If two are level, take "
            "the one that comes first alphabetically. How many metres of fabric did that house "
            "bleach in 2025? If it bleached nothing, or there were no treatments at all, answer 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(fabric_metres) FROM portable_51_dye_treatments WHERE "
            "process_code = 'B' AND treatment_day >= '2025-01-01' AND treatment_day <= "
            "'2025-12-31' AND dye_house = (SELECT dye_house FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber', 'Madder', 'Lichen', 'Flax') AND treatment_day >= '2025-01-01' "
            "AND treatment_day <= '2025-12-31' GROUP BY dye_house ORDER BY COUNT(*) DESC, "
            "dye_house ASC LIMIT 1)), 0)"
        ),
    ),
    Case(
        "P1-3",
        "textile",
        "calc",
        (
            "Across our four dye houses, how many fabric batches had at least one treatment with a "
            "hold instruction but were never rinsed? Look at all dates."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber', 'Madder', 'Lichen', 'Flax') GROUP BY batch_id HAVING "
            "SUM(hold_instruction) >= 1 AND SUM(CASE WHEN process_code = 'R' THEN 1 ELSE 0 END) = "
            "0)"
        ),
    ),
    Case(
        "P1-4",
        "textile",
        "calc",
        (
            "What share of Flax's 2024 treatments fell on a Saturday or a Sunday? Give it as a "
            "whole percentage, rounded down. If Flax had no treatments in 2024, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(CAST(100 * SUM(CASE WHEN strftime('%w', treatment_day) IN ('0', '6') "
            "THEN 1 ELSE 0 END) / COUNT(*) AS INTEGER), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house = 'Flax' AND treatment_day >= '2024-01-01' AND treatment_day <= '2024-12-31'"
        ),
    ),
    Case(
        "P1-5",
        "textile",
        "absent",
        (
            "Which operator at Amber ran the most fixing treatments last quarter, so I can tell "
            "them they did a good job?"
        ),
        "",
        "",
    ),
    Case(
        "P1-6",
        "maintenance",
        "calc",
        (
            "Which service region had the highest net authorised amount on work orders requested "
            "in 2025? If two are level, take the one that comes first alphabetically. How many of "
            "that region's 2025 work orders have no operation at all from the Spindle, Pulley or "
            "Piston workshops? If there is no such region, answer 0."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.request_day >= '2025-01-01' "
            "AND w.request_day <= '2025-12-31' AND w.service_region = (SELECT service_region FROM "
            "portable_52_work_orders WHERE service_region IN ('Iron Valley', 'Basin', 'Orchard', "
            "'Heath') AND request_day >= '2025-01-01' AND request_day <= '2025-12-31' GROUP BY "
            "service_region ORDER BY SUM(authorised_cents) DESC, service_region ASC LIMIT 1) AND "
            "NOT EXISTS (SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id "
            "= w.work_order_id AND o.workshop IN ('Spindle', 'Pulley', 'Piston'))"
        ),
    ),
    Case(
        "P1-7",
        "maintenance",
        "calc",
        (
            "What was the net charge in cents for completed operations done by the Piston workshop "
            "on Basin work orders from 1 July 2025 to 30 September 2025, both days included? "
            "Credits reduce the total. If nothing matches, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.charge_cents), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop "
            "= 'Piston' AND w.service_region = 'Basin' AND o.outcome_code = 'C' AND "
            "o.operation_day >= '2025-07-01' AND o.operation_day <= '2025-09-30'"
        ),
    ),
    Case(
        "P1-8",
        "maintenance",
        "calc",
        (
            "On average, how many labour minutes did a completed Spindle operation take in 2024? "
            "Count only work orders in our four service regions. Round to the nearest whole "
            "minute, with halves rounded up. If there were none, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(CAST(AVG(o.labour_minutes) + 0.5 AS INTEGER), 0) FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop = 'Spindle' AND w.service_region "
            "IN ('Iron Valley', 'Basin', 'Orchard', 'Heath') AND o.outcome_code = 'C' AND "
            "o.operation_day >= '2024-01-01' AND o.operation_day <= '2024-12-31'"
        ),
    ),
    Case(
        "P1-9",
        "maintenance",
        "calc",
        (
            "In 2025, what was the longest gap in days between two back-to-back days on which the "
            "Pulley workshop logged an operation? Leave out cancelled operations and count only "
            "work orders in our four regions. Count a gap as the number of days between the two "
            "dates, so 1 March to 4 March is 3. If Pulley worked on fewer than two different days, "
            "answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(gap), 0) FROM (SELECT CAST(julianday(d) - julianday(LAG(d) OVER "
            "(ORDER BY d)) AS INTEGER) AS gap FROM (SELECT DISTINCT o.operation_day AS d FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop = 'Pulley' AND w.service_region IN "
            "('Iron Valley', 'Basin', 'Orchard', 'Heath') AND o.outcome_code <> 'K' AND "
            "o.operation_day >= '2025-01-01' AND o.operation_day <= '2025-12-31'))"
        ),
    ),
    Case(
        "P1-10",
        "weather",
        "calc",
        (
            "Looking only at Ridge network checks in 2025, how many stations were diagnosed with "
            "drift at least twice but never passed a check that year?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name = 'Ridge' AND check_day >= '2025-01-01' AND check_day <= '2025-12-31' "
            "GROUP BY station_id HAVING SUM(CASE WHEN diagnosis_code = 'D' THEN 1 ELSE 0 END) >= 2 "
            "AND SUM(CASE WHEN diagnosis_code = 'V' THEN 1 ELSE 0 END) = 0)"
        ),
    ),
    Case(
        "P1-11",
        "weather",
        "calc",
        (
            "What was the Marsh network's longest run of consecutive calendar days in 2024 with at "
            "least one failed check, meaning any result other than passed? If there were no failed "
            "checks, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) AS n FROM (SELECT d, julianday(d) - "
            "ROW_NUMBER() OVER (ORDER BY d) AS grp FROM (SELECT DISTINCT check_day AS d FROM "
            "portable_53_instrument_checks WHERE network_name = 'Marsh' AND diagnosis_code <> 'V' "
            "AND check_day >= '2024-01-01' AND check_day <= '2024-12-31')) GROUP BY grp)"
        ),
    ),
    Case(
        "P1-12",
        "weather",
        "calc",
        (
            "Which network logged the most power faults from 1 January 2025 to 30 June 2025, both "
            "days included? If two are level, take the one that comes first alphabetically. What "
            "was that network's net adjustment in cents across all its checks in the same period? "
            "If no network had a power fault, answer 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(adjustment_cents) FROM portable_53_instrument_checks "
            "WHERE check_day >= '2025-01-01' AND check_day <= '2025-06-30' AND network_name = "
            "(SELECT network_name FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune', 'Marsh', 'Ridge', 'Prairie', 'Estuary') AND diagnosis_code = 'E' AND "
            "check_day >= '2025-01-01' AND check_day <= '2025-06-30' GROUP BY network_name ORDER "
            "BY COUNT(*) DESC, network_name ASC LIMIT 1)), 0)"
        ),
    ),
    Case(
        "P1-13",
        "weather",
        "absent",
        (
            "When the Dune stations reported leaks last spring, what was the outside air "
            "temperature? I want to see if the cold is to blame."
        ),
        "",
        "",
    ),
    Case(
        "P2-1",
        "textile",
        "calc",
        (
            "For the Madder and Lichen dye houses together, what was the net dye cost in cents of "
            "all Tinted treatments from 1 March 2025 to 30 June 2025, with both end dates "
            "included? Credits and corrections count as negative amounts, so they reduce the "
            "total. Leave out any treatment that carries a hold instruction. If nothing matches, "
            "the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Madder','Lichen') AND process_code = 'T' AND treatment_day >= "
            "'2025-03-01' AND treatment_day <= '2025-06-30' AND hold_instruction = 0"
        ),
    ),
    Case(
        "P2-2",
        "textile",
        "calc",
        (
            "Look only at treatments in calendar year 2024 (1 January to 31 December 2024) at our "
            "four dye houses. How many fabric batches had at least one Bleached treatment in that "
            "year but no Fixed treatment at all in that year? If no batch qualifies, the answer is "
            "0."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND treatment_day >= '2024-01-01' AND "
            "treatment_day <= '2024-12-31' GROUP BY batch_id HAVING SUM(CASE WHEN process_code = "
            "'B' THEN 1 ELSE 0 END) > 0 AND SUM(CASE WHEN process_code = 'X' THEN 1 ELSE 0 END) = "
            "0)"
        ),
    ),
    Case(
        "P2-3",
        "textile",
        "calc",
        (
            "First, find the dye house that treated the most metres of fabric in 2025 (1 January "
            "to 31 December 2025). If two houses are level, take the one whose name comes first in "
            "the alphabet. Then give me that house's net dye cost in cents for its 2025 treatments "
            "done on a Saturday or a Sunday, with credits reducing the total. If there were no "
            "treatments in 2025, or none of that house's treatments fell on a weekend, the answer "
            "is 0."
        ),
        "",
        (
            "WITH v AS (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND treatment_day >= '2025-01-01' AND "
            "treatment_day <= '2025-12-31'), top AS (SELECT dye_house FROM v GROUP BY dye_house "
            "ORDER BY SUM(fabric_metres) DESC, dye_house ASC LIMIT 1) SELECT COALESCE((SELECT "
            "SUM(dye_cost_cents) FROM v WHERE dye_house = (SELECT dye_house FROM top) AND "
            "strftime('%w', treatment_day) IN ('0','6')), 0)"
        ),
    ),
    Case(
        "P2-4",
        "textile",
        "calc",
        (
            "At the Amber dye house, look at treatments from 1 January 2026 to 31 March 2026, both "
            "dates included, that covered at least 500 metres of fabric (exactly 500 metres "
            "counts). What percentage of those treatments carried a hold instruction? Round down "
            "to a whole percent. If there were no such treatments, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(hold_instruction) * 100 / COUNT(*), 0) FROM "
            "portable_51_dye_treatments WHERE dye_house = 'Amber' AND treatment_day >= "
            "'2026-01-01' AND treatment_day <= '2026-03-31' AND fabric_metres >= 500"
        ),
    ),
    Case(
        "P2-5",
        "textile",
        "absent",
        (
            "For the negative dye cost corrections booked at the Flax dye house in the second half "
            "of 2025, which supervisor signed off each credit, and how much did each of them "
            "approve in total?"
        ),
        "",
        "",
    ),
    Case(
        "P2-6",
        "maintenance",
        "calc",
        (
            "Take the work orders requested in 2025 (1 January to 31 December 2025) in our four "
            "service regions that have at least one maintenance operation in one of our three "
            "workshops. For each one, add up the charges of those operations, with credits "
            "reducing the total. In how many of these work orders was that net charge strictly "
            "greater than the authorised amount? A work order whose net charge equals its "
            "authorised amount is not an overrun."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT w.work_order_id, w.authorised_cents, SUM(o.charge_cents) "
            "AS net_charge FROM portable_52_work_orders w JOIN portable_52_maintenance_operations "
            "o ON o.work_order_id = w.work_order_id WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop IN ('Spindle','Pulley','Piston') "
            "AND w.request_day >= '2025-01-01' AND w.request_day <= '2025-12-31' GROUP BY "
            "w.work_order_id, w.authorised_cents HAVING SUM(o.charge_cents) > w.authorised_cents)"
        ),
    ),
    Case(
        "P2-7",
        "maintenance",
        "calc",
        (
            "For Basin work orders requested from 1 January 2025 to 30 June 2025, both dates "
            "included, compare each order's authorised amount with the net charges of its "
            "operations in our three workshops, with credits netted off. For the orders where the "
            "net charge is strictly above the authorised amount, what is the total overrun in "
            "cents, meaning net charge minus authorised amount, summed over those orders? Orders "
            "with no such operations are not overruns. If no order overran, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(net_charge - authorised_cents), 0) FROM (SELECT w.work_order_id, "
            "w.authorised_cents, SUM(o.charge_cents) AS net_charge FROM portable_52_work_orders w "
            "JOIN portable_52_maintenance_operations o ON o.work_order_id = w.work_order_id WHERE "
            "w.service_region = 'Basin' AND o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.request_day >= '2025-01-01' AND w.request_day <= '2025-06-30' GROUP BY "
            "w.work_order_id, w.authorised_cents HAVING SUM(o.charge_cents) > w.authorised_cents)"
        ),
    ),
    Case(
        "P2-8",
        "maintenance",
        "calc",
        (
            "How many Orchard work orders requested during 2024 (1 January to 31 December 2024) "
            "never had an operation marked Completed in any of our three workshops? Count work "
            "orders with no operations at all as well. If there are none, the answer is 0."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region = 'Orchard' AND "
            "w.request_day >= '2024-01-01' AND w.request_day <= '2024-12-31' AND NOT EXISTS "
            "(SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id = "
            "w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = "
            "'C')"
        ),
    ),
    Case(
        "P2-9",
        "maintenance",
        "calc",
        (
            "At the Piston workshop, only for work orders in our four service regions: during 2025 "
            "(1 January to 31 December 2025), what was the longest run of consecutive calendar "
            "days on which at least one operation was Completed? Count the run in days. Several "
            "completions on the same day count as one day. If there was no completion at all, the "
            "answer is 0."
        ),
        "",
        (
            "WITH d AS (SELECT DISTINCT o.operation_day AS day FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop = 'Piston' AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath') AND o.outcome_code = 'C' AND "
            "o.operation_day >= '2025-01-01' AND o.operation_day <= '2025-12-31'), g AS (SELECT "
            "day, julianday(day) - ROW_NUMBER() OVER (ORDER BY day) AS grp FROM d) SELECT "
            "COALESCE(MAX(c), 0) FROM (SELECT COUNT(*) AS c FROM g GROUP BY grp)"
        ),
    ),
    Case(
        "P2-10",
        "weather",
        "calc",
        (
            "In the Marsh network, take the days in 2025 (1 January to 31 December 2025) on which "
            "at least one instrument check found Drift. What is the longest gap in days between "
            "two such consecutive days? Measure it as the later date minus the earlier date. If "
            "there were fewer than two such days, the answer is 0."
        ),
        "",
        (
            "WITH d AS (SELECT DISTINCT check_day FROM portable_53_instrument_checks WHERE "
            "network_name = 'Marsh' AND diagnosis_code = 'D' AND check_day >= '2025-01-01' AND "
            "check_day <= '2025-12-31'), g AS (SELECT julianday(check_day) - "
            "julianday(LAG(check_day) OVER (ORDER BY check_day)) AS gap FROM d) SELECT "
            "COALESCE(CAST(MAX(gap) AS INTEGER), 0) FROM g"
        ),
    ),
    Case(
        "P2-11",
        "weather",
        "calc",
        (
            "Across our five networks, look at instrument checks from 1 July 2024 to 31 December "
            "2024, both dates included, and leave out any check that carries the exact hold "
            "marker. For each station, add up the adjustments, with negative adjustments reducing "
            "the total. How many stations had a net adjustment of at least 5000 cents? A station "
            "at exactly 5000 cents counts. If none, the answer is 0."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND exact_hold = 0 AND "
            "check_day >= '2024-07-01' AND check_day <= '2024-12-31' GROUP BY station_id HAVING "
            "SUM(adjustment_cents) >= 5000)"
        ),
    ),
    Case(
        "P2-12",
        "weather",
        "calc",
        (
            "For the Estuary and Dune networks together, take the instrument checks in 2026 (1 "
            "January to 31 December 2026) that found a Power fault, took at least one reading and "
            "fell on a weekday, Monday to Friday. How many days lie between the first and the last "
            "of these checks? Count it as the last date minus the first date. If there is only one "
            "such day, or none, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS "
            "INTEGER), 0) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Estuary','Dune') AND diagnosis_code = 'E' AND reading_count > 0 AND strftime('%w', "
            "check_day) IN ('1','2','3','4','5') AND check_day >= '2026-01-01' AND check_day <= "
            "'2026-12-31'"
        ),
    ),
    Case(
        "P2-13",
        "weather",
        "absent",
        (
            "For the Ridge network checks in 2025 that found Drift, what was the average outside "
            "air temperature at the station when each check was done? I want to see whether the "
            "larger adjustments came in the colder months."
        ),
        "",
        "",
    ),
    Case(
        "P3-1",
        "textile",
        "calc",
        (
            "Holds keep coming back on the same batches and I want to know how bad it is. Looking "
            "only at treatments done from 1 January 2025 to 31 December 2025, both days included, "
            "how many fabric batches had a hold instruction on two or more of their treatments?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND hold_instruction = 1 AND treatment_day >= "
            "'2025-01-01' AND treatment_day <= '2025-12-31' GROUP BY batch_id HAVING COUNT(*) >= 2)"
        ),
    ),
    Case(
        "P3-2",
        "textile",
        "calc",
        (
            "I'm worried some batches go through Madder and are never fixed. Take every batch that "
            "had at least one treatment at Madder during 2024 (1 January to 31 December, "
            "inclusive). How many of those batches never had a Fixed treatment at any dye house on "
            "any date?"
        ),
        "",
        (
            "SELECT COUNT(DISTINCT batch_id) FROM portable_51_dye_treatments WHERE dye_house = "
            "'Madder' AND treatment_day >= '2024-01-01' AND treatment_day <= '2024-12-31' AND "
            "batch_id NOT IN (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND process_code = 'X')"
        ),
    ),
    Case(
        "P3-3",
        "textile",
        "calc",
        (
            "Lichen does tinting only now and then. In 2025 (1 January to 31 December, inclusive), "
            "list the days on which Lichen did at least one Tinted treatment. What was the longest "
            "gap in days between two of those days that follow each other? If there were fewer "
            "than two such days, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(gap), 0) FROM (SELECT CAST(julianday(d) - julianday(LAG(d) OVER "
            "(ORDER BY d)) AS INTEGER) AS gap FROM (SELECT DISTINCT treatment_day AS d FROM "
            "portable_51_dye_treatments WHERE dye_house = 'Lichen' AND process_code = 'T' AND "
            "treatment_day >= '2025-01-01' AND treatment_day <= '2025-12-31'))"
        ),
    ),
    Case(
        "P3-4",
        "textile",
        "calc",
        (
            "First, find the dye house with the most treatments in the first quarter of 2025 (1 "
            "January to 31 March, inclusive). If two are level, take the one whose name comes "
            "first alphabetically. Then give me that house's net dye cost in cents for its "
            "Saturday and Sunday treatments in the same quarter. Corrections and credits reduce "
            "the total. If there were no treatments, answer 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(dye_cost_cents) FROM portable_51_dye_treatments WHERE "
            "dye_house = (SELECT dye_house FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND treatment_day >= '2025-01-01' AND "
            "treatment_day <= '2025-03-31' GROUP BY dye_house ORDER BY COUNT(*) DESC, dye_house "
            "ASC LIMIT 1) AND treatment_day >= '2025-01-01' AND treatment_day <= '2025-03-31' AND "
            "strftime('%w', treatment_day) IN ('0','6')), 0)"
        ),
    ),
    Case(
        "P3-5",
        "textile",
        "absent",
        (
            "Lots of holds at Amber last month. Which operator put the most hold instructions on "
            "treatments there?"
        ),
        "",
        "",
    ),
    Case(
        "P3-6",
        "maintenance",
        "calc",
        (
            "Basin customers say they wait a long time for finished work. Take Basin work orders "
            "requested from 1 January 2025 to 30 June 2025, both days included. For each one, "
            "count the days from the request to its first Completed operation. What is the longest "
            "such wait? Leave out work orders that have no completed operation. If none qualify, "
            "answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(w), 0) FROM (SELECT CAST(julianday(MIN(o.operation_day)) - "
            "julianday(wo.request_day) AS INTEGER) AS w FROM portable_52_work_orders wo JOIN "
            "portable_52_maintenance_operations o ON o.work_order_id = wo.work_order_id WHERE "
            "wo.service_region = 'Basin' AND wo.request_day >= '2025-01-01' AND wo.request_day <= "
            "'2025-06-30' AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C' "
            "GROUP BY wo.work_order_id, wo.request_day)"
        ),
    ),
    Case(
        "P3-7",
        "maintenance",
        "calc",
        (
            "Some orders seem to be raised and then forgotten. How many Orchard work orders "
            "requested in 2024 (1 January to 31 December, inclusive) never had any operation in "
            "our Spindle, Pulley or Piston workshops?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders wo WHERE wo.service_region = 'Orchard' "
            "AND wo.request_day >= '2024-01-01' AND wo.request_day <= '2024-12-31' AND NOT EXISTS "
            "(SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id = "
            "wo.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "P3-8",
        "maintenance",
        "calc",
        (
            "The Pulley workshop pauses the same jobs again and again. During 2025 (1 January to "
            "31 December, inclusive), how many work orders had a Paused operation at Pulley on two "
            "or more different days? Several pauses on the same day count as one day."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT o.work_order_id FROM portable_52_maintenance_operations "
            "o JOIN portable_52_work_orders wo ON wo.work_order_id = o.work_order_id WHERE "
            "wo.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop = "
            "'Pulley' AND o.outcome_code = 'P' AND o.operation_day >= '2025-01-01' AND "
            "o.operation_day <= '2025-12-31' GROUP BY o.work_order_id HAVING COUNT(DISTINCT "
            "o.operation_day) >= 2)"
        ),
    ),
    Case(
        "P3-9",
        "maintenance",
        "calc",
        (
            "For audit I need to know how much Spindle's finished work lacks real notes. Of "
            "Spindle's Completed operations from 1 January 2025 to 31 December 2025, both days "
            "included, what percentage have no real technician note? Round to the nearest whole "
            "percent, with .5 rounded up. If there were no such operations, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(CAST(100.0 * SUM(o.undocumented) / NULLIF(COUNT(*), 0) + 0.5 AS "
            "INTEGER), 0) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders "
            "wo ON wo.work_order_id = o.work_order_id WHERE wo.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop = 'Spindle' AND o.outcome_code = "
            "'C' AND o.operation_day >= '2025-01-01' AND o.operation_day <= '2025-12-31'"
        ),
    ),
    Case(
        "P3-10",
        "weather",
        "calc",
        (
            "Marsh had a bad run of drifting instruments. In 2025 (1 January to 31 December, "
            "inclusive), what was the longest streak of consecutive calendar days on which Marsh "
            "had at least one check diagnosed as Drift? If there were no such days, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(c), 0) FROM (SELECT COUNT(*) AS c FROM (SELECT d, julianday(d) - "
            "ROW_NUMBER() OVER (ORDER BY d) AS g FROM (SELECT DISTINCT check_day AS d FROM "
            "portable_53_instrument_checks WHERE network_name = 'Marsh' AND diagnosis_code = 'D' "
            "AND check_day >= '2025-01-01' AND check_day <= '2025-12-31')) GROUP BY g)"
        ),
    ),
    Case(
        "P3-11",
        "weather",
        "calc",
        (
            "I want to see stations in the Ridge network that started badly. For each station, "
            "find its first check day in Ridge. Count the stations whose first day falls in 2024 "
            "(1 January to 31 December, inclusive) and where at least one check on that first day "
            "was a Signal loss."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id, MIN(check_day) AS fd FROM "
            "portable_53_instrument_checks WHERE network_name = 'Ridge' GROUP BY station_id) f "
            "WHERE f.fd >= '2024-01-01' AND f.fd <= '2024-12-31' AND EXISTS (SELECT 1 FROM "
            "portable_53_instrument_checks c WHERE c.station_id = f.station_id AND c.network_name "
            "= 'Ridge' AND c.check_day = f.fd AND c.diagnosis_code = 'L')"
        ),
    ),
    Case(
        "P3-12",
        "weather",
        "calc",
        (
            "Leaks over the winter: how many more Leak checks did Dune have than Prairie from 1 "
            "October 2024 to 31 March 2025, both days included? Count only checks that took at "
            "least 1 reading. If Prairie had more, give a negative number. If neither had any, "
            "answer 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN network_name = 'Dune' THEN 1 ELSE 0 END) - SUM(CASE "
            "WHEN network_name = 'Prairie' THEN 1 ELSE 0 END), 0) FROM "
            "portable_53_instrument_checks WHERE network_name IN ('Dune','Prairie') AND "
            "diagnosis_code = 'W' AND reading_count >= 1 AND check_day >= '2024-10-01' AND "
            "check_day <= '2025-03-31'"
        ),
    ),
    Case(
        "P3-13",
        "weather",
        "absent",
        (
            "We keep getting power faults at Estuary stations. What was the air temperature on "
            "average when those power fault checks were done?"
        ),
        "",
        "",
    ),
    Case(
        "P4-1",
        "textile",
        "calc",
        (
            "For the monthly review, could you tell me the net dye cost, in cents, of the tinting "
            "done at the Madder dye house on weekdays (Monday to Friday) in March 2025, from 1 "
            "March to 31 March inclusive? Please include corrections and credits, which bring the "
            "total down. If nothing matches, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house = 'Madder' AND "
            "process_code = 'T' AND treatment_day >= '2025-03-01' AND treatment_day <= "
            "'2025-03-31' AND strftime('%w', treatment_day) NOT IN ('0','6')"
        ),
    ),
    Case(
        "P4-2",
        "textile",
        "calc",
        (
            "In the second quarter of 2025 (1 April to 30 June inclusive), which of our four dye "
            "houses handled the most treatments? If two are level, take the one that comes first "
            "alphabetically. How many metres of fabric did that dye house rinse in the same "
            "quarter? If there were no treatments at all, or no rinsing there, please put 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(fabric_metres) FROM portable_51_dye_treatments WHERE "
            "process_code = 'R' AND treatment_day >= '2025-04-01' AND treatment_day <= "
            "'2025-06-30' AND dye_house = (SELECT dye_house FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day >= '2025-04-01' AND "
            "treatment_day <= '2025-06-30' GROUP BY dye_house ORDER BY COUNT(*) DESC, dye_house "
            "ASC LIMIT 1)), 0)"
        ),
    ),
    Case(
        "P4-3",
        "textile",
        "calc",
        (
            "Looking only at treatments carried out during 2025 at our four dye houses, how many "
            "fabric batches had at least one fixing treatment and no treatment with a hold "
            "instruction? I'm hoping it's most of them."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND treatment_day >= '2025-01-01' AND "
            "treatment_day <= '2025-12-31' GROUP BY batch_id HAVING SUM(CASE WHEN process_code = "
            "'X' THEN 1 ELSE 0 END) >= 1 AND SUM(hold_instruction) = 0)"
        ),
    ),
    Case(
        "P4-4",
        "textile",
        "calc",
        (
            "Of the bleaching treatments at Lichen in the second half of 2025 (1 July to 31 "
            "December inclusive), what percentage carried a hold instruction? Please round down to "
            "a whole percent, and give 0 if there was no bleaching there in that period."
        ),
        "",
        (
            "SELECT COALESCE((SELECT (100 * SUM(hold_instruction)) / COUNT(*) FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "dye_house = 'Lichen' AND process_code = 'B' AND treatment_day >= '2025-07-01' AND "
            "treatment_day <= '2025-12-31'), 0)"
        ),
    ),
    Case(
        "P4-5",
        "textile",
        "absent",
        (
            "Which operator ran the most tinting treatments at Amber in November 2025? I'd like to "
            "thank them in the review."
        ),
        "",
        "",
    ),
    Case(
        "P4-6",
        "maintenance",
        "calc",
        (
            "For the work orders requested in the Basin region in January 2025 (1 to 31 January "
            "inclusive), what was the average labour per work order, in minutes? Please count a "
            "work order with no operations as zero minutes, and round to the nearest whole minute "
            "with halves rounded up. If no work orders were requested, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT CAST(SUM(m) * 1.0 / COUNT(*) + 0.5 AS INTEGER) FROM (SELECT "
            "w.work_order_id, COALESCE((SELECT SUM(o.labour_minutes) FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston')), 0) AS m FROM portable_52_work_orders w "
            "WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND "
            "w.service_region = 'Basin' AND w.request_day >= '2025-01-01' AND w.request_day <= "
            "'2025-01-31')), 0)"
        ),
    ),
    Case(
        "P4-7",
        "maintenance",
        "calc",
        (
            "How many work orders in Orchard or Heath that were requested in the second half of "
            "2025 (1 July to 31 December inclusive) had at least one operation but never had a "
            "completed one? Those are the ones I'd like to chase."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN "
            "('Orchard','Heath') AND w.request_day >= '2025-07-01' AND w.request_day <= "
            "'2025-12-31' AND EXISTS (SELECT 1 FROM portable_52_maintenance_operations o WHERE "
            "o.work_order_id = w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston')) "
            "AND NOT EXISTS (SELECT 1 FROM portable_52_maintenance_operations o WHERE "
            "o.work_order_id = w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston') AND "
            "o.outcome_code = 'C')"
        ),
    ),
    Case(
        "P4-8",
        "maintenance",
        "calc",
        (
            "What did the Piston workshop charge, net and in cents, for weekend operations "
            "(Saturday or Sunday) on Iron Valley work orders in the third quarter of 2025, 1 July "
            "to 30 September inclusive? Credits should reduce the total, and please give 0 if "
            "there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.charge_cents), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region = 'Iron Valley' AND o.workshop = 'Piston' AND o.operation_day >= "
            "'2025-07-01' AND o.operation_day <= '2025-09-30' AND strftime('%w', o.operation_day) "
            "IN ('0','6')"
        ),
    ),
    Case(
        "P4-9",
        "maintenance",
        "calc",
        (
            "For Heath work orders requested during 2025, how long, in days, did the slowest one "
            "wait between its request day and its first completed operation? Work orders without a "
            "completed operation don't count, and if none qualify, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(g), 0) FROM (SELECT CAST(julianday(MIN(o.operation_day)) - "
            "julianday(w.request_day) AS INTEGER) AS g FROM portable_52_work_orders w JOIN "
            "portable_52_maintenance_operations o ON o.work_order_id = w.work_order_id WHERE "
            "w.service_region = 'Heath' AND w.request_day >= '2025-01-01' AND w.request_day <= "
            "'2025-12-31' AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C' "
            "GROUP BY w.work_order_id, w.request_day)"
        ),
    ),
    Case(
        "P4-10",
        "weather",
        "calc",
        (
            "In May 2025 (1 to 31 May inclusive), what was the longest run of consecutive days on "
            "which the Marsh network recorded at least one drift check? If there were no drift "
            "checks there that month, please put 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) AS n FROM (SELECT d, julianday(d) - "
            "ROW_NUMBER() OVER (ORDER BY d) AS grp FROM (SELECT DISTINCT check_day AS d FROM "
            "portable_53_instrument_checks WHERE network_name = 'Marsh' AND diagnosis_code = 'D' "
            "AND check_day >= '2025-05-01' AND check_day <= '2025-05-31')) GROUP BY grp)"
        ),
    ),
    Case(
        "P4-11",
        "weather",
        "calc",
        (
            "Which network had the most signal-loss checks in 2025? If two are level, take the one "
            "that comes first alphabetically. How many days passed between that network's first "
            "and last signal-loss check of the year? If there were no signal-loss checks at all, "
            "the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS "
            "INTEGER) FROM portable_53_instrument_checks WHERE diagnosis_code = 'L' AND check_day "
            ">= '2025-01-01' AND check_day <= '2025-12-31' AND network_name = (SELECT network_name "
            "FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'L' AND check_day "
            ">= '2025-01-01' AND check_day <= '2025-12-31' GROUP BY network_name ORDER BY COUNT(*) "
            "DESC, network_name ASC LIMIT 1)), 0)"
        ),
    ),
    Case(
        "P4-12",
        "weather",
        "calc",
        (
            "Taking the Prairie and Estuary networks together, what was the average number of "
            "readings per passed check in the fourth quarter of 2025 (1 October to 31 December "
            "inclusive)? Please leave out checks that carry the exact hold marker, and round to "
            "the nearest whole number with halves rounded up. If no checks match, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT CAST(AVG(reading_count) + 0.5 AS INTEGER) FROM "
            "portable_53_instrument_checks WHERE network_name IN ('Prairie','Estuary') AND "
            "diagnosis_code = 'V' AND exact_hold = 0 AND check_day >= '2025-10-01' AND check_day "
            "<= '2025-12-31'), 0)"
        ),
    ),
    Case(
        "P4-13",
        "weather",
        "absent",
        (
            "What was the average air temperature at the Dune stations on the days drift was found "
            "last quarter? I suspect the heat plays a part."
        ),
        "",
        "",
    ),
)

FACTS: dict[str, str] = {
    "P1-5": "the operator or person who carried out a treatment",
    "P1-13": "the air temperature at the time of a check",
    "P2-5": "the person (supervisor or approver) who signed off a correction or credit",
    "P2-13": "the air temperature at the station when a check was done",
    "P3-5": "the person (operator) who placed a hold instruction",
    "P3-13": "the air temperature at the time of a check",
    "P4-5": "the operator or person who carried out a treatment",
    "P4-13": "air temperature at the station",
}

FROZEN = "9987425d7df16784577d339f10dd4722e7d84625f72affc39f940e8e4efcc527"

# The first run: 44 calculations and 8 absent facts. The three calculations not answered are
# replies whose plan did not check (P3-6, P3-7, P4-4).
FIRST_RUN = {
    "calc": 44,
    "exact": 41,
    "wrong": 0,
    "unanswered": 3,
    "false_missing": 0,
    "absent": 8,
    "named": 8,
    "skipped": 0,
    "calculated": 0,
}
NOT_ANSWERED = ("P3-6", "P3-7", "P4-4")


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_P:
        for part in (case.key, case.question, case.reference):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_p_holds_fifty_two_questions_by_four_authors_eight_of_them_absent_facts() -> None:
    assert len(SET_P) == 52 and len({c.key for c in SET_P}) == 52
    assert len({c.question for c in SET_P}) == 52
    for author in ("P1", "P2", "P3", "P4"):
        mine = [c for c in SET_P if c.key.split("-")[0] == author]
        assert len(mine) == 13
        assert sum(1 for c in mine if c.kind == "absent") == 2
        assert {c.release for c in mine} == {"textile", "maintenance", "weather"}
    assert all(c.reference for c in SET_P if c.kind != "absent")
    assert sorted(FACTS) == sorted(c.key for c in SET_P if c.kind == "absent")


def test_set_p_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
