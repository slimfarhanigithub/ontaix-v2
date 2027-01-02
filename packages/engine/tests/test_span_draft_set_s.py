"""Set S: fifty questions by two authors, frozen before the drafting route ran on them.

Each author saw only a plain description of the textile, maintenance and weather tables (their
fields, states, places and marker), a list of kinds of calculation to prefer and of voices to
write in, and one instruction: write as a business person would, state periods by calendar
dates, boundaries, rounding, tie rules and defaults, and vary the calculations widely. Neither
saw a question of another set, the route, its request or its plan language. Each wrote
twenty-five questions: twenty-one calculations, seven per release, with a reference query of
their own, and four that ask casually for a fact the data does not hold, of four different
kinds. The text is kept word for word.

The module was built from the authors' files by a script, and `FROZEN`, a digest of every key,
question and reference in order, was recorded before any question was read or drafted. The
route ran once on the set. `FIRST_RUN` holds that run as it was: with the one model call of a
question, with the repair turn, and with the comparison call and the repair turn.

A reference is run on the eight generated populations of the breadth sets and on four dense ones
(`span_draft_sets.dense`). A plan is exact when it gives the reference's figure on every one.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

SET_S: tuple[Case, ...] = (
    Case(
        "S1-1",
        "textile",
        "calc",
        (
            "What was Amber's net dye cost from 1 January 2025 to 31 March 2025, both days included? "
            "Corrections and credits reduce the total. Give it in cents, and 0 if there was nothing."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND dye_house = 'Amber' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-03-31'"
        ),
    ),
    Case(
        "S1-2",
        "textile",
        "calc",
        (
            "Tinted treatments in 2025, all dye houses: second highest fabric metres on a single "
            "treatment? Equal values count once. 0 if there are fewer than two different values."
        ),
        "",
        (
            "SELECT COALESCE((SELECT fabric_metres FROM (SELECT DISTINCT fabric_metres FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "process_code = 'T' AND treatment_day BETWEEN '2025-01-01' AND '2025-12-31') ORDER BY "
            "fabric_metres DESC LIMIT 1 OFFSET 1), 0)"
        ),
    ),
    Case(
        "S1-3",
        "textile",
        "calc",
        (
            "Hi, we are trying to see whether batches grow as they move through the dye house. Could "
            "you go through every batch over the whole history, take its treatments in date order (on "
            "the same date, the lower treatment number comes first), and count how many treatments "
            "used strictly more fabric metres than the treatment just before them in the same batch? "
            "The first treatment of each batch has nothing to compare with, so leave it out. Just the "
            "count, please."
        ),
        "",
        (
            "WITH x AS (SELECT fabric_metres, LAG(fabric_metres) OVER (PARTITION BY batch_id ORDER BY "
            "treatment_day, treatment_id) AS prev FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax')) SELECT COUNT(*) FROM x WHERE prev IS NOT NULL AND "
            "fabric_metres > prev"
        ),
    ),
    Case(
        "S1-4",
        "textile",
        "calc",
        ("How many batches have exactly three Rinsed treatments, counting all dates?"),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND process_code = 'R' GROUP BY batch_id HAVING "
            "COUNT(*) = 3)"
        ),
    ),
    Case(
        "S1-5",
        "textile",
        "calc",
        (
            "Of the batches that have at least two treatments, how many never had a hold instruction "
            "on any of their treatments?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') GROUP BY batch_id HAVING COUNT(*) >= 2 AND "
            "SUM(hold_instruction) = 0)"
        ),
    ),
    Case(
        "S1-6",
        "textile",
        "calc",
        ("Flax, 2025: number of treatments done on a Saturday."),
        "",
        (
            "SELECT COUNT(*) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house = 'Flax' AND treatment_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' AND strftime('%w', treatment_day) = '6'"
        ),
    ),
    Case(
        "S1-7",
        "textile",
        "calc",
        (
            "Step 1: find the batch with the most treatments (if several tie, take the lowest batch "
            "number). Step 2: take the date of its first treatment and the date of its last treatment. "
            "Step 3: tell me how many days lie between those two dates (0 if they are the same day, "
            "and 0 if there are no batches at all)."
        ),
        "",
        (
            "WITH b AS (SELECT batch_id FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') GROUP BY batch_id ORDER BY COUNT(*) DESC, batch_id "
            "LIMIT 1) SELECT COALESCE((SELECT CAST(julianday(MAX(treatment_day)) - "
            "julianday(MIN(treatment_day)) AS INTEGER) FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND batch_id = (SELECT batch_id FROM b)), 0)"
        ),
    ),
    Case(
        "S1-8",
        "textile",
        "absent",
        ("How many treatments at Madder in 2025 were signed off by the shift supervisor Dana Reyes?"),
        "",
    ),
    Case(
        "S1-9",
        "maintenance",
        "calc",
        (
            "Take Spindle's Completed operations of 2025 in date order (same date: lower operation "
            "number first) and keep a running total of labour minutes. Which operation is the one "
            "where the running total first reaches 5,000 minutes or more? Give its operation number, "
            "or 0 if it never gets there."
        ),
        "",
        (
            "WITH x AS (SELECT o.operation_id, o.operation_day, SUM(o.labour_minutes) OVER (ORDER BY "
            "o.operation_day, o.operation_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum "
            "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop = 'Spindle' "
            "AND o.outcome_code = 'C' AND o.operation_day BETWEEN '2025-01-01' AND '2025-12-31') "
            "SELECT COALESCE((SELECT operation_id FROM x WHERE cum >= 5000 ORDER BY operation_day, "
            "operation_id LIMIT 1), 0)"
        ),
    ),
    Case(
        "S1-10",
        "maintenance",
        "calc",
        (
            "Pulley, 2025: what percentage of operations had no technician note? Round to the nearest "
            "whole percent, halves up. 0 if Pulley had no operations."
        ),
        "",
        (
            "SELECT COALESCE(CAST(ROUND(100.0 * SUM(o.undocumented) / NULLIF(COUNT(*), 0)) AS "
            "INTEGER), 0) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
            "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop = 'Pulley' "
            "AND o.operation_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "S1-11",
        "maintenance",
        "calc",
        (
            "Net charges, all workshops: March 2026 minus February 2026, in cents. Corrections "
            "included. Negative if March was lower."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN o.operation_day BETWEEN '2026-03-01' AND '2026-03-31' THEN "
            "o.charge_cents ELSE 0 END), 0) - COALESCE(SUM(CASE WHEN o.operation_day BETWEEN "
            "'2026-02-01' AND '2026-02-28' THEN o.charge_cents ELSE 0 END), 0) FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')"
        ),
    ),
    Case(
        "S1-12",
        "maintenance",
        "calc",
        (
            "How many Basin work orders requested between 1 January 2025 and 31 December 2025 never "
            "had a single operation at any of our workshops?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region = 'Basin' AND w.request_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' AND NOT EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "S1-13",
        "maintenance",
        "calc",
        (
            "For Orchard work orders requested in 2025, I want to know the worst wait: for each work "
            "order, count the days from the request date to the date of its first Completed operation, "
            "and give me the longest of those waits. Work orders with no completed operation are left "
            "out. If none qualify, answer 0."
        ),
        "",
        (
            "WITH f AS (SELECT w.work_order_id, w.request_day, MIN(o.operation_day) AS first_c FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath') AND w.service_region = 'Orchard' AND "
            "w.request_day BETWEEN '2025-01-01' AND '2025-12-31' AND o.outcome_code = 'C' GROUP BY "
            "w.work_order_id, w.request_day) SELECT COALESCE(MAX(CAST(julianday(first_c) - "
            "julianday(request_day) AS INTEGER)), 0) FROM f"
        ),
    ),
    Case(
        "S1-14",
        "maintenance",
        "calc",
        (
            "Piston's operations of 2025, lined up by date (same date: lower operation number first). "
            "For each operation, add its labour minutes to those of the two operations just before it "
            "in that line (the first two only have one or zero before them, so add what is there). "
            "What is the highest of these three-operation totals? 0 if Piston had no operations."
        ),
        "",
        (
            "WITH x AS (SELECT SUM(o.labour_minutes) OVER (ORDER BY o.operation_day, o.operation_id "
            "ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS s FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop = 'Piston' AND o.operation_day BETWEEN "
            "'2025-01-01' AND '2025-12-31') SELECT COALESCE(MAX(s), 0) FROM x"
        ),
    ),
    Case(
        "S1-15",
        "maintenance",
        "calc",
        (
            "Across all time, how many Heath work orders were charged more than they were authorised "
            "for? Use the net charge of all their operations, corrections included, and treat a work "
            "order with no operations as charged 0. Strictly more only."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT w.work_order_id, w.authorised_cents, "
            "COALESCE(SUM(o.charge_cents), 0) AS net FROM portable_52_work_orders w LEFT JOIN "
            "portable_52_maintenance_operations o ON o.work_order_id = w.work_order_id AND o.workshop "
            "IN ('Spindle','Pulley','Piston') WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region = 'Heath' GROUP BY "
            "w.work_order_id, w.authorised_cents) WHERE net > authorised_cents"
        ),
    ),
    Case(
        "S1-16",
        "maintenance",
        "absent",
        ("How many operations at Spindle in 2025 were started after 6 pm?"),
        "",
    ),
    Case(
        "S1-17",
        "maintenance",
        "absent",
        (
            "Of the operations cancelled in 2025, how many were cancelled because the spare parts did "
            "not arrive in time?"
        ),
        "",
    ),
    Case(
        "S1-18",
        "weather",
        "calc",
        (
            "Over the whole history, how many Drift checks came right after a Passed check at the same "
            "station? Order each station's checks by date, and on the same date by check number."
        ),
        "",
        (
            "WITH x AS (SELECT diagnosis_code, LAG(diagnosis_code) OVER (PARTITION BY station_id ORDER "
            "BY check_day, check_id) AS prev FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary')) SELECT COUNT(*) FROM x WHERE diagnosis_code "
            "= 'D' AND prev = 'V'"
        ),
    ),
    Case(
        "S1-19",
        "weather",
        "calc",
        (
            "Marsh, 2025, checks ordered by date then check number: check number of the third from "
            "last? 0 if fewer than three checks."
        ),
        "",
        (
            "SELECT COALESCE((SELECT check_id FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Marsh' AND check_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' ORDER BY check_day DESC, check_id DESC LIMIT 1 "
            "OFFSET 2), 0)"
        ),
    ),
    Case(
        "S1-20",
        "weather",
        "calc",
        (
            "On which weekday did we record the most Signal loss checks in 2025? Answer 0 for Sunday, "
            "1 for Monday, up to 6 for Saturday. If two weekdays tie, give the lower number; if there "
            "were no Signal loss checks, answer -1."
        ),
        "",
        (
            "SELECT COALESCE((SELECT CAST(strftime('%w', check_day) AS INTEGER) AS wd FROM "
            "portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'L' AND check_day "
            "BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY wd ORDER BY COUNT(*) DESC, wd LIMIT 1), -1)"
        ),
    ),
    Case(
        "S1-21",
        "weather",
        "calc",
        ("How many stations had exactly two Power fault checks in 2025?"),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'E' AND "
            "check_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING COUNT(*) = 2)"
        ),
    ),
    Case(
        "S1-22",
        "weather",
        "calc",
        (
            "Hello, the Estuary team says they get more than their share of leaks. Of all Leak checks "
            "recorded in 2025 across the five networks, what percentage were at Estuary? Please round "
            "down to a whole percent, and answer 0 if there were no Leak checks."
        ),
        "",
        (
            "SELECT COALESCE(CAST(100.0 * SUM(CASE WHEN network_name = 'Estuary' THEN 1 ELSE 0 END) / "
            "NULLIF(COUNT(*), 0) AS INTEGER), 0) FROM portable_53_instrument_checks WHERE network_name "
            "IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'W' AND check_day "
            "BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "S1-23",
        "weather",
        "calc",
        (
            "Net adjustments at Prairie in 2025 on checks carrying the hold marker, corrections "
            "included, in cents. 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Prairie' "
            "AND exact_hold = 1 AND check_day BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "S1-24",
        "weather",
        "calc",
        (
            "How many stations with at least three checks have passed every single one of them, over "
            "the whole history?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') GROUP BY station_id HAVING "
            "COUNT(*) >= 3 AND SUM(CASE WHEN diagnosis_code <> 'V' THEN 1 ELSE 0 END) = 0)"
        ),
    ),
    Case(
        "S1-25",
        "weather",
        "absent",
        (
            "What was the highest air temperature, in whole degrees, recorded at any Ridge station "
            "during the checks of July 2025?"
        ),
        "",
    ),
    Case(
        "S2-1",
        "textile",
        "calc",
        (
            "We keep getting asked how long a batch sits in the dye houses from start to finish. Take "
            "every fabric batch whose first treatment happened between 1 January 2025 and 31 December "
            "2025, both days included. For each of those batches, count the days from its first "
            "treatment to its last treatment (a batch treated on a single day counts as 0 days). What "
            "is the average over those batches, rounded to the nearest whole day with halves rounded "
            "up? If no batch qualifies, answer 0."
        ),
        "",
        (
            "WITH b AS (SELECT batch_id, MIN(treatment_day) AS f, MAX(treatment_day) AS l FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') GROUP BY "
            "batch_id) SELECT COALESCE(CAST(ROUND(AVG(julianday(l) - julianday(f))) AS INTEGER), 0) "
            "FROM b WHERE f BETWEEN '2025-01-01' AND '2025-12-31'"
        ),
    ),
    Case(
        "S2-2",
        "maintenance",
        "calc",
        (
            "Customers keep telling us they wait forever before a technician actually starts. For work "
            "orders requested between 1 January and 31 March 2025 inclusive, how many days on average "
            "passed from the request to the first operation marked Started? Leave out orders that "
            "never had a Started operation. Round to the nearest whole day, halves up; answer 0 if "
            "there are none."
        ),
        "",
        (
            "WITH ops AS (SELECT o.work_order_id, o.operation_day, o.outcome_code FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')), s AS (SELECT work_order_id, "
            "MIN(operation_day) AS first_start FROM ops WHERE outcome_code = 'A' GROUP BY "
            "work_order_id) SELECT COALESCE(CAST(ROUND(AVG(julianday(s.first_start) - "
            "julianday(w.request_day))) AS INTEGER), 0) FROM portable_52_work_orders w JOIN s ON "
            "s.work_order_id = w.work_order_id WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2025-01-01' AND '2025-03-31'"
        ),
    ),
    Case(
        "S2-3",
        "weather",
        "calc",
        (
            "Look at each weather station's checks in 2025 (1 January to 31 December), in order by day "
            "and, on the same day, by check number. How many stations had a last check of 2025 that "
            "did not pass, and a check just before it that did not pass either? Stations with fewer "
            "than two checks in 2025 don't count; answer 0 if none."
        ),
        "",
        (
            "WITH r AS (SELECT station_id, diagnosis_code, ROW_NUMBER() OVER (PARTITION BY station_id "
            "ORDER BY check_day DESC, check_id DESC) AS rn FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31') SELECT COUNT(*) FROM r a JOIN r b ON a.station_id = "
            "b.station_id AND a.rn = 1 AND b.rn = 2 WHERE a.diagnosis_code <> 'V' AND b.diagnosis_code "
            "<> 'V'"
        ),
    ),
    Case(
        "S2-4",
        "textile",
        "calc",
        ("how many batches got tinted, then tinted again on a later day? any date, 0 if none"),
        "",
        (
            "SELECT COUNT(DISTINCT a.batch_id) FROM portable_51_dye_treatments a JOIN "
            "portable_51_dye_treatments b ON b.batch_id = a.batch_id AND b.treatment_day > "
            "a.treatment_day WHERE a.dye_house IN ('Amber','Madder','Lichen','Flax') AND b.dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND a.process_code = 'T' AND b.process_code = 'T'"
        ),
    ),
    Case(
        "S2-5",
        "maintenance",
        "calc",
        (
            "How many work orders requested in 2025 (1 January to 31 December) went over budget, "
            "meaning their total charges, corrections included, are strictly greater than the amount "
            "authorised for the order? Only orders with at least one operation count. Answer 0 if none."
        ),
        "",
        (
            "WITH ops AS (SELECT o.work_order_id, o.charge_cents FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')), t AS (SELECT work_order_id, SUM(charge_cents) "
            "AS c FROM ops GROUP BY work_order_id) SELECT COUNT(*) FROM portable_52_work_orders w JOIN "
            "t ON t.work_order_id = w.work_order_id WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2025-01-01' AND "
            "'2025-12-31' AND t.c > w.authorised_cents"
        ),
    ),
    Case(
        "S2-6",
        "weather",
        "calc",
        (
            "Count the drift findings in 2025 (1 January to 31 December) for each of the five "
            "networks, a network with none counting as 0. How many networks are strictly above the "
            "average of those five counts?"
        ),
        "",
        (
            "WITH n(name) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS "
            "(SELECT n.name, (SELECT COUNT(*) FROM portable_53_instrument_checks k WHERE "
            "k.network_name = n.name AND k.diagnosis_code = 'D' AND k.check_day BETWEEN '2025-01-01' "
            "AND '2025-12-31') AS d FROM n) SELECT COUNT(*) FROM c WHERE d > (SELECT AVG(d) FROM c)"
        ),
    ),
    Case(
        "S2-7",
        "textile",
        "calc",
        (
            "In 2025 (1 January to 31 December), what was the average dye cost per treatment at each "
            "dye house, with credits counted as negative amounts? How many of the four dye houses had "
            "an average strictly above the average per treatment across all four houses together? "
            "Answer from 0 to 4."
        ),
        "",
        (
            "WITH f AS (SELECT dye_house, dye_cost_cents FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day BETWEEN '2025-01-01' "
            "AND '2025-12-31'), h AS (SELECT dye_house, AVG(dye_cost_cents) AS a FROM f GROUP BY "
            "dye_house) SELECT COUNT(*) FROM h WHERE h.a > (SELECT AVG(dye_cost_cents) FROM f)"
        ),
    ),
    Case(
        "S2-8",
        "maintenance",
        "absent",
        (
            "Our biggest customer in the Basin region keeps phoning us. How many work orders did that "
            "customer raise in Basin during 2025?"
        ),
        "",
    ),
    Case(
        "S2-9",
        "weather",
        "calc",
        (
            "Leaks that come back are killing our budget. How many stations had a leak found and then "
            "another leak found at the same station 1 to 30 days later, both ends included? Any date; "
            "0 if none."
        ),
        "",
        (
            "SELECT COUNT(DISTINCT a.station_id) FROM portable_53_instrument_checks a JOIN "
            "portable_53_instrument_checks b ON b.station_id = a.station_id AND julianday(b.check_day) "
            "- julianday(a.check_day) BETWEEN 1 AND 30 WHERE a.network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND b.network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND a.diagnosis_code = 'W' AND "
            "b.diagnosis_code = 'W'"
        ),
    ),
    Case(
        "S2-10",
        "textile",
        "calc",
        (
            "1. Take March 2026, from 1 to 31 March inclusive.\n2. Find the days on which the Madder "
            "dye house recorded no treatment at all.\n3. How many such days are there?"
        ),
        "",
        (
            "WITH RECURSIVE d(day) AS (SELECT '2026-03-01' UNION ALL SELECT date(day, '+1 day') FROM d "
            "WHERE day < '2026-03-31') SELECT COUNT(*) FROM d WHERE NOT EXISTS (SELECT 1 FROM "
            "portable_51_dye_treatments t WHERE t.dye_house IN ('Amber','Madder','Lichen','Flax') AND "
            "t.dye_house = 'Madder' AND t.treatment_day = d.day)"
        ),
    ),
    Case(
        "S2-11",
        "maintenance",
        "calc",
        ("# of work orders completed, then completed again on a later day? any date"),
        "",
        (
            "WITH ops AS (SELECT o.work_order_id, o.operation_day, o.outcome_code FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')) SELECT COUNT(DISTINCT a.work_order_id) FROM "
            "ops a JOIN ops b ON b.work_order_id = a.work_order_id AND b.operation_day > "
            "a.operation_day WHERE a.outcome_code = 'C' AND b.outcome_code = 'C'"
        ),
    ),
    Case(
        "S2-12",
        "weather",
        "calc",
        (
            "How many stations in 2025 (1 January to 31 December) had at least one check carrying the "
            "hold marker and also a power fault check without the hold marker? 0 if none."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING SUM(CASE WHEN exact_hold = 1 "
            "THEN 1 ELSE 0 END) > 0 AND SUM(CASE WHEN diagnosis_code = 'E' AND exact_hold = 0 THEN 1 "
            "ELSE 0 END) > 0)"
        ),
    ),
    Case(
        "S2-13",
        "textile",
        "calc",
        (
            "Status note for the ops review: tinting volume looks lower after the summer, and the "
            "floor managers say it is just seasonal. To settle it, give me the fabric metres tinted in "
            "the second half of 2025 (1 July to 31 December) minus the metres tinted in the first half "
            "(1 January to 30 June). A negative result is fine; a half with nothing tinted counts as 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN treatment_day BETWEEN '2025-07-01' AND '2025-12-31' THEN "
            "fabric_metres END), 0) - COALESCE(SUM(CASE WHEN treatment_day BETWEEN '2025-01-01' AND "
            "'2025-06-30' THEN fabric_metres END), 0) FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND process_code = 'T'"
        ),
    ),
    Case(
        "S2-14",
        "maintenance",
        "calc",
        (
            "Rank the service regions by total labour minutes on operations dated in 2025 (1 January "
            "to 31 December). Which region comes second? Just give me its total labour minutes. Break "
            "ties by region name in alphabetical order, and answer 0 if fewer than two regions had any "
            "operation in 2025."
        ),
        "",
        (
            "WITH ops AS (SELECT o.labour_minutes, o.operation_day, w.service_region FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')), r AS (SELECT service_region, "
            "SUM(labour_minutes) AS m FROM ops WHERE operation_day BETWEEN '2025-01-01' AND "
            "'2025-12-31' GROUP BY service_region) SELECT COALESCE((SELECT m FROM r ORDER BY m DESC, "
            "service_region ASC LIMIT 1 OFFSET 1), 0)"
        ),
    ),
    Case(
        "S2-15",
        "weather",
        "calc",
        (
            "Which network had the fewest readings in 2025 (1 January to 31 December)? A network with "
            "no checks counts as 0 readings, and a tie goes to the name that comes first "
            "alphabetically. Tell me how many checks that network did in 2025."
        ),
        "",
        (
            "WITH n(name) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS "
            "(SELECT n.name, (SELECT COALESCE(SUM(k.reading_count), 0) FROM "
            "portable_53_instrument_checks k WHERE k.network_name = n.name AND k.check_day BETWEEN "
            "'2025-01-01' AND '2025-12-31') AS r, (SELECT COUNT(*) FROM portable_53_instrument_checks "
            "k WHERE k.network_name = n.name AND k.check_day BETWEEN '2025-01-01' AND '2025-12-31') AS "
            "k FROM n) SELECT k FROM c ORDER BY r ASC, name ASC LIMIT 1"
        ),
    ),
    Case(
        "S2-16",
        "textile",
        "absent",
        ("How many fabric batches came out of fixing with an A quality grade in 2025?"),
        "",
    ),
    Case(
        "S2-17",
        "textile",
        "calc",
        (
            "What was Lichen's cumulative net dye cost from the very first record up to and including "
            "30 June 2025, with corrections and credits subtracted? Give it in cents; 0 if there is "
            "nothing."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE dye_house "
            "IN ('Amber','Madder','Lichen','Flax') AND dye_house = 'Lichen' AND treatment_day <= "
            "'2025-06-30'"
        ),
    ),
    Case(
        "S2-18",
        "maintenance",
        "calc",
        (
            "On how many different days in February 2026 (1 to 28 February) did the Piston workshop "
            "cancel at least one operation?"
        ),
        "",
        (
            "SELECT COUNT(DISTINCT o.operation_day) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop = 'Piston' AND o.outcome_code = 'K' AND "
            "o.operation_day BETWEEN '2026-02-01' AND '2026-02-28'"
        ),
    ),
    Case(
        "S2-19",
        "weather",
        "calc",
        ("total readings for Prairie, start of records through 15 May 2025 incl? 0 if none"),
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Prairie' "
            "AND check_day <= '2025-05-15'"
        ),
    ),
    Case(
        "S2-20",
        "textile",
        "calc",
        (
            "For each batch, put its treatments in order by day and, on the same day, by treatment "
            "number. How many batches started with a scour and had a rinse as their very next "
            "treatment? Batches with only one treatment don't count; answer 0 if none."
        ),
        "",
        (
            "WITH r AS (SELECT batch_id, process_code, ROW_NUMBER() OVER (PARTITION BY batch_id ORDER "
            "BY treatment_day, treatment_id) AS rn FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax')) SELECT COUNT(*) FROM r a JOIN r b ON a.batch_id = "
            "b.batch_id AND a.rn = 1 AND b.rn = 2 WHERE a.process_code = 'S' AND b.process_code = 'R'"
        ),
    ),
    Case(
        "S2-21",
        "maintenance",
        "calc",
        (
            "For work orders requested from 1 January to 30 June 2025 inclusive, what is the average "
            "labour minutes per work order? Orders with no operations count as 0 minutes. Round to the "
            "nearest minute, halves up; 0 if there are no such orders."
        ),
        "",
        (
            "WITH ops AS (SELECT o.work_order_id, o.labour_minutes FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')), t AS (SELECT work_order_id, "
            "SUM(labour_minutes) AS m FROM ops GROUP BY work_order_id) SELECT "
            "COALESCE(CAST(ROUND(AVG(COALESCE(t.m, 0))) AS INTEGER), 0) FROM portable_52_work_orders w "
            "LEFT JOIN t ON t.work_order_id = w.work_order_id WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.request_day BETWEEN '2025-01-01' AND '2025-06-30'"
        ),
    ),
    Case(
        "S2-22",
        "weather",
        "calc",
        (
            "Per check we allow an adjustment of at most 250.00. For checks dated 1 October to 31 "
            "December 2025, by how much did adjustments go over that limit in total? Only count the "
            "part above 250.00 on checks strictly above it, and give the answer in cents; 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents - 25000), 0) FROM portable_53_instrument_checks "
            "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-10-01' AND '2025-12-31' AND adjustment_cents > 25000"
        ),
    ),
    Case(
        "S2-23",
        "maintenance",
        "calc",
        (
            "1. Count the work orders that had at least one cancelled operation dated in the second "
            "quarter of 2026 (1 April to 30 June).\n2. Do the same for the first quarter of 2026 (1 "
            "January to 31 March).\n3. Give me the first number minus the second; it can be negative."
        ),
        "",
        (
            "WITH ops AS (SELECT o.work_order_id, o.operation_day, o.outcome_code FROM "
            "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
            "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
            "('Iron Valley','Basin','Orchard','Heath')) SELECT (SELECT COUNT(DISTINCT work_order_id) "
            "FROM ops WHERE outcome_code = 'K' AND operation_day BETWEEN '2026-04-01' AND "
            "'2026-06-30') - (SELECT COUNT(DISTINCT work_order_id) FROM ops WHERE outcome_code = 'K' "
            "AND operation_day BETWEEN '2026-01-01' AND '2026-03-31')"
        ),
    ),
    Case(
        "S2-24",
        "maintenance",
        "absent",
        (
            "Quick one before the board meeting: by how many labour minutes did Orchard beat its 2025 "
            "labour target?"
        ),
        "",
    ),
    Case(
        "S2-25",
        "weather",
        "absent",
        (
            "The mayor's office asked: how many checks at stations located inside the city limits of "
            "the main town of the Marsh network failed in 2025?"
        ),
        "",
    ),
)

FACTS: dict[str, str] = {
    "S1-8": "the person who signed off a treatment",
    "S1-16": "the time of day an operation started",
    "S1-17": "the reason an operation was cancelled",
    "S1-25": "the air temperature measured at a check",
    "S2-8": "the customer who requested a work order",
    "S2-16": "the quality grade of a fabric batch",
    "S2-24": "a labour target or plan figure per region",
    "S2-25": "the city or town where a station stands",
}

FROZEN = "17b32d705d8b809b58005e6fe042649f43b7490a0e6783f372818e06ecb529bf"

# The one run. Calculations, exact, wrong, not answered, falsely missing; absent facts, named,
# skipped, calculated. The wrong figure is S1-20: the question numbers the weekdays from Sunday
# as 0 and the plan from Monday as 0; no rule of the platform sees it and the comparison refuses
# it. The reply that was not valid is S2-11, a first value in a window over all rows where the
# question means each work order; the repair turn gives it back exact.
FIRST_RUN = {
    "no check": (42, 40, 1, 1, 0, 8, 8, 0, 0),
    "one call": (42, 40, 1, 1, 0, 8, 8, 0, 0),
    "one call and repair": (42, 41, 1, 0, 0, 8, 8, 0, 0),
    "chosen": (42, 40, 0, 2, 0, 8, 8, 0, 0),
    "chosen and repair": (42, 41, 0, 1, 0, 8, 8, 0, 0),
}


def frozen() -> str:
    digest = hashlib.sha256()
    for case in SET_S:
        for part in (case.key, case.question, case.reference):
            digest.update((part + "\x00").encode("utf-8"))
    return digest.hexdigest()


def test_set_s_holds_fifty_questions_by_two_authors_eight_of_them_absent_facts() -> None:
    assert len(SET_S) == 50 and len({c.key for c in SET_S}) == 50
    assert len({c.question for c in SET_S}) == 50
    for author in ("S1", "S2"):
        mine = [c for c in SET_S if c.key.split("-")[0] == author]
        assert len(mine) == 25
        assert sum(1 for c in mine if c.kind == "absent") == 4
        for release in ("textile", "maintenance", "weather"):
            assert sum(1 for c in mine if c.kind == "calc" and c.release == release) == 7
    assert all(c.reference for c in SET_S if c.kind != "absent")
    assert sorted(FACTS) == sorted(c.key for c in SET_S if c.kind == "absent")


def test_set_s_is_the_set_that_was_frozen() -> None:
    assert frozen() == FROZEN
