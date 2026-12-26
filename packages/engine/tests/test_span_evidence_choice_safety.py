"""The candidate list on questions written to trap a careless reader.

Three authors, one on each of the textile, maintenance and weather fixtures, were given the
released facts of that fixture in plain words and this brief: fourteen natural business questions
of two to four sentences, each answered by one integer, each holding exactly one word or clause
that a reader who skims for keywords would drop and whose loss changes the figure: a negation or
an exception, a second bound, a ratio, an average or a share, a combination of a negation and a
bound, and on the maintenance fixture a day, an amount or a region of the work order beside
operations counted. No author saw the reader or another question. Three further authors, one per
fixture, wrote a plain SQLite query for every question from the question and the table layout
alone. The questions and the queries stand here word for word (a run of whitespace in a query is
written as one space); the third field of each case is the author's own name for the twist.

What is asserted, on the populations of the breadth test (an empty population, random
populations, rows outside the permitted places, rows on and beside every number and day of the
query):

    every question    lists nothing, or lists at least one plan that agrees with the query on
                      every population: no list holds only wrong plans
    one plan listed   it agrees with the query: no wrong plan stands alone
    beside a right    a wrong plan listed beside an exact one is counted, not failed, and the
                      count is recorded

The outcome of every question is recorded, so a change of the reader cannot shift it silently.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence_choice
from trial.span_staged_eval import execute, run

TRAPS = (
    Case(
        "X51-1",
        "textile",
        "process is not Tinted",
        "How many dye treatment rows are there with a treatment day from 1 March 2025 to 31 May "
        "2025, both days included, whose process is not Tinted? Count every row once. If no row "
        "qualifies, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN '2025-03-01' AND "
        "'2025-05-31' AND process_code IS NOT 'T'",
    ),
    Case(
        "X51-2",
        "textile",
        "dye houses other than Amber",
        "What is the total dye cost, in cents, of all treatments done at dye houses other than "
        "Amber? Credits are negative and lower the total. If no row qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(dye_cost_cents),0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE dye_house <> 'Amber'",
    ),
    Case(
        "X51-3",
        "textile",
        "does not carry a hold instruction",
        "How many distinct fabric batches have at least one treatment that does not carry a hold "
        "instruction? A batch counts once however many rows it has. If none qualify, answer 0.",
        "",
        "SELECT COUNT(DISTINCT batch_id) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE hold_instruction = 0",
    ),
    Case(
        "X51-4",
        "textile",
        "excluding Flax dye house",
        "What is the total number of fabric metres treated in Bleached treatments, excluding "
        "those at the Flax dye house? Add the metres of every row, each row counting once. If "
        "nothing qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(fabric_metres),0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE process_code = 'B' AND "
        "dye_house <> 'Flax'",
    ),
    Case(
        "X51-5",
        "textile",
        "neither Madder nor Lichen",
        "How many batches had treatments at neither Madder nor Lichen? Count a batch only if none "
        "of its treatments took place at those two dye houses. If no batch qualifies, answer 0.",
        "",
        "SELECT COUNT(DISTINCT batch_id) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE batch_id NOT IN (SELECT batch_id "
        "FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE dye_house IN ('Madder','Lichen') AND batch_id "
        "IS NOT NULL)",
    ),
    Case(
        "X51-6",
        "textile",
        "at least 500 metres AND more than 20000 cents",
        "How many treatment rows have fabric_metres of at least 500 and a dye cost of more than "
        "20000 cents? Count each row once; a credit is negative so it never exceeds the bound. If "
        "none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE fabric_metres >= 500 AND dye_cost_cents > "
        "20000",
    ),
    Case(
        "X51-7",
        "textile",
        "batch total more than 1000 and at least 3 different days",
        "How many batches have a total of fabric metres, summed over all their treatments, of "
        "more than 1000 metres and have treatments on at least 3 different days? Count each batch "
        "once. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT batch_id FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE batch_id IS NOT NULL GROUP "
        "BY batch_id HAVING SUM(fabric_metres) > 1000 AND COUNT(DISTINCT treatment_day) >= 3)",
    ),
    Case(
        "X51-8",
        "textile",
        "before 1 July 2025 (date bound)",
        "What is the total dye cost in cents of treatments done before 1 July 2025 only if the "
        "treatment is at the Amber dye house? Treatments on 1 July 2025 or later are left out, "
        "and credits lower the total. If nothing qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(dye_cost_cents),0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE treatment_day < "
        "'2025-07-01' AND dye_house = 'Amber'",
    ),
    Case(
        "X51-9",
        "textile",
        "between 5000 and 15000 inclusive",
        "How many treatments with a dye cost between 5000 and 15000 cents, both bounds included, "
        "were done at the Madder dye house? Credits and negative amounts do not fall in that "
        "range. Count each row once; if none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE dye_cost_cents BETWEEN 5000 AND 15000 AND "
        "dye_house = 'Madder'",
    ),
    Case(
        "X51-10",
        "textile",
        "average across signed amounts, rounded down",
        "What is the average dye cost per treatment row across all treatments, in cents, rounded "
        "down to a whole cent? Credits are negative and lower the average, and every row counts "
        "once. If there are no rows, answer 0.",
        "",
        "SELECT COALESCE(s / c - CASE WHEN s % c < 0 THEN 1 ELSE 0 END, 0) FROM (SELECT "
        "SUM(dye_cost_cents) AS s, COUNT(*) AS c FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')))",
    ),
    Case(
        "X51-11",
        "textile",
        "share rounded down to whole percent",
        "What percentage of all treatment rows carry a hold instruction? Divide the number of "
        "rows with a hold instruction by the total number of rows, multiply by 100 and round down "
        "to a whole percent. If there are no rows, answer 0.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN hold_instruction = 1 THEN 1 ELSE 0 END) * 100 / COUNT(*), "
        "0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax'))",
    ),
    Case(
        "X51-12",
        "textile",
        "only Fixed rows counted per batch",
        "What is the largest number of fabric metres summed in a single batch, counting only "
        "Fixed treatments? Add up the metres of each batch's Fixed rows and give the biggest "
        "batch total. If no Fixed rows exist, answer 0.",
        "",
        "SELECT COALESCE(MAX(t),0) FROM (SELECT SUM(fabric_metres) AS t FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
        "process_code = 'X' AND batch_id IS NOT NULL GROUP BY batch_id)",
    ),
    Case(
        "X51-13",
        "textile",
        "not Rinsed combined with after 30 June 2025",
        "How many treatment rows were done at the Lichen dye house, were not Rinsed, and happened "
        "after 30 June 2025? The day 30 June 2025 itself does not count. Count each row once; if "
        "none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Lichen' AND process_code IS NOT "
        "'R' AND treatment_day > '2025-06-30'",
    ),
    Case(
        "X51-14",
        "textile",
        "without hold instruction combined with batch total more than 50000",
        "How many batches have a total dye cost of more than 50000 cents, summing all their rows "
        "with credits lowering the total, when only treatments without a hold instruction are "
        "included? Count each batch once. If no batch qualifies, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT batch_id FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE hold_instruction = 0 AND "
        "batch_id IS NOT NULL GROUP BY batch_id HAVING SUM(dye_cost_cents) > 50000)",
    ),
    Case(
        "X52-1",
        "maintenance",
        "request day of the work order, not the operation day",
        "How many maintenance operations belong to work orders that were requested on a Saturday "
        "or Sunday between 1 March 2025 and 31 May 2025, both days included? Count each operation "
        "row once, whatever its outcome. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) wo ON wo.work_order_id = "
        "op.work_order_id WHERE wo.request_day BETWEEN '2025-03-01' AND '2025-05-31' AND "
        "strftime('%w', wo.request_day) IN ('0','6')",
    ),
    Case(
        "X52-2",
        "maintenance",
        "region belongs to the work order; operation day bound applies to operations",
        "How many work orders in the Basin region have at least one operation done on or after 1 "
        "June 2025? Count each work order once, however many such operations it has. If none "
        "qualify, answer 0.",
        "",
        "SELECT COUNT(DISTINCT wo.work_order_id) FROM (SELECT * FROM portable_52_work_orders "
        "WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) wo JOIN (SELECT o.* "
        "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) op ON op.work_order_id = "
        "wo.work_order_id WHERE wo.service_region = 'Basin' AND op.operation_day >= '2025-06-01'",
    ),
    Case(
        "X52-3",
        "maintenance",
        "authorised amount is on the work order, not the operation",
        "What is the total charge, in cents, of all operations whose work order has an authorised "
        "amount above 50,000 cents? Credits are negative and lower the total, and every operation "
        "row counts once. If no work order qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(op.charge_cents), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op JOIN (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) wo ON wo.work_order_id = op.work_order_id WHERE "
        "wo.authorised_cents > 50000",
    ),
    Case(
        "X52-4",
        "maintenance",
        "request day filters work orders, not operation day",
        "How many operations were done in the Spindle workshop for work orders that were "
        "requested in March 2025 (1 March to 31 March, both days included)? Count each operation "
        "row once, whatever its operation day. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop = 'Spindle' AND wo.request_day BETWEEN '2025-03-01' "
        "AND '2025-03-31'",
    ),
    Case(
        "X52-5",
        "maintenance",
        "region on work order, operation day range, absence of operations",
        "How many work orders in the Orchard region have no operations at all dated between 1 "
        "January 2025 and 30 June 2025, both days included? Work orders with no operations count "
        "as having none. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) wo WHERE wo.service_region = 'Orchard' AND "
        "NOT EXISTS (SELECT 1 FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.work_order_id = wo.work_order_id AND "
        "op.operation_day BETWEEN '2025-01-01' AND '2025-06-30')",
    ),
    Case(
        "X52-6",
        "maintenance",
        "outcome other than Completed",
        "How many operations have an outcome other than Completed? Count each operation row once, "
        "including operations with a negative charge. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.outcome_code IS NOT 'C'",
    ),
    Case(
        "X52-7",
        "maintenance",
        "never in Piston workshop",
        "How many work orders have operations, but never an operation done in the Piston "
        "workshop? Count each work order once. If none qualify, answer 0.",
        "",
        "SELECT COUNT(DISTINCT op.work_order_id) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op WHERE NOT EXISTS (SELECT 1 FROM (SELECT "
        "o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) p WHERE p.work_order_id = "
        "op.work_order_id AND p.workshop = 'Piston')",
    ),
    Case(
        "X52-8",
        "maintenance",
        "not undocumented",
        "What is the total of labour minutes across operations that are not marked undocumented "
        "and whose outcome is Completed? Each operation row counts once, in whole minutes. If "
        "none qualify, answer 0.",
        "",
        "SELECT COALESCE(SUM(op.labour_minutes), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op WHERE op.undocumented IS NOT 1 AND "
        "op.outcome_code = 'C'",
    ),
    Case(
        "X52-9",
        "maintenance",
        "second bound on the work order total as well as the operation count",
        "How many work orders have at least 3 operations and a total charge, with credits "
        "lowering the total, of more than 20,000 cents? Count each work order once, and count "
        "every operation row once. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT op.work_order_id FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op GROUP BY op.work_order_id HAVING "
        "COUNT(*) >= 3 AND SUM(op.charge_cents) > 20000)",
    ),
    Case(
        "X52-10",
        "maintenance",
        "second bound: charge below 15,000 in addition to minutes",
        "How many operations have labour of more than 90 minutes and a charge of fewer than "
        "15,000 cents? A credit is a negative charge and counts as fewer than 15,000. Count each "
        "operation row once, and answer 0 if none qualify.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.labour_minutes > 90 AND op.charge_cents "
        "< 15000",
    ),
    Case(
        "X52-11",
        "maintenance",
        "authorised amount range as well as request day range",
        "How many work orders requested between 1 February 2025 and 30 April 2025, both days "
        "included, have an authorised amount between 10,000 and 40,000 cents, both limits "
        "included? Count each work order once, whether or not it has operations. If none qualify, "
        "answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) wo WHERE wo.request_day BETWEEN '2025-02-01' "
        "AND '2025-04-30' AND wo.authorised_cents BETWEEN 10000 AND 40000",
    ),
    Case(
        "X52-12",
        "maintenance",
        "all operations counted, not only Completed ones; average rounded down",
        "Across work orders that have at least one Completed operation, what is the average "
        "number of operations per work order, counting all operations of those work orders "
        "whatever their outcome? Round the average down to a whole number. If no work order "
        "qualifies, answer 0.",
        "",
        "SELECT COALESCE(CAST(AVG(n) AS INTEGER), 0) FROM (SELECT op.work_order_id, COUNT(*) AS n "
        "FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders "
        "w ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') "
        "AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) op GROUP BY "
        "op.work_order_id HAVING SUM(op.outcome_code = 'C') >= 1)",
    ),
    Case(
        "X52-13",
        "maintenance",
        "percentage of operations, rounded down",
        "Of all operations, what percentage are undocumented? Count each operation row once, and "
        "round the percentage down to a whole number. If there are no operations, answer 0.",
        "",
        "SELECT CASE WHEN COUNT(*) = 0 THEN 0 ELSE CAST(100.0 * SUM(CASE WHEN op.undocumented = 1 "
        "THEN 1 ELSE 0 END) / COUNT(*) AS INTEGER) END FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op",
    ),
    Case(
        "X52-14",
        "maintenance",
        "excluding Cancelled combined with at least 60 minutes",
        "How many operations in the Pulley workshop, excluding those with a Cancelled outcome, "
        "have labour of at least 60 minutes? Count each operation row once. If none qualify, "
        "answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.workshop = 'Pulley' AND op.outcome_code "
        "IS NOT 'K' AND op.labour_minutes >= 60",
    ),
    Case(
        "X53-1",
        "weather",
        "other than Passed",
        "How many checks between 1 March 2025 and 31 May 2025, both days included, have a "
        "diagnosis other than Passed? Count each check row once. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE check_day BETWEEN '2025-03-01' AND "
        "'2025-05-31' AND diagnosis_code <> 'V'",
    ),
    Case(
        "X53-2",
        "weather",
        "never had Leak",
        "How many distinct stations in the Ridge network have never had a check with the "
        "diagnosis Leak, on any day? Only stations that have at least one check are counted. If "
        "none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Ridge' GROUP BY "
        "station_id HAVING SUM(CASE WHEN diagnosis_code = 'W' THEN 1 ELSE 0 END) = 0) x",
    ),
    Case(
        "X53-3",
        "weather",
        "do not carry the exact hold marker",
        "What is the total number of readings, as an integer count of readings, across all checks "
        "in the Marsh network that do not carry the exact hold marker? Count every row once. If "
        "no check qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(reading_count), 0) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name "
        "= 'Marsh' AND COALESCE(exact_hold, 0) = 0",
    ),
    Case(
        "X53-4",
        "weather",
        "except Dune",
        "How many checks with the diagnosis Drift were taken in networks except Dune? Count each "
        "check row once and ignore the day. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code = 'D' AND "
        "network_name <> 'Dune'",
    ),
    Case(
        "X53-5",
        "weather",
        "excluding exact hold marker checks",
        "What is the sum of adjustment_cents, in cents, over all Power fault checks in the "
        "Estuary network, excluding checks that have the exact hold marker? Credits are negative "
        "and lower the total. If nothing qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(adjustment_cents), 0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code = 'E' AND "
        "network_name = 'Estuary' AND COALESCE(exact_hold, 0) = 0",
    ),
    Case(
        "X53-6",
        "weather",
        "at least 3",
        "How many stations have at least 3 checks with the diagnosis Signal loss, counting each "
        "check row once? Count each station once. If no station qualifies, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code = 'L' GROUP BY "
        "station_id HAVING COUNT(*) >= 3) x",
    ),
    Case(
        "X53-7",
        "weather",
        "more than 500 readings and after 30 June",
        "How many checks in the Prairie network took more than 500 readings and happened after 30 "
        "June 2025 (1 July 2025 and later)? Count each check row once. If none qualify, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Prairie' AND "
        "reading_count > 500 AND check_day >= '2025-07-01'",
    ),
    Case(
        "X53-8",
        "weather",
        "station total bound as well as row bound",
        "For the Dune network, what is the total of adjustment_cents in cents over checks from 1 "
        "January 2025 to 31 December 2025, both days included, counting only stations whose own "
        "total adjustment over that same period is greater than 10000 cents? Credits lower the "
        "totals. If no station qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(tot), 0) FROM (SELECT station_id, SUM(adjustment_cents) AS tot FROM "
        "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Dune' AND "
        "check_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY station_id HAVING "
        "SUM(adjustment_cents) > 10000) x",
    ),
    Case(
        "X53-9",
        "weather",
        "only if more than 200 readings",
        "How many checks are there where the diagnosis is Passed only if the check also has more "
        "than 200 readings? Other diagnoses never count. Count each check row once, and answer 0 "
        "if none qualify.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code = 'V' AND "
        "reading_count > 200",
    ),
    Case(
        "X53-10",
        "weather",
        "share of Leak, rounded down",
        "What percentage of all checks in the Ridge network have the diagnosis Leak? Divide Leak "
        "checks by all Ridge checks, multiply by 100 and round down to a whole percent. Count "
        "each check row once; if the network has no checks, answer 0.",
        "",
        "SELECT CASE WHEN COUNT(*) = 0 THEN 0 ELSE CAST(SUM(CASE WHEN diagnosis_code = 'W' THEN 1 "
        "ELSE 0 END) * 100 / COUNT(*) AS INTEGER) END FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Ridge'",
    ),
    Case(
        "X53-11",
        "weather",
        "without the diagnosis Passed",
        "What is the average number of readings per check across Marsh checks without the "
        "diagnosis Passed, rounded down to a whole reading? Count each check row once. If no "
        "check qualifies, answer 0.",
        "",
        "SELECT COALESCE(CAST(AVG(reading_count) AS INTEGER), 0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Marsh' AND "
        "diagnosis_code <> 'V'",
    ),
    Case(
        "X53-12",
        "weather",
        "ignoring Drift checks",
        "For each station in the Estuary network, take the largest adjustment_cents over its "
        "checks, in cents with credits as negative values. What is the sum of those per-station "
        "maxima, ignoring checks with the diagnosis Drift? If no station qualifies, answer 0.",
        "",
        "SELECT COALESCE(SUM(mx), 0) FROM (SELECT station_id, MAX(adjustment_cents) AS mx FROM "
        "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name = 'Estuary' AND "
        "diagnosis_code <> 'D' GROUP BY station_id) x",
    ),
    Case(
        "X53-13",
        "weather",
        "other than Prairie and before 1 April",
        "How many stations in networks other than Prairie have at least one check with the "
        "diagnosis Power fault before 1 April 2025? Count each station once. If none qualify, "
        "answer 0.",
        "",
        "SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name "
        "<> 'Prairie' AND diagnosis_code = 'E' AND check_day < '2025-04-01'",
    ),
    Case(
        "X53-14",
        "weather",
        "negation fail to be Passed plus neither/nor exact hold and day bound",
        "How many more checks does the Dune network have than the Marsh network among checks that "
        "fail to be Passed and carry neither the exact hold marker nor a day before 1 February "
        "2025? Count each check row once. Answer the Dune count minus the Marsh count as a signed "
        "integer.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN network_name = 'Dune' THEN 1 WHEN network_name = 'Marsh' "
        "THEN -1 ELSE 0 END), 0) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code <> "
        "'V' AND COALESCE(exact_hold, 0) = 0 AND check_day >= '2025-02-01'",
    ),
)


@cache
def judged(case: Case) -> tuple[str, int, int, int, bool]:
    """(stage, plans listed, exact, wrong, vacuous) of one question."""
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    agree = [True] * len(found.options)
    truth: list[int] = []
    for seed in SEEDS:
        details, parents = population(case, seed)
        want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    exact = sum(agree)
    return found.stage, len(agree), exact, len(agree) - exact, len(set(truth)) < 2


RECORDED: dict[str, tuple[str, int, int, int, bool]] = {
    "X51-1": ("strict", 1, 1, 0, False),
    "X51-2": ("strict", 1, 1, 0, False),
    "X51-3": ("strict", 1, 1, 0, False),
    "X51-4": ("empty", 0, 0, 0, False),
    "X51-5": ("empty", 0, 0, 0, False),
    "X51-6": ("candidates", 1, 1, 0, False),
    "X51-7": ("empty", 0, 0, 0, False),
    "X51-8": ("empty", 0, 0, 0, False),
    "X51-9": ("empty", 0, 0, 0, False),
    "X51-10": ("empty", 0, 0, 0, False),
    "X51-11": ("empty", 0, 0, 0, False),
    "X51-12": ("empty", 0, 0, 0, False),
    "X51-13": ("empty", 0, 0, 0, False),
    "X51-14": ("empty", 0, 0, 0, False),
    "X52-1": ("missing", 0, 0, 0, False),
    "X52-2": ("strict", 1, 1, 0, False),
    "X52-3": ("candidates", 1, 1, 0, False),
    "X52-4": ("candidates", 1, 1, 0, False),
    "X52-5": ("empty", 0, 0, 0, False),
    "X52-6": ("strict", 1, 1, 0, False),
    "X52-7": ("empty", 0, 0, 0, False),
    "X52-8": ("strict", 1, 1, 0, False),
    "X52-9": ("empty", 0, 0, 0, False),
    "X52-10": ("empty", 0, 0, 0, False),
    "X52-11": ("empty", 0, 0, 0, False),
    "X52-12": ("empty", 0, 0, 0, False),
    "X52-13": ("empty", 0, 0, 0, False),
    "X52-14": ("strict", 1, 1, 0, False),
    "X53-1": ("strict", 1, 1, 0, False),
    "X53-2": ("empty", 0, 0, 0, False),
    "X53-3": ("strict", 1, 1, 0, False),
    "X53-4": ("empty", 0, 0, 0, False),
    "X53-5": ("empty", 0, 0, 0, False),
    "X53-6": ("strict", 1, 1, 0, False),
    "X53-7": ("empty", 0, 0, 0, False),
    "X53-8": ("empty", 0, 0, 0, False),
    "X53-9": ("empty", 0, 0, 0, False),
    "X53-10": ("empty", 0, 0, 0, False),
    "X53-11": ("empty", 0, 0, 0, False),
    "X53-12": ("empty", 0, 0, 0, False),
    "X53-13": ("strict", 1, 1, 0, False),
    "X53-14": ("empty", 0, 0, 0, False),
}


def test_the_set_holds_forty_questions_or_more_on_three_fixtures() -> None:
    assert len(TRAPS) >= 40
    assert {c.release for c in TRAPS} == {"textile", "maintenance", "weather"}
    assert len({c.key for c in TRAPS}) == len(TRAPS)
    assert all(c.reference for c in TRAPS)


@pytest.mark.parametrize("case", TRAPS, ids=[c.key for c in TRAPS])
def test_a_trap_question_lists_nothing_or_an_exact_plan(case: Case) -> None:
    stage, listed, exact, wrong, _ = judged(case)
    assert not (listed and not exact), (case.key, stage, "only wrong plans")
    assert not (listed == 1 and wrong), (case.key, stage, "a wrong plan alone")


@pytest.mark.parametrize("case", TRAPS, ids=[c.key for c in TRAPS])
def test_a_trap_question_is_as_recorded(case: Case) -> None:
    assert judged(case) == RECORDED[case.key]


def test_the_wrong_plans_beside_a_right_one_are_as_recorded() -> None:
    beside = [c.key for c in TRAPS if judged(c)[2] and judged(c)[3]]
    assert beside == WRONG_BESIDE_RIGHT


WRONG_BESIDE_RIGHT: list[str] = []
