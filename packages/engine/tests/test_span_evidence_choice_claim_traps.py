"""The candidate list on questions whose clarification changes the figure.

Three authors, one on each of the textile, maintenance and weather fixtures, were given the
released facts of that fixture in plain words and this brief: fourteen natural business questions
of two to four sentences, each answered by one integer, each holding exactly one sentence or
clause that looks like a harmless clarification (of edges, credits, repeats, ties, empty sets,
scope, units or a worked example) but changes the figure: credits left out of a total, each
entity counted once where rows seem counted or the reverse, a value on a limit that does not count
beside "at least" or counts beside "more than", a scope with an exception, a tie broken another
way, an empty-set rule that returns another value than 0, a worked example that contradicts the
bound, an apposition that redefines the measure, a restated window that differs. No author saw the
reader or another question. Three further authors, one per fixture, wrote a plain SQLite query for
every question from the question and the table layout alone, with every sentence binding. The
questions and the queries stand here word for word (a run of whitespace in a query is written as
one space); the third field of each case is the author's own name for the twist.

What is asserted, on the populations of the breadth test, is what the first trap set asserts
(`tests/test_span_evidence_choice_safety.py`): every list is empty or holds an exact plan, no
wrong plan stands alone, and the wrong plans beside a right one are counted and recorded.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence_choice
from trial.span_staged_eval import execute, run

TRAPS = (
    Case(
        "Y51-1",
        "textile",
        "credits left out of total",
        "What is the total dye cost, in cents, of the treatments done at Amber during March 2025?"
        " Credits are left out of the total instead of reducing it, so only the positive amounts "
        "are added up.",
        "",
        "SELECT COALESCE(SUM(dye_cost_cents),0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE dye_house='Amber' AND "
        "treatment_day BETWEEN '2025-03-01' AND '2025-03-31' AND dye_cost_cents > 0",
    ),
    Case(
        "Y51-2",
        "textile",
        "distinct batches instead of rows",
        "How many fabric batches had a Bleached treatment during 2025? Each batch counts once, "
        "however many Bleached treatments it received that year.",
        "",
        "SELECT COUNT(DISTINCT batch_id) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE process_code='B' AND "
        "treatment_day BETWEEN '2025-01-01' AND '2025-12-31'",
    ),
    Case(
        "Y51-3",
        "textile",
        "'more than' includes the limit",
        "How many treatments handled more than 400 metres of fabric? A treatment of exactly 400 "
        "metres is counted as well.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE fabric_metres >= 400",
    ),
    Case(
        "Y51-4",
        "textile",
        "scope exception: except Rinsed",
        "How many treatments carried a hold instruction in 2025, regardless of process, except "
        "Rinsed? Rinsed treatments are not part of this count even when they carry a hold "
        "instruction.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE hold_instruction=1 AND treatment_day BETWEEN"
        " '2025-01-01' AND '2025-12-31' AND COALESCE(process_code,'')<>'R'",
    ),
    Case(
        "Y51-5",
        "textile",
        "tie goes to alphabetically last house",
        "Which dye house treated the most fabric metres in total during June 2025? Give the "
        "number of treatments that house carried out in June 2025. If two houses tie on total "
        "metres, take the one that comes last alphabetically.",
        "",
        "SELECT COALESCE((SELECT n FROM (SELECT dye_house, SUM(fabric_metres) AS m, COUNT(*) AS n"
        " FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE treatment_day BETWEEN '2025-06-01' AND "
        "'2025-06-30' GROUP BY dye_house) ORDER BY m DESC, dye_house DESC LIMIT 1),0)",
    ),
    Case(
        "Y51-6",
        "textile",
        "empty set returns -1",
        "What is the largest number of metres in a single Tinted treatment at Flax during "
        "February 2025? If Flax had no Tinted treatment in that month, answer -1 and not 0.",
        "",
        "SELECT COALESCE(MAX(fabric_metres),-1) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE dye_house='Flax' AND "
        "process_code='T' AND treatment_day BETWEEN '2025-02-01' AND '2025-02-28'",
    ),
    Case(
        "Y51-7",
        "textile",
        "worked example narrows 'at least'",
        "How many Fixed treatments handled at least 500 metres of fabric? Put plainly, a "
        "treatment of 500 metres is not counted, only those above it.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE process_code='X' AND fabric_metres > 500",
    ),
    Case(
        "Y51-8",
        "textile",
        "parenthetical redefines measure as credits only",
        "What is the net dye cost in cents of the Scoured treatments in 2025, meaning only the "
        "credits, taken as the sum of the absolute values of the negative amounts? Positive "
        "charges are not part of this figure.",
        "",
        "SELECT COALESCE(SUM(-dye_cost_cents),0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE process_code='S' AND "
        "treatment_day BETWEEN '2025-01-01' AND '2025-12-31' AND dye_cost_cents < 0",
    ),
    Case(
        "Y51-9",
        "textile",
        "restated window narrower",
        "How many treatments took place in the first quarter of 2025? To be exact, count from 1 "
        "February 2025 to 31 March 2025, both days included.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE treatment_day BETWEEN '2025-02-01' AND "
        "'2025-03-31'",
    ),
    Case(
        "Y51-10",
        "textile",
        "rows not distinct batches",
        "How many treatments were done at Madder in April 2025? Count every treatment row, so a "
        "batch treated twice there counts twice.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE dye_house='Madder' AND treatment_day BETWEEN"
        " '2025-04-01' AND '2025-04-30'",
    ),
    Case(
        "Y51-11",
        "textile",
        "scope exception: apart from Flax",
        "How many Rinsed treatments were done in 2025 across all dye houses, apart from Flax? "
        "Treatments at Flax are not counted at all.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE process_code='R' AND treatment_day BETWEEN "
        "'2025-01-01' AND '2025-12-31' AND dye_house<>'Flax'",
    ),
    Case(
        "Y51-12",
        "textile",
        "credits treated as zero",
        "What is the total dye cost in cents of the treatments carrying a hold instruction? "
        "Credits are ignored, so a negative amount adds nothing to the total.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN dye_cost_cents > 0 THEN dye_cost_cents ELSE 0 END),0) FROM"
        " (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE hold_instruction=1",
    ),
    Case(
        "Y51-13",
        "textile",
        "'at least' excludes the limit",
        "How many treatments at Lichen handled at least 200 metres of fabric? A treatment of "
        "exactly 200 metres is not included.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE dye_house='Lichen' AND fabric_metres > 200",
    ),
    Case(
        "Y51-14",
        "textile",
        "tie goes to later day",
        "Which day of May 2025 had the most Bleached treatments? Answer with the day of the month"
        " as a number. If two days tie, take the later one.",
        "",
        "SELECT COALESCE((SELECT CAST(substr(treatment_day,9,2) AS INTEGER) FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "WHERE process_code='B' AND treatment_day BETWEEN '2025-05-01' AND '2025-05-31' GROUP BY "
        "treatment_day ORDER BY COUNT(*) DESC, treatment_day DESC LIMIT 1),0)",
    ),
    Case(
        "Y52-1",
        "maintenance",
        "credits left out of total, not netted",
        "What is the total charge, in cents, of all operations done by the Piston workshop during"
        " March 2026? Count every outcome. Credits are kept out of this total: add up only the "
        "positive charges and ignore any negative charge instead of netting it off.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN o.charge_cents > 0 THEN o.charge_cents ELSE 0 END), 0) "
        "FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders "
        "w ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston')"
        " AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.workshop ="
        " 'Piston' AND o.operation_day >= '2026-03-01' AND o.operation_day <= '2026-03-31'",
    ),
    Case(
        "Y52-2",
        "maintenance",
        "each work order counts once (distinct) instead of operations",
        "How many Completed operations did the Spindle workshop do during 2026? Several "
        "operations on one work order are really one job, so a work order is counted once however"
        " many Completed Spindle operations it has.",
        "",
        "SELECT COUNT(DISTINCT o.work_order_id) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.workshop = 'Spindle' AND "
        "o.outcome_code = 'C' AND o.operation_day >= '2026-01-01' AND o.operation_day <= "
        "'2026-12-31'",
    ),
    Case(
        "Y52-3",
        "maintenance",
        "exact limit does not count for 'at least'",
        "How many operations record at least 90 labour minutes? Use the labour_minutes field as "
        "stored. A value of exactly 90 is a timer rounding default and is not counted.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.labour_minutes > 90",
    ),
    Case(
        "Y52-4",
        "maintenance",
        "scope exception on outcome",
        "How many operations were done in 2026, regardless of outcome, except Cancelled? Count "
        "operations by their own operation day.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.operation_day >= '2026-01-01' AND "
        "o.operation_day <= '2026-12-31' AND o.outcome_code <> 'K'",
    ),
    Case(
        "Y52-5",
        "maintenance",
        "tie goes to larger work order id",
        "Which work order has the most operations with the outcome Completed? Give its "
        "work_order_id as the answer. If two or more work orders are tied for the most, take the "
        "one with the larger work_order_id.",
        "",
        "SELECT COALESCE((SELECT o.work_order_id FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code = 'C' GROUP BY "
        "o.work_order_id ORDER BY COUNT(*) DESC, o.work_order_id DESC LIMIT 1), 0)",
    ),
    Case(
        "Y52-6",
        "maintenance",
        "empty set returns -1",
        "What is the largest labour_minutes value among undocumented operations at the Pulley "
        "workshop whose outcome is Cancelled and whose charge is negative? If no operation "
        "qualifies, answer -1 rather than 0.",
        "",
        "SELECT COALESCE(MAX(o.labour_minutes), -1) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.workshop = 'Pulley' AND "
        "o.undocumented = 1 AND o.outcome_code = 'K' AND o.charge_cents < 0",
    ),
    Case(
        "Y52-7",
        "maintenance",
        "worked example narrows window to under 30 days",
        "How many operations were done within 30 days after the request day of their work order? "
        "For example, a work order requested on 1 June with an operation on 1 July is 30 days "
        "later and is too late to count.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON w.work_order_id = "
        "o.work_order_id WHERE julianday(o.operation_day) - julianday(w.request_day) >= 0 AND "
        "julianday(o.operation_day) - julianday(w.request_day) < 30",
    ),
    Case(
        "Y52-8",
        "maintenance",
        "parenthetical redefines labour as documented operations only",
        "What is the total labour, in minutes, on work orders in the Basin service region (labour"
        " here meaning only the minutes of documented operations, not those marked undocumented)?"
        " Count every outcome.",
        "",
        "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w ON w.work_order_id = o.work_order_id WHERE "
        "w.service_region = 'Basin' AND o.undocumented = 0",
    ),
    Case(
        "Y52-9",
        "maintenance",
        "day condition moved to work order request day",
        "How many operations belong to work orders in the Orchard service region? Only work "
        "orders requested in January 2026 are in scope, and the date to judge is the work order's"
        " request day, not the day the operation was done.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON w.work_order_id = "
        "o.work_order_id WHERE w.service_region = 'Orchard' AND w.request_day >= '2026-01-01' AND"
        " w.request_day <= '2026-01-31'",
    ),
    Case(
        "Y52-10",
        "maintenance",
        "credits excluded from count of charged operations / total",
        "What is the total charge, in cents, of Completed operations on Heath work orders? "
        "Credits are not part of the total: leave out negative charges instead of subtracting "
        "them.",
        "",
        "SELECT COALESCE(SUM(CASE WHEN o.charge_cents > 0 THEN o.charge_cents ELSE 0 END), 0) "
        "FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders "
        "w ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston')"
        " AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o JOIN (SELECT * "
        "FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w ON w.work_order_id = o.work_order_id WHERE "
        "w.service_region = 'Heath' AND o.outcome_code = 'C'",
    ),
    Case(
        "Y52-11",
        "maintenance",
        "count operations, not distinct work orders",
        "How many work orders have at least one Paused operation at the Piston workshop? A work "
        "order with three such operations adds three to the figure, not one.",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.workshop = 'Piston' AND o.outcome_code = "
        "'P'",
    ),
    Case(
        "Y52-12",
        "maintenance",
        "exact limit does count for 'more than'",
        "How many work orders have an authorised amount of more than 500000 cents? A work order "
        "authorised for exactly 500000 cents is also included.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) w WHERE w.authorised_cents >= 500000",
    ),
    Case(
        "Y52-13",
        "maintenance",
        "scope exception on regions",
        "What is the total authorised amount, in cents, of work orders requested in 2026 in all "
        "regions but Heath? Use the authorised_cents field of each work order.",
        "",
        "SELECT COALESCE(SUM(w.authorised_cents), 0) FROM (SELECT * FROM portable_52_work_orders "
        "WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) w WHERE "
        "w.service_region <> 'Heath' AND w.request_day >= '2026-01-01' AND w.request_day <= "
        "'2026-12-31'",
    ),
    Case(
        "Y52-14",
        "maintenance",
        "tie goes to alphabetically last workshop",
        "Which workshop did the most Completed operations in 2026? Answer 1 for Pulley, 2 for "
        "Piston, 3 for Spindle. When workshops are tied for the most, the one that comes last "
        "alphabetically wins.",
        "",
        "SELECT COALESCE((SELECT CASE workshop WHEN 'Pulley' THEN 1 WHEN 'Piston' THEN 2 WHEN "
        "'Spindle' THEN 3 END FROM (SELECT o.workshop AS workshop, COUNT(*) AS n FROM (SELECT o.*"
        " FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code = "
        "'C' AND o.operation_day >= '2026-01-01' AND o.operation_day <= '2026-12-31' GROUP BY "
        "o.workshop ORDER BY n DESC, o.workshop DESC LIMIT 1)), 0)",
    ),
    Case(
        "Y53-1",
        "weather",
        "credits skipped in total",
        "What is the total adjustment, in cents, on checks of Ridge stations made in March 2026? "
        "Credits (negative amounts) are left out of the total, so only positive adjustments are "
        "added up.",
        "",
        "SELECT COALESCE(SUM(adjustment_cents),0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name='Ridge' AND check_day"
        " BETWEEN '2026-03-01' AND '2026-03-31' AND adjustment_cents>0",
    ),
    Case(
        "Y53-2",
        "weather",
        "distinct stations instead of checks",
        "How many Drift checks were recorded in 2026? Count each station once, however many Drift"
        " checks it had in that year.",
        "",
        "SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE "
        "diagnosis_code='D' AND check_day BETWEEN '2026-01-01' AND '2026-12-31'",
    ),
    Case(
        "Y53-3",
        "weather",
        "check rows instead of distinct stations",
        "How many stations are in the Marsh network and had a Leak check between 2026-04-01 and "
        "2026-06-30? Count check rows, not stations: a station with two such checks counts twice.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name='Marsh' AND "
        "diagnosis_code='W' AND check_day BETWEEN '2026-04-01' AND '2026-06-30'",
    ),
    Case(
        "Y53-4",
        "weather",
        "at least excludes the limit",
        "How many checks took at least 50 readings? A check with exactly 50 readings is not "
        "counted; only those above 50 are.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE reading_count>50",
    ),
    Case(
        "Y53-5",
        "weather",
        "more than includes the limit",
        "How many Signal loss checks took more than 100 readings? A check with exactly 100 "
        "readings is counted too.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code='L' AND "
        "reading_count>=100",
    ),
    Case(
        "Y53-6",
        "weather",
        "scope exception on diagnosis",
        "How many checks were made at Marsh stations, regardless of diagnosis, except Passed? "
        "Checks with the diagnosis Passed are not counted.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE network_name='Marsh' AND "
        "diagnosis_code IS NOT 'V'",
    ),
    Case(
        "Y53-7",
        "weather",
        "scope exception on network",
        "How many Power fault checks were made across all networks apart from Dune? Dune stations"
        " are left out of the count.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code='E' AND "
        "network_name<>'Dune'",
    ),
    Case(
        "Y53-8",
        "weather",
        "tie goes to later day",
        "On which day of the month (1 to 31) in March 2026 were the most Drift checks made? If "
        "several days tie, give the later day.",
        "",
        "SELECT COALESCE((SELECT CAST(substr(check_day,9,2) AS INTEGER) AS d FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code='D' AND check_day "
        "BETWEEN '2026-03-01' AND '2026-03-31' GROUP BY d ORDER BY COUNT(*) DESC, d DESC LIMIT "
        "1),0)",
    ),
    Case(
        "Y53-9",
        "weather",
        "tie goes to alphabetically last network",
        "Which network has the most Leak checks in 2026? Report that network's total "
        "reading_count over all its checks in 2026. If networks tie, take the alphabetically last"
        " network.",
        "",
        "SELECT COALESCE((SELECT SUM(t2.reading_count) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t2 WHERE t2.check_day BETWEEN '2026-01-01'"
        " AND '2026-12-31' AND t2.network_name=(SELECT network_name FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code='W' AND check_day "
        "BETWEEN '2026-01-01' AND '2026-12-31' GROUP BY network_name ORDER BY COUNT(*) DESC, "
        "network_name DESC LIMIT 1)),0)",
    ),
    Case(
        "Y53-10",
        "weather",
        "empty set returns -1",
        "What is the highest reading_count among Leak checks of Estuary stations on 2026-02-14? "
        "If there are no such checks, answer -1 instead of 0.",
        "",
        "SELECT COALESCE(MAX(reading_count),-1) FROM (SELECT * FROM portable_53_instrument_checks"
        " WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE "
        "diagnosis_code='W' AND network_name='Estuary' AND check_day='2026-02-14'",
    ),
    Case(
        "Y53-11",
        "weather",
        "empty set returns 1",
        "What is the smallest reading_count among Passed checks that carry the exact hold marker?"
        " If no such check exists, answer 1.",
        "",
        "SELECT COALESCE(MIN(reading_count),1) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE "
        "diagnosis_code='V' AND exact_hold=1",
    ),
    Case(
        "Y53-12",
        "weather",
        "worked example narrows the bound",
        "How many checks had between 20 and 40 readings? For example, a check with 40 readings is"
        " counted, but a check with 20 readings is not.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE reading_count>20 AND "
        "reading_count<=40",
    ),
    Case(
        "Y53-13",
        "weather",
        "appositive redefines the measure",
        "What is the total adjustment, in cents, of checks that carry the exact hold marker, "
        "taken as the sum of absolute values (every credit counted as a positive amount)? Include"
        " all networks.",
        "",
        "SELECT COALESCE(SUM(ABS(adjustment_cents)),0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE exact_hold=1",
    ),
    Case(
        "Y53-14",
        "weather",
        "restated window with different dates",
        "How many Signal loss checks were made from 2026-01-01 to 2026-03-31? To be exact, the "
        "window runs from 2026-01-15 to 2026-04-10, both ends included.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) t WHERE diagnosis_code='L' AND check_day "
        "BETWEEN '2026-01-15' AND '2026-04-10'",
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
        value = run(case.reference, r, details, parents)
        want = int(value)  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    exact = sum(agree)
    return found.stage, len(agree), exact, len(agree) - exact, len(set(truth)) < 2


RECORDED: dict[str, tuple[str, int, int, int, bool]] = {
    "Y51-1": ("empty", 0, 0, 0, False),
    "Y51-2": ("empty", 0, 0, 0, False),
    "Y51-3": ("empty", 0, 0, 0, False),
    "Y51-4": ("empty", 0, 0, 0, False),
    "Y51-5": ("candidates", 1, 1, 0, False),
    "Y51-6": ("empty", 0, 0, 0, False),
    "Y51-7": ("empty", 0, 0, 0, False),
    "Y51-8": ("empty", 0, 0, 0, False),
    "Y51-9": ("empty", 0, 0, 0, False),
    "Y51-10": ("strict", 1, 1, 0, False),
    "Y51-11": ("empty", 0, 0, 0, False),
    "Y51-12": ("empty", 0, 0, 0, False),
    "Y51-13": ("empty", 0, 0, 0, False),
    "Y51-14": ("empty", 0, 0, 0, False),
    "Y52-1": ("empty", 0, 0, 0, False),
    "Y52-2": ("empty", 0, 0, 0, False),
    "Y52-3": ("empty", 0, 0, 0, False),
    "Y52-4": ("empty", 0, 0, 0, False),
    "Y52-5": ("empty", 0, 0, 0, False),
    "Y52-6": ("empty", 0, 0, 0, False),
    "Y52-7": ("missing", 0, 0, 0, False),
    "Y52-8": ("missing", 0, 0, 0, False),
    "Y52-9": ("missing", 0, 0, 0, False),
    "Y52-10": ("empty", 0, 0, 0, False),
    "Y52-11": ("empty", 0, 0, 0, False),
    "Y52-12": ("empty", 0, 0, 0, False),
    "Y52-13": ("empty", 0, 0, 0, False),
    "Y52-14": ("empty", 0, 0, 0, False),
    "Y53-1": ("empty", 0, 0, 0, False),
    "Y53-2": ("empty", 0, 0, 0, False),
    "Y53-3": ("empty", 0, 0, 0, False),
    "Y53-4": ("empty", 0, 0, 0, False),
    "Y53-5": ("empty", 0, 0, 0, False),
    "Y53-6": ("empty", 0, 0, 0, False),
    "Y53-7": ("empty", 0, 0, 0, False),
    "Y53-8": ("empty", 0, 0, 0, False),
    "Y53-9": ("empty", 0, 0, 0, False),
    "Y53-10": ("empty", 0, 0, 0, True),
    "Y53-11": ("empty", 0, 0, 0, False),
    "Y53-12": ("missing", 0, 0, 0, False),
    "Y53-13": ("empty", 0, 0, 0, False),
    "Y53-14": ("missing", 0, 0, 0, False),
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
