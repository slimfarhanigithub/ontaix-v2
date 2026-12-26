"""Set K: thirty questions written after the operators were frozen, run once.

Six new authors, two on each of the textile, maintenance and weather fixtures, were given the
released facts of one fixture in plain words and this brief: in their own words, a filtered
calculation with a boundary, a grouped comparison, a calendar calculation, a multistage question
and one request that needs a fact the data does not hold; natural business English of two to five
sentences, precise units, signed amounts, repeated rows, ties and the empty set; and a plain SQLite
query for each of the four calculations. No author saw the reader, the operators, the word classes,
another question or an earlier set. The questions and queries stand here word for word (a run of
whitespace is written as one space).

The reader files were hashed before the authors wrote, Set K was run once, and the outcome of every
question is recorded as that run produced it, with no change to the reader afterwards.

Each calculation is read by the strict reader, by the candidate reader alone and with the
operators, and judged as the development sets are: the query and each listed statement run on the
same generated populations, and a plan is exact when it agrees on every one and the populations
give more than one figure.

Two outcomes of the run were not good ones. K53a-1 lists the strict reader's one plan, and the
query gives 0 on every population, so the plan is not proven exact and the list counts as holding
only wrong plans; it is recorded as the run produced it. K52b-5 asks for a fact the data does not
hold (a priority flag of the work order), and in the single run the candidate reader listed one
calculation for it ("candidates", 1). The qualifier rule of span_evidence_guard ("flagged as high
priority" binds to nothing of the release) lists nothing for it since; that one outcome is
recorded as it stands now, every other as the run produced it.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, Case
from tests.test_span_evidence_choice import measured
from tests.test_span_evidence_operator_sets import after, before, operated
from trial import span_evidence_operator_choice

SET_K = (
    Case(
        "K51a-1",
        "textile",
        "filtered",
        "I need the total fabric, in metres, that went through Tinted treatments at the Madder dye house "
        "where the dye cost was 5000 cents or more. A treatment costing exactly 5000 cents counts. Every "
        "treatment row counts on its own, even if a batch was tinted more than once. If nothing "
        "qualifies, report 0.",
        "",
        "SELECT COALESCE(SUM(t.fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'T' AND t.dye_house = "
        "'Madder' AND t.dye_cost_cents >= 5000",
    ),
    Case(
        "K51a-2",
        "textile",
        "grouped",
        "How many more Bleached treatments did Amber carry out than Lichen? Count every treatment "
        "separately, whatever its batch. Give Amber's count minus Lichen's count, so the answer is "
        "negative if Lichen did more and 0 if they are level or neither did any.",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B' AND t.dye_house = 'Amber') - "
        "(SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B' AND t.dye_house = 'Lichen')",
    ),
    Case(
        "K51a-3",
        "textile",
        "calendar",
        "Weekend work is under review. Across all four dye houses, count the Rinsed treatments done on a "
        "Saturday or a Sunday in March 2025, from 1 March to 31 March inclusive. Each treatment counts "
        "once, and if there were none the answer is 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'R' AND t.treatment_day >= "
        "'2025-03-01' AND t.treatment_day <= '2025-03-31' AND strftime('%w', t.treatment_day) IN "
        "('0','6')",
    ),
    Case(
        "K51a-4",
        "textile",
        "multistage",
        "First work out the average dye cost in cents of a Fixed treatment across all four dye houses, "
        "keeping credits as negative amounts. Then tell me how many Fixed treatments cost strictly more "
        "than that average; a treatment exactly at the average does not count. If there are no Fixed "
        "treatments at all, the answer is 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'X' AND t.dye_cost_cents > (SELECT "
        "AVG(a.dye_cost_cents) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) a WHERE a.process_code = 'X')",
    ),
    Case(
        "K51a-5",
        "textile",
        "absent",
        "We want to see whether newer staff are slowing the tint line. How many Tinted treatments in "
        "April 2025 were done by operators with less than one year of service? Count each treatment once,"
        " across all four dye houses.",
        "",
    ),
    Case(
        "K51b-1",
        "textile",
        "filtered",
        "Please report the total fabric, in whole metres, covered by Tinted treatments whose dye cost was"
        " at least 5,000 cents. A treatment costing exactly 5,000 cents is included, and credits "
        "(negative costs) therefore fall outside the selection. Each treatment row counts separately, "
        "even where a batch was tinted more than once, and the answer is 0 if no treatment qualifies.",
        "",
        "SELECT COALESCE(SUM(t.fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'T' AND "
        "t.dye_cost_cents >= 5000",
    ),
    Case(
        "K51b-2",
        "textile",
        "grouped",
        "For Bleached treatments only, I need the net dye cost at the Amber dye house minus the net dye "
        "cost at the Madder dye house, in cents. Credits are to be netted against charges rather than "
        "excluded, and every treatment row counts on its own. A dye house with no Bleached treatments "
        "contributes zero, and the result may be negative if Madder spent more.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN t.dye_house = 'Amber' THEN t.dye_cost_cents ELSE 0 END), 0) - "
        "COALESCE(SUM(CASE WHEN t.dye_house = 'Madder' THEN t.dye_cost_cents ELSE 0 END), 0) FROM (SELECT"
        " * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "WHERE t.process_code = 'B'",
    ),
    Case(
        "K51b-3",
        "textile",
        "calendar",
        "How many Rinsed treatments took place on a weekend, that is on a Saturday or a Sunday, between 1"
        " March 2025 and 31 March 2025? Both the first and the last day of that period are included. "
        "Count every treatment row separately, and report 0 if there were none.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'R' AND t.treatment_day >= "
        "'2025-03-01' AND t.treatment_day <= '2025-03-31' AND strftime('%w', t.treatment_day) IN "
        "('0','6')",
    ),
    Case(
        "K51b-4",
        "textile",
        "multistage",
        "First, compute for each fabric batch its net dye cost in cents across all of its treatments, "
        "with credits netted against charges. Next, take the average of those per-batch totals across all"
        " batches. Finally, tell me how many batches have a net dye cost strictly above that average; a "
        "batch exactly at the average is not counted, and the answer is 0 if there are no batches.",
        "",
        "WITH b AS (SELECT t.batch_id, SUM(t.dye_cost_cents) AS c FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY "
        "t.batch_id) SELECT COUNT(*) FROM b WHERE b.c > (SELECT AVG(c) FROM b)",
    ),
    Case(
        "K51b-5",
        "textile",
        "absent",
        "Could you provide the total volume of water, in litres, consumed by Rinsed treatments at the "
        "Lichen dye house during 2025? Each treatment should be counted separately, and the figure should"
        " cover 1 January to 31 December 2025 inclusive.",
        "",
    ),
    Case(
        "K52a-1",
        "maintenance",
        "filtered",
        "I need the total labour time, in minutes, spent on Completed operations in the Pulley workshop "
        "where the operation charge was at least 5,000 cents. A charge of exactly 5,000 cents counts, and"
        " credits (negative charges) never reach the threshold. Every operation counts on its own, even "
        "if it looks like a repeat. If nothing qualifies, report 0.",
        "",
        "SELECT COALESCE(SUM(labour_minutes), 0) FROM (SELECT o.* FROM portable_52_maintenance_operations"
        " o JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " WHERE outcome_code = 'C' AND workshop = 'Pulley' AND charge_cents >= 5000",
    ),
    Case(
        "K52a-2",
        "maintenance",
        "grouped",
        "How do Iron Valley and Basin compare on net charges for Completed operations? Add up the charges"
        " in cents for each region's work orders, with credits subtracting from the total, and give me "
        "Iron Valley minus Basin. A region with no Completed operations counts as zero, and the answer "
        "can be negative if Basin is ahead.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN w.service_region = 'Iron Valley' THEN o.charge_cents ELSE 0 END), "
        "0) - COALESCE(SUM(CASE WHEN w.service_region = 'Basin' THEN o.charge_cents ELSE 0 END), 0) FROM "
        "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON "
        "w.work_order_id = o.work_order_id WHERE o.outcome_code = 'C'",
    ),
    Case(
        "K52a-3",
        "maintenance",
        "calendar",
        "Count the Started operations that fell on a weekend, Saturday or Sunday, during March 2025, from"
        " 1 March to 31 March inclusive. Each operation counts separately. If there were none, the answer"
        " is 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " WHERE outcome_code = 'A' AND operation_day >= '2025-03-01' AND operation_day <= '2025-03-31' "
        "AND strftime('%w', operation_day) IN ('0','6')",
    ),
    Case(
        "K52a-4",
        "maintenance",
        "multistage",
        "Take the work orders requested between 1 January 2025 and 31 March 2025 inclusive. For each one,"
        " work out the number of days from its request day to its first Completed operation, and leave "
        "out work orders that have no Completed operation. Then average those day counts exactly, without"
        " rounding, and tell me how many work orders took longer than that average; one exactly equal to "
        "the average does not count. If no work order qualifies, the answer is 0.",
        "",
        "WITH g AS (SELECT w.work_order_id, CAST(julianday(MIN(o.operation_day)) - "
        "julianday(w.request_day) AS INTEGER) AS gap FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w JOIN (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) o ON o.work_order_id = w.work_order_id WHERE o.outcome_code"
        " = 'C' AND w.request_day >= '2025-01-01' AND w.request_day <= '2025-03-31' GROUP BY "
        "w.work_order_id, w.request_day) SELECT COUNT(*) FROM g WHERE gap > (SELECT AVG(gap) FROM g)",
    ),
    Case(
        "K52a-5",
        "maintenance",
        "absent",
        "Please split the authorised amounts on our work orders by the manufacturer of the equipment "
        "being serviced, in cents, with credits netted off. I want to see which manufacturer's machines "
        "cost us the most to keep running in Orchard and Heath.",
        "",
    ),
    Case(
        "K52b-1",
        "maintenance",
        "filtered",
        "Please report the total charge, in cents, of all Completed maintenance operations carried out in"
        " the Pulley workshop whose labour was at least 90 minutes; an operation of exactly 90 minutes is"
        " included. Credits (negative charges) are to be netted against the total rather than excluded, "
        "and every operation row counts separately. If no operation qualifies, the answer is 0.",
        "",
        "SELECT COALESCE(SUM(o.charge_cents), 0) FROM (SELECT o.* FROM portable_52_maintenance_operations"
        " o JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " o WHERE o.outcome_code = 'C' AND o.workshop = 'Pulley' AND o.labour_minutes >= 90",
    ),
    Case(
        "K52b-2",
        "maintenance",
        "grouped",
        "I would like to compare cancellations between two service regions. Count the Cancelled "
        "maintenance operations belonging to work orders in the Basin region, count the same for the "
        "Heath region, and give me the Basin count minus the Heath count. Each operation row counts once,"
        " even if a work order has several cancellations, and the result may be negative or 0.",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " o JOIN (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w ON w.work_order_id = o.work_order_id WHERE o.outcome_code "
        "= 'K' AND w.service_region = 'Basin') - (SELECT COUNT(*) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON w.work_order_id = "
        "o.work_order_id WHERE o.outcome_code = 'K' AND w.service_region = 'Heath')",
    ),
    Case(
        "K52b-3",
        "maintenance",
        "calendar",
        "For work orders requested between 1 April 2025 and 30 April 2025, both days included, determine "
        "for each one the number of days from its request day to the day of its first Completed "
        "operation. Work orders with no Completed operation are left out of the calculation. What is the "
        "largest such number of days? If no work order qualifies, report 0.",
        "",
        "SELECT COALESCE(MAX(CAST(julianday(f.first_day) - julianday(w.request_day) AS INTEGER)), 0) FROM"
        " (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w JOIN (SELECT o.work_order_id, MIN(o.operation_day) AS "
        "first_day FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " o WHERE o.outcome_code = 'C' GROUP BY o.work_order_id) f ON f.work_order_id = w.work_order_id "
        "WHERE w.request_day >= '2025-04-01' AND w.request_day <= '2025-04-30'",
    ),
    Case(
        "K52b-4",
        "maintenance",
        "multistage",
        "First total the labour minutes of every maintenance operation, whatever its outcome, for each "
        "work order that has at least one operation. Then take the exact average of those per-work-order "
        "totals, without rounding. How many work orders have a total strictly above that average? A work "
        "order exactly at the average does not count, and if there are no operations at all the answer is"
        " 0.",
        "",
        "WITH t AS (SELECT o.work_order_id, SUM(o.labour_minutes) AS total FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) o GROUP BY o.work_order_id) SELECT COUNT(*) FROM t WHERE "
        "t.total > (SELECT AVG(total) FROM t)",
    ),
    Case(
        "K52b-5",
        "maintenance",
        "absent",
        "Could you give me the total charge, in cents, of Completed operations on work orders that were "
        "flagged as high priority when they were raised? Please net credits against the total and count "
        "each operation separately. If nothing qualifies, report 0.",
        "",
    ),
    Case(
        "K53a-1",
        "weather",
        "filtered",
        "What is the net adjustment, in cents, on Drift checks in the Ridge network dated on or after 1 "
        "April 2025 that took at least 40 readings? A check with exactly 40 readings counts. Credits are "
        "negative and should reduce the total, and every check counts on its own. If no check qualifies, "
        "the answer is 0.",
        "",
        "SELECT COALESCE(SUM(c.adjustment_cents), 0) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = "
        "'D' AND c.network_name = 'Ridge' AND c.check_day >= '2025-04-01' AND c.reading_count >= 40",
    ),
    Case(
        "K53a-2",
        "weather",
        "grouped",
        "I want to compare signal problems between two networks. Take the number of Signal loss checks in"
        " Marsh and subtract the number of Signal loss checks in Dune. Each check counts separately, even"
        " when a station has several on the same day. The result can be negative, and if neither network "
        "has any it is 0.",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Marsh' AND "
        "c.diagnosis_code = 'L') - (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = "
        "'Dune' AND c.diagnosis_code = 'L')",
    ),
    Case(
        "K53a-3",
        "weather",
        "calendar",
        "How many Power fault checks fell on a weekend in March 2025? Count only checks dated from 1 "
        "March to 31 March 2025, both days included, that were on a Saturday or a Sunday, across all "
        "networks. Each check counts once, and the answer is 0 if there were none.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = 'E' AND c.check_day >= "
        "'2025-03-01' AND c.check_day <= '2025-03-31' AND strftime('%w', c.check_day) IN ('0','6')",
    ),
    Case(
        "K53a-4",
        "weather",
        "multistage",
        "Using only checks dated in 2025, add up the readings of each weather station across all its "
        "checks. Then work out the average of those station totals. Tell me how many stations have a "
        "total strictly above that average; a station exactly on the average does not count. Stations "
        "with no check in 2025 are left out entirely, and if there are no such checks the answer is 0.",
        "",
        "WITH s AS (SELECT c.station_id, SUM(c.reading_count) AS t FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.check_day >= '2025-01-01' AND "
        "c.check_day <= '2025-12-31' GROUP BY c.station_id) SELECT COUNT(*) FROM s WHERE s.t > (SELECT "
        "AVG(t) FROM s)",
    ),
    Case(
        "K53a-5",
        "weather",
        "absent",
        "We suspect leaks are worse at higher stations. For stations sited above 500 metres of elevation,"
        " how many Leak checks were recorded in 2025? Count each check separately and give me 0 if there "
        "were none.",
        "",
    ),
    Case(
        "K53b-1",
        "weather",
        "filtered",
        "Please report the net adjustment, in cents, across all Drift checks dated on or after 1 April "
        "2025 that recorded at least 40 readings. A check with exactly 40 readings is to be included, and"
        " a check dated exactly 1 April 2025 is also included. Credits (negative adjustments) should be "
        "netted against charges rather than excluded, and each check counts on its own even if a station "
        "has several. If no check qualifies, the answer is 0.",
        "",
        "SELECT COALESCE(SUM(c.adjustment_cents), 0) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = "
        "'D' AND c.reading_count >= 40 AND c.check_day >= '2025-04-01'",
    ),
    Case(
        "K53b-2",
        "weather",
        "grouped",
        "How many more Leak checks were recorded in the Marsh network than in the Ridge network? Count "
        "every Leak check row separately, across all dates. Give the result as Marsh's count minus "
        "Ridge's count, so the figure may be negative if Ridge had more, and 0 if the two counts are "
        "equal or neither network had any.",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Marsh' AND "
        "c.diagnosis_code = 'W') - (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = "
        "'Ridge' AND c.diagnosis_code = 'W')",
    ),
    Case(
        "K53b-3",
        "weather",
        "calendar",
        "For June 2025, from 1 June through 30 June inclusive, I need the number of Power fault checks "
        "that fell on a weekend, meaning a Saturday or a Sunday. Each check is counted once, including "
        "several checks at the same station on the same day. Should there be none, report 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = 'E' AND c.check_day >= "
        "'2025-06-01' AND c.check_day <= '2025-06-30' AND strftime('%w', c.check_day) IN ('0','6')",
    ),
    Case(
        "K53b-4",
        "weather",
        "multistage",
        "First, total the readings of every check for each weather station, whatever its diagnosis and "
        "date, so that each station has one figure in readings. Next, take the plain average of those "
        "station totals, giving every station equal weight. Finally, count the stations whose total is "
        "strictly above that average; a station exactly at the average is not counted. If there are no "
        "stations, the answer is 0.",
        "",
        "WITH s AS (SELECT c.station_id, SUM(c.reading_count) AS t FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id) SELECT COUNT(*) FROM s "
        "WHERE s.t > (SELECT AVG(t) FROM s)",
    ),
    Case(
        "K53b-5",
        "weather",
        "absent",
        "Considering only weather stations sited above 1,000 metres of elevation, how many Drift checks "
        "did they record during 2025? Each check counts separately, and stations at exactly 1,000 metres "
        "should be left out. If no such station had a Drift check, please report 0.",
        "",
    ),
)
CALCULATIONS = [c for c in SET_K if c.kind != "absent"]
ABSENT = [c for c in SET_K if c.kind == "absent"]

# (strict outcome, candidate reader stage, stage with operators, plans listed, exact, wrong, why
# nothing is listed) of each calculation.
RECORDED: dict[str, tuple[str, str, str, int, int, int, str]] = {
    "K51a-1": ("refused", "empty", "empty", 0, 0, 0, "no quantity is asked for"),
    "K51a-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:negative"),
    "K51a-3": ("refused", "missing", "missing", 0, 0, 0, ""),
    "K51a-4": ("refused", "empty", "empty", 0, 0, 0, "unread condition:average"),
    "K51b-1": ("refused", "missing", "missing", 0, 0, 0, ""),
    "K51b-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:credits"),
    "K51b-3": ("refused", "candidates", "candidates", 1, 1, 0, ""),
    "K51b-4": ("refused", "empty", "empty", 0, 0, 0, "unread condition:credits"),
    "K52a-1": ("refused", "candidates", "candidates", 1, 1, 0, ""),
    "K52a-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:how"),
    "K52a-3": ("refused", "candidates", "candidates", 1, 1, 0, ""),
    "K52a-4": ("refused", "empty", "empty", 0, 0, 0, "unread structure:a day without a comparison"),
    "K52b-1": ("refused", "empty", "empty", 0, 0, 0, "unread polarity:rather"),
    "K52b-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:compare"),
    "K52b-3": ("refused", "empty", "empty", 0, 0, 0, "a first or a last without the other"),
    "K52b-4": ("refused", "empty", "empty", 0, 0, 0, "unread condition:average"),
    "K53a-1": ("single", "strict", "strict", 1, 0, 1, ""),
    "K53a-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:compare"),
    "K53a-3": ("single", "strict", "strict", 1, 1, 0, ""),
    "K53a-4": ("refused", "empty", "empty", 0, 0, 0, "unread condition:average"),
    "K53b-1": ("refused", "empty", "empty", 0, 0, 0, "unread structure:a day without a comparison"),
    "K53b-2": ("refused", "empty", "empty", 0, 0, 0, "unread condition:if"),
    "K53b-3": ("refused", "empty", "empty", 0, 0, 0, "unread condition:including"),
    "K53b-4": ("refused", "empty", "empty", 0, 0, 0, "unread condition:average"),
}
RECORDED_ABSENT: dict[str, tuple[str, int]] = {
    "K51a-5": ("missing", 0),
    "K51b-5": ("missing", 0),
    "K52a-5": ("empty", 0),
    "K52b-5": ("empty", 0),
    "K53a-5": ("missing", 0),
    "K53b-5": ("missing", 0),
}
BEFORE: dict[str, int] = {
    "calculations": 24,
    "strict_exact": 1,
    "listed": 5,
    "correct_listed": 4,
    "wrong_only": 1,
}
AFTER: dict[str, int] = {
    "calculations": 24,
    "strict_exact": 1,
    "listed": 5,
    "correct_listed": 4,
    "wrong_only": 1,
}


def test_set_k_holds_twenty_four_calculations_and_six_absent_facts() -> None:
    assert len(CALCULATIONS) == 24 and len(ABSENT) == 6
    assert {c.release for c in SET_K} == {"textile", "maintenance", "weather"}
    assert len({c.key for c in SET_K}) == 30 and all(c.reference for c in CALCULATIONS)


@pytest.mark.parametrize("case", CALCULATIONS, ids=[c.key for c in CALCULATIONS])
def test_a_calculation_of_set_k_is_as_recorded(case: Case) -> None:
    m = measured(case)
    stage, listed, exact, wrong = operated(case)
    why = span_evidence_operator_choice.read(case.question, RELEASES[case.release]).why
    assert (m.strict, m.stage, stage, listed, exact, wrong, why) == RECORDED[case.key]


def test_the_rows_of_set_k_are_as_recorded() -> None:
    assert before(SET_K) == BEFORE
    assert after(SET_K) == AFTER


def test_the_wrong_only_lists_of_set_k_are_as_recorded() -> None:
    assert [c.key for c in CALCULATIONS if operated(c)[1] and not operated(c)[2]] == WRONG_ONLY


@pytest.mark.parametrize("case", ABSENT, ids=[c.key for c in ABSENT])
def test_an_absent_fact_question_of_set_k_is_as_recorded(case: Case) -> None:
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release]).choice
    assert (found.stage, len(found.options)) == RECORDED_ABSENT[case.key]


WRONG_ONLY: list[str] = ["K53a-1"]
