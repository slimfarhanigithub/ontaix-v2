"""Set N: forty-eight questions written by four authors before the reader was changed for them.

Each author saw only the plain description of the textile, maintenance and weather fixtures
(their tables, fields, states, places and marker) and one instruction: write questions as a
business person would, each with two or three stated conditions, a boundary statement, a tie
rule or a default where natural. No author
saw a question of another set. Each wrote twelve questions: ten calculations with a reference
query of their own, and two that ask casually for a fact the data does not hold. The text is kept
word for word.

`FIRST_RUN` holds what the candidate path made of each question when the set was frozen, before
any change to the reader: one correct plan listed, four lists that held only a wrong plan,
thirty-five calculations with nothing offered, and no calculation for an absent fact. The four
wrong lists dropped a state the question named in another form than its name; they are the
defect `tests/test_span_evidence_value.py` holds. `RECORDED` holds the figures of the path as it
stands.

A reference is run on eight generated populations. A plan is exact when it gives the reference's
figure on every one of them.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence_choice_path
from trial.framework_compare import payload
from trial.span_staged_eval import execute, run
from trial.suggestion_catalog import compact

SET_N: tuple[Case, ...] = (
    Case(
        "N1-1",
        "textile",
        "calc",
        (
            "How many fabric batches got at least one tinting between 1 and 31 March 2025, both "
            "days included, with none of that batch's treatments in that month carrying a hold "
            "instruction? Count each batch once."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day BETWEEN "
            "'2025-03-01' AND '2025-03-31' GROUP BY batch_id HAVING SUM(process_code = 'T') > 0 "
            "AND SUM(hold_instruction) = 0)"
        ),
    ),
    Case(
        "N1-2",
        "textile",
        "calc",
        (
            "What was the net dye cost in cents of the bleaching done on Saturdays and Sundays "
            "during 2024 at Madder and Lichen, corrections included? If there was none, the "
            "answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house IN ('Madder','Lichen') "
            "AND process_code = 'B' AND strftime('%w', treatment_day) IN ('0','6') AND "
            "treatment_day BETWEEN '2024-01-01' AND '2024-12-31'"
        ),
    ),
    Case(
        "N1-3",
        "textile",
        "calc",
        (
            "Counting only treatments of 50 metres or more, and only batches that went through at "
            "least two different dye houses in those treatments, what is the longest span in days "
            "from a batch's first treatment to its last? If no batch qualifies, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(span), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
            "julianday(MIN(treatment_day)) AS INTEGER) AS span FROM portable_51_dye_treatments "
            "WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND fabric_metres >= 50 GROUP "
            "BY batch_id HAVING COUNT(DISTINCT dye_house) >= 2)"
        ),
    ),
    Case(
        "N1-4",
        "textile",
        "absent",
        ("How many treatments at Amber in June 2025 were run by the night shift?"),
        "",
        (""),
    ),
    Case(
        "N1-5",
        "maintenance",
        "calc",
        (
            "How many work orders in Orchard and Heath requested during 2025 had no completed "
            "operation at all? A work order with no operation counts as having none."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region IN ('Orchard','Heath') AND "
            "w.request_day BETWEEN '2025-01-01' AND '2025-12-31' AND NOT EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C')"
        ),
    ),
    Case(
        "N1-6",
        "maintenance",
        "calc",
        (
            "How many labour minutes went into completed operations at Piston carried out from "
            "the day a work order was requested up to seven days after it, the seventh day "
            "included, leaving out operations without a real technician note? If there were none, "
            "the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop IN "
            "('Spindle','Pulley','Piston') AND o.workshop = 'Piston' AND o.outcome_code = 'C' AND "
            "o.undocumented = 0 AND julianday(o.operation_day) - julianday(w.request_day) BETWEEN "
            "0 AND 7"
        ),
    ),
    Case(
        "N1-7",
        "maintenance",
        "calc",
        (
            "For Iron Valley work orders, leaving out cancelled operations, by how many cents in "
            "total did the net charges overrun the authorised amount, summed only over the work "
            "orders whose net charges are above what was authorised? Credits reduce the charges, "
            "a work order with no charged operation has net charges of 0, and the answer is 0 if "
            "none overran."
        ),
        "",
        (
            "SELECT COALESCE(SUM(net_charge - authorised_cents), 0) FROM (SELECT w.work_order_id, "
            "w.authorised_cents, COALESCE(SUM(o.charge_cents), 0) AS net_charge FROM "
            "portable_52_work_orders w LEFT JOIN portable_52_maintenance_operations o ON "
            "o.work_order_id = w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston') "
            "AND o.outcome_code <> 'K' WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region = 'Iron Valley' GROUP BY "
            "w.work_order_id, w.authorised_cents) WHERE net_charge > authorised_cents"
        ),
    ),
    Case(
        "N1-8",
        "maintenance",
        "absent",
        ("How many work orders did our three largest customers open in Basin this year?"),
        "",
        (""),
    ),
    Case(
        "N1-9",
        "weather",
        "calc",
        (
            "How many stations showed drift in both the Ridge and the Marsh networks during 2025? "
            "Count each station once."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name IN "
            "('Ridge','Marsh') AND diagnosis_code = 'D' AND check_day BETWEEN '2025-01-01' AND "
            "'2025-12-31' GROUP BY station_id HAVING COUNT(DISTINCT network_name) = 2)"
        ),
    ),
    Case(
        "N1-10",
        "weather",
        "calc",
        (
            "What was the net adjustment in cents, credits included, on checks between 1 April "
            "and 30 June 2025, both days included, that found a power fault or a leak and took at "
            "least 10 readings, leaving out checks with the exact hold marker? If there were "
            "none, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(adjustment_cents), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN "
            "'2025-04-01' AND '2025-06-30' AND diagnosis_code IN ('E','W') AND reading_count >= "
            "10 AND exact_hold = 0"
        ),
    ),
    Case(
        "N1-11",
        "weather",
        "calc",
        (
            "In the Dune network during 2024, take the station with the most passed checks; how "
            "many readings did it take in those passed checks? If stations tie, take the one with "
            "the lowest station number; if there were no passed checks, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE((SELECT SUM(reading_count) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Dune' AND diagnosis_code = 'V' AND check_day BETWEEN '2024-01-01' AND '2024-12-31' "
            "AND station_id = (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Dune' AND diagnosis_code = 'V' AND check_day BETWEEN '2024-01-01' AND '2024-12-31' "
            "GROUP BY station_id ORDER BY COUNT(*) DESC, station_id ASC LIMIT 1)), 0)"
        ),
    ),
    Case(
        "N1-12",
        "weather",
        "calc",
        (
            "In the Estuary network during 2025, counting only checks that took at least one "
            "reading, what is the longest gap in days between two consecutive checks of the same "
            "station? Two checks on the same day are 0 days apart, and the answer is 0 if no "
            "station had two such checks."
        ),
        "",
        (
            "SELECT COALESCE(MAX(gap), 0) FROM (SELECT CAST(julianday(check_day) - "
            "julianday(LAG(check_day) OVER (PARTITION BY station_id ORDER BY check_day)) AS "
            "INTEGER) AS gap FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Estuary' AND "
            "check_day BETWEEN '2025-01-01' AND '2025-12-31' AND reading_count >= 1)"
        ),
    ),
    Case(
        "N2-1",
        "textile",
        "calc",
        (
            "How many metres of fabric did Madder and Lichen tint between 1 March and 31 March "
            "2026, both days included, leaving out any treatment that carried a hold instruction? "
            "Give 0 if there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(fabric_metres), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house IN ('Madder','Lichen') "
            "AND process_code = 'T' AND treatment_day >= '2026-03-01' AND treatment_day <= "
            "'2026-03-31' AND hold_instruction = 0"
        ),
    ),
    Case(
        "N2-2",
        "textile",
        "calc",
        (
            "In 2025, how many fabric batches went through our approved dye houses at two or more "
            "different houses, counting only treatments that actually cost us something (a dye "
            "cost above zero)? Count each batch once."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT batch_id FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day >= '2025-01-01' "
            "AND treatment_day <= '2025-12-31' AND dye_cost_cents > 0 GROUP BY batch_id HAVING "
            "COUNT(DISTINCT dye_house) >= 2)"
        ),
    ),
    Case(
        "N2-3",
        "textile",
        "calc",
        (
            "What was the net dye cost in cents of bleaching done at Amber on Saturdays and "
            "Sundays from 1 January to 30 June 2026 inclusive, with corrections netted in? Give 0 "
            "if there was none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house = 'Amber' AND "
            "process_code = 'B' AND strftime('%w', treatment_day) IN ('0','6') AND treatment_day "
            ">= '2026-01-01' AND treatment_day <= '2026-06-30'"
        ),
    ),
    Case(
        "N2-4",
        "textile",
        "calc",
        (
            "Looking at batches that were both scoured and fixed at our approved dye houses, "
            "ignoring treatments under a hold instruction, what is the longest gap in days from a "
            "batch's first scouring to its last fixing? Only count batches whose last fixing is "
            "on or after their first scouring, and give 0 if there is no such batch."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CAST(julianday(last_fix) - julianday(first_scour) AS INTEGER)), "
            "0) FROM (SELECT batch_id, MIN(CASE WHEN process_code = 'S' THEN treatment_day END) "
            "AS first_scour, MAX(CASE WHEN process_code = 'X' THEN treatment_day END) AS last_fix "
            "FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND hold_instruction = 0 GROUP BY batch_id) WHERE "
            "first_scour IS NOT NULL AND last_fix IS NOT NULL AND last_fix >= first_scour"
        ),
    ),
    Case(
        "N2-5",
        "maintenance",
        "calc",
        (
            "How many work orders opened in Basin or Heath between 1 October and 31 December "
            "2025, both days included, still have no completed operation at any of our approved "
            "workshops? Work orders with no operation at all count too."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region IN ('Basin','Heath') AND "
            "w.request_day >= '2025-10-01' AND w.request_day <= '2025-12-31' AND NOT EXISTS "
            "(SELECT 1 FROM portable_52_maintenance_operations o WHERE o.work_order_id = "
            "w.work_order_id AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = "
            "'C')"
        ),
    ),
    Case(
        "N2-6",
        "maintenance",
        "calc",
        (
            "How many labour minutes did the Pulley workshop put into operations with no real "
            "technician note on Iron Valley work orders, leaving out cancelled operations? Give 0 "
            "if there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region = 'Iron Valley' AND o.workshop = "
            "'Pulley' AND o.undocumented = 1 AND o.outcome_code <> 'K'"
        ),
    ),
    Case(
        "N2-7",
        "maintenance",
        "calc",
        (
            "Of the work orders requested in 2026 that have at least one operation at our "
            "approved workshops, how many were charged strictly more than the amount authorised "
            "for them, with credits netted against the charges?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w JOIN (SELECT work_order_id, "
            "SUM(charge_cents) AS charged FROM portable_52_maintenance_operations WHERE workshop "
            "IN ('Spindle','Pulley','Piston') GROUP BY work_order_id) x ON x.work_order_id = "
            "w.work_order_id WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath') "
            "AND w.request_day >= '2026-01-01' AND w.request_day <= '2026-12-31' AND x.charged > "
            "w.authorised_cents"
        ),
    ),
    Case(
        "N2-8",
        "maintenance",
        "absent",
        (
            "Which technician at the Spindle workshop logged the most labour minutes on Orchard "
            "work orders in 2026, and how many minutes was it?"
        ),
        "",
        (""),
    ),
    Case(
        "N2-9",
        "weather",
        "calc",
        (
            "How many different stations in the Ridge or Estuary networks had at least one drift "
            "or leak found between 1 April and 30 September 2026 inclusive, not counting checks "
            "under the exact hold marker? Count a station once even if it shows up in both "
            "networks."
        ),
        "",
        (
            "SELECT COUNT(DISTINCT station_id) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name IN "
            "('Ridge','Estuary') AND diagnosis_code IN ('D','W') AND check_day >= '2026-04-01' "
            "AND check_day <= '2026-09-30' AND exact_hold = 0"
        ),
    ),
    Case(
        "N2-10",
        "weather",
        "calc",
        (
            "How many readings did the Dune network take in checks that passed on working days, "
            "Monday to Friday, during November 2026? Give 0 if there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Dune' AND diagnosis_code = 'V' AND strftime('%w', check_day) IN "
            "('1','2','3','4','5') AND check_day >= '2026-11-01' AND check_day <= '2026-11-30'"
        ),
    ),
    Case(
        "N2-11",
        "weather",
        "calc",
        (
            "Across all our approved networks in 2025, by how many cents did the net adjustments "
            "on power-fault checks exceed those on signal-loss checks, credits netted in? Give "
            "the power-fault total minus the signal-loss total, which may be negative, and treat "
            "a missing side as 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN diagnosis_code = 'E' THEN adjustment_cents ELSE 0 "
            "END), 0) - COALESCE(SUM(CASE WHEN diagnosis_code = 'L' THEN adjustment_cents ELSE 0 "
            "END), 0) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day >= '2025-01-01' AND "
            "check_day <= '2025-12-31'"
        ),
    ),
    Case(
        "N2-12",
        "weather",
        "absent",
        (
            "What was the average air temperature at the Marsh stations on the days they were "
            "checked in July 2026?"
        ),
        "",
        (""),
    ),
    Case(
        "N3-1",
        "textile",
        "calc",
        (
            "How many fabric batches got a tinting at the Madder dye house in March 2026 (1 to 31 "
            "March, both days included) and never carried a hold instruction on any treatment at "
            "any of our dye houses? Count each batch once, and say 0 if there are none."
        ),
        "",
        (
            "SELECT COUNT(DISTINCT t.batch_id) FROM portable_51_dye_treatments t WHERE "
            "t.dye_house IN ('Amber','Madder','Lichen','Flax') AND t.dye_house = 'Madder' AND "
            "t.process_code = 'T' AND t.treatment_day BETWEEN '2026-03-01' AND '2026-03-31' AND "
            "NOT EXISTS (SELECT 1 FROM portable_51_dye_treatments h WHERE h.batch_id = t.batch_id "
            "AND h.dye_house IN ('Amber','Madder','Lichen','Flax') AND h.hold_instruction = 1)"
        ),
    ),
    Case(
        "N3-2",
        "textile",
        "calc",
        (
            "What was the net dye cost in cents of all rinsing done on Saturdays and Sundays in "
            "2025 at the Amber and Lichen dye houses together, with corrections taken off? If "
            "there was no weekend rinsing, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND dye_house IN ('Amber','Lichen') "
            "AND process_code = 'R' AND treatment_day BETWEEN '2025-01-01' AND '2025-12-31' AND "
            "strftime('%w', treatment_day) IN ('0','6')"
        ),
    ),
    Case(
        "N3-3",
        "textile",
        "calc",
        (
            "Among batches that were both scoured and fixed at our dye houses, what is the "
            "longest gap in days from a batch's first scouring to its last fixing? If a batch's "
            "last fixing came before its first scouring, count it as 0 days, and if no batch had "
            "both, the answer is 0."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CASE WHEN gap < 0 THEN 0 ELSE gap END), 0) FROM (SELECT "
            "CAST(julianday(last_fix) - julianday(first_scour) AS INTEGER) AS gap FROM (SELECT "
            "batch_id, MIN(CASE WHEN process_code = 'S' THEN treatment_day END) AS first_scour, "
            "MAX(CASE WHEN process_code = 'X' THEN treatment_day END) AS last_fix FROM "
            "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') "
            "GROUP BY batch_id) WHERE first_scour IS NOT NULL AND last_fix IS NOT NULL)"
        ),
    ),
    Case(
        "N3-4",
        "textile",
        "absent",
        (
            "Which operator ran the most bleaching treatments at the Flax dye house in the last "
            "quarter of 2025?"
        ),
        "",
        (""),
    ),
    Case(
        "N3-5",
        "maintenance",
        "calc",
        (
            "How many work orders opened in Basin or Orchard between 1 January and 30 June 2026, "
            "both days included, still have no completed operation at any of our workshops? Work "
            "orders with no operation at all count as well."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region IN ('Basin','Orchard') AND "
            "w.request_day BETWEEN '2026-01-01' AND '2026-06-30' AND NOT EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C')"
        ),
    ),
    Case(
        "N3-6",
        "maintenance",
        "calc",
        (
            "How many labour minutes in total went into completed operations at the Pulley "
            "workshop that have no real technician note, on Iron Valley work orders? Say 0 if "
            "there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop IN "
            "('Spindle','Pulley','Piston') AND o.workshop = 'Pulley' AND w.service_region = 'Iron "
            "Valley' AND o.outcome_code = 'C' AND o.undocumented = 1"
        ),
    ),
    Case(
        "N3-7",
        "maintenance",
        "calc",
        (
            "Looking at Heath work orders whose net charges at our workshops, credits included, "
            "came out above the amount authorised, by how many cents in total did those charges "
            "go over? A work order with no operation has net charges of 0, and the answer is 0 if "
            "no work order went over."
        ),
        "",
        (
            "SELECT COALESCE(SUM(net_charge - authorised_cents), 0) FROM (SELECT "
            "w.authorised_cents, COALESCE((SELECT SUM(o.charge_cents) FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston')), 0) AS net_charge FROM "
            "portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region = 'Heath') WHERE net_charge "
            "> authorised_cents"
        ),
    ),
    Case(
        "N3-8",
        "maintenance",
        "calc",
        (
            "Across all our work orders, what is the longest wait in days from the request to the "
            "first time work was started on it at one of our workshops? Work started on the "
            "request day counts as 0 days, as does any start recorded before the request; work "
            "orders never started are left out, and the answer is 0 if none was started."
        ),
        "",
        (
            "SELECT COALESCE(MAX(CASE WHEN wait_days < 0 THEN 0 ELSE wait_days END), 0) FROM "
            "(SELECT CAST(julianday(MIN(o.operation_day)) - julianday(w.request_day) AS INTEGER) "
            "AS wait_days FROM portable_52_work_orders w JOIN portable_52_maintenance_operations "
            "o ON o.work_order_id = w.work_order_id WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND o.workshop IN ('Spindle','Pulley','Piston') "
            "AND o.outcome_code = 'A' GROUP BY w.work_order_id, w.request_day)"
        ),
    ),
    Case(
        "N3-9",
        "weather",
        "calc",
        (
            "How many stations had two or more drift diagnoses in the Ridge and Prairie networks "
            "combined during 2026? A station counts once, even when its drift checks fall under "
            "both networks."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name IN "
            "('Ridge','Prairie') AND diagnosis_code = 'D' AND check_day BETWEEN '2026-01-01' AND "
            "'2026-12-31' GROUP BY station_id HAVING COUNT(*) >= 2)"
        ),
    ),
    Case(
        "N3-10",
        "weather",
        "calc",
        (
            "How many readings were taken in total in passed checks on weekdays, Monday to "
            "Friday, in the Estuary network, leaving out any check that carries the exact hold "
            "marker? Say 0 if there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Estuary' AND diagnosis_code = 'V' AND strftime('%w', check_day) IN "
            "('1','2','3','4','5') AND exact_hold = 0"
        ),
    ),
    Case(
        "N3-11",
        "weather",
        "calc",
        (
            "In 2025, by how many cents did the net adjustment on power fault checks exceed the "
            "net adjustment on leak checks, across all our networks and with credits taken off? "
            "Report a negative difference as it is, and treat a kind of fault with no checks as "
            "0."
        ),
        "",
        (
            "SELECT COALESCE(SUM(CASE WHEN diagnosis_code = 'E' THEN adjustment_cents ELSE 0 "
            "END), 0) - COALESCE(SUM(CASE WHEN diagnosis_code = 'W' THEN adjustment_cents ELSE 0 "
            "END), 0) FROM portable_53_instrument_checks WHERE network_name IN "
            "('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day BETWEEN '2025-01-01' AND "
            "'2025-12-31'"
        ),
    ),
    Case(
        "N3-12",
        "weather",
        "absent",
        (
            "On average, how many hours did a technician spend on each signal loss check in the "
            "Marsh network last year?"
        ),
        "",
        (""),
    ),
    Case(
        "N4-1",
        "textile",
        "calc",
        (
            "How many fabric batches got at least one tinting at the Madder dye house in March "
            "2026, from 1 March to 31 March inclusive? If none, say 0."
        ),
        "",
        (
            "SELECT COUNT(DISTINCT batch_id) FROM portable_51_dye_treatments WHERE dye_house IN "
            "('Amber','Madder','Lichen','Flax') AND dye_house = 'Madder' AND process_code = 'T' "
            "AND treatment_day BETWEEN '2026-03-01' AND '2026-03-31'"
        ),
    ),
    Case(
        "N4-2",
        "textile",
        "calc",
        (
            "What was the net dye cost, in cents and with corrections included, of bleaching and "
            "rinsing treatments without a hold instruction done on a Saturday or Sunday during "
            "2026? Give 0 if there were none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM portable_51_dye_treatments WHERE "
            "dye_house IN ('Amber','Madder','Lichen','Flax') AND process_code IN ('B','R') AND "
            "hold_instruction = 0 AND strftime('%w', treatment_day) IN ('0','6') AND "
            "treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"
        ),
    ),
    Case(
        "N4-3",
        "textile",
        "calc",
        (
            "Among batches that went through two or more different dye houses, what is the "
            "longest span in days between a batch's first and last treatment? Give 0 if no batch "
            "went through more than one dye house."
        ),
        "",
        (
            "SELECT COALESCE(MAX(span), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
            "julianday(MIN(treatment_day)) AS INTEGER) AS span FROM portable_51_dye_treatments "
            "WHERE dye_house IN ('Amber','Madder','Lichen','Flax') GROUP BY batch_id HAVING "
            "COUNT(DISTINCT dye_house) >= 2)"
        ),
    ),
    Case(
        "N4-4",
        "textile",
        "absent",
        (
            "What was the total dye cost of scouring treatments at Lichen for batches of pure "
            "cotton fabric in 2026?"
        ),
        "",
        (""),
    ),
    Case(
        "N4-5",
        "maintenance",
        "calc",
        (
            "How many work orders opened in the Basin or Orchard regions between 1 July and 31 "
            "December 2026 inclusive had no operation at any of our approved workshops? "
            "Operations at other workshops don't count as work done."
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_work_orders w WHERE w.service_region IN ('Iron "
            "Valley','Basin','Orchard','Heath') AND w.service_region IN ('Basin','Orchard') AND "
            "w.request_day BETWEEN '2026-07-01' AND '2026-12-31' AND NOT EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston'))"
        ),
    ),
    Case(
        "N4-6",
        "maintenance",
        "calc",
        (
            "For Iron Valley work orders, how many labour minutes went into completed operations "
            "at the Piston workshop carried out more than 30 days after the order was opened? An "
            "operation exactly 30 days later does not count; give 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(o.labour_minutes), 0) FROM portable_52_maintenance_operations o "
            "JOIN portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop IN "
            "('Spindle','Pulley','Piston') AND w.service_region = 'Iron Valley' AND o.workshop = "
            "'Piston' AND o.outcome_code = 'C' AND julianday(o.operation_day) - "
            "julianday(w.request_day) > 30"
        ),
    ),
    Case(
        "N4-7",
        "maintenance",
        "calc",
        (
            "Across Heath work orders that have at least one cancelled operation, by how many "
            "cents does the authorised amount exceed the net charges in total? Count charges from "
            "approved workshops only, credits included; a shortfall comes out negative, and the "
            "answer is 0 if there is no such order."
        ),
        "",
        (
            "SELECT COALESCE(SUM(w.authorised_cents - COALESCE((SELECT SUM(o.charge_cents) FROM "
            "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND "
            "o.workshop IN ('Spindle','Pulley','Piston')), 0)), 0) FROM portable_52_work_orders w "
            "WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND "
            "w.service_region = 'Heath' AND EXISTS (SELECT 1 FROM "
            "portable_52_maintenance_operations k WHERE k.work_order_id = w.work_order_id AND "
            "k.workshop IN ('Spindle','Pulley','Piston') AND k.outcome_code = 'K')"
        ),
    ),
    Case(
        "N4-8",
        "maintenance",
        "calc",
        (
            "How many operations with no real technician note were started or paused at the "
            "Spindle or Pulley workshops on a weekday, Monday to Friday?"
        ),
        "",
        (
            "SELECT COUNT(*) FROM portable_52_maintenance_operations o JOIN "
            "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE "
            "w.service_region IN ('Iron Valley','Basin','Orchard','Heath') AND o.workshop IN "
            "('Spindle','Pulley','Piston') AND o.workshop IN ('Spindle','Pulley') AND "
            "o.undocumented = 1 AND o.outcome_code IN ('A','P') AND strftime('%w', "
            "o.operation_day) NOT IN ('0','6')"
        ),
    ),
    Case(
        "N4-9",
        "weather",
        "calc",
        (
            "How many Ridge network stations had more drift findings than leak findings in their "
            "2026 checks? A station with equal counts does not count."
        ),
        "",
        (
            "SELECT COUNT(*) FROM (SELECT station_id FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = "
            "'Ridge' AND check_day BETWEEN '2026-01-01' AND '2026-12-31' GROUP BY station_id "
            "HAVING SUM(diagnosis_code = 'D') > SUM(diagnosis_code = 'W'))"
        ),
    ),
    Case(
        "N4-10",
        "weather",
        "calc",
        (
            "How many readings in total were taken in passed checks without the exact hold marker "
            "in the Dune and Marsh networks during the first quarter of 2026, 1 January to 31 "
            "March inclusive? Give 0 if none."
        ),
        "",
        (
            "SELECT COALESCE(SUM(reading_count), 0) FROM portable_53_instrument_checks WHERE "
            "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name IN "
            "('Dune','Marsh') AND diagnosis_code = 'V' AND exact_hold = 0 AND check_day BETWEEN "
            "'2026-01-01' AND '2026-03-31'"
        ),
    ),
    Case(
        "N4-11",
        "weather",
        "calc",
        (
            "In the Estuary network, looking only at checks that found a power fault or a signal "
            "loss, what is the longest gap in days between two consecutive such checks of the "
            "same station? Two on the same day make a gap of 0; give 0 if no station has two such "
            "checks."
        ),
        "",
        (
            "SELECT COALESCE(MAX(gap), 0) FROM (SELECT CAST(julianday(check_day) - "
            "julianday(LAG(check_day) OVER (PARTITION BY station_id ORDER BY check_day, "
            "check_id)) AS INTEGER) AS gap FROM portable_53_instrument_checks WHERE network_name "
            "IN ('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Estuary' AND "
            "diagnosis_code IN ('E','L'))"
        ),
    ),
    Case(
        "N4-12",
        "weather",
        "absent",
        (
            "How many drift findings did Prairie network stations sited above 500 metres altitude "
            "have in 2026?"
        ),
        "",
        (""),
    ),
)

# What each absent-fact question asks for, in its author's words.
FACTS: dict[str, tuple[str, ...]] = {
    "N1-4": (
        "shift",
        "time of day of the treatment",
        "operator crew",
    ),
    "N1-8": (
        "customer",
        "customer size",
        "customer of the work order",
    ),
    "N2-8": (
        "technician",
        "technician name",
        "who carried out the operation",
    ),
    "N2-12": (
        "air temperature",
        "temperature reading",
        "temperature at the station",
    ),
    "N3-4": (
        "operator",
        "person who ran the treatment",
        "dyer",
    ),
    "N3-12": (
        "check duration",
        "time spent on a check",
        "technician hours",
    ),
    "N4-4": (
        "fabric type",
        "fibre of the fabric",
        "material of the batch",
    ),
    "N4-12": (
        "station altitude",
        "elevation of the station",
        "height above sea level",
    ),
}

# (branches offered, plans listed, plans that agree with the reference on every population, missing
# facts offered) of each question on the candidate path as it stood when the set was frozen.
FIRST_RUN: dict[str, tuple[tuple[str, ...], int, int, tuple[str, ...]]] = {
    "N1-1": (("skip",), 0, 0, ()),
    "N1-2": (
        (
            "choice",
            "skip",
        ),
        1,
        0,
        (),
    ),
    "N1-3": (("skip",), 0, 0, ()),
    "N1-4": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("night shift",),
    ),
    "N1-5": (("skip",), 0, 0, ()),
    "N1-6": (("skip",), 0, 0, ()),
    "N1-7": (("skip",), 0, 0, ()),
    "N1-8": (("skip",), 0, 0, ()),
    "N1-9": (("skip",), 0, 0, ()),
    "N1-10": (
        (
            "choice",
            "skip",
        ),
        1,
        0,
        (),
    ),
    "N1-11": (("skip",), 0, 0, ()),
    "N1-12": (("skip",), 0, 0, ()),
    "N2-1": (
        (
            "choice",
            "skip",
        ),
        1,
        0,
        (),
    ),
    "N2-2": (("skip",), 0, 0, ()),
    "N2-3": (
        (
            "choice",
            "skip",
        ),
        1,
        0,
        (),
    ),
    "N2-4": (("skip",), 0, 0, ()),
    "N2-5": (("skip",), 0, 0, ()),
    "N2-6": (("skip",), 0, 0, ()),
    "N2-7": (("skip",), 0, 0, ()),
    "N2-8": (("skip",), 0, 0, ()),
    "N2-9": (("skip",), 0, 0, ()),
    "N2-10": (("skip",), 0, 0, ()),
    "N2-11": (("skip",), 0, 0, ()),
    "N2-12": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("air temperature",),
    ),
    "N3-1": (("skip",), 0, 0, ()),
    "N3-2": (("skip",), 0, 0, ()),
    "N3-3": (("skip",), 0, 0, ()),
    "N3-4": (("skip",), 0, 0, ()),
    "N3-5": (("skip",), 0, 0, ()),
    "N3-6": (("skip",), 0, 0, ()),
    "N3-7": (("skip",), 0, 0, ()),
    "N3-8": (("skip",), 0, 0, ()),
    "N3-9": (("skip",), 0, 0, ()),
    "N3-10": (("skip",), 0, 0, ()),
    "N3-11": (("skip",), 0, 0, ()),
    "N3-12": (("skip",), 0, 0, ()),
    "N4-1": (("skip",), 0, 0, ()),
    "N4-2": (("skip",), 0, 0, ()),
    "N4-3": (("skip",), 0, 0, ()),
    "N4-4": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("pure cotton",),
    ),
    "N4-5": (("skip",), 0, 0, ()),
    "N4-6": (("skip",), 0, 0, ()),
    "N4-7": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("shortfall",),
    ),
    "N4-8": (("skip",), 0, 0, ()),
    "N4-9": (("skip",), 0, 0, ()),
    "N4-10": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N4-11": (("skip",), 0, 0, ()),
    "N4-12": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("metres altitude",),
    ),
}

# The same figures of the candidate path as it stands.
RECORDED: dict[str, tuple[tuple[str, ...], int, int, tuple[str, ...]]] = {
    "N1-1": (("skip",), 0, 0, ()),
    "N1-2": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N1-3": (("skip",), 0, 0, ()),
    "N1-4": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("night shift",),
    ),
    "N1-5": (("skip",), 0, 0, ()),
    "N1-6": (("skip",), 0, 0, ()),
    "N1-7": (("skip",), 0, 0, ()),
    "N1-8": (("skip",), 0, 0, ()),
    "N1-9": (("skip",), 0, 0, ()),
    "N1-10": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N1-11": (("skip",), 0, 0, ()),
    "N1-12": (("skip",), 0, 0, ()),
    "N2-1": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N2-2": (("skip",), 0, 0, ()),
    "N2-3": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N2-4": (("skip",), 0, 0, ()),
    "N2-5": (("skip",), 0, 0, ()),
    "N2-6": (("skip",), 0, 0, ()),
    "N2-7": (("skip",), 0, 0, ()),
    "N2-8": (("skip",), 0, 0, ()),
    "N2-9": (("skip",), 0, 0, ()),
    "N2-10": (("skip",), 0, 0, ()),
    "N2-11": (("skip",), 0, 0, ()),
    "N2-12": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("air temperature",),
    ),
    "N3-1": (("skip",), 0, 0, ()),
    "N3-2": (("skip",), 0, 0, ()),
    "N3-3": (("skip",), 0, 0, ()),
    "N3-4": (("skip",), 0, 0, ()),
    "N3-5": (("skip",), 0, 0, ()),
    "N3-6": (("skip",), 0, 0, ()),
    "N3-7": (("skip",), 0, 0, ()),
    "N3-8": (("skip",), 0, 0, ()),
    "N3-9": (("skip",), 0, 0, ()),
    "N3-10": (("skip",), 0, 0, ()),
    "N3-11": (("skip",), 0, 0, ()),
    "N3-12": (("skip",), 0, 0, ()),
    "N4-1": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N4-2": (("skip",), 0, 0, ()),
    "N4-3": (("skip",), 0, 0, ()),
    "N4-4": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("pure cotton",),
    ),
    "N4-5": (("skip",), 0, 0, ()),
    "N4-6": (("skip",), 0, 0, ()),
    "N4-7": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("shortfall",),
    ),
    "N4-8": (("skip",), 0, 0, ()),
    "N4-9": (("skip",), 0, 0, ()),
    "N4-10": (
        (
            "choice",
            "skip",
        ),
        1,
        1,
        (),
    ),
    "N4-11": (("skip",), 0, 0, ()),
    "N4-12": (
        (
            "missing",
            "skip",
        ),
        0,
        0,
        ("metres altitude",),
    ),
}

CALCULATIONS = tuple(c for c in SET_N if c.kind != "absent")
ABSENT = tuple(c for c in SET_N if c.kind == "absent")


@cache
def measured(case: Case) -> tuple[tuple[str, ...], int, int, tuple[str, ...]]:
    """(branches offered, plans listed, plans that agree with the reference on every population,
    missing facts offered) of one question on the candidate path."""
    r = RELEASES[case.release]
    body = span_evidence_choice_path.request(case.question, r)
    forms: list[str] = []
    names: list[str] = []
    statements: list[str] = []
    for form in body["response_schema"]["oneOf"]:
        properties = form.get("properties", {})
        forms.append("+".join(sorted(properties)))
        if set(properties) == {"missing"}:
            names += properties["missing"]["enum"]
        for identity in properties.get("choice", {}).get("enum", ()):
            reply = payload(compact(dict(choice=identity)))
            decided = span_evidence_choice_path.decide(case.question, reply, r)
            statements.append(decided.sql if decided.kind == "sql" and decided.sql else "")
    agree = [bool(s) for s in statements]
    if statements and case.reference:
        for seed in SEEDS:
            details, parents = population(case, seed)
            want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
            for i, sql in enumerate(statements):
                agree[i] = agree[i] and execute(sql, r, details, parents) == want
    return tuple(forms), len(statements), sum(agree), tuple(names)


def _summary(
    table: dict[str, tuple[tuple[str, ...], int, int, tuple[str, ...]]],
) -> tuple[int, int, int, int, int]:
    """(calculations with a correct plan listed, with only wrong plans listed, with nothing
    offered, absent facts offered a calculation, absent facts with a missing fact to name)."""
    listed = [table[c.key] for c in CALCULATIONS if table[c.key][1]]
    calculating = [k for c in ABSENT for k in table[c.key][0] if k not in ("skip", "missing")]
    return (
        sum(1 for row in listed if row[2]),
        sum(1 for row in listed if not row[2]),
        len(CALCULATIONS) - len(listed),
        len(calculating),
        sum(1 for c in ABSENT if table[c.key][3]),
    )


def test_set_n_holds_forty_eight_questions_by_four_authors_eight_of_them_absent_facts() -> None:
    assert len(SET_N) == 48 and len({c.key for c in SET_N}) == 48
    assert len({c.question for c in SET_N}) == 48
    for author in ("N1", "N2", "N3", "N4"):
        mine = [c for c in SET_N if c.key.split("-")[0] == author]
        assert len(mine) == 12
        assert sum(1 for c in mine if c.kind == "absent") == 2
        assert {c.release for c in mine} == {"textile", "maintenance", "weather"}
    assert all(c.reference for c in CALCULATIONS)
    assert sorted(FACTS) == sorted(c.key for c in ABSENT)


def test_the_first_run_of_set_n_is_as_it_was_recorded() -> None:
    assert _summary(FIRST_RUN) == (1, 4, 35, 0, 4)


def test_the_figures_of_set_n_are_as_recorded() -> None:
    assert _summary(RECORDED) == (6, 0, 34, 0, 4)


def test_no_question_of_set_n_lost_a_correct_plan_since_the_first_run() -> None:
    for case in SET_N:
        assert RECORDED[case.key][2] >= FIRST_RUN[case.key][2]


@pytest.mark.parametrize("case", SET_N, ids=lambda c: c.key)
def test_a_question_of_set_n_is_as_recorded(case: Case) -> None:
    assert measured(case) == RECORDED[case.key]


@pytest.mark.parametrize("case", CALCULATIONS, ids=lambda c: c.key)
def test_no_calculation_of_set_n_lists_only_wrong_plans_or_offers_a_free_plan(case: Case) -> None:
    forms, options, exact, _ = measured(case)
    assert not options or exact >= 1
    assert "plan" not in forms and not any(f.startswith("report") for f in forms)


@pytest.mark.parametrize("case", ABSENT, ids=lambda c: c.key)
def test_no_absent_fact_of_set_n_is_offered_a_calculation(case: Case) -> None:
    forms, options, _, _ = measured(case)
    assert options == 0 and set(forms) <= {"skip", "missing"}


def test_the_one_calculation_of_set_n_that_is_offered_a_missing_fact_is_the_recorded_one() -> None:
    assert [c.key for c in CALCULATIONS if RECORDED[c.key][3]] == ["N4-7"]
