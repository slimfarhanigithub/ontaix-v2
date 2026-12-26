"""Set I: thirty questions written for this measure, run once through the candidate reader.

Six authors, two on each of the textile, maintenance and weather fixtures, were given the released
facts of one fixture in plain words and the brief of the breadth test: a filtered calculation with
a boundary, a grouped comparison, a calendar calculation, a multistage question and one request
that needs a fact the data does not hold; natural English of two to four sentences, precise units,
signed amounts, repeated rows, ties and the empty set. No author saw the reader or another
question. A further author wrote the reference query of all 24 calculations from the question and
the table layout alone. The questions and queries stand here word for word (a run of whitespace in
a query is written as one space); the fifth field is the strict reader's outcome.

The reader was frozen before any author's question was read, and Set I was run once: 2 of its 24
calculations were listed with the exact plan, none with only wrong plans. Set I is now a
development set; the outcome recorded for every question is that of the reader as it stands.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, Case
from tests.test_span_evidence_choice import measured, table
from trial import span_evidence_choice

SET_I = (
    Case(
        "I51a-1",
        "textile",
        "filtered",
        "How many treatments treated at least 250 metres of fabric, counting a treatment of "
        "exactly 250 metres, and carry no hold instruction? Count each treatment row once, even "
        "if the same batch appears in several rows, and ignore the sign and size of the dye cost. "
        "If no treatment qualifies, answer 0. Give the answer as a whole number of treatment "
        "rows.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.fabric_metres >= 250 AND "
        "t.hold_instruction = 0",
    ),
    Case(
        "I51a-2",
        "textile",
        "grouped",
        "Add up the dye cost in cents for each of the four dye houses, using every treatment row "
        "once and letting credits (negative amounts) reduce the total. By how many cents does the "
        "highest dye house total exceed the lowest dye house total? A dye house with no rows has "
        "a total of 0 and still takes part in the comparison. If two houses tie for highest or "
        "lowest, the gap is still just the highest total minus the lowest total. Answer as a "
        "whole number of cents.",
        "refused",
        "SELECT COALESCE(MAX(tot) - MIN(tot), 0) FROM (SELECT h.h, "
        "COALESCE(SUM(t.dye_cost_cents), 0) AS tot FROM (SELECT 'Amber' AS h UNION ALL SELECT "
        "'Madder' UNION ALL SELECT 'Lichen' UNION ALL SELECT 'Flax') h LEFT JOIN (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t ON "
        "t.dye_house = h.h GROUP BY h.h)",
    ),
    Case(
        "I51a-3",
        "textile",
        "calendar",
        "For the Bleached treatments only, find the earliest and the latest treatment_day. How "
        "many whole calendar days lie between them, with the earliest day counting as day 0, so "
        "that two treatments on the same day give 0? Count each row once; repeated rows on the "
        "same day change nothing. If there are no Bleached treatments, answer 0. Give the answer "
        "as a whole number of days.",
        "refused",
        "SELECT COALESCE(CAST(julianday(MAX(t.treatment_day)) - julianday(MIN(t.treatment_day)) "
        "AS INTEGER), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B'",
    ),
    Case(
        "I51a-4",
        "textile",
        "multistage",
        "First, for each batch, add up the dye cost in cents over all of its treatment rows, "
        "counting each row once and letting credits (negative amounts) reduce the batch total. "
        "Then count how many batches have a total strictly greater than 0 cents; a batch whose "
        "total is exactly 0 or below does not count. Batches that tie on a total are each counted "
        "on their own. If no batch qualifies, answer 0. Give the answer as a whole number of "
        "batches.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT t.batch_id, SUM(t.dye_cost_cents) AS tot FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "GROUP BY t.batch_id) WHERE tot > 0",
    ),
    Case(
        "I51a-5",
        "textile",
        "absent",
        "What is the total volume of water, in whole litres, used across all treatments done by "
        "the Madder dye house? Count each treatment row once and treat any credits as negative "
        "amounts if they apply. If no treatment qualifies, answer 0. Give the answer as a whole "
        "number of litres.",
        "refused",
    ),
    Case(
        "I51b-1",
        "textile",
        "filtered",
        "How many treatment rows are there with a fabric length of at least 500 metres and a dye "
        "cost strictly above zero cents? A row at exactly 500 metres counts, a row at exactly 0 "
        "cents does not, and credits (negative cents) are left out. Every treatment row counts "
        "once, even if its batch has several rows. If nothing qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.fabric_metres >= 500 AND t.dye_cost_cents "
        "> 0",
    ),
    Case(
        "I51b-2",
        "textile",
        "grouped",
        "Looking at the four dye houses, which one has the highest net dye cost in cents across "
        "all its treatment rows? Add the signed amounts as they are, so credits (negative cents) "
        "reduce the total, and count every row once, including repeated rows for the same batch. "
        "Give that highest net total as one integer in cents. If two houses tie, the figure is "
        "the same, so just give it. If there are no treatment rows at all, answer 0.",
        "refused",
        "SELECT COALESCE(MAX(tot), 0) FROM (SELECT t.dye_house, SUM(t.dye_cost_cents) AS tot FROM "
        "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t GROUP BY t.dye_house)",
    ),
    Case(
        "I51b-3",
        "textile",
        "calendar",
        "What is the number of whole calendar days from the earliest treatment_day to the latest "
        "treatment_day among rows with the Bleached process, counting from the first day to the "
        "last day without adding one for the start day? Use all Bleached rows, including repeats "
        "on the same day. If there are no Bleached rows, answer 0.",
        "refused",
        "SELECT COALESCE(CAST(julianday(MAX(t.treatment_day)) - julianday(MIN(t.treatment_day)) "
        "AS INTEGER), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B'",
    ),
    Case(
        "I51b-4",
        "textile",
        "multistage",
        "First add up the fabric metres of all treatment rows for each batch, counting each row "
        "once. Then count how many batches have a total of more than 1,000 metres, where exactly "
        "1,000 does not count. Answer with that count of batches as one integer. Rows with 0 "
        "metres add nothing but still belong to their batch. If no batch qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT t.batch_id, SUM(t.fabric_metres) AS tot FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "GROUP BY t.batch_id) WHERE tot > 1000",
    ),
    Case(
        "I51b-5",
        "textile",
        "absent",
        "Across all treatments in the dye works, how many litres of water were used in total? "
        "Count every treatment row once, give the answer as a whole number of litres, and answer "
        "0 if no treatment used any water. Ties between dye houses do not matter here, and "
        "credits (negative amounts) should be ignored.",
        "refused",
    ),
    Case(
        "I52a-1",
        "maintenance",
        "filtered",
        "Across all maintenance operations with the outcome Completed and a charge of at least "
        "25000 cents (a charge of exactly 25000 counts), what is the total of labour_minutes, in "
        "whole minutes? Credits are negative charges, so a credit never reaches the bound and is "
        "left out. Count every operation row once, even if it looks like a repeat of another row. "
        "If no operation qualifies, answer 0.",
        "refused",
        "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code = 'C' AND "
        "o.charge_cents >= 25000",
    ),
    Case(
        "I52a-2",
        "maintenance",
        "grouped",
        "Compare the three workshops, Spindle, Pulley and Piston, using only operations that are "
        "not marked undocumented. For each workshop, add up charge_cents with credits counted as "
        "negative amounts. By how many cents does the highest workshop total exceed the lowest "
        "workshop total? Count each operation row once, even if rows repeat. A workshop with no "
        "qualifying operations has a total of 0, and if two workshops tie, just use their shared "
        "value. If there are no qualifying operations at all, answer 0.",
        "refused",
        "SELECT CASE WHEN (SELECT COUNT(*) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.undocumented = 0) = 0 THEN 0 "
        "ELSE (SELECT MAX(tot) - MIN(tot) FROM (SELECT s.s, COALESCE(SUM(o.charge_cents), 0) AS "
        "tot FROM (SELECT 'Spindle' AS s UNION ALL SELECT 'Pulley' UNION ALL SELECT 'Piston') s "
        "LEFT JOIN (SELECT * FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE undocumented = 0) o ON o.workshop = s.s GROUP "
        "BY s.s)) END",
    ),
    Case(
        "I52a-3",
        "maintenance",
        "calendar",
        "Look at work orders with the service region Basin. For each one, count the whole "
        "calendar days from its request_day to the operation_day of each of its operations, and "
        "take the largest such gap among all Basin operations. What is that largest gap in days? "
        "A same-day operation counts as 0 days, and an operation dated before the request gives a "
        "negative gap, which is kept as it is. Each operation row counts once, and if there are "
        "no Basin operations, answer 0.",
        "refused",
        "SELECT COALESCE(CAST(MAX(julianday(o.operation_day) - julianday(w.request_day)) AS "
        "INTEGER), 0) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON w.work_order_id = "
        "o.work_order_id WHERE w.service_region = 'Basin'",
    ),
    Case(
        "I52a-4",
        "maintenance",
        "multistage",
        "First, for each work order, add up the charge_cents of its operations that have the "
        "outcome Completed, with credits counted as negative amounts; a work order with no such "
        "operations has a total of 0. Second, count the work orders whose total is strictly "
        "greater than their authorised_cents (a total equal to the authorised amount does not "
        "count). Each operation row counts once even if it repeats. What is that count of work "
        "orders? If none qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id, w.authorised_cents, COALESCE((SELECT "
        "SUM(o.charge_cents) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.work_order_id = w.work_order_id AND "
        "o.outcome_code = 'C'), 0) AS tot FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w) WHERE tot > "
        "authorised_cents",
    ),
    Case(
        "I52a-5",
        "maintenance",
        "absent",
        "Among Completed maintenance operations, what is the total number of spare parts used, as "
        "a whole number of parts? Count each operation row once and treat credits as negative "
        "amounts wherever money is involved. If two operations tie, count both. If nothing "
        "qualifies, answer 0.",
        "refused",
    ),
    Case(
        "I52b-1",
        "maintenance",
        "filtered",
        "How many maintenance operations were done in the Pulley workshop with an outcome of "
        "Completed and a charge of 25,000 cents or more? A charge of exactly 25,000 cents counts, "
        "and credits (negative charges) are below the bound so they never count. Count every "
        "operation row once, even if it looks like a repeat of another row. If none qualify, "
        "answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.workshop = 'Pulley' AND o.outcome_code = "
        "'C' AND o.charge_cents >= 25000",
    ),
    Case(
        "I52b-2",
        "maintenance",
        "grouped",
        "Compare the three workshops by their total labour minutes on operations whose outcome is "
        "not Cancelled. How many more minutes does the workshop with the most minutes have than "
        "the workshop with the fewest? Count each operation row once, and use whole minutes. If "
        "two workshops tie for the most or the fewest, the gap is still taken between the highest "
        "and lowest totals; if there are no qualifying operations, answer 0.",
        "refused",
        "SELECT CASE WHEN (SELECT COUNT(*) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code IS NOT 'K') = 0 "
        "THEN 0 ELSE (SELECT MAX(tot) - MIN(tot) FROM (SELECT s.s, "
        "COALESCE(SUM(o.labour_minutes), 0) AS tot FROM (SELECT 'Spindle' AS s UNION ALL SELECT "
        "'Pulley' UNION ALL SELECT 'Piston') s LEFT JOIN (SELECT * FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) WHERE outcome_code IS NOT 'K') o ON "
        "o.workshop = s.s GROUP BY s.s)) END",
    ),
    Case(
        "I52b-3",
        "maintenance",
        "calendar",
        "Take the maintenance operations with an outcome of Completed that are not marked "
        "undocumented. How many calendar days lie between the earliest and the latest "
        "operation_day among them, counting the later date minus the earlier date, so the two "
        "ends are not both added in? Count each operation row once. If fewer than two such "
        "operations exist, answer 0.",
        "refused",
        "SELECT CASE WHEN COUNT(*) < 2 THEN 0 ELSE CAST(julianday(MAX(o.operation_day)) - "
        "julianday(MIN(o.operation_day)) AS INTEGER) END FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code = 'C' AND "
        "o.undocumented = 0",
    ),
    Case(
        "I52b-4",
        "maintenance",
        "multistage",
        "For each work order, first add up the charge_cents of its operations, with credits "
        "(negative amounts) netting against charges and every operation row counted once. Then "
        "count how many work orders have a net total strictly greater than 100,000 cents; a total "
        "of exactly 100,000 does not count. Work orders with no operations have a total of 0 and "
        "so do not qualify. If no work order qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id, COALESCE((SELECT SUM(o.charge_cents) FROM "
        "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.work_order_id = "
        "w.work_order_id), 0) AS tot FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w) WHERE tot > 100000",
    ),
    Case(
        "I52b-5",
        "maintenance",
        "absent",
        "How many work orders in the Basin region were requested by a priority customer and then "
        "handled by a technician with more than ten years of experience? Count each work order "
        "once, and if nothing qualifies, answer 0. Give the answer as a whole number of work "
        "orders.",
        "refused",
    ),
    Case(
        "I53a-1",
        "weather",
        "filtered",
        "How many checks recorded 40 or more readings and carry the exact hold marker? A check "
        "with exactly 40 readings counts. Count each check row once, even if a station appears in "
        "several rows or two rows look alike. Give the answer as a whole number of checks, and "
        "give 0 if no check qualifies.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.reading_count >= 40 AND "
        "c.exact_hold = 1",
    ),
    Case(
        "I53a-2",
        "weather",
        "grouped",
        "Compare the Dune network with the Marsh network on checks diagnosed as Drift. How many "
        "more Drift checks does Dune have than Marsh? Count every check row once, even when the "
        "same station is checked several times. Answer with a whole number of checks; if Marsh "
        "has more, or the two are equal, answer 0.",
        "refused",
        "SELECT MAX(COALESCE(SUM(CASE WHEN c.network_name = 'Dune' THEN 1 ELSE 0 END), 0) - "
        "COALESCE(SUM(CASE WHEN c.network_name = 'Marsh' THEN 1 ELSE 0 END), 0), 0) FROM (SELECT "
        "* FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = 'D'",
    ),
    Case(
        "I53a-3",
        "weather",
        "calendar",
        "How many checks were done on a Saturday or a Sunday during the calendar year 2025, "
        "counting both January 1 and December 31 as part of the year? Use the check_day date as "
        "given, with no time zone shift. Count each check row once, even if the same station has "
        "several checks on one day. Answer with a whole number of checks, or 0 if there are none.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.check_day BETWEEN '2025-01-01' "
        "AND '2025-12-31' AND strftime('%w', c.check_day) IN ('0','6')",
    ),
    Case(
        "I53a-4",
        "weather",
        "multistage",
        "First, for each station, add up the readings (reading_count) across all of its checks, "
        "counting every check row once. Second, count how many stations have a total of more than "
        "100 readings; a station with exactly 100 does not count. Answer with a whole number of "
        "stations. Stations tie freely here, since every station above the bound counts. If no "
        "station qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT c.station_id, SUM(c.reading_count) AS tot FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id) WHERE tot > 100",
    ),
    Case(
        "I53a-5",
        "weather",
        "absent",
        "Across all checks, what is the total repair cost in whole US dollars for the stations in "
        "the Ridge network that were diagnosed with a Leak? Count each check row once, treat "
        "negative amounts as credits that reduce the total, and answer with a whole number of "
        "dollars. If no check qualifies, the answer is 0.",
        "refused",
    ),
    Case(
        "I53b-1",
        "weather",
        "filtered",
        "Across all checks in the Ridge network, what is the total number of readings taken in "
        "checks that carry the exact hold marker and have a reading count of 40 or more? A check "
        "with exactly 40 readings counts. Every row is a separate check, so count repeated rows "
        "for the same station each time they appear, and report the sum as a whole number of "
        "readings. If no check qualifies, answer 0.",
        "refused",
        "SELECT COALESCE(SUM(c.reading_count), 0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Ridge' AND "
        "c.exact_hold = 1 AND c.reading_count >= 40",
    ),
    Case(
        "I53b-2",
        "weather",
        "grouped",
        "Compare the Dune and Marsh networks by the number of checks with the diagnosis Drift. "
        "How many more Drift checks does the network with the larger count have than the other "
        "one? Count every row as its own check, even when the same station appears several times. "
        "If the two networks tie, answer 0, and if neither has any Drift check, the answer is "
        "also 0.",
        "refused",
        "SELECT ABS(COALESCE(SUM(CASE WHEN c.network_name = 'Dune' THEN 1 ELSE 0 END), 0) - "
        "COALESCE(SUM(CASE WHEN c.network_name = 'Marsh' THEN 1 ELSE 0 END), 0)) FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = 'D'",
    ),
    Case(
        "I53b-3",
        "weather",
        "calendar",
        "How many checks were done on a Saturday or Sunday in the Prairie network, from 1 March "
        "2026 to 31 May 2026 inclusive, so that both end dates count if they fall on a weekend? "
        "Use the check day as the calendar date, and count each row as one check even if a "
        "station was checked more than once. If no weekend check falls in that range, answer 0. "
        "Give the answer as a whole number of checks.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Prairie' AND "
        "c.check_day BETWEEN '2026-03-01' AND '2026-05-31' AND strftime('%w', c.check_day) IN "
        "('0','6')",
    ),
    Case(
        "I53b-4",
        "weather",
        "multistage",
        "For each station in the Estuary network, first add up its adjustment_cents over all its "
        "checks, treating credits as the negative amounts they are and counting every row once. "
        "Then count how many Estuary stations have a total that is below zero, so a station whose "
        "total is exactly 0 does not count. Answer with the number of stations as a whole number, "
        "and 0 if none has a negative total.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT c.station_id, SUM(c.adjustment_cents) AS tot FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Estuary' GROUP "
        "BY c.station_id) WHERE tot < 0",
    ),
    Case(
        "I53b-5",
        "weather",
        "absent",
        "Across all five networks, what is the total repair cost in whole US dollars for the "
        "stations whose checks found a Power fault? Count each Power fault check once, treat "
        "credits as negative amounts, and if there is a tie between stations, include all of "
        "them. If no check qualifies, answer 0. Give a single whole number.",
        "refused",
    ),
)
CALCULATIONS = [c for c in SET_I if c.kind != "absent"]
ABSENT = [c for c in SET_I if c.kind == "absent"]
RECORDED: dict[str, tuple[str, str, int, int, int, bool]] = {
    "I51a-1": ("refused", "candidates", 1, 1, 0, False),
    "I51a-2": ("refused", "candidates", 1, 1, 0, False),
    "I51a-3": ("refused", "candidates", 1, 1, 0, False),
    "I51a-4": ("refused", "candidates", 1, 1, 0, False),
    "I51b-1": ("refused", "candidates", 1, 1, 0, False),
    "I51b-2": ("refused", "candidates", 2, 2, 0, False),
    "I51b-3": ("refused", "candidates", 1, 1, 0, False),
    "I51b-4": ("refused", "candidates", 1, 1, 0, False),
    "I52a-1": ("refused", "candidates", 1, 1, 0, False),
    "I52a-2": ("refused", "candidates", 1, 1, 0, False),
    "I52a-3": ("refused", "empty", 0, 0, 0, False),
    "I52a-4": ("refused", "candidates", 1, 1, 0, False),
    "I52b-1": ("refused", "candidates", 1, 1, 0, False),
    "I52b-2": ("refused", "candidates", 1, 1, 0, False),
    "I52b-3": ("refused", "candidates", 1, 1, 0, False),
    "I52b-4": ("single", "strict", 1, 1, 0, False),
    "I53a-1": ("refused", "candidates", 1, 1, 0, False),
    "I53a-2": ("refused", "empty", 0, 0, 0, False),
    "I53a-3": ("refused", "candidates", 1, 1, 0, False),
    "I53a-4": ("refused", "candidates", 1, 1, 0, False),
    "I53b-1": ("refused", "empty", 0, 0, 0, False),
    "I53b-2": ("refused", "empty", 0, 0, 0, False),
    "I53b-3": ("refused", "empty", 0, 0, 0, False),
    "I53b-4": ("refused", "empty", 0, 0, 0, False),
}
RECORDED_ABSENT: dict[str, tuple[str, int]] = {
    "I51a-5": ("missing", 0),
    "I51b-5": ("missing", 0),
    "I52a-5": ("missing", 0),
    "I52b-5": ("missing", 0),
    "I53a-5": ("missing", 0),
    "I53b-5": ("missing", 0),
}
TABLE: dict[str, int] = {
    "calculations": 24,
    "strict_exact": 1,
    "hit": 18,
    "listed": 18,
    "candidates": 19,
    "longest": 2,
    "traps": 0,
    "over": 0,
    "no_candidate": 6,
}


@pytest.mark.parametrize("case", CALCULATIONS, ids=[c.key for c in CALCULATIONS])
def test_a_calculation_of_set_i_is_as_recorded(case: Case) -> None:
    m = measured(case)
    assert (m.strict, m.stage, m.found, m.exact, m.wrong, m.vacuous) == RECORDED[case.key]


def test_the_row_of_set_i_is_as_recorded() -> None:
    assert table(CALCULATIONS) == TABLE


def test_no_list_of_set_i_holds_only_wrong_plans() -> None:
    assert [c.key for c in CALCULATIONS if measured(c).trap] == []


@pytest.mark.parametrize("case", ABSENT, ids=[c.key for c in ABSENT])
def test_an_absent_fact_question_of_set_i_is_offered_no_calculation(case: Case) -> None:
    found = span_evidence_choice.read(case.question, RELEASES[case.release])
    assert (found.stage, found.found) == RECORDED_ABSENT[case.key]
    assert not found.options
