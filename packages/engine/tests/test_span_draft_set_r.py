"""Set R: fifty questions by two authors, frozen before the drafting route ran on them.

Each author saw only a plain description of the textile, maintenance and weather tables (their
fields, states, places and marker) and one instruction: write as a business person would, state
periods by calendar dates, boundaries, rounding, tie rules and defaults, and vary the
calculations widely. Neither saw a question of another set, the route, its prompt or its plan
language. Each wrote twenty-five questions: twenty-one calculations, seven per release, with a
reference query of their own, and four that ask casually for a fact the data does not hold, of
four different kinds. The text is kept word for word.

`FROZEN` is a digest of every key, question and reference in order; it was recorded before the
first run. The route ran once on the set; `FIRST_RUN` holds that run as it was, without a check,
with the checks the platform computes itself, and with the chosen checks, each also with the
repair turn. That run is spent: the set is a development set, measured with the others under
the present request.

A reference is run on the eight generated populations of the breadth sets and on four dense ones
(`span_draft_sets.dense`). A plan is exact when it gives the reference's figure on every one.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

SET_R: tuple[Case, ...] = (
    Case(
        "R1-1",
        "textile",
        "calc",
        (
            "Quick one: how many bleaching jobs did the Madder dye house run between 1 January 2025 and "
            "30 June 2025, both days included?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_51_dye_treatments WHERE dye_house = 'Madder' AND process_code "
            "= 'B' AND treatment_day BETWEEN '2025-01-01' AND '2025-06-30'"
        ),
    ),
    Case(
        "R1-2",
        "maintenance",
        "calc",
        (
            "For the Basin region, how many work orders were requested during calendar year 2025 (1 "
            "January to 31 December 2025) with an authorised amount of at least 50.00? An order "
            "authorised at exactly 50.00 counts."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders WHERE service_region = 'Basin' AND request_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' AND authorised_cents >= 5000"
        ),
    ),
    Case(
        "R1-3",
        "weather",
        "calc",
        ("How many leak findings did the Marsh network record in 2025, from 1 January through 31 December?"),
        "",
        (
            "SELECT COUNT(*) FROM portable_53_instrument_checks WHERE network_name = 'Marsh' AND "
            "diagnosis_code = 'W' AND check_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R1-4",
        "textile",
        "calc",
        (
            "I'm reviewing holds across our four dye houses. Of all dye treatments done between 1 "
            "January 2025 and 31 December 2025 (inclusive), what percentage carried a hold instruction? "
            "Give a whole percent, rounding halves up (12.5 becomes 13). If there were no treatments at "
            "all in that period, answer 0."
        ),
        "",
        (
            "SELECT COALESCE(CAST((200 * SUM(hold_instruction) + COUNT(*)) / (2 * COUNT(*)) AS INTEGER), "
            "0) FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') "
            "AND treatment_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R1-5",
        "textile",
        "absent",
        (
            "Could you tell me the average dye bath temperature on the bleaching jobs at Amber during "
            "2025? Want to see if they're running hot."
        ),
        "",
        "",
    ),
    Case(
        "R1-6",
        "maintenance",
        "calc",
        (
            "Some work orders seem to sit there with nothing ever done on them. Across our four service "
            "regions, how many work orders requested between 1 January 2025 and 31 December 2025 "
            "(inclusive) have no maintenance operation recorded at all, in any status, on any date, at "
            "any of our three workshops?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2025-01-01' AND '2025-12-31' "
            "AND NOT EXISTS (SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id = "
            "w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "R1-7",
        "weather",
        "calc",
        (
            "Drift keeps coming back on certain stations. How many weather stations had at least 3 drift "
            "findings (exactly 3 counts) on checks dated between 1 January 2025 and 31 December 2025, "
            "both included? Count findings in all five networks together."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'D' AND "
            "check_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING COUNT(*) >= 3)"
        ),
    ),
    Case(
        "R1-8",
        "textile",
        "calc",
        (
            "How many fabric batches have been bleached at least once but never fixed? Look at every "
            "treatment on record at our four dye houses, whatever the date."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') GROUP BY batch_id HAVING SUM(process_code = 'B') > 0 AND "
            "SUM(process_code = 'X') = 0)"
        ),
    ),
    Case(
        "R1-9",
        "maintenance",
        "calc",
        (
            "What did the Piston workshop charge, net of credits and corrections, for completed "
            "operations dated 1 April 2025 to 30 September 2025 inclusive, on work orders in our four "
            "regions? Answer in cents (0 if nothing)."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.charge_cents), 0) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop = 'Piston' "
            "AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.outcome_code = 'C' "
            "AND o.operation_day BETWEEN '2025-04-01' AND '2025-09-30'"
        ),
    ),
    Case(
        "R1-10",
        "weather",
        "calc",
        (
            "Total number of readings taken on passed checks in the Ridge network between 1 June 2024 "
            "and 31 December 2024 (both days in), leaving out any check that carries an exact hold "
            "marker. 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM portable_53_instrument_checks WHERE "
            "network_name = 'Ridge' AND diagnosis_code = 'V' AND exact_hold = 0 AND check_day BETWEEN "
            "'2024-06-01' AND '2024-12-31'"
        ),
    ),
    Case(
        "R1-11",
        "maintenance",
        "absent",
        (
            "Which of our technicians put in the most labour minutes on completed jobs in the Orchard "
            "region last year? I'd like their total for the review."
        ),
        "",
        "",
    ),
    Case(
        "R1-12",
        "textile",
        "calc",
        (
            "Take the dye house that rinsed the most fabric (in metres) between 1 January 2025 and 31 "
            "December 2025, inclusive; only houses with at least one rinse in that period are in the "
            "running, and if two or more tie, take the one whose name comes first alphabetically. How "
            "many distinct fabric batches did that house treat in the same period, counting treatments "
            "of any kind? If nobody rinsed anything in 2025, answer 0."
        ),
        "",
        (
            "WITH r AS (SELECT dye_house, SUM(fabric_metres) AS m FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND process_code = 'R' AND treatment_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY dye_house), p AS (SELECT dye_house FROM r "
            "ORDER BY m DESC, dye_house ASC LIMIT 1) SELECT COUNT(DISTINCT batch_id) FROM "
            "portable_51_dye_treatments WHERE dye_house = (SELECT dye_house FROM p) AND treatment_day "
            "BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R1-13",
        "maintenance",
        "calc",
        (
            "Rank our three workshops (Spindle, Pulley, Piston) by the number of completed operations "
            "dated between 1 January 2025 and 31 December 2025 inclusive, on work orders in our four "
            "regions. A workshop with none still takes part in the ranking with 0. Break ties "
            "alphabetically by workshop name (earlier name ranks higher). For the workshop ranked "
            "second, what is the total of labour minutes on those completed operations?"
        ),
        "",
        (
            "WITH ws(name) AS (VALUES ('Spindle'),('Pulley'),('Piston')), c AS (SELECT ws.name, (SELECT "
            "COUNT(*) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop = ws.name AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.outcome_code = 'C' AND o.operation_day BETWEEN "
            "'2025-01-01' AND '2025-12-31') AS n, (SELECT COALESCE(SUM(o.labour_minutes), 0) FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop = ws.name AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.outcome_code = 'C' AND o.operation_day BETWEEN "
            "'2025-01-01' AND '2025-12-31') AS m FROM ws) SELECT m FROM c ORDER BY n DESC, name ASC "
            "LIMIT 1 OFFSET 1"
        ),
    ),
    Case(
        "R1-14",
        "weather",
        "calc",
        (
            "Signal loss year on year: take the number of signal-loss findings across all five networks "
            "in March 2025 (1 to 31 March) and subtract the number in March 2024 (1 to 31 March). The "
            "sign matters, so give a negative figure if 2025 had fewer."
        ),
        "",
        (
            "SELECT (SELECT COUNT(*) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'L' AND check_day BETWEEN "
            "'2025-03-01' AND '2025-03-31') - (SELECT COUNT(*) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'L' AND "
            "check_day BETWEEN '2024-03-01' AND '2024-03-31')"
        ),
    ),
    Case(
        "R1-15",
        "textile",
        "calc",
        (
            "We're checking weekend work. Between 1 January 2025 and 30 June 2025 (inclusive), how many "
            "treatments at our four dye houses fell on a Saturday or a Sunday and covered at least 25 "
            "metres of fabric (25 exactly counts)?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND treatment_day BETWEEN '2025-01-01' AND '2025-06-30' "
            "AND strftime('%w', treatment_day) IN ('0','6') AND fabric_metres >= 25"
        ),
    ),
    Case(
        "R1-16",
        "maintenance",
        "calc",
        (
            "Of all labour minutes logged on maintenance operations dated 1 January 2025 to 31 December "
            "2025 (inclusive), in any status, at our three workshops and on work orders in our four "
            "regions, what share came from undocumented operations, where the technician left no note? "
            "Give a whole percent, halves rounded up; if no minutes were logged, answer 0."
        ),
        "",
        (
            "WITH s AS (SELECT SUM(CASE WHEN o.undocumented = 1 THEN o.labour_minutes ELSE 0 END) AS u, "
            "SUM(o.labour_minutes) AS t FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.operation_day BETWEEN '2025-01-01' AND "
            "'2025-12-31') SELECT COALESCE(CASE WHEN t > 0 THEN CAST((200 * u + t) / (2 * t) AS INTEGER) "
            "END, 0) FROM s"
        ),
    ),
    Case(
        "R1-17",
        "weather",
        "absent",
        (
            "How many checks in the Marsh network were done before 9 in the morning during 2025? Early "
            "visits seem to show more leaks."
        ),
        "",
        "",
    ),
    Case(
        "R1-18",
        "weather",
        "calc",
        (
            "Which stations look dead? Count the weather stations that had at least one power fault "
            "finding between 1 January 2025 and 31 December 2025 (inclusive) but no passed check at all "
            "in that same period. Use all five networks."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING SUM(diagnosis_code = 'E') > 0 AND "
            "SUM(diagnosis_code = 'V') = 0)"
        ),
    ),
    Case(
        "R1-19",
        "textile",
        "calc",
        (
            "For each fabric batch, look only at its treatments dated 1 January 2025 to 31 December 2025 "
            "(inclusive) at our four dye houses, and count the days from its earliest to its latest such "
            "treatment (same day = 0). What is the longest span any batch had? 0 if no batch was treated "
            "in 2025."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CAST(julianday(mx) - julianday(mn) AS INTEGER)), 0) FROM (SELECT "
            "batch_id, MIN(treatment_day) AS mn, MAX(treatment_day) AS mx FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "treatment_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY batch_id)"
        ),
    ),
    Case(
        "R1-20",
        "maintenance",
        "calc",
        (
            "Overruns: for work orders in our four regions requested between 1 July 2024 and 30 June "
            "2025 (inclusive), how many ended up with net operation charges strictly greater than the "
            "amount authorised on the order? Use all of the order's operations at our three workshops, "
            "of any status and any date, net of credits; an order with no operations has charges of 0."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2024-07-01' AND '2025-06-30' "
            "AND COALESCE((SELECT SUM(o.charge_cents) FROM portable_52_maintenance_operations o WHERE "
            "o.work_order_id = w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston')), 0) > "
            "w.authorised_cents"
        ),
    ),
    Case(
        "R1-21",
        "weather",
        "calc",
        (
            "What was the longest streak of consecutive calendar days in 2024 and 2025 (1 January 2024 "
            "to 31 December 2025, inclusive) on which the Dune network logged at least one instrument "
            "check? Answer the number of days in the streak, or 0 if Dune had no checks in that period."
        ),
        "",
        (
            "WITH d AS (SELECT DISTINCT check_day FROM portable_53_instrument_checks WHERE network_name "
            "= 'Dune' AND check_day BETWEEN '2024-01-01' AND '2025-12-31'), g AS (SELECT check_day, "
            "CAST(julianday(check_day) AS INTEGER) - ROW_NUMBER() OVER (ORDER BY check_day) AS grp FROM "
            "d) SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) AS n FROM g GROUP BY grp)"
        ),
    ),
    Case(
        "R1-22",
        "textile",
        "absent",
        (
            "For the treatments put on hold at Lichen this year, how many were held because of a colour "
            "mismatch versus everything else? Just the colour-mismatch count is fine."
        ),
        "",
        "",
    ),
    Case(
        "R1-23",
        "textile",
        "calc",
        (
            "Net dye spend on tinting for 2025 (1 January to 31 December, inclusive) across the four dye "
            "houses, in cents, after credits and corrections. 0 if there was none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND process_code = 'T' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R1-24",
        "maintenance",
        "calc",
        (
            "Response time check. Among work orders in our four regions requested between 1 January 2024 "
            "and 31 December 2025 (inclusive) that have at least one operation at our three workshops, "
            "how many had their first operation (the earliest operation day, any status) more than 30 "
            "days after the request day? Exactly 30 days does not count; 31 does."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w JOIN (SELECT work_order_id, "
            "MIN(operation_day) AS first_day FROM portable_52_maintenance_operations WHERE workshop IN "
            "('Spindle','Pulley','Piston') GROUP BY work_order_id) f ON f.work_order_id = "
            "w.work_order_id WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND "
            "w.request_day BETWEEN '2024-01-01' AND '2025-12-31' AND julianday(f.first_day) - "
            "julianday(w.request_day) > 30"
        ),
    ),
    Case(
        "R1-25",
        "weather",
        "calc",
        (
            "For each of our five networks (Dune, Marsh, Ridge, Prairie, Estuary), total the adjustment "
            "amounts, net of credits, on checks dated 1 January 2025 to 31 December 2025 inclusive; a "
            "network with no checks totals 0. Then take the plain average of those five totals. How many "
            "networks are strictly above that average?"
        ),
        "",
        (
            "WITH n(name) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), s AS (SELECT "
            "n.name, COALESCE((SELECT SUM(c.adjustment_cents) FROM portable_53_instrument_checks c WHERE "
            "c.network_name = n.name AND c.check_day BETWEEN '2025-01-01' AND '2025-12-31'), 0) AS a "
            "FROM n) SELECT COUNT(*) FROM s WHERE a > (SELECT AVG(a) FROM s)"
        ),
    ),
    Case(
        "R2-1",
        "textile",
        "calc",
        (
            "Madder has been complaining about its bleaching load. How many bleaching treatments did the "
            "Madder dye house carry out from 1 January 2025 to 30 June 2025, both days included?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house = 'Madder' AND process_code = 'B' AND "
            "treatment_day BETWEEN '2025-01-01' AND '2025-06-30'"
        ),
    ),
    Case(
        "R2-2",
        "maintenance",
        "calc",
        (
            "Quick one for the Basin planning meeting: how many work orders were requested for the Basin "
            "region between 1 January 2025 and 30 June 2025, both dates included?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders WHERE service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND service_region = 'Basin' AND request_day BETWEEN "
            "'2025-01-01' AND '2025-06-30'"
        ),
    ),
    Case(
        "R2-3",
        "weather",
        "calc",
        (
            "The Marsh network keeps flooding its enclosures. How many instrument checks in the Marsh "
            "network found a leak during calendar year 2025 (1 January to 31 December 2025 inclusive)?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Marsh' AND diagnosis_code "
            "= 'W' AND check_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R2-4",
        "textile",
        "absent",
        (
            "We set targets for every fabric batch at the start of the year. For 2025, how many metres "
            "short of plan did the tinted batches come in, in total, across all four dye houses?"
        ),
        "",
        "",
    ),
    Case(
        "R2-5",
        "textile",
        "calc",
        (
            "Finance is closing the dye cost accounts. What was the net dye cost of all tinting "
            "treatments in 2025 (1 January to 31 December 2025 inclusive), across all dye houses, in "
            "cents? Credits and corrections reduce the total, so just net everything."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND process_code = 'T' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R2-6",
        "maintenance",
        "calc",
        (
            "I need the hands-on time from the Piston workshop for the annual review. Add up the labour "
            "minutes of every completed operation done at Piston with an operation date in 2025, 1 "
            "January to 31 December inclusive. Only finished work, please, not anything queued, started, "
            "paused or cancelled."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop = 'Piston' AND o.outcome_code = 'C' AND "
            "o.operation_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R2-7",
        "weather",
        "calc",
        (
            "How many different weather stations had at least one instrument check in the Ridge network "
            "between 1 March 2025 and 31 August 2025, both days included?"
        ),
        "",
        (
            "SELECT COUNT(DISTINCT station_id) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Ridge' AND check_day "
            "BETWEEN '2025-03-01' AND '2025-08-31'"
        ),
    ),
    Case(
        "R2-8",
        "textile",
        "calc",
        (
            "Quality wants to know how many batches went through fixing cleanly. Looking only at "
            "treatments dated 1 July 2024 to 30 June 2025 (both ends included): how many fabric batches "
            "had at least one fixing treatment in that window and not a single treatment in that same "
            "window carrying a hold instruction?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND treatment_day BETWEEN '2024-07-01' AND '2025-06-30' "
            "GROUP BY batch_id HAVING SUM(CASE WHEN process_code = 'X' THEN 1 ELSE 0 END) > 0 AND "
            "SUM(hold_instruction) = 0)"
        ),
    ),
    Case(
        "R2-9",
        "maintenance",
        "calc",
        (
            "Some work orders get raised and then nobody ever touches them. Of the work orders requested "
            "between 1 January 2025 and 31 December 2025 inclusive, how many have no maintenance "
            "operation logged against them at all, on any date and with any outcome?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2025-01-01' AND '2025-12-31' "
            "AND NOT EXISTS (SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id = "
            "w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "R2-10",
        "weather",
        "calc",
        (
            "We pay a premium for weekend visits and I want to see what they did to the books. What is "
            "the net adjustment amount, in cents, of all instrument checks carried out on a Saturday or "
            "a Sunday in 2025 (1 January to 31 December 2025 inclusive), across all networks? Negative "
            "adjustments count against the total."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' AND strftime('%w', check_day) IN ('0','6')"
        ),
    ),
    Case(
        "R2-11",
        "weather",
        "absent",
        (
            "The rain gauges seem to be the weak spot on our stations. Of the leak findings in the "
            "Estuary network during 2025, how many were on the rain gauge itself rather than on the wind "
            "or temperature sensors?"
        ),
        "",
        "",
    ),
    Case(
        "R2-12",
        "textile",
        "calc",
        (
            "Lichen's holds look high to me. Of all treatments at the Lichen dye house dated 1 January "
            "2025 to 30 June 2025 (inclusive), what percentage carried a hold instruction? Round to the "
            "nearest whole percent, halves rounded up, and answer 0 if Lichen had no treatments in that "
            "period."
        ),
        "",
        (
            "SELECT CASE WHEN COUNT(*) = 0 THEN 0 ELSE (200 * SUM(hold_instruction) + COUNT(*)) / (2 * "
            "COUNT(*)) END FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house = 'Lichen' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-06-30'"
        ),
    ),
    Case(
        "R2-13",
        "maintenance",
        "calc",
        (
            "For the Orchard budget reconciliation: what is the net authorised amount, in cents, of all "
            "Orchard work orders requested in 2024 (1 January to 31 December 2024 inclusive)? Count each "
            "work order's authorised amount once; negative amounts are credits and reduce the total."
        ),
        "",
        (
            "SELECT COALESCE(SUM(authorised_cents), 0) FROM portable_52_work_orders WHERE service_region "
            "IN ('Iron Valley','Basin','Orchard','Heath') AND service_region = 'Orchard' AND request_day "
            "BETWEEN '2024-01-01' AND '2024-12-31'"
        ),
    ),
    Case(
        "R2-14",
        "weather",
        "calc",
        (
            "Is drift getting better or worse? Take the number of checks that diagnosed drift in "
            "calendar 2025 and subtract the number that diagnosed drift in calendar 2024, all networks "
            "together. Direction matters: give a negative number if 2025 had fewer."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN check_day BETWEEN '2025-01-01' AND '2025-12-31' THEN 1 ELSE 0 "
            "END), 0) - COALESCE(SUM(CASE WHEN check_day BETWEEN '2024-01-01' AND '2024-12-31' THEN 1 "
            "ELSE 0 END), 0) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'D'"
        ),
    ),
    Case(
        "R2-15",
        "textile",
        "calc",
        (
            "I want to understand how busy our main bleaching house is. Among the dye houses, find the "
            "one that bleached the most fabric metres in 2025 (treatments dated 1 January to 31 December "
            "2025 inclusive); if two or more are tied, take the one whose name comes first "
            "alphabetically. On how many different days in 2025 did that dye house carry out any "
            "treatment at all, of any kind? If there was no bleaching anywhere in 2025, answer 0."
        ),
        "",
        (
            "WITH b AS (SELECT dye_house, SUM(fabric_metres) AS m FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND process_code = 'B' AND treatment_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY dye_house), pick AS (SELECT dye_house FROM b "
            "ORDER BY m DESC, dye_house ASC LIMIT 1) SELECT COUNT(DISTINCT treatment_day) FROM "
            "portable_51_dye_treatments WHERE dye_house = (SELECT dye_house FROM pick) AND treatment_day "
            "BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "R2-16",
        "maintenance",
        "calc",
        (
            "How long do customers wait before work actually gets finished? For each work order "
            "requested between 1 January 2025 and 31 December 2025 inclusive, take the date of its first "
            "completed operation on or after the request date (ignore any completion dated before the "
            "request) and count the days from request to that completion. Leave out work orders with no "
            "such completion. What is the average of those day counts, rounded to the nearest whole day "
            "with halves rounded up? Answer 0 if no work order qualifies."
        ),
        "",
        (
            "WITH f AS (SELECT w.work_order_id, w.request_day, MIN(o.operation_day) AS fc FROM "
            "portable_52_work_orders w JOIN portable_52_maintenance_operations o ON o.work_order_id = "
            "w.work_order_id WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND "
            "o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C' AND o.operation_day >= "
            "w.request_day AND w.request_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY "
            "w.work_order_id, w.request_day) SELECT COALESCE(CAST(AVG(julianday(fc) - "
            "julianday(request_day)) + 0.5 AS INTEGER), 0) FROM f"
        ),
    ),
    Case(
        "R2-17",
        "maintenance",
        "absent",
        (
            "Bonus season is coming up. Which of our technicians logged the most labour minutes on "
            "completed work at the Pulley workshop in 2025, and how many minutes was that?"
        ),
        "",
        "",
    ),
    Case(
        "R2-18",
        "weather",
        "calc",
        (
            "I'm worried about stations that fail and never recover. Looking only at checks dated 1 "
            "January 2025 to 31 December 2025 inclusive: how many weather stations had at least one "
            "power fault finding that year and not one passed check in the same year?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING SUM(CASE WHEN diagnosis_code = 'E' "
            "THEN 1 ELSE 0 END) > 0 AND SUM(CASE WHEN diagnosis_code = 'V' THEN 1 ELSE 0 END) = 0)"
        ),
    ),
    Case(
        "R2-19",
        "textile",
        "calc",
        (
            "Amber had some quiet spells last year. Considering the days in 2025 (1 January to 31 "
            "December inclusive) on which Amber carried out at least one treatment, what was the longest "
            "gap, in days, between two consecutive such days? For example, treatments on 3 March and "
            "next on 10 March is a gap of 7. Answer 0 if Amber worked on fewer than two days in 2025."
        ),
        "",
        (
            "WITH d AS (SELECT DISTINCT treatment_day AS day FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house = 'Amber' AND treatment_day "
            "BETWEEN '2025-01-01' AND '2025-12-31'), g AS (SELECT julianday(day) - julianday(LAG(day) "
            "OVER (ORDER BY day)) AS gap FROM d) SELECT COALESCE(CAST(MAX(gap) AS INTEGER), 0) FROM g"
        ),
    ),
    Case(
        "R2-20",
        "maintenance",
        "calc",
        (
            "Cancellations by region, 2025. Count the cancelled operations with an operation date from 1 "
            "January to 31 December 2025 inclusive, per service region (a region with none counts as "
            "zero). Rank the four regions from most to fewest cancellations, breaking ties "
            "alphabetically by region name. How many cancelled operations does the region in second "
            "place have?"
        ),
        "",
        (
            "WITH r(region) AS (VALUES ('Iron Valley'),('Basin'),('Orchard'),('Heath')), c AS (SELECT "
            "r.region, (SELECT COUNT(*) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE w.service_region = "
            "r.region AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'K' AND "
            "o.operation_day BETWEEN '2025-01-01' AND '2025-12-31') AS n FROM r) SELECT n FROM c ORDER "
            "BY n DESC, region ASC LIMIT 1 OFFSET 1"
        ),
    ),
    Case(
        "R2-21",
        "weather",
        "calc",
        (
            "For the Dune network only: for each station, take its first and its last check in the Dune "
            "network during 2025 (1 January to 31 December inclusive) and count the days between them. "
            "What is the largest such number across all stations? A station checked on a single day "
            "counts as 0, and answer 0 if Dune had no checks in 2025."
        ),
        "",
        (
            "SELECT COALESCE(CAST(MAX(julianday(mx) - julianday(mn)) AS INTEGER), 0) FROM (SELECT "
            "station_id, MIN(check_day) AS mn, MAX(check_day) AS mx FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Dune' AND check_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY station_id)"
        ),
    ),
    Case(
        "R2-22",
        "textile",
        "calc",
        (
            "Some batches eat far more dye budget than others. Take every fabric batch with at least one "
            "treatment dated in 2025 (1 January to 31 December inclusive) and work out its net dye cost "
            "from those 2025 treatments, credits included. How many batches have a net cost strictly "
            "above the average net cost of those batches?"
        ),
        "",
        (
            "WITH b AS (SELECT batch_id, SUM(dye_cost_cents) AS c FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day BETWEEN '2025-01-01' AND "
            "'2025-12-31' GROUP BY batch_id) SELECT COUNT(*) FROM b WHERE c * (SELECT COUNT(*) FROM b) > "
            "(SELECT SUM(c) FROM b)"
        ),
    ),
    Case(
        "R2-23",
        "maintenance",
        "absent",
        (
            "Our service promise is a same-day fix. For work orders requested in Heath during 2025, what "
            "was the average number of hours between the request coming in and the first operation being "
            "completed?"
        ),
        "",
        "",
    ),
    Case(
        "R2-24",
        "maintenance",
        "calc",
        (
            "I'd like to know our best streak. Over 1 January 2024 to 31 December 2025 inclusive, what "
            "is the longest run of consecutive calendar days on which at least one operation was "
            "completed, in any workshop? Answer 0 if nothing was completed in that period."
        ),
        "",
        (
            "WITH d AS (SELECT DISTINCT o.operation_day AS day FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.outcome_code = 'C' AND o.operation_day BETWEEN "
            "'2024-01-01' AND '2025-12-31'), g AS (SELECT day, julianday(day) - ROW_NUMBER() OVER (ORDER "
            "BY day) AS grp FROM d) SELECT COALESCE(MAX(cnt), 0) FROM (SELECT COUNT(*) AS cnt FROM g "
            "GROUP BY grp)"
        ),
    ),
    Case(
        "R2-25",
        "weather",
        "calc",
        (
            "Signal loss in Prairie, month by month. Compare each calendar month of 2025 with the same "
            "month of 2024: in how many of the twelve months did the Prairie network record more "
            "signal-loss findings in 2025 than in 2024? A month with no findings counts as zero."
        ),
        "",
        (
            "WITH RECURSIVE m(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM m WHERE n < 12), a AS (SELECT "
            "CAST(strftime('%m', check_day) AS INTEGER) AS mo, SUM(CASE WHEN check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' THEN 1 ELSE 0 END) AS y25, SUM(CASE WHEN check_day BETWEEN "
            "'2024-01-01' AND '2024-12-31' THEN 1 ELSE 0 END) AS y24 FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Prairie' AND diagnosis_code = 'L' GROUP BY mo) SELECT COUNT(*) FROM m LEFT JOIN a ON a.mo "
            "= m.n WHERE COALESCE(a.y25, 0) > COALESCE(a.y24, 0)"
        ),
    ),
)

FACTS: dict[str, str] = {
    "R1-5": "the dye bath temperature",
    "R1-11": "the technician who did the operation",
    "R1-17": "the time of day of the check",
    "R1-22": "the reason for a hold instruction",
    "R2-4": "the planned fabric metres for each batch",
    "R2-11": "the instrument within the station that was checked",
    "R2-17": "the technician who did each operation",
    "R2-23": "the time of day of requests and operations",
}

FROZEN = "8a1f5a92807385208011630e2a43ee2052c05fdef47ca9e9410f62d4d6fe3b1e"

# The first run: 42 calculations and 8 absent facts. Per configuration: calculations, exact,
# wrong, not answered, falsely missing; absent facts, named, skipped, calculated. No reply was
# invalid. The wrong figure is R1-18, which the comparison refuses; the calculation the rules
# refuse is R2-14, which the repair turn gives back exact.
FIRST_RUN = {
    "no check": (42, 41, 1, 0, 0, 8, 8, 0, 0),
    "one call": (42, 40, 1, 1, 0, 8, 8, 0, 0),
    "chosen": (42, 40, 0, 2, 0, 8, 8, 0, 0),
    "chosen and repair": (42, 41, 0, 1, 0, 8, 8, 0, 0),
}


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_R:
        for part in (case.key, case.question, case.reference):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_r_holds_fifty_questions_by_two_authors_eight_of_them_absent_facts() -> None:
    assert len(SET_R) == 50 and len({c.key for c in SET_R}) == 50
    assert len({c.question for c in SET_R}) == 50
    for author in ("R1", "R2"):
        mine = [c for c in SET_R if c.key.split("-")[0] == author]
        assert len(mine) == 25
        assert sum(1 for c in mine if c.kind == "absent") == 4
        for release in ("textile", "maintenance", "weather"):
            assert sum(1 for c in mine if c.kind == "calc" and c.release == release) == 7
    assert all(c.reference for c in SET_R if c.kind != "absent")
    assert sorted(FACTS) == sorted(c.key for c in SET_R if c.kind == "absent")


def test_set_r_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
