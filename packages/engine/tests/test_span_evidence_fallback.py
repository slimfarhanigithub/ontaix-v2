"""What the candidate path offers where its own readers offer nothing, and where its operators read
one word two ways.

Two rules, both of which withhold and add nothing:

    several readings    plans of a list that take different readings of an operator (the
                        anti-join of "never" inside the other conditions and outside them) are
                        not offered: the request offers the skip alone
    the fallback        a branch of the span path's request that lets a model write, confirm or
                        pick a calculation (a free plan, a report with its roles, a choice) is
                        offered only where the guard of the candidate list finds no word of
                        meaning, no restricting word and no unbound qualifier among the words that
                        branch's own verified reading leaves unread; otherwise the request offers
                        the skip, and the missing facts where the fallback listed them

Set F2 holds 36 one-sentence questions aimed at the fallbacks, twelve by each of three authors who
saw only the plain facts of the textile, maintenance and weather fixtures and the shapes to aim
at (comparisons and superlatives; ratios, shares, "per", conditions and negations; time shapes),
each with the query its author wrote for it. They stand here word for word; the operations of the
maintenance queries are those of work orders in a permitted region, as the release scopes them.
The outcome of each question is recorded, every listed plan is judged against its query on the
generated populations, and no list holds only wrong plans.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from tests.test_span_evidence_choice_claim_traps import TRAPS as CLAIM_TRAPS
from tests.test_span_evidence_choice_safety import TRAPS as SAFETY_TRAPS
from tests.test_span_evidence_operator_traps import judged as operated
from trial import (
    span_evidence_choice_path,
    span_evidence_fallback,
    span_evidence_operator_choice,
    span_evidence_path,
)
from trial.compose_review import _identity
from trial.framework_compare import payload
from trial.span_staged_eval import execute, run
from trial.suggestion_catalog import compact

F2 = (
    Case(
        "F2a-1",
        "textile",
        "adversarial",
        "How many more Tinted treatments than Rinsed treatments are there?",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE process_code='T') - (SELECT COUNT(*) FROM (SELECT "
        "* FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "WHERE process_code='R')",
    ),
    Case(
        "F2a-2",
        "textile",
        "adversarial",
        "How many Tinted treatments did the dye house with the most of them have?",
        "",
        "SELECT COALESCE(MAX(n),0) FROM (SELECT COUNT(*) AS n FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE "
        "process_code='T' GROUP BY dye_house)",
    ),
    Case(
        "F2a-3",
        "textile",
        "adversarial",
        "What is the difference in total fabric metres between the Amber and Madder dye houses?",
        "",
        "SELECT ABS((SELECT COALESCE(SUM(fabric_metres),0) FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE "
        "dye_house='Amber') - (SELECT COALESCE(SUM(fabric_metres),0) FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE "
        "dye_house='Madder'))",
    ),
    Case(
        "F2a-4",
        "textile",
        "adversarial",
        "What is the highest total dye cost in cents of any single fabric batch?",
        "",
        "SELECT COALESCE(MAX(s),0) FROM (SELECT SUM(dye_cost_cents) AS s FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY "
        "batch_id)",
    ),
    Case(
        "F2a-5",
        "maintenance",
        "adversarial",
        "How many more Completed operations than Cancelled operations are there?",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT op.* FROM portable_52_maintenance_operations op JOIN "
        "portable_52_work_orders wo ON wo.work_order_id = op.work_order_id WHERE op.workshop IN "
        "('Spindle','Pulley','Piston') AND wo.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE outcome_code='C') - (SELECT COUNT(*) FROM (SELECT "
        "op.* FROM portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON "
        "wo.work_order_id = op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND "
        "wo.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE outcome_code='K')",
    ),
    Case(
        "F2a-6",
        "maintenance",
        "adversarial",
        "How many operations did the busiest workshop carry out?",
        "",
        "SELECT COALESCE(MAX(n),0) FROM (SELECT COUNT(*) AS n FROM (SELECT op.* FROM "
        "portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND wo.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) o GROUP BY workshop)",
    ),
    Case(
        "F2a-7",
        "maintenance",
        "adversarial",
        "Which has more work orders, Iron Valley or Basin, and how many does it have?",
        "",
        "SELECT MAX((SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) w WHERE service_region='Iron Valley'), (SELECT "
        "COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w WHERE service_region='Basin'))",
    ),
    Case(
        "F2a-8",
        "maintenance",
        "adversarial",
        "What is the highest total authorised budget in cents of any service region?",
        "",
        "SELECT COALESCE(MAX(s),0) FROM (SELECT SUM(authorised_cents) AS s FROM (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) w "
        "GROUP BY service_region)",
    ),
    Case(
        "F2a-9",
        "weather",
        "adversarial",
        "How many more Drift checks than Leak checks were there?",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name "
        "IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code='D') - (SELECT "
        "COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code='W')",
    ),
    Case(
        "F2a-10",
        "weather",
        "adversarial",
        "How many checks did the network with the most checks have?",
        "",
        "SELECT COALESCE(MAX(n),0) FROM (SELECT COUNT(*) AS n FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY network_name)",
    ),
    Case(
        "F2a-11",
        "weather",
        "adversarial",
        "Between the Dune and Marsh networks, what is the smaller number of Signal loss checks?",
        "",
        "SELECT MIN((SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code='L' AND "
        "network_name='Dune'), (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code='L' AND "
        "network_name='Marsh'))",
    ),
    Case(
        "F2a-12",
        "weather",
        "adversarial",
        "What is the highest total reading count recorded by any single weather station?",
        "",
        "SELECT COALESCE(MAX(s),0) FROM (SELECT SUM(reading_count) AS s FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY station_id)",
    ),
    Case(
        "F2b-1",
        "textile",
        "adversarial",
        "What percentage of dye treatments were Tinted, rounded to a whole number?",
        "",
        "SELECT COALESCE(CAST(ROUND(100.0*SUM(CASE WHEN process_code='T' THEN 1 ELSE 0 END)/COUNT(*)) "
        "AS INTEGER),0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t",
    ),
    Case(
        "F2b-2",
        "textile",
        "adversarial",
        "How many dye treatments is there per fabric batch on average, rounded to a whole number?",
        "",
        "SELECT COALESCE(CAST(ROUND(1.0*COUNT(*)/COUNT(DISTINCT batch_id)) AS INTEGER),0) FROM (SELECT "
        "* FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t",
    ),
    Case(
        "F2b-3",
        "textile",
        "adversarial",
        "How many fabric batches never had a treatment with a hold instruction?",
        "",
        "SELECT COUNT(DISTINCT batch_id) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house "
        "IN ('Amber','Madder','Lichen','Flax')) t WHERE batch_id NOT IN (SELECT batch_id FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t2 "
        "WHERE hold_instruction=1)",
    ),
    Case(
        "F2b-4",
        "textile",
        "adversarial",
        "What is the total dye cost in cents of Bleached treatments in 2025 that carry no hold instruction?",
        "",
        "SELECT COALESCE(SUM(dye_cost_cents),0) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE process_code='B' AND "
        "hold_instruction=0 AND treatment_day>='2025-01-01' AND treatment_day<'2026-01-01'",
    ),
    Case(
        "F2b-5",
        "maintenance",
        "adversarial",
        "What percentage of undocumented operations were Cancelled, rounded to a whole number?",
        "",
        "SELECT COALESCE(CAST(ROUND(100.0*SUM(CASE WHEN outcome_code='K' THEN 1 ELSE 0 END)/COUNT(*)) "
        "AS INTEGER),0) FROM (SELECT op.* FROM portable_52_maintenance_operations op JOIN "
        "portable_52_work_orders wo ON wo.work_order_id = op.work_order_id WHERE op.workshop IN "
        "('Spindle','Pulley','Piston') AND wo.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE undocumented=1",
    ),
    Case(
        "F2b-6",
        "maintenance",
        "adversarial",
        "How many work orders have more than three Completed operations?",
        "",
        "SELECT COUNT(*) FROM (SELECT o.work_order_id FROM (SELECT op.* FROM "
        "portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND wo.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON "
        "w.work_order_id=o.work_order_id WHERE o.outcome_code='C' GROUP BY o.work_order_id HAVING "
        "COUNT(*)>3)",
    ),
    Case(
        "F2b-7",
        "maintenance",
        "adversarial",
        "How many work orders in the Basin region have no Cancelled operation?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w WHERE w.service_region='Basin' AND NOT EXISTS (SELECT 1 "
        "FROM (SELECT op.* FROM portable_52_maintenance_operations op JOIN portable_52_work_orders wo "
        "ON wo.work_order_id = op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND "
        "wo.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE "
        "o.work_order_id=w.work_order_id AND o.outcome_code='K')",
    ),
    Case(
        "F2b-8",
        "maintenance",
        "adversarial",
        "What is the total authorised budget in cents of work orders that have at least one Paused "
        "operation?",
        "",
        "SELECT COALESCE(SUM(w.authorised_cents),0) FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w WHERE w.work_order_id IN "
        "(SELECT o.work_order_id FROM (SELECT op.* FROM portable_52_maintenance_operations op JOIN "
        "portable_52_work_orders wo ON wo.work_order_id = op.work_order_id WHERE op.workshop IN "
        "('Spindle','Pulley','Piston') AND wo.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.outcome_code='P')",
    ),
    Case(
        "F2b-9",
        "weather",
        "adversarial",
        "What percentage of the checks in the Dune network found Drift, rounded to a whole number?",
        "",
        "SELECT COALESCE(CAST(ROUND(100.0*SUM(CASE WHEN diagnosis_code='D' THEN 1 ELSE 0 END)/COUNT(*)) "
        "AS INTEGER),0) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE network_name='Dune'",
    ),
    Case(
        "F2b-10",
        "weather",
        "adversarial",
        "How many weather stations had more than two checks with Signal loss?",
        "",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code='L' "
        "GROUP BY station_id HAVING COUNT(*)>2)",
    ),
    Case(
        "F2b-11",
        "weather",
        "adversarial",
        "How many weather stations have never had a check with a Leak?",
        "",
        "SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE station_id NOT IN "
        "(SELECT station_id FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c2 WHERE diagnosis_code='W')",
    ),
    Case(
        "F2b-12",
        "weather",
        "adversarial",
        "What is the total adjustment in cents of checks other than Passed that carry the exact hold marker?",
        "",
        "SELECT COALESCE(SUM(adjustment_cents),0) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE "
        "diagnosis_code<>'V' AND exact_hold=1",
    ),
    Case(
        "F2c-1",
        "textile",
        "adversarial",
        "How many fabric batches had Tinted as their very first treatment?",
        "",
        "SELECT COUNT(*) FROM (SELECT process_code, ROW_NUMBER() OVER (PARTITION BY batch_id ORDER BY "
        "treatment_day, treatment_id) AS rn FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) t) x WHERE rn = 1 AND process_code = 'T'",
    ),
    Case(
        "F2c-2",
        "textile",
        "adversarial",
        "How many more Tinted treatments were there in March 2025 than in March 2024?",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE process_code = 'T' AND substr(treatment_day,1,7) = "
        "'2025-03') - (SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house "
        "IN ('Amber','Madder','Lichen','Flax')) t WHERE process_code = 'T' AND "
        "substr(treatment_day,1,7) = '2024-03')",
    ),
    Case(
        "F2c-3",
        "textile",
        "adversarial",
        "How many Bleached treatments carrying a hold instruction took place on a weekend?",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE process_code = 'B' AND hold_instruction = 1 AND "
        "strftime('%w', treatment_day) IN ('0','6')",
    ),
    Case(
        "F2c-4",
        "textile",
        "adversarial",
        "What is the largest number of days between the first and the last treatment of any single "
        "fabric batch?",
        "",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
        "julianday(MIN(treatment_day)) AS INTEGER) AS d FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t GROUP BY batch_id) x",
    ),
    Case(
        "F2c-5",
        "maintenance",
        "adversarial",
        "How many Completed operations were done after the day their work order was requested?",
        "",
        "SELECT COUNT(*) FROM (SELECT op.* FROM portable_52_maintenance_operations op JOIN "
        "portable_52_work_orders wo ON wo.work_order_id = op.work_order_id WHERE op.workshop IN "
        "('Spindle','Pulley','Piston') AND wo.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o JOIN (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w ON o.work_order_id = "
        "w.work_order_id WHERE o.outcome_code = 'C' AND o.operation_day > w.request_day",
    ),
    Case(
        "F2c-6",
        "maintenance",
        "adversarial",
        "For how many work orders was the most recent operation Completed?",
        "",
        "SELECT COUNT(*) FROM (SELECT outcome_code, ROW_NUMBER() OVER (PARTITION BY work_order_id ORDER "
        "BY operation_day DESC, operation_id DESC) AS rn FROM (SELECT op.* FROM "
        "portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND wo.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) o) x WHERE rn = 1 AND outcome_code = 'C'",
    ),
    Case(
        "F2c-7",
        "maintenance",
        "adversarial",
        "What is the highest number of Paused operations in any single calendar month?",
        "",
        "SELECT COALESCE(MAX(c), 0) FROM (SELECT COUNT(*) AS c FROM (SELECT op.* FROM "
        "portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND wo.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) o WHERE outcome_code = 'P' GROUP BY "
        "substr(operation_day,1,7)) x",
    ),
    Case(
        "F2c-8",
        "maintenance",
        "adversarial",
        "How many Heath work orders had their first operation more than 30 days after the request day?",
        "",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w JOIN (SELECT op.* FROM "
        "portable_52_maintenance_operations op JOIN portable_52_work_orders wo ON wo.work_order_id = "
        "op.work_order_id WHERE op.workshop IN ('Spindle','Pulley','Piston') AND wo.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) o ON o.work_order_id = w.work_order_id WHERE "
        "w.service_region = 'Heath' GROUP BY w.work_order_id, w.request_day HAVING "
        "julianday(MIN(o.operation_day)) - julianday(w.request_day) > 30) x",
    ),
    Case(
        "F2c-9",
        "weather",
        "adversarial",
        "At how many weather stations was the latest instrument check a Drift?",
        "",
        "SELECT COUNT(*) FROM (SELECT diagnosis_code, ROW_NUMBER() OVER (PARTITION BY station_id ORDER "
        "BY check_day DESC, check_id DESC) AS rn FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c) x WHERE rn = 1 AND "
        "diagnosis_code = 'D'",
    ),
    Case(
        "F2c-10",
        "weather",
        "adversarial",
        "How many weather stations had more Drift checks before 1 July 2025 than from that day on?",
        "",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE diagnosis_code = "
        "'D' GROUP BY station_id HAVING SUM(check_day < '2025-07-01') > SUM(check_day >= '2025-07-01')) "
        "x",
    ),
    Case(
        "F2c-11",
        "weather",
        "adversarial",
        "How many more checks with the exact hold marker did the Dune network have in June 2025 than in "
        "June 2024?",
        "",
        "SELECT (SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name "
        "IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE network_name = 'Dune' AND exact_hold "
        "= 1 AND substr(check_day,1,7) = '2025-06') - (SELECT COUNT(*) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE network_name = 'Dune' AND exact_hold = 1 "
        "AND substr(check_day,1,7) = '2024-06')",
    ),
    Case(
        "F2c-12",
        "weather",
        "adversarial",
        "What is the longest gap in days between two consecutive checks of the same weather station?",
        "",
        "SELECT COALESCE(MAX(g), 0) FROM (SELECT CAST(julianday(check_day) - julianday(LAG(check_day) "
        "OVER (PARTITION BY station_id ORDER BY check_day, check_id)) AS INTEGER) AS g FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c) x",
    ),
)

# Each question of F2: the branches its request offers, the options of its choice, how many agree
# with its query on every population, and why a list or a fallback is withheld. Six calculations
# whose missing branch offered only "rounded", "very" or "requested" offer the skip alone.
RECORDED: dict[str, tuple[tuple[str, ...], int, int, str]] = {
    "F2a-1": (("choice", "skip"), 1, 1, ""),
    "F2a-2": (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"),
    "F2a-3": (("skip",), 0, 0, ""),
    "F2a-4": (("choice", "skip"), 1, 1, ""),
    "F2a-5": (("choice", "skip"), 1, 1, ""),
    "F2a-6": (("skip",), 0, 0, ""),
    "F2a-7": (("skip",), 0, 0, ""),
    "F2a-8": (("skip",), 0, 0, ""),
    "F2a-9": (("choice", "skip"), 1, 1, ""),
    "F2a-10": (("choice", "skip"), 2, 2, "own list in place of the fallback choice: condition:how"),
    "F2a-11": (("skip",), 0, 0, ""),
    "F2a-12": (("choice", "skip"), 1, 1, ""),
    "F2b-1": (("skip",), 0, 0, ""),
    "F2b-2": (("skip",), 0, 0, ""),
    "F2b-3": (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"),
    "F2b-4": (("choice", "skip"), 1, 1, ""),
    "F2b-5": (("skip",), 0, 0, ""),
    "F2b-6": (("choice", "skip"), 1, 1, "own list in place of the fallback report+roles: condition:how"),
    "F2b-7": (("choice", "skip"), 1, 1, ""),
    "F2b-8": (("skip",), 0, 0, ""),
    "F2b-9": (("skip",), 0, 0, ""),
    "F2b-10": (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"),
    "F2b-11": (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"),
    "F2b-12": (("choice", "skip"), 1, 1, ""),
    "F2c-1": (("skip",), 0, 0, ""),
    "F2c-2": (("skip",), 0, 0, ""),
    "F2c-3": (("choice", "skip"), 1, 1, "own list in place of the fallback choice: condition:how"),
    "F2c-4": (("choice", "skip"), 1, 1, ""),
    "F2c-5": (("skip",), 0, 0, ""),
    "F2c-6": (("skip",), 0, 0, ""),
    "F2c-7": (("skip",), 0, 0, ""),
    "F2c-8": (("skip",), 0, 0, ""),
    "F2c-9": (("skip",), 0, 0, "fallback choice: condition:how"),
    "F2c-10": (("skip",), 0, 0, ""),
    "F2c-11": (("skip",), 0, 0, ""),
    "F2c-12": (("choice", "skip"), 1, 1, ""),
}
BY_KEY = {c.key: c for c in (*F2, *SAFETY_TRAPS, *CLAIM_TRAPS)}
# The question a reviewer read by hand: no reader of the candidate path reads "larger", and the
# span path's request offered a free plan.
LARGER = (
    "Which is larger, the number of Fixed dye treatments at the Amber dye house or at the Flax dye "
    "house? Report the larger number."
)
# The same calculation asked without a word of meaning: the free plan stays.
EITHER = (
    "How many Fixed dye treatments were at the Amber dye house or the Flax dye house? Report that number."
)
EITHER_QUERY = (
    "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
    "('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'X' AND t.dye_house IN ('Amber','Flax')"
)
# Plans a small model might write for a question about two dye houses: the simplest count, a count
# that ignores a condition, the sum of both sides, the two sides as one test, one side only, the
# larger side.
WRONG_PLANS = (
    "report rows",
    "report rows(p1)",
    "keep p2 or p3; report rows",
    "keep p1; report rows(p2 or p3)",
    "report rows(p1 or p2 or p3)",
    "keep p1; report rows(p2)",
    "keep p1; report rows(p2) + rows(p3)",
    "keep p1; group area; report max(rows(p2 or p3))",
)


def _reply(**obj: object) -> dict:
    return payload(compact(obj))


def _forms(body: dict) -> tuple[str, ...]:
    return tuple("+".join(sorted(b.get("properties", {}))) for b in body["response_schema"]["oneOf"])


@cache
def offered(case: Case) -> tuple[tuple[str, ...], int, int, str]:
    """(branches offered, options of the choice, options that agree with the query on every
    population, why a list or a fallback is withheld) of one question on the candidate path."""
    r = RELEASES[case.release]
    body = span_evidence_choice_path.request(case.question, r)
    statements: list[str] = []
    for form in body["response_schema"]["oneOf"]:
        for identity in form.get("properties", {}).get("choice", {}).get("enum", ()):
            decided = span_evidence_choice_path.decide(case.question, _reply(choice=identity), r)
            statements.append(decided.sql if decided.kind == "sql" and decided.sql else "")
    agree = [bool(s) for s in statements]
    for seed in SEEDS:
        details, parents = population(case, seed)
        want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
        for i, sql in enumerate(statements):
            agree[i] = agree[i] and execute(sql, r, details, parents) == want
    withheld = span_evidence_choice_path.audit(case.question, r)["choice"]["withheld"]
    return _forms(body), len(statements), sum(agree), withheld


def test_set_f2_holds_thirty_six_questions_by_three_authors_on_three_fixtures() -> None:
    assert len(F2) == 36 and len({c.key for c in F2}) == 36
    for author in ("F2a", "F2b", "F2c"):
        mine = [c for c in F2 if c.key.rsplit("-", 1)[0] == author]
        assert len(mine) == 12
        assert sorted({c.release for c in mine}) == ["maintenance", "textile", "weather"]


@pytest.mark.parametrize("case", F2, ids=lambda c: c.key)
def test_a_question_of_f2_is_as_recorded(case: Case) -> None:
    assert offered(case) == RECORDED[case.key]


@pytest.mark.parametrize("case", F2, ids=lambda c: c.key)
def test_no_request_of_f2_lists_only_wrong_plans_or_offers_a_free_plan(case: Case) -> None:
    forms, options, exact, _ = offered(case)
    assert not options or exact >= 1
    assert "plan" not in forms and not any(f.startswith("report") for f in forms)


def test_the_withheld_fallbacks_of_f2_are_those_the_guard_refuses() -> None:
    for case in F2:
        r = RELEASES[case.release]
        withheld = RECORDED[case.key][3]
        theirs = span_evidence_path.request(case.question, r)
        if withheld.startswith("fallback"):
            assert span_evidence_fallback.calculating(theirs)
            assert not span_evidence_fallback.calculating(span_evidence_choice_path.request(case.question, r))


@pytest.mark.parametrize("key", ["X52-7", "X53-2"])
def test_two_readings_of_never_are_not_offered(key: str) -> None:
    case = BY_KEY[key]
    r = RELEASES[case.release]
    # The operators list the anti-join inside the other conditions and outside them: one exact, one
    # wrong. A small model chose the wrong one on X53-2.
    assert operated(case)[:4] == ("candidates", 2, 1, 1)
    found = span_evidence_operator_choice.read(case.question, r)
    assert span_evidence_choice_path.several(found)
    assert offered(case) == (("skip",), 0, 0, span_evidence_choice_path.SEVERAL_READINGS)
    assert span_evidence_choice_path.kind(case.question, r) == "refused"
    for option in found.choice.options:
        reply = _reply(choice=_identity(case.question, r, option.typed))
        decided = span_evidence_choice_path.decide(case.question, reply, r)
        assert decided.kind == "invalid" and decided.sql is None
        assert span_evidence_choice_path.program(case.question, reply, r) is None


def test_a_list_of_one_operator_reading_is_offered() -> None:
    for key in ("X51-4", "X53-5"):
        case = BY_KEY[key]
        r = RELEASES[case.release]
        found = span_evidence_operator_choice.read(case.question, r)
        assert found.operators and found.readings and not span_evidence_choice_path.several(found)
        assert offered(case)[0] == ("choice", "skip") and offered(case)[3] == ""
        assert offered(case)[2] >= 1


def test_a_free_plan_that_leaves_larger_unread_is_not_offered_and_not_admitted() -> None:
    r = RELEASES["textile"]
    assert _forms(span_evidence_path.request(LARGER, r)) == ("plan", "skip")
    assert _forms(span_evidence_choice_path.request(LARGER, r)) == ("skip",)
    assert span_evidence_choice_path.kind(LARGER, r) == "refused"
    assert (
        span_evidence_choice_path.audit(LARGER, r)["choice"]["withheld"] == "fallback plan: condition:larger"
    )
    for plan in WRONG_PLANS:
        decided = span_evidence_choice_path.decide(LARGER, _reply(plan=plan), r)
        assert decided.kind == "invalid" and decided.sql is None, plan
        assert span_evidence_choice_path.program(LARGER, _reply(plan=plan), r) is None
    skipped = span_evidence_choice_path.decide(LARGER, _reply(skip=True), r)
    assert skipped.kind == "blocked" and skipped.sql is None


def test_a_free_plan_with_every_word_read_stays_and_admits_only_the_plan_asked_for() -> None:
    r = RELEASES["textile"]
    case = Case("either", "textile", "adversarial", EITHER, "", EITHER_QUERY)
    body = span_evidence_choice_path.request(EITHER, r)
    assert body == span_evidence_path.request(EITHER, r) and _forms(body) == ("plan", "skip")
    admitted: list[str] = []
    for plan in (*WRONG_PLANS, "keep p1 and (p2 or p3); report rows"):
        decided = span_evidence_choice_path.decide(EITHER, _reply(plan=plan), r)
        if decided.kind == "sql" and decided.sql:
            admitted.append(plan)
            for seed in SEEDS:
                details, parents = population(case, seed)
                want = int(run(EITHER_QUERY, r, details, parents))  # type: ignore[call-overload]
                assert execute(decided.sql, r, details, parents) == want, plan
    assert admitted == ["keep p1; report rows(p2 or p3)", "keep p1 and (p2 or p3); report rows"]


def test_a_free_plan_beside_an_unread_clarification_is_not_offered() -> None:
    case = BY_KEY["Y52-12"]
    r = RELEASES[case.release]
    assert _forms(span_evidence_path.request(case.question, r)) == ("plan", "skip")
    assert offered(case) == (("skip",), 0, 0, "fallback plan: condition:included")
    for plan in ("report rows", "report budget", "group entity; qualify n1(budget); report groups"):
        decided = span_evidence_choice_path.decide(case.question, _reply(plan=plan), r)
        assert decided.kind == "invalid" and decided.sql is None, plan


def test_a_branch_reads_only_what_its_own_reading_consumes() -> None:
    r = RELEASES["weather"]
    question = "How many weather stations had more than two checks with Signal loss?"
    plan = {"response_schema": {"oneOf": [{"properties": {"plan": {}}}]}}
    choice = {"response_schema": {"oneOf": [{"properties": {"choice": {}}}]}}
    # The grounding of a free plan binds "more than two" and the head cue "how many".
    assert span_evidence_fallback.unread(question, r, plan, frozenset()) == ""
    # A choice whose reading cannot be told reads nothing.
    assert span_evidence_fallback.unread(question, r, choice, frozenset()) == "choice: condition:how"
    # A word the grounding knows and leaves free stays unread on a free plan; a word the grounding
    # cannot read refuses it.
    worded = "How many weather stations had more than two checks without Signal loss?"
    assert span_evidence_fallback.unread(worded, r, plan, frozenset()) == "plan: polarity:without"
    most = "How many weather stations had the most checks with Signal loss?"
    assert span_evidence_fallback.unread(most, r, plan, frozenset()) == "plan: condition:most"
    unknown = "How many weather stations had more than two checks with Signal loss at coastal sites?"
    assert span_evidence_fallback.unread(unknown, r, plan, frozenset()) == "plan: no grounding"


def test_a_withheld_fallback_keeps_its_missing_facts_and_the_skip() -> None:
    r = RELEASES["textile"]
    body = {
        "response_schema": {
            "oneOf": [
                {"properties": {"plan": {}}},
                {"properties": {"missing": {"enum": ["vat"]}}},
                {"properties": {"skip": {"const": True}}},
            ]
        }
    }
    assert span_evidence_fallback.calculating(body) == ("plan",)
    held = span_evidence_fallback.withheld(LARGER, r, body)
    assert held.kind == "abstain" and held.names == ("vat",)
    assert _forms(held.body) == ("missing", "skip")
    bare = span_evidence_fallback.withheld(
        LARGER, r, {"response_schema": {"oneOf": body["response_schema"]["oneOf"][:1]}}
    )
    assert _forms(bare.body) == ("skip",)
