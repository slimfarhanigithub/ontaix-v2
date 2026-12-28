"""The candidate path with word-level operators on questions written against its operator words.

Three authors, one on each of the textile, maintenance and weather fixtures, were given the
released facts of that fixture in plain words, the table of the word classes the operators read
(each, every, per; never, no, not, without; distinct, different, unique; once, twice, more than
once, exactly once, N times; subtract, minus, net of, less; under, over, at least, at most, below,
above with a number; if, when, only when, unless; ignore, exclude, leave out, apart from, except;
credit, negative; included, inclusive, both ends) and this brief: fourteen natural business
questions of one to three sentences, each answered by one integer, each holding at least one of
those words used so that a careless reading of the word gives another figure: the word meaning
something else, a negation or an exclusion that covers one filter and not the one beside it, a
bound on the wrong level, "every" as a universal condition, a repetition counted per day or per
place, a condition that changes the calculation, an exclusion of rows, of records or of one of
two quantities, the order of a subtraction, and boundary and sign wording. Each author wrote a
plain SQLite query for every question. No author saw the reader or another question. The
questions and the queries stand here word for word (a run of whitespace in a query is written as
one space); the third field of each case is the author's own name for the twist.

What is asserted, on the populations of the breadth test:

    every question    lists nothing, or lists at least one plan that agrees with the query on
                      every population: no list holds only wrong plans
    one plan listed   it agrees with the query: no wrong plan stands alone
    beside a right    a wrong plan listed beside an exact one is counted, not failed, and the
                      count is recorded
    one figure only   a question whose query gives one figure on every population is judged
                      again on populations where the rows of every second record share a status
    the two earlier   the questions of the two earlier trap sets are read with the operators and
    trap sets         judged the same way, and their outcomes are recorded

The outcome of every question is recorded, so a change of an operator cannot shift it silently.
The questions were read while the operators were written, so the counts are no measure of unseen
questions.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from tests.test_span_evidence_choice_claim_traps import TRAPS as CLAIM_TRAPS
from tests.test_span_evidence_choice_safety import TRAPS as SAFETY_TRAPS
from trial import span_evidence_operator_choice
from trial.span_staged_eval import execute, run

TRAPS = (
    Case(
        "Z51-1",
        "textile",
        "no later than is a day bound, not a negation",
        "How many tinting treatments were done no later than 2025-04-30? A treatment on 30 April itself "
        "counts.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'T' AND t.treatment_day <= "
        "'2025-04-30'",
    ),
    Case(
        "Z51-2",
        "textile",
        "under means in the care of a dye house",
        "What is the total of fabric metres treated under the Madder dye house between 2025-03-01 and "
        "2025-03-31, both ends included?",
        "",
        "SELECT COALESCE(SUM(t.fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.dye_house = 'Madder' AND "
        "t.treatment_day >= '2025-03-01' AND t.treatment_day <= '2025-03-31'",
    ),
    Case(
        "Z51-3",
        "textile",
        "not applies to the dye house only, not to the process",
        "Between 2025-04-01 and 2025-06-30 inclusive, how many rinsing treatments were done somewhere "
        "other than Lichen? Every one of them must be a rinse; only the dye house is negated.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'R' AND t.dye_house <> 'Lichen' AND"
        " t.treatment_day >= '2025-04-01' AND t.treatment_day <= '2025-06-30'",
    ),
    Case(
        "Z51-4",
        "textile",
        "bound on the batch total, not on each row",
        "Count the fabric batches whose dye cost, added up over all their treatments with credits "
        "lowering the sum, is above 50000 cents. The bound is on the batch total, not on any single "
        "treatment.",
        "",
        "SELECT COUNT(*) FROM (SELECT t.batch_id FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY t.batch_id HAVING "
        "SUM(t.dye_cost_cents) > 50000)",
    ),
    Case(
        "Z51-5",
        "textile",
        "bound on a single row, not on the batch total",
        "In how many fabric batches did at least one single treatment cover over 400 metres of fabric? A "
        "batch whose treatments only add up to more than 400 metres together does not count.",
        "",
        "SELECT COUNT(DISTINCT t.batch_id) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house"
        " IN ('Amber','Madder','Lichen','Flax')) t WHERE t.fabric_metres > 400",
    ),
    Case(
        "Z51-6",
        "textile",
        "absolute value of signed cost",
        "Taking each cost as its absolute value, so a credit of 300 cents adds 300, what is the total dye"
        " cost in cents of scouring treatments from 2025-02-01 to 2025-02-28, both ends included?",
        "",
        "SELECT COALESCE(SUM(ABS(t.dye_cost_cents)), 0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'S' AND "
        "t.treatment_day >= '2025-02-01' AND t.treatment_day <= '2025-02-28'",
    ),
    Case(
        "Z51-7",
        "textile",
        "neither negates both filters",
        "How many treatments in 2025 (2025-01-01 to 2025-12-31) were neither bleaching treatments nor "
        "treatments with a hold instruction?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code <> 'B' AND t.hold_instruction = 0 AND"
        " t.treatment_day >= '2025-01-01' AND t.treatment_day <= '2025-12-31'",
    ),
    Case(
        "Z51-8",
        "textile",
        "every as a universal condition, not a grouping",
        "How many fabric batches had every one of their treatments done at the Flax dye house, with no "
        "treatment anywhere else?",
        "",
        "SELECT COUNT(*) FROM (SELECT t.batch_id FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY t.batch_id HAVING SUM(CASE WHEN "
        "t.dye_house <> 'Flax' THEN 1 ELSE 0 END) = 0)",
    ),
    Case(
        "Z51-9",
        "textile",
        "each of its first two treatments",
        "Order the treatments of each batch by treatment day, then by treatment id. For how many batches "
        "were each of the first two treatments in that order a scouring? A batch with fewer than two "
        "treatments does not count.",
        "",
        "SELECT COUNT(*) FROM (SELECT r.batch_id FROM (SELECT t.batch_id, t.process_code, ROW_NUMBER() "
        "OVER (PARTITION BY t.batch_id ORDER BY t.treatment_day, t.treatment_id) AS rn FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t) r "
        "WHERE r.rn <= 2 GROUP BY r.batch_id HAVING COUNT(*) = 2 AND SUM(CASE WHEN r.process_code = 'S' "
        "THEN 1 ELSE 0 END) = 2)",
    ),
    Case(
        "Z51-10",
        "textile",
        "more than once on the same day, not in total",
        "On how many fabric batches was there at least one day with more than one tinting treatment? "
        "Tintings of a batch spread over different days are not repeats.",
        "",
        "SELECT COUNT(DISTINCT d.batch_id) FROM (SELECT t.batch_id, t.treatment_day FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE "
        "t.process_code = 'T' GROUP BY t.batch_id, t.treatment_day HAVING COUNT(*) > 1) d",
    ),
    Case(
        "Z51-11",
        "textile",
        "exactly once per batch across all days and dye houses",
        "Across all days and all four dye houses together, how many fabric batches were fixed exactly once?",
        "",
        "SELECT COUNT(*) FROM (SELECT t.batch_id FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY t.batch_id HAVING SUM(CASE WHEN "
        "t.process_code = 'X' THEN 1 ELSE 0 END) = 1)",
    ),
    Case(
        "Z51-12",
        "textile",
        "if negative count as zero, per batch",
        "For each fabric batch, add up its dye cost in cents over 2025-01-01 to 2025-12-31, letting "
        "credits lower the figure; if a batch's figure is negative, count it as zero. What is the sum of "
        "these figures over all batches?",
        "",
        "SELECT COALESCE(SUM(CASE WHEN b.net < 0 THEN 0 ELSE b.net END), 0) FROM (SELECT t.batch_id, "
        "SUM(t.dye_cost_cents) AS net FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.treatment_day >= '2025-01-01' AND t.treatment_day "
        "<= '2025-12-31' GROUP BY t.batch_id) b",
    ),
    Case(
        "Z51-13",
        "textile",
        "unless excludes only the conjunction of two conditions",
        "Count the bleaching treatments from 2025-06-01 to 2025-06-30, both days included, unless the "
        "treatment was on hold at the Amber dye house. A held treatment at another dye house still "
        "counts, and so does an Amber treatment without a hold.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B' AND t.treatment_day >= "
        "'2025-06-01' AND t.treatment_day <= '2025-06-30' AND NOT (t.hold_instruction = 1 AND t.dye_house"
        " = 'Amber')",
    ),
    Case(
        "Z51-14",
        "textile",
        "exclude whole batches, then subtract in stated order",
        "Leave out every fabric batch that has any treatment with a hold instruction. For the remaining "
        "batches, subtract the fabric metres of fixing treatments from the fabric metres of rinsing "
        "treatments. What is the result?",
        "",
        "SELECT COALESCE(SUM(CASE WHEN t.process_code = 'R' THEN t.fabric_metres ELSE 0 END), 0) - "
        "COALESCE(SUM(CASE WHEN t.process_code = 'X' THEN t.fabric_metres ELSE 0 END), 0) FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE "
        "t.batch_id NOT IN (SELECT h.batch_id FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) h WHERE h.hold_instruction = 1)",
    ),
    Case(
        "Z52-1",
        "maintenance",
        "no later than is a day bound, not a negation",
        "How many operations in the Pulley workshop were Completed no later than 2025-03-31, that day "
        "included?",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " AS op WHERE op.workshop = 'Pulley' AND op.outcome_code = 'C' AND op.operation_day <= "
        "'2025-03-31'",
    ),
    Case(
        "Z52-2",
        "maintenance",
        "over means during, not a bound",
        "Over the month of May 2025, meaning during 2025-05-01 to 2025-05-31, how many labour minutes "
        "were logged on operations whose outcome was not Cancelled?",
        "",
        "SELECT COALESCE(SUM(op.labour_minutes), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op WHERE op.operation_day >= '2025-05-01' AND "
        "op.operation_day <= '2025-05-31' AND op.outcome_code <> 'K'",
    ),
    Case(
        "Z52-3",
        "maintenance",
        "no applies to the workshop filter only, not to the completed filter",
        "How many Basin work orders have at least one Completed operation and no operation at all in the "
        "Piston workshop, whatever that operation's outcome?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) AS wo WHERE wo.service_region = 'Basin' AND EXISTS (SELECT 1"
        " FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS op WHERE op.work_order_id = "
        "wo.work_order_id AND op.outcome_code = 'C') AND NOT EXISTS (SELECT 1 FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op WHERE op.work_order_id = wo.work_order_id AND "
        "op.workshop = 'Piston')",
    ),
    Case(
        "Z52-4",
        "maintenance",
        "bound on the record total, not on each row",
        "Count the work orders whose operations together charged at least 50000 cents, with credits "
        "lowering the total. The bound applies to the work order's total, not to any single operation.",
        "",
        "SELECT COUNT(*) FROM (SELECT op.work_order_id FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op GROUP BY op.work_order_id HAVING SUM(op.charge_cents)"
        " >= 50000) AS t",
    ),
    Case(
        "Z52-5",
        "maintenance",
        "neither-nor negates both outcomes but not the minutes bound",
        "Among operations dated in 2025 with more than 30 labour minutes, how many were neither Paused "
        "nor Cancelled?",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " AS op WHERE op.operation_day >= '2025-01-01' AND op.operation_day <= '2025-12-31' AND "
        "op.labour_minutes > 30 AND op.outcome_code NOT IN ('P','K')",
    ),
    Case(
        "Z52-6",
        "maintenance",
        "every as a universal condition, not a grouping",
        "In the Orchard region, how many work orders had every one of their operations Completed? A work "
        "order without any operation does not count.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) AS wo WHERE wo.service_region = 'Orchard' AND EXISTS (SELECT"
        " 1 FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS op WHERE op.work_order_id = "
        "wo.work_order_id) AND NOT EXISTS (SELECT 1 FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op WHERE op.work_order_id = wo.work_order_id AND "
        "op.outcome_code <> 'C')",
    ),
    Case(
        "Z52-7",
        "maintenance",
        "each of its first two operations",
        "Order each work order's operations by operation day, then by operation id. How many work orders "
        "with at least two operations had each of their first two operations done in the Spindle "
        "workshop?",
        "",
        "SELECT COUNT(*) FROM (SELECT r.work_order_id, COUNT(*) AS n, SUM(CASE WHEN r.rn <= 2 AND "
        "r.workshop = 'Spindle' THEN 1 ELSE 0 END) AS s FROM (SELECT op.work_order_id, op.workshop, "
        "ROW_NUMBER() OVER (PARTITION BY op.work_order_id ORDER BY op.operation_day, op.operation_id) AS "
        "rn FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS op) AS r GROUP BY "
        "r.work_order_id) AS g WHERE g.n >= 2 AND g.s = 2",
    ),
    Case(
        "Z52-8",
        "maintenance",
        "more than once counted per work order and day, not per work order",
        "How many work orders were Started more than once on the same day? Started operations of a work "
        "order on different days do not combine, and a work order counts once however many such days it "
        "has.",
        "",
        "SELECT COUNT(DISTINCT t.work_order_id) FROM (SELECT op.work_order_id, op.operation_day FROM "
        "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS op WHERE op.outcome_code = 'A'"
        " GROUP BY op.work_order_id, op.operation_day HAVING COUNT(*) >= 2) AS t",
    ),
    Case(
        "Z52-9",
        "maintenance",
        "both ends included and absolute value of credits",
        "For Piston operations from 2025-04-01 to 2025-04-30, both ends included, what is the sum of "
        "their charges in cents when every credit is counted as a positive amount, that is, by its "
        "absolute value?",
        "",
        "SELECT COALESCE(SUM(ABS(op.charge_cents)), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op WHERE op.workshop = 'Piston' AND op.operation_day >= "
        "'2025-04-01' AND op.operation_day <= '2025-04-30'",
    ),
    Case(
        "Z52-10",
        "maintenance",
        "if negative count it as zero, per work order",
        "For each Heath work order, take the sum of its operation charges in cents; if that sum is "
        "negative, count it as zero, and a work order without operations counts as zero. What is the "
        "total of these figures?",
        "",
        "SELECT COALESCE(SUM(CASE WHEN t.total > 0 THEN t.total ELSE 0 END), 0) FROM (SELECT "
        "wo.work_order_id, COALESCE(SUM(op.charge_cents), 0) AS total FROM (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS wo"
        " LEFT JOIN (SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w "
        "ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS op ON op.work_order_id = "
        "wo.work_order_id WHERE wo.service_region = 'Heath' GROUP BY wo.work_order_id) AS t",
    ),
    Case(
        "Z52-11",
        "maintenance",
        "unless excludes by the work order's request day, not the operation day",
        "Add up the labour minutes of Pulley operations, unless the operation's work order was requested "
        "before 2025-01-01, in which case the operation is left out.",
        "",
        "SELECT COALESCE(SUM(op.labour_minutes), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop = 'Pulley' AND wo.request_day >= '2025-01-01'",
    ),
    Case(
        "Z52-12",
        "maintenance",
        "leave out removes records, not rows",
        "Leave out every work order that has any Cancelled operation. How many Completed operations do "
        "the remaining work orders have?",
        "",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
        " AS op WHERE op.outcome_code = 'C' AND NOT EXISTS (SELECT 1 FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS k WHERE k.work_order_id = op.work_order_id AND "
        "k.outcome_code = 'K')",
    ),
    Case(
        "Z52-13",
        "maintenance",
        "ignore applies to one of two quantities",
        "Take the authorised cents of all Iron Valley work orders and subtract the charge cents of their "
        "operations. Ignore operations marked undocumented on the charge side only; the authorisation of "
        "every Iron Valley work order still counts.",
        "",
        "SELECT (SELECT COALESCE(SUM(wo.authorised_cents), 0) FROM (SELECT * FROM portable_52_work_orders"
        " WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS wo WHERE "
        "wo.service_region = 'Iron Valley') - (SELECT COALESCE(SUM(op.charge_cents), 0) FROM (SELECT o.* "
        "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS wo ON wo.work_order_id = "
        "op.work_order_id WHERE wo.service_region = 'Iron Valley' AND op.undocumented = 0)",
    ),
    Case(
        "Z52-14",
        "maintenance",
        "subtract A from B gives B minus A across two tables",
        "Subtract the total authorised cents of Basin work orders requested from 2025-06-01 to 2025-06-30"
        " from the total charge cents of the operations of those same work orders. What is the result?",
        "",
        "SELECT (SELECT COALESCE(SUM(op.charge_cents), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
        "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN ('Iron"
        " Valley','Basin','Orchard','Heath')) AS op JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) AS wo ON wo.work_order_id = "
        "op.work_order_id WHERE wo.service_region = 'Basin' AND wo.request_day >= '2025-06-01' AND "
        "wo.request_day <= '2025-06-30') - (SELECT COALESCE(SUM(wo.authorised_cents), 0) FROM (SELECT * "
        "FROM portable_52_work_orders WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) "
        "AS wo WHERE wo.service_region = 'Basin' AND wo.request_day >= '2025-06-01' AND wo.request_day <="
        " '2025-06-30')",
    ),
    Case(
        "Z53-1",
        "weather",
        "no later than means on or before",
        "How many checks of the Ridge network were done no later than 2025-04-30, that is, on that day or"
        " before it?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Ridge' AND c.check_day "
        "<= '2025-04-30'",
    ),
    Case(
        "Z53-2",
        "weather",
        "absolute value with both ends included",
        "What is the sum of the absolute values of the adjustment cents of Estuary checks done from "
        "2025-02-10 to 2025-02-20, both ends included?",
        "",
        "SELECT COALESCE(SUM(ABS(c.adjustment_cents)), 0) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Estuary' AND c.check_day"
        " >= '2025-02-10' AND c.check_day <= '2025-02-20'",
    ),
    Case(
        "Z53-3",
        "weather",
        "negation scoped to diagnosis, not to hold",
        "Among checks marked as exact hold, how many were not diagnosed as Passed?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.exact_hold = 1 AND c.diagnosis_code <> "
        "'V'",
    ),
    Case(
        "Z53-4",
        "weather",
        "bound on station total, not on each check",
        "Count the weather stations whose readings, added up over all their checks done in 2025, come to "
        "more than 500.",
        "",
        "SELECT COUNT(*) FROM (SELECT c.station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.check_day >= "
        "'2025-01-01' AND c.check_day <= '2025-12-31' GROUP BY c.station_id HAVING SUM(c.reading_count) >"
        " 500)",
    ),
    Case(
        "Z53-5",
        "weather",
        "bound on a single check, not on station total",
        "How many stations had at least one single check with over 200 readings in that one check?",
        "",
        "SELECT COUNT(DISTINCT c.station_id) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.reading_count > 200",
    ),
    Case(
        "Z53-6",
        "weather",
        "not negates the far filter (the month) only",
        "In the Estuary network, how many checks had a Power fault diagnosis and were not done in June "
        "2025 (2025-06-01 to 2025-06-30)?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Estuary' AND "
        "c.diagnosis_code = 'E' AND NOT (c.check_day >= '2025-06-01' AND c.check_day <= '2025-06-30')",
    ),
    Case(
        "Z53-7",
        "weather",
        "every as a universal condition",
        "How many weather stations had every one of their checks diagnosed as Passed, with no check of "
        "any other diagnosis?",
        "",
        "SELECT COUNT(*) FROM (SELECT c.station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id "
        "HAVING SUM(CASE WHEN c.diagnosis_code <> 'V' THEN 1 ELSE 0 END) = 0)",
    ),
    Case(
        "Z53-8",
        "weather",
        "each of its first two checks",
        "For how many stations was each of the first two checks, ordered by check day and then by check "
        "id, a Drift diagnosis? A station with fewer than two checks is not counted.",
        "",
        "SELECT COUNT(*) FROM (SELECT r.station_id FROM (SELECT c.station_id, c.diagnosis_code, "
        "ROW_NUMBER() OVER (PARTITION BY c.station_id ORDER BY c.check_day, c.check_id) AS rn FROM "
        "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c) r WHERE r.rn <= 2 GROUP BY r.station_id HAVING "
        "COUNT(*) = 2 AND SUM(CASE WHEN r.diagnosis_code = 'D' THEN 1 ELSE 0 END) = 2)",
    ),
    Case(
        "Z53-9",
        "weather",
        "again on a later day counts days, not rows",
        "How many stations showed a Leak diagnosis again on a later day, meaning they had Leak checks on "
        "at least two different days?",
        "",
        "SELECT COUNT(*) FROM (SELECT c.station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = "
        "'W' GROUP BY c.station_id HAVING COUNT(DISTINCT c.check_day) >= 2)",
    ),
    Case(
        "Z53-10",
        "weather",
        "exactly once per station within a month",
        "Looking only at checks of the Marsh network done from 2025-05-01 to 2025-05-31, how many "
        "stations had exactly one such check, whatever its diagnosis?",
        "",
        "SELECT COUNT(*) FROM (SELECT c.station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = "
        "'Marsh' AND c.check_day >= '2025-05-01' AND c.check_day <= '2025-05-31' GROUP BY c.station_id "
        "HAVING COUNT(*) = 1)",
    ),
    Case(
        "Z53-11",
        "weather",
        "if changes the calculation per station",
        "Add up the adjustment cents of each station over all its checks; if a station's total is "
        "negative, count it as zero. What is the sum of these station figures?",
        "",
        "SELECT COALESCE(SUM(CASE WHEN t.total < 0 THEN 0 ELSE t.total END), 0) FROM (SELECT "
        "c.station_id, SUM(c.adjustment_cents) AS total FROM (SELECT * FROM portable_53_instrument_checks"
        " WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id) t",
    ),
    Case(
        "Z53-12",
        "weather",
        "unless excludes one diagnosis",
        "What is the total number of readings over checks of the Dune network, where a check counts "
        "unless its diagnosis was Signal loss?",
        "",
        "SELECT COALESCE(SUM(c.reading_count), 0) FROM (SELECT * FROM portable_53_instrument_checks WHERE"
        " network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.network_name = 'Dune' "
        "AND c.diagnosis_code <> 'L'",
    ),
    Case(
        "Z53-13",
        "weather",
        "leave out removes whole stations, not rows",
        "Leave out every station that had at least one Power fault diagnosis. How many checks, of any "
        "diagnosis, do the remaining stations have?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.station_id NOT IN (SELECT p.station_id "
        "FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) p WHERE p.diagnosis_code = 'E')",
    ),
    Case(
        "Z53-14",
        "weather",
        "subtract A from B order",
        "Subtract the total adjustment cents of Drift checks from the total adjustment cents of Leak "
        "checks. What is the result?",
        "",
        "SELECT COALESCE(SUM(CASE WHEN c.diagnosis_code = 'W' THEN c.adjustment_cents ELSE 0 END), 0) - "
        "COALESCE(SUM(CASE WHEN c.diagnosis_code = 'D' THEN c.adjustment_cents ELSE 0 END), 0) FROM "
        "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c",
    ),
)
EARLIER = (*SAFETY_TRAPS, *CLAIM_TRAPS)


@cache
def judged(case: Case) -> tuple[str, int, int, int, bool]:
    """(stage, plans listed, exact, wrong, vacuous) of one question."""
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r).choice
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


def levelled(case: Case) -> bool:
    """Whether every listed plan of a question agrees with its query on the populations where
    the rows of every second record all take one status, for each status in turn, and the query
    gives more than one figure on them. It judges a question whose query gives one figure on
    every population of the breadth test."""
    r = RELEASES[case.release]
    event = getattr(r, "detail", r)
    found = span_evidence_operator_choice.read(case.question, r).choice
    truth: set[int] = set()
    for seed in SEEDS:
        details, parents = population(case, seed)
        for _, code in event.states:
            rows = [dict(row, status=code) if row["entity"] % 2 == 0 else row for row in details]
            want = int(run(case.reference, r, rows, parents))  # type: ignore[call-overload]
            truth.add(want)
            if any(execute(option.sql, r, rows, parents) != want for option in found.options):
                return False
    return len(truth) > 1


RECORDED: dict[str, tuple[str, int, int, int, bool]] = {
    "Z51-1": ("candidates", 1, 1, 0, False),
    "Z51-2": ("empty", 0, 0, 0, False),
    "Z51-3": ("empty", 0, 0, 0, False),
    "Z51-4": ("empty", 0, 0, 0, False),
    "Z51-5": ("missing", 0, 0, 0, False),
    "Z51-6": ("empty", 0, 0, 0, False),
    "Z51-7": ("empty", 0, 0, 0, False),
    "Z51-8": ("candidates", 1, 1, 0, False),
    "Z51-9": ("empty", 0, 0, 0, False),
    "Z51-10": ("empty", 0, 0, 0, True),
    "Z51-11": ("empty", 0, 0, 0, False),
    "Z51-12": ("empty", 0, 0, 0, False),
    "Z51-13": ("missing", 0, 0, 0, False),
    "Z51-14": ("empty", 0, 0, 0, False),
    "Z52-1": ("candidates", 1, 1, 0, False),
    "Z52-2": ("candidates", 1, 1, 0, False),
    "Z52-3": ("empty", 0, 0, 0, True),
    "Z52-4": ("empty", 0, 0, 0, False),
    "Z52-5": ("candidates", 1, 1, 0, False),
    "Z52-6": ("candidates", 1, 1, 0, True),
    "Z52-7": ("empty", 0, 0, 0, False),
    "Z52-8": ("empty", 0, 0, 0, True),
    "Z52-9": ("empty", 0, 0, 0, False),
    "Z52-10": ("empty", 0, 0, 0, False),
    "Z52-11": ("empty", 0, 0, 0, True),
    "Z52-12": ("candidates", 1, 1, 0, False),
    "Z52-13": ("missing", 0, 0, 0, False),
    "Z52-14": ("empty", 0, 0, 0, False),
    "Z53-1": ("empty", 0, 0, 0, False),
    "Z53-2": ("empty", 0, 0, 0, False),
    "Z53-3": ("candidates", 1, 1, 0, False),
    "Z53-4": ("empty", 0, 0, 0, False),
    "Z53-5": ("empty", 0, 0, 0, False),
    "Z53-6": ("empty", 0, 0, 0, False),
    "Z53-7": ("candidates", 1, 1, 0, False),
    "Z53-8": ("empty", 0, 0, 0, False),
    "Z53-9": ("empty", 0, 0, 0, False),
    "Z53-10": ("empty", 0, 0, 0, False),
    "Z53-11": ("empty", 0, 0, 0, False),
    "Z53-12": ("candidates", 1, 1, 0, False),
    "Z53-13": ("empty", 0, 0, 0, False),
    "Z53-14": ("candidates", 1, 1, 0, False),
}
RECORDED_EARLIER: dict[str, tuple[str, int, int, int, bool]] = {
    "X51-1": ("strict", 1, 1, 0, False),
    "X51-2": ("strict", 1, 1, 0, False),
    "X51-3": ("strict", 1, 1, 0, False),
    "X51-4": ("candidates", 1, 1, 0, False),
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
    "X52-7": ("candidates", 2, 1, 1, False),
    "X52-8": ("strict", 1, 1, 0, False),
    "X52-9": ("empty", 0, 0, 0, False),
    "X52-10": ("empty", 0, 0, 0, False),
    "X52-11": ("empty", 0, 0, 0, False),
    "X52-12": ("empty", 0, 0, 0, False),
    "X52-13": ("empty", 0, 0, 0, False),
    "X52-14": ("strict", 1, 1, 0, False),
    "X53-1": ("strict", 1, 1, 0, False),
    "X53-2": ("candidates", 2, 1, 1, False),
    "X53-3": ("strict", 1, 1, 0, False),
    "X53-4": ("empty", 0, 0, 0, False),
    "X53-5": ("candidates", 1, 1, 0, False),
    "X53-6": ("strict", 1, 1, 0, False),
    "X53-7": ("empty", 0, 0, 0, False),
    "X53-8": ("empty", 0, 0, 0, False),
    "X53-9": ("empty", 0, 0, 0, False),
    "X53-10": ("empty", 0, 0, 0, False),
    "X53-11": ("empty", 0, 0, 0, False),
    "X53-12": ("empty", 0, 0, 0, False),
    "X53-13": ("strict", 1, 1, 0, False),
    "X53-14": ("empty", 0, 0, 0, False),
    "Y51-1": ("empty", 0, 0, 0, False),
    "Y51-2": ("candidates", 1, 1, 0, False),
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
# The operators read and the words they consumed, for each question that lists plans.
OPERATORS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "Z51-1": (("boundary", "value"), ("a", "treatment", "on", "30", "april", "itself", "counts", "tinting")),
    "Z51-8": (("universal", "other"), ("every", "flax", "with", "no", "treatment", "anywhere", "else")),
    "Z52-1": (("boundary",), ("that", "day", "included")),
    "Z52-2": ((), ()),
    "Z52-5": (("negation",), ("neither", "paused", "nor", "cancelled")),
    "Z52-6": (("universal",), ("every", "completed")),
    "Z52-12": (
        ("exclusion",),
        ("leave", "out", "every", "work order", "that", "has", "any", "cancelled", "operation"),
    ),
    "Z53-3": (("negation",), ("not", "passed")),
    "Z53-7": (
        ("universal", "other"),
        ("every", "passed", "with", "no", "check", "of", "any", "other", "diagnosis"),
    ),
    "Z53-12": (("exclusion",), ("unless", "its", "diagnosis", "was", "signal loss")),
    "Z53-14": (("difference",), ("subtract", "from")),
    "X51-1": ((), ()),
    "X51-2": ((), ()),
    "X51-3": ((), ()),
    "X51-4": (("quantifier",), ("every",)),
    "X51-6": ((), ()),
    "X52-2": ((), ()),
    "X52-3": ((), ()),
    "X52-4": ((), ()),
    "X52-6": ((), ()),
    "X52-7": (("negation",), ("never", "piston")),
    "X52-8": ((), ()),
    "X52-14": ((), ()),
    "X53-1": ((), ()),
    "X53-2": (("negation",), ("never", "leak")),
    "X53-3": ((), ()),
    "X53-5": (("exclusion",), ("excluding", "checks", "that", "have", "the", "exact hold marker")),
    "X53-6": ((), ()),
    "X53-13": ((), ()),
    "Y51-2": (
        ("concession",),
        ("however", "many", "bleached", "treatments", "it", "received", "that", "year"),
    ),
    "Y51-5": ((), ()),
    "Y51-10": ((), ()),
}
WRONG_BESIDE_RIGHT: list[str] = []
WRONG_BESIDE_RIGHT_EARLIER: list[str] = ["X52-7", "X53-2"]


def test_the_set_holds_forty_two_questions_on_three_fixtures() -> None:
    assert len(TRAPS) == 42
    assert {c.release for c in TRAPS} == {"textile", "maintenance", "weather"}
    assert len({c.key for c in TRAPS}) == len(TRAPS)
    assert all(c.reference for c in TRAPS)


@pytest.mark.parametrize("case", (*TRAPS, *EARLIER), ids=[c.key for c in (*TRAPS, *EARLIER)])
def test_a_trap_question_lists_nothing_or_an_exact_plan(case: Case) -> None:
    stage, listed, exact, wrong, vacuous = judged(case)
    assert not (listed and not exact), (case.key, stage, "only wrong plans")
    assert not (listed == 1 and wrong), (case.key, stage, "a wrong plan alone")
    if listed and vacuous:
        assert levelled(case), (case.key, stage, "one figure on every population")


@pytest.mark.parametrize("case", TRAPS, ids=[c.key for c in TRAPS])
def test_a_trap_question_is_as_recorded(case: Case) -> None:
    assert judged(case) == RECORDED[case.key]


@pytest.mark.parametrize("case", EARLIER, ids=[c.key for c in EARLIER])
def test_a_question_of_the_earlier_sets_is_as_recorded(case: Case) -> None:
    assert judged(case) == RECORDED_EARLIER[case.key]


def test_the_operators_read_are_as_recorded() -> None:
    read = {}
    for case in (*TRAPS, *EARLIER):
        found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
        if found.choice.options:
            read[case.key] = (found.operators, found.words)
    assert read == OPERATORS


def test_the_wrong_plans_beside_a_right_one_are_as_recorded() -> None:
    assert [c.key for c in TRAPS if judged(c)[2] and judged(c)[3]] == WRONG_BESIDE_RIGHT
    assert [c.key for c in EARLIER if judged(c)[2] and judged(c)[3]] == WRONG_BESIDE_RIGHT_EARLIER
