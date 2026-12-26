"""What the candidate reader lists for the questions of independent authors, and how often the
correct plan is in the list.

Sets A to G are the questions of `tests/test_span_evidence_breadth.py`, word for word. They are
development sets: the candidate reader was written beside them. For every calculation a plain
SQLite query written by an independent author from the question and the table layout alone is
the reference: the query of the breadth test where it has one, otherwise the query in
REFERENCES, written for this measure by two further authors who saw no reader and no plan.

For every calculation the measure records:

    strict     what the strict reader does: single, several or refused
    stage      what the candidate reader does: strict, candidates, over, empty, missing or none
    found      how many candidates fit (also over the cap)
    exact      how many offered candidates agree with the reference on every population
    wrong      how many offered candidates disagree with it on some population

A calculation is an oracle hit when some offered candidate is exact, and a trap when candidates
are offered and none is exact. Populations are those of the breadth test (an empty population,
random populations, rows outside the permitted places, rows on and beside every number and day
the reference names); a calculation whose populations give one figure only is vacuous and is
never a hit. The figures are recorded, so a change of the reader cannot shift them silently.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, SETS, Case, population
from trial import span_evidence, span_evidence_choice
from trial.span_evidence_plans import view
from trial.span_evidence_render import render
from trial.span_staged_eval import execute, run
from trial.suggestion_catalog import compact

# The reference queries of the calculations the breadth test holds none for, word for word (a run
# of whitespace is written as one space).
REFERENCES = {
    "A51-4": (
        "WITH t AS (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax') AND batch_id IS NOT NULL), f AS (SELECT batch_id, "
        "process_code, ROW_NUMBER() OVER (PARTITION BY batch_id ORDER BY treatment_day, "
        "treatment_id) AS rn FROM t), n AS (SELECT batch_id, COALESCE(SUM(dye_cost_cents), 0) AS "
        "s FROM t GROUP BY batch_id) SELECT COUNT(*) FROM f JOIN n ON n.batch_id = f.batch_id "
        "WHERE f.rn = 1 AND f.process_code = 'S' AND n.s > 0"
    ),
    "B81-2": (
        "WITH w(wing) AS (VALUES ('Garden'), ('Tower'), ('Lakeside'), ('Annex')), tot AS (SELECT "
        "w.wing, COALESCE(SUM(r.repair_cost_cents), 0) AS s FROM w LEFT JOIN "
        "portable_81_room_inspections r ON r.wing = w.wing GROUP BY w.wing) SELECT MAX(s) - "
        "MIN(s) FROM tot"
    ),
    "B81-4": (
        "WITH r AS (SELECT * FROM portable_81_room_inspections WHERE wing IN "
        "('Garden','Tower','Lakeside','Annex') AND room_id IS NOT NULL), l AS (SELECT room_id, "
        "MAX(inspection_day) AS d FROM r GROUP BY room_id) SELECT COUNT(*) FROM l WHERE EXISTS "
        "(SELECT 1 FROM r WHERE r.room_id = l.room_id AND r.inspection_day = l.d AND "
        "r.result_code = 'O') AND EXISTS (SELECT 1 FROM r WHERE r.room_id = l.room_id AND "
        "r.inspection_day < l.d AND r.result_code = 'C')"
    ),
    "B82-1": (
        "SELECT COUNT(*) FROM (SELECT c.* FROM portable_82_container_movements c JOIN "
        "portable_82_shipments s ON s.shipment_id = c.shipment_id WHERE c.terminal IN "
        "('Quay','Railhead','Depot') AND s.trade_lane IN "
        "('Atlantic','Pacific','Baltic','Coastal')) m WHERE m.movement_day >= '2025-03-01' AND "
        "m.movement_day <= '2025-03-31' AND m.pallet_count >= 10 AND m.stage_code IS NOT 'H'"
    ),
    "B82-3": (
        "WITH s1 AS (SELECT s.shipment_id, s.booking_day FROM portable_82_shipments s WHERE "
        "s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal') AND s.booking_day IS NOT NULL "
        "ORDER BY s.booking_day, s.shipment_id LIMIT 1), m AS (SELECT MAX(c.movement_day) AS d "
        "FROM portable_82_container_movements c JOIN s1 ON s1.shipment_id = c.shipment_id WHERE "
        "c.terminal IN ('Quay','Railhead','Depot')) SELECT COALESCE((SELECT CAST(julianday(m.d) "
        "- julianday(s1.booking_day) AS INTEGER) FROM s1, m), 0)"
    ),
    "C81-4": (
        "SELECT COUNT(*) FROM ( SELECT room_id FROM portable_81_room_inspections WHERE wing IN "
        "('Garden','Tower','Lakeside','Annex') AND room_id IS NOT NULL GROUP BY room_id HAVING "
        "MAX(recheck_needed = 1) = 1 AND COALESCE(SUM(repair_cost_cents), 0) < 0)"
    ),
    "C82-4": (
        "WITH m AS (SELECT c.* FROM portable_82_container_movements c JOIN portable_82_shipments "
        "s ON s.shipment_id = c.shipment_id WHERE c.terminal IN ('Quay','Railhead','Depot') AND "
        "s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal')), g AS (SELECT shipment_id, "
        "MAX(movement_day) AS d FROM m GROUP BY shipment_id HAVING COALESCE(SUM(pallet_count), "
        "0) > 20) SELECT COUNT(*) FROM g WHERE EXISTS (SELECT 1 FROM m WHERE m.shipment_id = "
        "g.shipment_id AND m.movement_day = g.d AND m.stage_code = 'R')"
    ),
    "D81-3": (
        "WITH RECURSIVE d(day) AS (SELECT '2024-02-01' UNION ALL SELECT date(day, '+1 day') FROM "
        "d WHERE day < '2024-02-29') SELECT COUNT(*) FROM d WHERE NOT EXISTS (SELECT 1 FROM "
        "portable_81_room_inspections r WHERE wing IN ('Garden','Tower','Lakeside','Annex') AND "
        "r.inspection_day = d.day)"
    ),
    "D81-4": (
        "WITH r AS (SELECT * FROM portable_81_room_inspections WHERE wing IN "
        "('Garden','Tower','Lakeside','Annex') AND room_id IS NOT NULL AND inspection_day >= "
        "'2026-01-01' AND inspection_day <= '2026-12-31'), l AS (SELECT room_id, "
        "MAX(inspection_day) AS d FROM r GROUP BY room_id) SELECT COUNT(*) FROM l WHERE EXISTS "
        "(SELECT 1 FROM r WHERE r.room_id = l.room_id AND r.inspection_day = l.d AND "
        "r.result_code IN ('J', 'O') AND r.recheck_needed = 1)"
    ),
    "D91-2": (
        "WITH c(clinic) AS (VALUES ('Northside'), ('Riverside'), ('Hillcrest'), ('Oldtown')), "
        "tot AS (SELECT c.clinic, COALESCE(SUM(t.fee_cents), 0) AS s FROM c LEFT JOIN "
        "portable_91_lab_tests t ON t.clinic = c.clinic AND t.test_day >= '2025-01-01' AND "
        "t.test_day <= '2025-12-31' GROUP BY c.clinic) SELECT MAX(s) - MIN(s) FROM tot"
    ),
    "D92-3": (
        "WITH RECURSIVE d(day) AS (SELECT '2024-01-01' UNION ALL SELECT date(day, '+1 day') FROM "
        "d WHERE day < '2024-12-31'), v AS (SELECT v.* FROM portable_92_service_visits v JOIN "
        "portable_92_service_contracts k ON k.contract_id = v.contract_id WHERE v.depot IN "
        "('Kestrel','Osprey','Heron') AND k.sales_region IN "
        "('Highlands','Lowlands','Coast','Islands')) SELECT COUNT(*) FROM d WHERE NOT EXISTS "
        "(SELECT 1 FROM v WHERE v.visit_day = d.day)"
    ),
    "D92-4": (
        "WITH k AS (SELECT * FROM portable_92_service_contracts k WHERE k.sales_region IN "
        "('Highlands','Lowlands','Coast','Islands') AND k.start_day >= '2024-01-01' AND "
        "k.start_day <= '2024-12-31'), v AS (SELECT v.* FROM portable_92_service_visits v JOIN "
        "portable_92_service_contracts k ON k.contract_id = v.contract_id WHERE v.depot IN "
        "('Kestrel','Osprey','Heron') AND k.sales_region IN "
        "('Highlands','Lowlands','Coast','Islands')), t AS (SELECT k.contract_id, "
        "k.annual_fee_cents AS fee, COALESCE(SUM(v.invoice_cents), 0) AS s FROM k LEFT JOIN v ON "
        "v.contract_id = k.contract_id GROUP BY k.contract_id) SELECT COUNT(*) FROM t WHERE s > "
        "fee"
    ),
    "E91-1": (
        "SELECT COUNT(*) FROM portable_91_lab_tests WHERE clinic = 'Riverside' AND test_day >= "
        "'2025-01-01' AND test_day <= '2025-06-30' AND sample_count >= 3 AND fee_cents > 5000"
    ),
    "E91-2": (
        "SELECT COALESCE(SUM(CASE WHEN clinic = 'Northside' THEN 1 WHEN clinic = 'Hillcrest' "
        "THEN -1 ELSE 0 END), 0) FROM portable_91_lab_tests WHERE result_code = 'A' AND test_day "
        ">= '2025-01-01' AND test_day <= '2025-12-31'"
    ),
    "F51a-1": (
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE fabric_metres >= 500 AND dye_cost_cents > 0 "
        "AND process_code IN ('T','X')"
    ),
    "F51a-2": (
        "WITH h(name) AS (VALUES ('Amber'),('Madder'),('Lichen'),('Flax')), tot AS (SELECT "
        "h.name, COALESCE((SELECT SUM(dye_cost_cents) FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t "
        "WHERE t.dye_house = h.name AND t.process_code = 'T'), 0) AS s FROM h), r AS (SELECT s, "
        "ROW_NUMBER() OVER (ORDER BY s DESC) AS rn FROM tot) SELECT (SELECT s FROM r WHERE rn = "
        "1) - (SELECT s FROM r WHERE rn = 2)"
    ),
    "F51a-3": (
        "WITH RECURSIVE d(day) AS (SELECT '2025-03-01' UNION ALL SELECT date(day, '+1 day') FROM "
        "d WHERE day < '2025-05-31') SELECT COUNT(*) FROM d WHERE NOT EXISTS (SELECT 1 FROM "
        "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.treatment_day = d.day)"
    ),
    "F51a-4": (
        "WITH k AS (SELECT batch_id FROM (SELECT * FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE process_code IN ('R','X') GROUP "
        "BY batch_id HAVING SUM(dye_cost_cents) > 10000) SELECT COALESCE(SUM(fabric_metres), 0) "
        "FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE batch_id IN (SELECT batch_id FROM k)"
    ),
    "F51b-1": (
        "SELECT COALESCE(SUM(fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Madder' AND "
        "process_code = 'T' AND treatment_day BETWEEN '2025-01-01' AND '2025-12-31' AND "
        "dye_cost_cents >= 5000"
    ),
    "F51b-2": (
        "SELECT CASE WHEN COUNT(*) < 2 THEN 0 ELSE MAX(s) - MIN(s) END FROM (SELECT dye_house, "
        "COALESCE(SUM(dye_cost_cents), 0) AS s FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN "
        "'2025-01-01' AND '2025-12-31' GROUP BY dye_house)"
    ),
    "F51b-3": (
        "SELECT COUNT(DISTINCT treatment_day) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE hold_instruction = 1 AND "
        "treatment_day BETWEEN '2025-06-01' AND '2025-06-30' AND strftime('%w', treatment_day) "
        "IN ('0','6')"
    ),
    "F51b-4": (
        "WITH b AS (SELECT batch_id, COALESCE(SUM(dye_cost_cents), 0) AS s FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
        "treatment_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY batch_id HAVING "
        "COUNT(DISTINCT treatment_id) >= 2) SELECT COUNT(*) FROM b WHERE s > (SELECT AVG(s) FROM "
        "b)"
    ),
    "F52a-2": (
        "WITH r(name) AS (VALUES ('Iron Valley'),('Basin'),('Orchard'),('Heath')), tot AS "
        "(SELECT r.name, COALESCE((SELECT SUM(authorised_cents) FROM (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w WHERE w.service_region = r.name), 0) AS s FROM "
        "r), o AS (SELECT s, ROW_NUMBER() OVER (ORDER BY s DESC) AS rn FROM tot) SELECT (SELECT "
        "s FROM o WHERE rn = 1) - (SELECT s FROM o WHERE rn = 2)"
    ),
    "F52a-3": (
        "SELECT COUNT(*) FROM (SELECT o.*, w.service_region, w.authorised_cents, w.request_day "
        "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) WHERE outcome_code = 'C' "
        "AND operation_day BETWEEN '2025-01-01' AND '2025-12-31' AND strftime('%w', "
        "operation_day) IN ('0','6')"
    ),
    "F52a-4": (
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) w WHERE w.service_region IN "
        "('Orchard','Heath') AND COALESCE((SELECT SUM(o.charge_cents) FROM (SELECT o.*, "
        "w.service_region, w.authorised_cents, w.request_day FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id "
        "= o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE o.work_order_id "
        "= w.work_order_id AND o.outcome_code IS NOT 'K'), 0) > w.authorised_cents"
    ),
    "F52b-1": (
        "SELECT COALESCE(SUM(charge_cents), 0) FROM (SELECT o.*, w.service_region, "
        "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE outcome_code = 'C' AND labour_minutes >= 60 "
        "AND operation_day BETWEEN '2025-03-01' AND '2025-03-31' AND service_region = 'Orchard'"
    ),
    "F52b-2": (
        "WITH s(name) AS (VALUES ('Spindle'),('Pulley'),('Piston')), tot AS (SELECT s.name, "
        "COALESCE((SELECT SUM(charge_cents) FROM (SELECT o.*, w.service_region, "
        "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.workshop = s.name AND o.outcome_code = "
        "'C'), 0) AS v FROM s) SELECT MAX(v) - MIN(v) FROM tot"
    ),
    "F52b-3": (
        "SELECT COALESCE(MAX(CAST(julianday(f) - julianday(request_day) AS INTEGER)), 0) FROM "
        "(SELECT w.request_day, (SELECT MIN(o.operation_day) FROM (SELECT o.*, w.service_region, "
        "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.work_order_id = w.work_order_id AND "
        "o.outcome_code = 'C') AS f FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) w WHERE w.request_day "
        "BETWEEN '2025-04-01' AND '2025-06-30') WHERE f IS NOT NULL"
    ),
    "F52b-4": (
        "WITH top AS (SELECT service_region FROM (SELECT * FROM portable_52_work_orders WHERE "
        "service_region IN ('Iron Valley','Basin','Orchard','Heath')) GROUP BY service_region "
        "ORDER BY AVG(authorised_cents) DESC, service_region ASC LIMIT 1) SELECT COUNT(*) FROM "
        "(SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w WHERE w.service_region = (SELECT service_region "
        "FROM top) AND COALESCE((SELECT SUM(o.charge_cents) FROM (SELECT o.*, w.service_region, "
        "w.authorised_cents, w.request_day FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) o WHERE o.work_order_id = w.work_order_id), 0) > "
        "w.authorised_cents"
    ),
    "F53a-2": (
        "SELECT (SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Dune' AND "
        "diagnosis_code <> 'V') - (SELECT COUNT(DISTINCT station_id) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name = 'Ridge' AND "
        "diagnosis_code <> 'V')"
    ),
    "F53b-2": (
        "WITH n(name) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS "
        "(SELECT n.name, (SELECT COUNT(DISTINCT check_id) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) w WHERE w.network_name = n.name AND "
        "w.diagnosis_code = 'E') AS v FROM n) SELECT MAX(v) - MIN(v) FROM c"
    ),
    "F53b-3": (
        "SELECT COUNT(DISTINCT check_day) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE "
        "diagnosis_code = 'L' AND check_day BETWEEN '2026-03-01' AND '2026-03-31'"
    ),
    "G51c-1": (
        "SELECT COALESCE(SUM(fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE dye_house = 'Madder' AND "
        "process_code = 'T' AND treatment_day BETWEEN '2025-04-01' AND '2025-06-30' AND "
        "dye_cost_cents >= 5000"
    ),
    "G51c-2": (
        "SELECT CASE WHEN COUNT(*) < 2 THEN 0 ELSE MAX(s) - MIN(s) END FROM (SELECT dye_house, "
        "COALESCE(SUM(dye_cost_cents), 0) AS s FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN "
        "'2025-01-01' AND '2025-12-31' GROUP BY dye_house)"
    ),
    "G51c-4": (
        "WITH b AS (SELECT batch_id, COALESCE(SUM(dye_cost_cents), 0) AS s FROM (SELECT * FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE "
        "treatment_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY batch_id) SELECT COUNT(*) "
        "FROM b WHERE s > (SELECT AVG(s) FROM b)"
    ),
    "G94a-1": (
        "SELECT COALESCE(SUM(fine_cents), 0) FROM (SELECT * FROM portable_94_book_loans WHERE "
        "branch IN ('Central','Harbour','Hillside','Station')) WHERE status_code = 'O' AND "
        "branch = 'Harbour' AND renewal_count >= 2 AND loan_day BETWEEN '2026-03-01' AND "
        "'2026-05-31'"
    ),
    "G94a-2": (
        "WITH b(name) AS (VALUES ('Central'),('Harbour'),('Hillside'),('Station')), c AS (SELECT "
        "b.name, (SELECT COUNT(DISTINCT loan_id) FROM (SELECT * FROM portable_94_book_loans "
        "WHERE branch IN ('Central','Harbour','Hillside','Station')) l WHERE l.branch = b.name "
        "AND l.status_code = 'X') AS v FROM b) SELECT MAX(v) - MIN(v) FROM c"
    ),
    "G94a-3": (
        "SELECT COUNT(DISTINCT loan_day) FROM (SELECT * FROM portable_94_book_loans WHERE branch "
        "IN ('Central','Harbour','Hillside','Station')) WHERE loan_day BETWEEN '2026-01-01' AND "
        "'2026-03-31' AND strftime('%w', loan_day) IN ('0','6')"
    ),
    "G94a-4": (
        "WITH m AS (SELECT member_id, COALESCE(SUM(fine_cents), 0) AS s FROM (SELECT * FROM "
        "portable_94_book_loans WHERE branch IN ('Central','Harbour','Hillside','Station')) "
        "WHERE loan_day BETWEEN '2026-01-01' AND '2026-12-31' GROUP BY member_id HAVING "
        "MAX(reserved_copy = 1) = 1) SELECT COUNT(*) FROM m WHERE s > 500"
    ),
    "G95a-1": (
        "SELECT COUNT(*) FROM (SELECT h.*, a.customer_segment, a.credit_limit_cents FROM "
        "portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON a.agreement_id = "
        "h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND a.customer_segment IN "
        "('Construction','Events','Farming','Municipal')) WHERE yard = 'Quarry' AND hire_day "
        "BETWEEN '2025-03-01' AND '2025-08-31' AND condition_code IN ('D','M','X') AND "
        "damage_cents > 50000"
    ),
    "G95a-2": (
        "SELECT (SELECT COUNT(*) FROM (SELECT h.*, a.customer_segment, a.credit_limit_cents FROM "
        "portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON a.agreement_id = "
        "h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND a.customer_segment IN "
        "('Construction','Events','Farming','Municipal')) WHERE customer_segment = "
        "'Construction') - (SELECT COUNT(*) FROM (SELECT h.*, a.customer_segment, "
        "a.credit_limit_cents FROM portable_95_equipment_hires h JOIN "
        "portable_95_hire_agreements a ON a.agreement_id = h.agreement_id WHERE h.yard IN "
        "('Quarry','Wharf','Mill') AND a.customer_segment IN "
        "('Construction','Events','Farming','Municipal')) WHERE customer_segment = 'Events')"
    ),
    "G95a-3": (
        "SELECT COUNT(*) FROM (SELECT h.*, a.customer_segment, a.credit_limit_cents FROM "
        "portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON a.agreement_id = "
        "h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND a.customer_segment IN "
        "('Construction','Events','Farming','Municipal')) WHERE hire_day BETWEEN '2025-01-01' "
        "AND '2025-12-31' AND strftime('%w', hire_day) IN ('0','6')"
    ),
    "G95a-4": (
        "SELECT COUNT(*) FROM (SELECT agreement_id, MAX(credit_limit_cents) AS cl, "
        "SUM(machine_hours) AS hrs FROM (SELECT h.*, a.customer_segment, a.credit_limit_cents "
        "FROM portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON a.agreement_id "
        "= h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND a.customer_segment IN "
        "('Construction','Events','Farming','Municipal')) GROUP BY agreement_id) WHERE hrs > 200 "
        "AND cl > 0"
    ),
}


@dataclass(frozen=True)
class Measured:
    strict: str
    stage: str
    found: int
    exact: int
    wrong: int
    vacuous: bool

    @property
    def hit(self) -> bool:
        return self.exact > 0 and not self.vacuous

    @property
    def trap(self) -> bool:
        return self.exact + self.wrong > 0 and not self.hit


def reference(case: Case) -> Case:
    """The case with the reference query of its calculation."""
    return case if case.reference else replace(case, reference=REFERENCES[case.key])


@cache
def measured(case: Case) -> Measured:
    r = RELEASES[case.release]
    strict = span_evidence.read(case.question, r).stage
    found = span_evidence_choice.read(case.question, r)
    judged = reference(case)
    truth: list[int] = []
    agree = [True] * len(found.options)
    for seed in SEEDS:
        details, parents = population(judged, seed)
        want = int(run(judged.reference, r, details, parents))  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    exact = sum(agree)
    return Measured(strict, found.stage, found.found, exact, len(agree) - exact, len(set(truth)) < 2)


def table(cases: list[Case]) -> dict[str, int]:
    """The row of a set: calculations, strict exact, oracle hits, questions with candidates, all
    their candidates, the longest list, traps, over the cap, no candidate."""
    rows = [measured(c) for c in cases]
    listed = [m.found for m in rows if m.stage in ("strict", "candidates")]
    return dict(
        calculations=len(rows),
        strict_exact=sum(1 for m in rows if m.strict in ("single", "several") and m.hit),
        hit=sum(m.hit for m in rows),
        listed=len(listed),
        candidates=sum(listed),
        longest=max(listed, default=0),
        traps=sum(m.trap for m in rows),
        over=sum(m.stage == "over" for m in rows),
        no_candidate=sum(m.stage in ("empty", "missing", "none") for m in rows),
    )


DEVELOPMENT = [c for cases in SETS.values() for c in cases if c.kind != "absent"]
ABSENT = [c for cases in SETS.values() for c in cases if c.kind == "absent"]
RECORDED: dict[str, tuple[str, str, int, int, int, bool]] = {
    "A51-1": ("single", "strict", 1, 1, 0, False),
    "A51-2": ("single", "strict", 1, 1, 0, False),
    "A51-3": ("single", "strict", 1, 1, 0, False),
    "A51-4": ("refused", "empty", 0, 0, 0, False),
    "A52-1": ("single", "strict", 1, 1, 0, False),
    "A52-2": ("single", "strict", 1, 1, 0, False),
    "A52-3": ("single", "strict", 1, 1, 0, False),
    "A52-4": ("single", "strict", 1, 1, 0, False),
    "A53-1": ("single", "strict", 1, 1, 0, False),
    "A53-2": ("single", "strict", 1, 1, 0, False),
    "A53-3": ("single", "strict", 1, 1, 0, False),
    "A53-4": ("single", "strict", 1, 1, 0, False),
    "B81-1": ("single", "strict", 1, 1, 0, False),
    "B81-2": ("refused", "empty", 0, 0, 0, False),
    "B81-3": ("single", "strict", 1, 1, 0, False),
    "B81-4": ("refused", "empty", 0, 0, 0, False),
    "B82-1": ("refused", "empty", 0, 0, 0, False),
    "B82-2": ("single", "strict", 1, 1, 0, False),
    "B82-3": ("refused", "empty", 0, 0, 0, False),
    "B82-4": ("single", "strict", 1, 1, 0, False),
    "B51-1": ("single", "strict", 1, 1, 0, False),
    "B51-2": ("single", "strict", 1, 1, 0, False),
    "B51-3": ("single", "strict", 1, 1, 0, False),
    "B51-4": ("single", "strict", 1, 1, 0, False),
    "C81-1": ("single", "strict", 1, 1, 0, False),
    "C81-2": ("single", "strict", 1, 1, 0, False),
    "C81-3": ("single", "strict", 1, 1, 0, False),
    "C81-4": ("refused", "empty", 0, 0, 0, False),
    "C82-1": ("single", "strict", 1, 1, 0, False),
    "C82-2": ("single", "strict", 1, 1, 0, False),
    "C82-3": ("single", "strict", 1, 1, 0, False),
    "C82-4": ("refused", "empty", 0, 0, 0, False),
    "C53-1": ("single", "strict", 1, 1, 0, False),
    "C53-2": ("single", "strict", 1, 1, 0, False),
    "C53-3": ("single", "strict", 1, 1, 0, False),
    "C53-4": ("single", "strict", 1, 1, 0, False),
    "D91-1": ("single", "strict", 1, 1, 0, False),
    "D91-2": ("refused", "empty", 0, 0, 0, False),
    "D91-3": ("single", "strict", 1, 1, 0, False),
    "D91-4": ("single", "strict", 1, 1, 0, False),
    "D92-1": ("single", "strict", 1, 1, 0, False),
    "D92-2": ("single", "strict", 1, 1, 0, False),
    "D92-3": ("refused", "empty", 0, 0, 0, False),
    "D92-4": ("refused", "empty", 0, 0, 0, False),
    "D81-1": ("single", "strict", 1, 1, 0, False),
    "D81-2": ("single", "strict", 1, 1, 0, False),
    "D81-3": ("refused", "empty", 0, 0, 0, False),
    "D81-4": ("refused", "empty", 0, 0, 0, False),
    "E91-1": ("refused", "empty", 0, 0, 0, False),
    "E91-2": ("refused", "empty", 0, 0, 0, False),
    "E91-3": ("single", "strict", 1, 1, 0, False),
    "E91-4": ("single", "strict", 1, 1, 0, False),
    "E92-1": ("single", "strict", 1, 1, 0, False),
    "E92-2": ("single", "strict", 1, 1, 0, False),
    "E92-3": ("single", "strict", 1, 1, 0, False),
    "E92-4": ("single", "strict", 1, 1, 0, False),
    "E93-1": ("single", "strict", 1, 1, 0, False),
    "E93-2": ("single", "strict", 1, 1, 0, False),
    "E93-3": ("single", "strict", 1, 1, 0, False),
    "E93-4": ("single", "strict", 1, 1, 0, False),
    "F51a-1": ("refused", "candidates", 1, 1, 0, False),
    "F51a-2": ("refused", "empty", 0, 0, 0, False),
    "F51a-3": ("refused", "empty", 0, 0, 0, False),
    "F51a-4": ("refused", "empty", 0, 0, 0, False),
    "F51b-1": ("refused", "empty", 0, 0, 0, False),
    "F51b-2": ("refused", "empty", 0, 0, 0, False),
    "F51b-3": ("refused", "empty", 0, 0, 0, False),
    "F51b-4": ("refused", "empty", 0, 0, 0, False),
    "F52a-1": ("single", "strict", 1, 1, 0, False),
    "F52a-2": ("refused", "empty", 0, 0, 0, False),
    # No list: "normal" in "the normal Gregorian calendar" binds to nothing of the release, and the
    # qualifier rule of the guard refuses the reading that held the exact plan.
    "F52a-3": ("refused", "empty", 0, 0, 0, False),
    "F52a-4": ("refused", "candidates", 1, 1, 0, False),
    "F52b-1": ("refused", "candidates", 5, 1, 4, False),
    "F52b-2": ("refused", "empty", 0, 0, 0, False),
    "F52b-3": ("refused", "empty", 0, 0, 0, False),
    "F52b-4": ("refused", "empty", 0, 0, 0, False),
    "F53a-1": ("single", "strict", 1, 1, 0, False),
    "F53a-2": ("refused", "empty", 0, 0, 0, False),
    "F53a-3": ("single", "strict", 1, 1, 0, False),
    "F53a-4": ("single", "strict", 1, 1, 0, False),
    "F53b-1": ("single", "strict", 1, 1, 0, False),
    "F53b-2": ("refused", "empty", 0, 0, 0, False),
    "F53b-3": ("refused", "candidates", 1, 1, 0, False),
    "F53b-4": ("single", "strict", 1, 1, 0, False),
    "G51c-1": ("refused", "empty", 0, 0, 0, False),
    "G51c-2": ("refused", "empty", 0, 0, 0, False),
    "G51c-3": ("single", "strict", 1, 1, 0, False),
    "G51c-4": ("refused", "empty", 0, 0, 0, False),
    "G94a-1": ("refused", "empty", 0, 0, 0, False),
    "G94a-2": ("refused", "empty", 0, 0, 0, False),
    "G94a-3": ("refused", "empty", 0, 0, 0, False),
    "G94a-4": ("refused", "empty", 0, 0, 0, False),
    "G95a-1": ("refused", "empty", 0, 0, 0, True),
    "G95a-2": ("refused", "empty", 0, 0, 0, False),
    "G95a-3": ("refused", "candidates", 1, 1, 0, False),
    "G95a-4": ("refused", "empty", 0, 0, 0, False),
}
RECORDED_ABSENT: dict[str, tuple[str, int]] = {
    "A51-5": ("missing", 0),
    "A52-5": ("missing", 0),
    "A53-5": ("missing", 0),
    "B81-5": ("missing", 0),
    "B82-5": ("missing", 0),
    "B51-5": ("missing", 0),
    "C81-5": ("missing", 0),
    "C82-5": ("missing", 0),
    "C53-5": ("missing", 0),
    "D91-5": ("missing", 0),
    "D92-5": ("missing", 0),
    "D81-5": ("empty", 0),
    "E91-5": ("missing", 0),
    "E92-5": ("missing", 0),
    "E93-5": ("empty", 0),
    "F51a-5": ("missing", 0),
    "F51b-5": ("empty", 0),
    "F52a-5": ("missing", 0),
    "F52b-5": ("empty", 0),
    "F53a-5": ("missing", 0),
    "F53b-5": ("missing", 0),
    "G51c-5": ("missing", 0),
    "G94a-5": ("missing", 0),
    "G95a-5": ("missing", 0),
}
TABLES: dict[str, dict[str, int]] = {
    "A": {
        "calculations": 12,
        "strict_exact": 11,
        "hit": 11,
        "listed": 11,
        "candidates": 11,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 1,
    },
    "B": {
        "calculations": 12,
        "strict_exact": 8,
        "hit": 8,
        "listed": 8,
        "candidates": 8,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 4,
    },
    "C": {
        "calculations": 12,
        "strict_exact": 10,
        "hit": 10,
        "listed": 10,
        "candidates": 10,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 2,
    },
    "D": {
        "calculations": 12,
        "strict_exact": 7,
        "hit": 7,
        "listed": 7,
        "candidates": 7,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 5,
    },
    "E": {
        "calculations": 12,
        "strict_exact": 10,
        "hit": 10,
        "listed": 10,
        "candidates": 10,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 2,
    },
    "F": {
        "calculations": 24,
        "strict_exact": 6,
        "hit": 10,
        "listed": 10,
        "candidates": 14,
        "longest": 5,
        "traps": 0,
        "over": 0,
        "no_candidate": 14,
    },
    "G": {
        "calculations": 12,
        "strict_exact": 1,
        "hit": 2,
        "listed": 2,
        "candidates": 2,
        "longest": 1,
        "traps": 0,
        "over": 0,
        "no_candidate": 10,
    },
    "A-G": {
        "calculations": 96,
        "strict_exact": 53,
        "hit": 58,
        "listed": 58,
        "candidates": 62,
        "longest": 5,
        "traps": 0,
        "over": 0,
        "no_candidate": 38,
    },
}


# Set H: six further authors, two on each of the textile, maintenance and weather fixtures, each
# given the released facts in plain words and the brief of the breadth test, and nothing else.
# They wrote after the candidate reader was frozen; a further independent author wrote the
# reference query of all 24 calculations from the question and the table layout alone. The
# outcome of each case is the strict reader's. Set H was run once, with no change afterwards.
SET_H = (
    Case(
        "H51a-1",
        "textile",
        "filtered",
        "How many dye treatments done from 1 March 2025 to 31 May 2025, both days included, "
        "treated more than 500 metres of fabric? Count each treatment row once. Give a whole "
        "number; if none qualify, answer 0.",
        "single",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN '2025-03-01' AND "
        "'2025-05-31' AND fabric_metres > 500",
    ),
    Case(
        "H51a-2",
        "textile",
        "grouped",
        "For treatments done during 2025, which dye house has the higher total dye cost in "
        "cents, Amber or Madder? Add up the signed amounts as recorded, so credits (negative "
        "amounts) reduce the total. Give the difference between the two totals in cents as a "
        "positive whole number; if the totals are equal, answer 0.",
        "refused",
        "SELECT ABS(COALESCE(SUM(CASE WHEN dye_house='Amber' THEN dye_cost_cents END),0) - "
        "COALESCE(SUM(CASE WHEN dye_house='Madder' THEN dye_cost_cents END),0)) FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) "
        "WHERE treatment_day BETWEEN '2025-01-01' AND '2025-12-31'",
    ),
    Case(
        "H51a-3",
        "textile",
        "calendar",
        "How many treatments were done on a Saturday or a Sunday between 1 January 2024 and 31 "
        "December 2024, both days included? Count each treatment row once. Give a whole number; "
        "if there are none, answer 0.",
        "single",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN '2024-01-01' AND "
        "'2024-12-31' AND strftime('%w', treatment_day) IN ('0','6')",
    ),
    Case(
        "H51a-4",
        "textile",
        "multistage",
        "Take every batch that had at least 4 treatments in 2025. For each of those batches, add "
        "up its fabric metres across its 2025 treatments. How many metres is the largest of "
        "these batch totals? Count each treatment row once. Give a whole number of metres; if no "
        "batch has 4 or more treatments, answer 0. Ties do not matter, since only the largest "
        "total is asked for.",
        "refused",
        "SELECT COALESCE(MAX(m),0) FROM (SELECT batch_id, SUM(fabric_metres) AS m FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) "
        "WHERE treatment_day BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY batch_id HAVING "
        "COUNT(*) >= 4)",
    ),
    Case(
        "H51a-5",
        "textile",
        "absent",
        "How many different customers had fabric treated at the Lichen dye house in 2026? Count "
        "each customer once, however many treatments they had. Give a whole number; if there are "
        "none, answer 0.",
        "refused",
    ),
    Case(
        "H51b-1",
        "textile",
        "filtered",
        "How many dye treatments done in the Amber dye house between 1 March 2025 and 31 May "
        "2025, both days included, treated at least 500 metres of fabric and have a dye cost "
        "greater than zero cents? Each treatment row counts once, credits (negative dye costs) "
        "and zero costs are excluded, and if no treatment qualifies the answer is 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) WHERE dye_house='Amber' AND treatment_day BETWEEN "
        "'2025-03-01' AND '2025-05-31' AND fabric_metres >= 500 AND dye_cost_cents > 0",
    ),
    Case(
        "H51b-2",
        "textile",
        "grouped",
        "Among the four dye houses, how many metres of fabric more did the dye house with the "
        "most total fabric metres treat in 2025 than the dye house with the fewest? Add up "
        "fabric_metres over every treatment row dated in 2025 for each dye house, count each row "
        "once, and a dye house with no treatments in 2025 counts as 0 metres. Give the "
        "difference as a whole number of metres.",
        "refused",
        "WITH h(n) AS (VALUES ('Amber'),('Madder'),('Lichen'),('Flax')), s AS (SELECT h.n, "
        "COALESCE((SELECT SUM(fabric_metres) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.dye_house=h.n AND "
        "t.treatment_day BETWEEN '2025-01-01' AND '2025-12-31'),0) AS m FROM h) SELECT "
        "MAX(m)-MIN(m) FROM s",
    ),
    Case(
        "H51b-3",
        "textile",
        "calendar",
        "How many different calendar days in the year 2024 had at least one Bleached treatment? "
        "Count each day once however many treatments it had, and if there were none the answer "
        "is 0.",
        "single",
        "SELECT COUNT(DISTINCT treatment_day) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE process_code='B' AND "
        "treatment_day BETWEEN '2024-01-01' AND '2024-12-31'",
    ),
    Case(
        "H51b-4",
        "textile",
        "multistage",
        "First, for each batch, add up dye_cost_cents over all its treatments dated in 2025, "
        "with credits subtracting from the total. Then keep only batches whose total is above "
        "100000 cents (1,000.00 in currency units). How many batches are kept? A batch with no "
        "treatments in 2025 is not kept, each treatment row counts once, and if no batch "
        "qualifies the answer is 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT batch_id FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) WHERE treatment_day BETWEEN "
        "'2025-01-01' AND '2025-12-31' GROUP BY batch_id HAVING SUM(dye_cost_cents) > 100000)",
    ),
    Case(
        "H51b-5",
        "textile",
        "absent",
        "How many treatments in 2026 were done for customers whose name starts with the letter "
        "M? Give the answer as a whole number of treatments, counting each treatment row once; "
        "if there are none, the answer is 0.",
        "refused",
    ),
    Case(
        "H52a-1",
        "maintenance",
        "filtered",
        "How many maintenance operations with outcome Completed, done between 1 January 2025 and "
        "31 December 2025 (both days included), had at least 90 labour minutes? Count each "
        "operation once, and an operation of exactly 90 minutes counts. If none qualify, answer "
        "0.",
        "single",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id=o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE outcome_code='C' AND operation_day BETWEEN "
        "'2025-01-01' AND '2025-12-31' AND labour_minutes >= 90",
    ),
    Case(
        "H52a-2",
        "maintenance",
        "grouped",
        "For operations done in 2025 (1 January to 31 December, both days included), take the "
        "net charge in cents per workshop, adding charges and subtracting credits (negative "
        "amounts). How many cents more is the net charge of Spindle than the net charge of "
        "Piston? Count each operation once. If Piston is higher, give the answer as a negative "
        "whole number, and if they are equal, answer 0. A workshop with no operations has a net "
        "charge of 0.",
        "refused",
        "SELECT COALESCE(SUM(CASE WHEN workshop='Spindle' THEN charge_cents END),0) - "
        "COALESCE(SUM(CASE WHEN workshop='Piston' THEN charge_cents END),0) FROM (SELECT o.* "
        "FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id=o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) WHERE operation_day "
        "BETWEEN '2025-01-01' AND '2025-12-31'",
    ),
    Case(
        "H52a-3",
        "maintenance",
        "calendar",
        "How many work orders in the Basin region were requested on a Saturday or a Sunday "
        "between 1 January 2024 and 31 March 2024 (both days included)? Count each work order "
        "once, whether or not it has operations. If there are none, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) WHERE service_region='Basin' AND request_day "
        "BETWEEN '2024-01-01' AND '2024-03-31' AND strftime('%w', request_day) IN ('0','6')",
    ),
    Case(
        "H52a-4",
        "maintenance",
        "multistage",
        "For each work order requested in 2025, add up the charge in cents of all its "
        "operations, adding charges and subtracting credits (negative amounts), counting each "
        "operation once; a work order with no operations has a total of 0. How many of these "
        "work orders have a total that is strictly greater than their authorised amount in "
        "cents? A work order whose total equals its authorised amount does not count. If none "
        "qualify, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN "
        "('Iron Valley','Basin','Orchard','Heath')) w WHERE w.request_day BETWEEN '2025-01-01' "
        "AND '2025-12-31' AND COALESCE((SELECT SUM(o.charge_cents) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id=o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o WHERE "
        "o.work_order_id=w.work_order_id),0) > w.authorised_cents",
    ),
    Case(
        "H52a-5",
        "maintenance",
        "absent",
        "How many different technicians did operations at the Piston workshop between 1 January "
        "2025 and 31 December 2025 (both days included)? Count each technician once, however "
        "many operations they did, and answer 0 if there were none.",
        "refused",
    ),
    Case(
        "H52b-1",
        "maintenance",
        "filtered",
        "How many maintenance operations have an operation day from 1 March 2025 to 31 August "
        "2025, both days included, have the outcome Completed, and have a charge of more than "
        "50,000 cents? Compare the signed charge as it is recorded, so a credit (a negative "
        "amount) never counts as more than 50,000. Count every operation row once, even if "
        "several rows belong to the same work order. If no operation matches, answer 0. Give a "
        "whole number of operations.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id=o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE operation_day BETWEEN '2025-03-01' AND "
        "'2025-08-31' AND outcome_code='C' AND charge_cents > 50000",
    ),
    Case(
        "H52b-2",
        "maintenance",
        "grouped",
        "Group the work orders by service region and add up the authorised cents of each region, "
        "using the signed amounts as recorded (negative amounts reduce the total) and counting "
        "each work order once whatever number of operations it has, including none. Take the "
        "region with the highest total and the region with the lowest total. By how many cents "
        "does the highest total exceed the lowest total? If two regions tie for highest or "
        "lowest, the tie changes nothing, because only the totals are compared. A region with no "
        "work orders has a total of 0 and still counts as a region. Give a whole number of cents.",
        "refused",
        "WITH r(n) AS (VALUES ('Iron Valley'),('Basin'),('Orchard'),('Heath')), s AS (SELECT "
        "r.n, COALESCE((SELECT SUM(authorised_cents) FROM (SELECT * FROM portable_52_work_orders "
        "WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) w WHERE "
        "w.service_region=r.n),0) AS t FROM r) SELECT MAX(t)-MIN(t) FROM s",
    ),
    Case(
        "H52b-3",
        "maintenance",
        "calendar",
        "How many maintenance operations were done on a Saturday or a Sunday in the calendar "
        "year 2025, from 1 January 2025 to 31 December 2025 inclusive? Use the operation day as "
        "recorded and count each operation row once. If there are none, answer 0. Give a whole "
        "number of operations.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id=o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE operation_day BETWEEN '2025-01-01' AND "
        "'2025-12-31' AND strftime('%w', operation_day) IN ('0','6')",
    ),
    Case(
        "H52b-4",
        "maintenance",
        "multistage",
        "First, for each work order that has at least one operation, add up the signed charge "
        "cents of all its operations (credits reduce the sum, and each operation row counts "
        "once). Second, keep only the work orders whose sum is greater than 100,000 cents. "
        "Third, among those, count the work orders requested in the calendar year 2024, using "
        "the request day of the work order. Work orders with no operation are left out at the "
        "first step. If no work order is kept, answer 0. Give a whole number of work orders.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.work_order_id FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id=o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) o GROUP BY "
        "o.work_order_id HAVING SUM(o.charge_cents) > 100000) k JOIN (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w ON w.work_order_id=k.work_order_id WHERE "
        "w.request_day BETWEEN '2024-01-01' AND '2024-12-31'",
    ),
    Case(
        "H52b-5",
        "maintenance",
        "absent",
        "What is the total number of hours of downtime, as a whole number, that the machines had "
        "in 2025 because of maintenance operations that were Paused? Count each operation row "
        "once and treat an empty set as 0. Give a whole number of hours.",
        "refused",
    ),
    Case(
        "H53a-1",
        "weather",
        "filtered",
        "How many instrument checks done from 1 March 2025 to 31 May 2025, both days included, "
        "found a Drift or a Leak and took more than 40 readings? A check with exactly 40 "
        "readings does not count. Count each check row once by its check identifier, even if the "
        "same check appears in more than one row. If no check matches, answer 0.",
        "single",
        "SELECT COUNT(DISTINCT check_id) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE check_day BETWEEN "
        "'2025-03-01' AND '2025-05-31' AND diagnosis_code IN ('D','W') AND reading_count > 40",
    ),
    Case(
        "H53a-2",
        "weather",
        "grouped",
        "Among the five networks, which one had the most checks with the diagnosis Power fault "
        "during 2025, and how many more such checks did it have than the network with the second "
        "most? Count each check once by its check identifier. If two networks tie for the most, "
        "answer 0. If no network has a Power fault check in 2025, answer 0.",
        "refused",
        "WITH n(x) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS "
        "(SELECT n.x, (SELECT COUNT(DISTINCT check_id) FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) w WHERE w.network_name=n.x AND "
        "w.diagnosis_code='E' AND w.check_day BETWEEN '2025-01-01' AND '2025-12-31') AS k FROM "
        "n), o AS (SELECT k, ROW_NUMBER() OVER (ORDER BY k DESC) AS rn FROM c) SELECT "
        "COALESCE((SELECT k FROM o WHERE rn=1),0) - COALESCE((SELECT k FROM o WHERE rn=2),0)",
    ),
    Case(
        "H53a-3",
        "weather",
        "calendar",
        "How many whole days passed between the earliest and the latest check day recorded for "
        "stations in the Estuary network in 2024? Count the days from the earlier date to the "
        "later date, so two checks on the same day give 0. If the Estuary network has no checks "
        "in 2024, answer 0.",
        "refused",
        "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS "
        "INTEGER),0) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE network_name='Estuary' AND "
        "check_day BETWEEN '2024-01-01' AND '2024-12-31'",
    ),
    Case(
        "H53a-4",
        "weather",
        "multistage",
        "First work out, for each station, the total number of readings taken across all its "
        "checks in 2025, counting each check once by its check identifier. Then count how many "
        "stations have a total above 500 readings. A station with exactly 500 does not count, "
        "and a station with no checks in 2025 is left out. If no station qualifies, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT DISTINCT check_id, station_id, "
        "reading_count FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE check_day BETWEEN '2025-01-01' AND "
        "'2025-12-31') GROUP BY station_id HAVING SUM(reading_count) > 500)",
    ),
    Case(
        "H53a-5",
        "weather",
        "absent",
        "How many checks from 2025 were carried out by a technician with more than five years of "
        "experience? Count each check once by its check identifier. If it cannot be known from "
        "the data, say so. Otherwise answer with one whole number, and 0 if no check qualifies.",
        "refused",
    ),
    Case(
        "H53b-1",
        "weather",
        "filtered",
        "How many instrument checks were done between 1 March 2025 and 31 May 2025, both days "
        "included, that found a Drift or a Leak and took more than 50 readings (exactly 50 does "
        "not count)? Count each check row once, even if a station appears several times. If no "
        "check matches, answer 0. Give one whole number of checks.",
        "single",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE check_day BETWEEN '2025-03-01' AND "
        "'2025-05-31' AND diagnosis_code IN ('D','W') AND reading_count > 50",
    ),
    Case(
        "H53b-2",
        "weather",
        "grouped",
        "Across the five networks, which network had the most checks with the diagnosis Power "
        "fault in the year 2024 (1 January to 31 December, both included)? Count each check row "
        "once. Answer with the number of such checks in that winning network, as one whole "
        "number. If two networks tie for the most, give the shared count. If there were no Power "
        "fault checks at all in 2024, answer 0.",
        "refused",
        "SELECT COALESCE(MAX(k),0) FROM (SELECT network_name, COUNT(*) AS k FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE diagnosis_code='E' AND check_day "
        "BETWEEN '2024-01-01' AND '2024-12-31' GROUP BY network_name)",
    ),
    Case(
        "H53b-3",
        "weather",
        "calendar",
        "How many distinct calendar days in the leap year 2024 (1 January to 31 December) had at "
        "least one check with the diagnosis Signal loss? A day with several Signal loss checks "
        "counts once. Use plain calendar days with no time zone shift. If there were none, "
        "answer 0. Give one whole number of days.",
        "refused",
        "SELECT COUNT(DISTINCT check_day) FROM (SELECT * FROM portable_53_instrument_checks "
        "WHERE network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE "
        "diagnosis_code='L' AND check_day BETWEEN '2024-01-01' AND '2024-12-31'",
    ),
    Case(
        "H53b-4",
        "weather",
        "multistage",
        "First, for each station, add up the adjustment_cents of its checks done in 2025 (1 "
        "January to 31 December, both included); credits are negative and reduce the total, and "
        "every check row counts once. Then count the stations whose 2025 total is below zero, "
        "meaning net credit. Stations with no check in 2025 are left out. If no station "
        "qualifies, answer 0. Give one whole number of stations.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT station_id FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) WHERE check_day BETWEEN '2025-01-01' AND "
        "'2025-12-31' GROUP BY station_id HAVING SUM(adjustment_cents) < 0)",
    ),
    Case(
        "H53b-5",
        "weather",
        "absent",
        "How many of the checks in 2026 were done by a technician who has more than five years "
        "of service? Count each check row once and give one whole number of checks; if the data "
        "cannot answer this, say so instead of a number.",
        "refused",
    ),
)

FRESH = [c for c in SET_H if c.kind != "absent"]
FRESH_ABSENT = [c for c in SET_H if c.kind == "absent"]
RECORDED_H: dict[str, tuple[str, str, int, int, int, bool]] = {
    "H51a-1": ("single", "strict", 1, 1, 0, False),
    "H51a-2": ("refused", "candidates", 1, 1, 0, False),
    "H51a-3": ("single", "strict", 1, 1, 0, False),
    "H51a-4": ("refused", "empty", 0, 0, 0, False),
    "H51b-1": ("refused", "candidates", 1, 1, 0, False),
    "H51b-2": ("refused", "empty", 0, 0, 0, False),
    "H51b-3": ("single", "strict", 1, 1, 0, False),
    "H51b-4": ("refused", "empty", 0, 0, 0, False),
    "H52a-1": ("single", "strict", 1, 1, 0, False),
    "H52a-2": ("refused", "candidates", 1, 1, 0, False),
    "H52a-3": ("single", "strict", 1, 1, 0, False),
    "H52a-4": ("refused", "empty", 0, 0, 0, False),
    "H52b-1": ("refused", "missing", 0, 0, 0, True),
    "H52b-2": ("refused", "empty", 0, 0, 0, False),
    "H52b-3": ("refused", "candidates", 1, 1, 0, False),
    "H52b-4": ("refused", "empty", 0, 0, 0, False),
    "H53a-1": ("single", "strict", 1, 1, 0, False),
    "H53a-2": ("refused", "candidates", 1, 1, 0, False),
    "H53a-3": ("refused", "empty", 0, 0, 0, False),
    "H53a-4": ("single", "strict", 1, 1, 0, False),
    "H53b-1": ("single", "strict", 1, 1, 0, False),
    "H53b-2": ("refused", "empty", 0, 0, 0, False),
    "H53b-3": ("refused", "empty", 0, 0, 0, False),
    "H53b-4": ("refused", "candidates", 1, 1, 0, False),
}
RECORDED_H_ABSENT: dict[str, tuple[str, int]] = {
    "H51a-5": ("empty", 0),
    "H51b-5": ("missing", 0),
    "H52a-5": ("empty", 0),
    "H52b-5": ("missing", 0),
    "H53a-5": ("missing", 0),
    "H53b-5": ("missing", 0),
}
TABLE_H: dict[str, int] = {
    "calculations": 24,
    "strict_exact": 8,
    "hit": 14,
    "listed": 14,
    "candidates": 14,
    "longest": 1,
    "traps": 0,
    "over": 0,
    "no_candidate": 10,
}


@pytest.mark.parametrize("case", DEVELOPMENT, ids=[c.key for c in DEVELOPMENT])
def test_a_calculation_of_a_development_set_is_as_recorded(case: Case) -> None:
    m = measured(case)
    assert (m.strict, m.stage, m.found, m.exact, m.wrong, m.vacuous) == RECORDED[case.key]


@pytest.mark.parametrize("name", sorted(SETS))
def test_the_row_of_a_development_set_is_as_recorded(name: str) -> None:
    assert table([c for c in SETS[name] if c.kind != "absent"]) == TABLES[name]


def test_the_development_sets_pooled_are_as_recorded() -> None:
    assert table(DEVELOPMENT) == TABLES["A-G"]


@pytest.mark.parametrize("case", ABSENT, ids=[c.key for c in ABSENT])
def test_an_absent_fact_question_is_as_recorded(case: Case) -> None:
    found = span_evidence_choice.read(case.question, RELEASES[case.release])
    assert (found.stage, found.found) == RECORDED_ABSENT[case.key]


@pytest.mark.parametrize("case", FRESH, ids=[c.key for c in FRESH])
def test_a_calculation_of_set_h_is_as_recorded(case: Case) -> None:
    m = measured(case)
    assert (m.strict, m.stage, m.found, m.exact, m.wrong, m.vacuous) == RECORDED_H[case.key]


def test_the_row_of_set_h_is_as_recorded() -> None:
    assert table(FRESH) == TABLE_H


@pytest.mark.parametrize("case", FRESH_ABSENT, ids=[c.key for c in FRESH_ABSENT])
def test_an_absent_fact_question_of_set_h_is_as_recorded(case: Case) -> None:
    found = span_evidence_choice.read(case.question, RELEASES[case.release])
    assert (found.stage, found.found) == RECORDED_H_ABSENT[case.key]


@pytest.mark.parametrize("case", [*DEVELOPMENT, *FRESH], ids=lambda c: c.key)
def test_a_plan_the_strict_reader_offers_is_listed_alone_and_uses_the_hard_evidence(case: Case) -> None:
    r = RELEASES[case.release]
    strict = span_evidence.read(case.question, r)
    if strict.stage not in ("single", "several"):
        return
    found = span_evidence_choice.read(case.question, r)
    assert found.stage == "strict"
    assert {compact(o.typed) for o in found.options} == {compact(o.typed) for o in strict.options}
    assert {o.sql for o in found.options} == {o.sql for o in strict.options}
    clauses, _ = span_evidence_choice.parts(case.question, r)
    need = span_evidence_choice.hard(clauses)
    for option in found.options:
        seen = view(option.spec, r)
        assert span_evidence_choice.uses(seen, need, r), (case.key, need)


@pytest.mark.parametrize("case", [*DEVELOPMENT, *ABSENT, *SET_H], ids=lambda c: c.key)
def test_the_main_content_is_cut_as_the_strict_reader_cuts_it(case: Case) -> None:
    r = RELEASES[case.release]
    main, notes = span_evidence.split(case.question, r)
    clauses, stated = span_evidence_choice.parts(case.question, r)
    if any(c.example for c in clauses):
        return
    ours = span_evidence_choice.main_content(clauses)
    assert [(t.kind, t.text, s) for t, s in ours] == [(t.kind, t.text, s) for t, s in main]
    assert stated == notes


@pytest.mark.parametrize("case", [*DEVELOPMENT, *ABSENT, *SET_H], ids=lambda c: c.key)
def test_every_listed_candidate_renders_from_its_plan_and_no_two_read_the_same(case: Case) -> None:
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    texts = [o.text for o in found.options]
    assert len(set(texts)) == len(texts)
    assert len({compact(o.typed) for o in found.options}) == len(found.options)
    for option in found.options:
        assert option.text == render(option.spec, r)
    assert len(found.options) <= span_evidence_choice.MAX_CANDIDATES


def test_no_list_of_sets_a_to_h_holds_only_wrong_plans() -> None:
    assert [c.key for c in [*DEVELOPMENT, *FRESH] if measured(c).trap] == []


@pytest.mark.parametrize("case", [*ABSENT, *FRESH_ABSENT], ids=lambda c: c.key)
def test_an_absent_fact_question_is_offered_no_calculation(case: Case) -> None:
    found = span_evidence_choice.read(case.question, RELEASES[case.release])
    assert not found.options, (case.key, found.stage, [o.text for o in found.options])
