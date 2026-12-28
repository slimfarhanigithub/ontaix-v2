"""Set J: thirty questions written for this measure, run once through the candidate reader.

Six new authors, two on each of the textile, maintenance and weather fixtures, were given the
released facts of one fixture in plain words and the brief of the breadth test: a filtered
calculation with a boundary, a grouped comparison, a calendar calculation, a multistage question
and one request that needs a fact the data does not hold; natural multi-sentence business English,
precise units, signed amounts, repeated rows, ties and the empty set. No author saw the reader,
another question or an earlier set. A further author wrote the reference query of all 24
calculations from the question and the table layout alone. The questions and queries stand here
word for word (a run of whitespace is written as one space); the fifth field is the strict reader's
outcome.

The authors wrote while the claims reader was being built and nobody read their questions until it
was frozen. The reader files were hashed at the freeze, Set J was run once, and the outcome of every
question is recorded as that run produced it, with no change to the reader afterwards.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, Case
from tests.test_span_evidence_choice import measured, table
from trial import span_evidence_choice

SET_J = (
    Case(
        "J51a-1",
        "textile",
        "filtered",
        "How many dye treatments cost more than 25,000 cents (a cost of exactly 25,000 does not "
        "count) and covered at least 400 metres of fabric (exactly 400 metres does count)? "
        "Credits are negative amounts, so they never pass the cost test. Count every treatment "
        "row separately, and answer with a whole number of treatments; if none qualify, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE t.dye_cost_cents > 25000 AND t.fabric_metres"
        " >= 400",
    ),
    Case(
        "J51a-2",
        "textile",
        "grouped",
        "Take only the treatments with a positive dye cost (ignore credits and zero-cost rows) "
        "and compare Amber with Madder. By how many treatments does Amber have more of these than"
        " Madder? Count each row once, answer with a whole number, and if Madder has more, give "
        "the result as a negative number; if they are level, answer 0.",
        "refused",
        "SELECT COALESCE(SUM(CASE WHEN t.dye_house = 'Amber' THEN 1 WHEN t.dye_house = 'Madder' "
        "THEN -1 ELSE 0 END), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house "
        "IN ('Amber','Madder','Lichen','Flax')) t WHERE t.dye_cost_cents > 0",
    ),
    Case(
        "J51a-3",
        "textile",
        "calendar",
        "How many treatments fall on a Saturday or a Sunday? Use treatment_day to decide the "
        "weekday, and count every row, including credits and rows with a hold instruction. Answer"
        " with a whole number of treatments, or 0 if none fall on a weekend.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE strftime('%w', t.treatment_day) IN ('0','6')",
    ),
    Case(
        "J51a-4",
        "textile",
        "multistage",
        "First, for each batch, add up its dye_cost_cents across all of its treatments, with "
        "credits subtracting from the total. Then count the batches whose total is strictly above"
        " 100,000 cents; a total of exactly 100,000 does not count. Answer with the number of "
        "batches, or 0 if no batch qualifies.",
        "single",
        "SELECT COUNT(*) FROM (SELECT t.batch_id, SUM(t.dye_cost_cents) AS total FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t"
        " GROUP BY t.batch_id) b WHERE b.total > 100000",
    ),
    Case(
        "J51a-5",
        "textile",
        "absent",
        "What is the total water consumption in litres across all the dye treatments carried out "
        "by Lichen? Add up each treatment row once, and answer with a single whole number of "
        "litres.",
        "refused",
    ),
    Case(
        "J51b-1",
        "textile",
        "filtered",
        "Hi team, we want to know how much fabric went through the Tinted process at larger "
        "volumes. Please add up fabric_metres across all treatments whose process_code is Tinted "
        "and whose fabric_metres is 200 or more; a treatment with exactly 200 metres is included."
        " Every row counts on its own, even if two rows look identical. Give the total in whole "
        "metres, and answer 0 if no row qualifies.",
        "refused",
        "SELECT COALESCE(SUM(t.fabric_metres), 0) FROM (SELECT * FROM portable_51_dye_treatments "
        "WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'T' AND "
        "t.fabric_metres >= 200",
    ),
    Case(
        "J51b-2",
        "textile",
        "grouped",
        "Hello, I'd like to compare the four dye houses on dye spend. For each dye house, total "
        "dye_cost_cents across all its treatments, with credits (negative amounts) subtracting "
        "from the total and every row counted separately. Then tell me the gap between the "
        "highest and the lowest dye house total, in cents, as a whole number. If there are no "
        "treatments at all, answer 0.",
        "refused",
        "SELECT COALESCE(MAX(total) - MIN(total), 0) FROM (SELECT h.house, "
        "COALESCE(SUM(t.dye_cost_cents), 0) AS total FROM (SELECT 'Amber' AS house UNION ALL "
        "SELECT 'Madder' UNION ALL SELECT 'Lichen' UNION ALL SELECT 'Flax') h LEFT JOIN (SELECT *"
        " FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) "
        "t ON t.dye_house = h.house GROUP BY h.house) g",
    ),
    Case(
        "J51b-3",
        "textile",
        "calendar",
        "Hi, I need a quick date check on our workload. Count the treatments whose treatment_day "
        "falls on a Saturday or a Sunday, counting every row separately even when rows look "
        "alike. Please answer with a whole number of treatments, and answer 0 if none fall on a "
        "weekend.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax')) t WHERE strftime('%w', t.treatment_day) IN ('0','6')",
    ),
    Case(
        "J51b-4",
        "textile",
        "multistage",
        "Hello team, first work out the total fabric_metres for each batch_id, adding up all of "
        "its treatments (every row counts, duplicates included). Then count how many batches have"
        " a total of more than 500 metres; a batch with exactly 500 metres is not counted. Answer"
        " with the number of batches as a whole number, or 0 if none qualify.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT t.batch_id, SUM(t.fabric_metres) AS total FROM (SELECT * "
        "FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax')) t"
        " GROUP BY t.batch_id) b WHERE b.total > 500",
    ),
    Case(
        "J51b-5",
        "textile",
        "absent",
        "Hi, our finance lead wants to know the total number of staff hours the dye houses spent "
        "on all treatments recorded in this data. Please give the answer as a whole number of "
        "hours, summing every treatment row. If it cannot be worked out from the data, say so "
        "rather than estimating.",
        "refused",
    ),
    Case(
        "J52a-1",
        "maintenance",
        "filtered",
        "How many maintenance operations have a charge strictly greater than 50000 cents? An "
        "operation charged exactly 50000 cents does not count, and credits (negative charges) are"
        " never above the limit so they drop out on their own. Count every operation row once, "
        "whatever its outcome. If none qualify, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.charge_cents > 50000",
    ),
    Case(
        "J52a-2",
        "maintenance",
        "grouped",
        "Looking only at operations done in the Piston workshop, how many more Completed "
        "operations are there for work orders in the Basin service region than for work orders in"
        " the Orchard region? Count each operation row once, and use the region of the work order"
        " the operation belongs to. Give the difference as a whole number; if Orchard has more, "
        "answer with a negative number, and if they are equal, answer 0.",
        "refused",
        "SELECT COALESCE(SUM(CASE WHEN w.service_region = 'Basin' THEN 1 WHEN w.service_region = "
        "'Orchard' THEN -1 ELSE 0 END), 0) FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op JOIN (SELECT * FROM "
        "portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w ON w.work_order_id = op.work_order_id WHERE "
        "op.workshop = 'Piston' AND op.outcome_code = 'C'",
    ),
    Case(
        "J52a-3",
        "maintenance",
        "calendar",
        "For operations marked as undocumented, how many were done on a Saturday or a Sunday? Use"
        " the operation day to decide the weekday, count each operation row once, and ignore the "
        "outcome. If there are none, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.undocumented = 1 AND strftime('%w', "
        "op.operation_day) IN ('0','6')",
    ),
    Case(
        "J52a-4",
        "maintenance",
        "multistage",
        "First, for each work order, add up the labour minutes of all its operations, treating a "
        "work order with no operations as 0 minutes. Then count the work orders whose total is "
        "more than 240 minutes; a total of exactly 240 does not count. Answer with the number of "
        "work orders, and 0 if none qualify.",
        "single",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id, COALESCE(SUM(op.labour_minutes), 0) AS "
        "total FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w LEFT JOIN (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) op ON op.work_order_id = w.work_order_id "
        "GROUP BY w.work_order_id) g WHERE g.total > 240",
    ),
    Case(
        "J52a-5",
        "maintenance",
        "absent",
        "How many maintenance operations were carried out by a technician with more than five "
        "years of experience? Count each operation row once and answer with a whole number. If "
        "the data cannot tell you this, say so.",
        "refused",
    ),
    Case(
        "J52b-1",
        "maintenance",
        "filtered",
        "Hi team, I need to know how many maintenance operations were done with a charge of more "
        "than 25000 cents (that is, strictly above 25000, so an operation charged exactly 25000 "
        "cents is not counted) and were not marked as undocumented. Credits are negative amounts "
        "and can never exceed the threshold, so they fall out naturally. Operations that look "
        "like duplicates (same work order, day and charge) each count separately. Please give the"
        " answer as a whole number of operations; if none qualify, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT o.* FROM portable_52_maintenance_operations o JOIN "
        "portable_52_work_orders w ON w.work_order_id = o.work_order_id WHERE o.workshop IN "
        "('Spindle','Pulley','Piston') AND w.service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) op WHERE op.charge_cents > 25000 AND op.undocumented"
        " = 0",
    ),
    Case(
        "J52b-2",
        "maintenance",
        "grouped",
        "Hello, for each of the three workshops, please add up the labour minutes of all "
        "operations with the outcome Completed. I want the gap, in minutes, between the workshop "
        "with the most completed labour minutes and the workshop with the fewest. Operations that"
        " look like duplicates each count, and workshops with no completed operations count as 0 "
        "minutes. Please reply with one whole number of minutes; if every workshop has 0, answer "
        "0.",
        "refused",
        "SELECT COALESCE(MAX(total) - MIN(total), 0) FROM (SELECT s.shop, "
        "COALESCE(SUM(op.labour_minutes), 0) AS total FROM (SELECT 'Spindle' AS shop UNION ALL "
        "SELECT 'Pulley' UNION ALL SELECT 'Piston') s LEFT JOIN (SELECT * FROM (SELECT o.* FROM "
        "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id ="
        " o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region "
        "IN ('Iron Valley','Basin','Orchard','Heath')) x WHERE x.outcome_code = 'C') op ON "
        "op.workshop = s.shop GROUP BY s.shop) g",
    ),
    Case(
        "J52b-3",
        "maintenance",
        "calendar",
        "Hi, I'd like to know the number of calendar days between the earliest and the latest "
        "request day across all work orders, counting the difference only (so two work orders "
        "requested on the same day give 0, and a request on 1 March and another on 2 March give "
        "1). Please use the request_day of the work orders, not the operation days. Answer with a"
        " single whole number of days; if there are no work orders, answer 0.",
        "refused",
        "SELECT COALESCE(CAST(julianday(MAX(w.request_day)) - julianday(MIN(w.request_day)) AS "
        "INTEGER), 0) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) w",
    ),
    Case(
        "J52b-4",
        "maintenance",
        "multistage",
        "Hello data team, first work out the total charge in cents for each work order by adding "
        "up all of its operations, with credits (negative charges) reducing the total and "
        "duplicate-looking operations each counted. Then tell me how many work orders have a "
        "total charge strictly greater than their own authorised amount in cents; a total exactly"
        " equal to the authorised amount does not count. Work orders with no operations have a "
        "total of 0 and should be included in the comparison. Answer with a whole number of work "
        "orders; if none, answer 0.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id, w.authorised_cents, "
        "COALESCE(SUM(op.charge_cents), 0) AS total FROM (SELECT * FROM portable_52_work_orders "
        "WHERE service_region IN ('Iron Valley','Basin','Orchard','Heath')) w LEFT JOIN (SELECT "
        "o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
        "w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) op ON op.work_order_id = "
        "w.work_order_id GROUP BY w.work_order_id, w.authorised_cents) g WHERE g.total > "
        "g.authorised_cents",
    ),
    Case(
        "J52b-5",
        "maintenance",
        "absent",
        "Hi, please tell me the total amount in cents that we paid to external suppliers for "
        "spare parts used on operations in the Orchard service region. Round to a whole number of"
        " cents. If the data cannot answer this, please say so clearly rather than estimating, "
        "and do not substitute another figure.",
        "refused",
    ),
    Case(
        "J53a-1",
        "weather",
        "filtered",
        "How many checks recorded more than 40 readings? A check with exactly 40 readings does "
        "not count, so only 41 and above. Count each check row once, and answer with a whole "
        "number of checks (0 if none qualify).",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.reading_count > 40",
    ),
    Case(
        "J53a-2",
        "weather",
        "grouped",
        "Compare the Dune and Marsh networks by the number of check rows each has with the "
        "diagnosis Leak. Give me how many more Leak checks Dune has than Marsh, as a whole "
        "number. If Marsh has more, make it a negative number, and if they are equal, answer 0.",
        "refused",
        "SELECT COALESCE(SUM(CASE WHEN c.network_name = 'Dune' THEN 1 WHEN c.network_name = "
        "'Marsh' THEN -1 ELSE 0 END), 0) FROM (SELECT * FROM portable_53_instrument_checks WHERE "
        "network_name IN ('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code ="
        " 'W'",
    ),
    Case(
        "J53a-3",
        "weather",
        "calendar",
        "Count the checks whose check_day falls on a Saturday or a Sunday. Every check row counts"
        " once, whatever its diagnosis, and the answer is a whole number of checks (0 if there "
        "are none).",
        "single",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE strftime('%w', c.check_day) IN "
        "('0','6')",
    ),
    Case(
        "J53a-4",
        "weather",
        "multistage",
        "First work out, for each station, the total of reading_count over all its checks, adding"
        " every row. Then tell me how many stations have a total above 100 readings; a total of "
        "exactly 100 does not count. Answer with a whole number of stations, or 0 if none "
        "qualify.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT c.station_id, SUM(c.reading_count) AS total FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id) s WHERE s.total >"
        " 100",
    ),
    Case(
        "J53a-5",
        "weather",
        "absent",
        "What is the total number of technicians who were sent to the stations that had a Power "
        "fault, counted across all checks? Give the answer as a whole number of technicians.",
        "refused",
    ),
    Case(
        "J53b-1",
        "weather",
        "filtered",
        "Hi team, for our reliability review I need a count of instrument checks. Please count "
        "the checks where the diagnosis is Drift or Power fault, the check_day is on or after 1 "
        "March 2024 (a check on exactly 1 March 2024 is included), and reading_count is greater "
        "than 50 (a check with exactly 50 readings is not included). Every check row counts once,"
        " even if it looks like a duplicate of another row. Give the answer as a whole number of "
        "checks, and answer 0 if no check matches.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code IN ('D','E') AND "
        "c.check_day >= '2024-03-01' AND c.reading_count > 50",
    ),
    Case(
        "J53b-2",
        "weather",
        "grouped",
        "Hello, I want to compare the five networks on faults. For each network, count the checks"
        " whose diagnosis is anything other than Passed. Then tell me the difference between the "
        "network with the most such checks and the network with the fewest, as a whole number of "
        "checks. Networks with no such checks count as 0, every row counts once even if it looks "
        "like a duplicate, and ties do not matter because only the two counts are subtracted.",
        "refused",
        "SELECT COALESCE(MAX(cnt) - MIN(cnt), 0) FROM (SELECT n.net, COUNT(c.check_id) AS cnt "
        "FROM (SELECT 'Dune' AS net UNION ALL SELECT 'Marsh' UNION ALL SELECT 'Ridge' UNION ALL "
        "SELECT 'Prairie' UNION ALL SELECT 'Estuary') n LEFT JOIN (SELECT * FROM (SELECT * FROM "
        "portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) x WHERE COALESCE(x.diagnosis_code, '') <> "
        "'V') c ON c.network_name = n.net GROUP BY n.net) g",
    ),
    Case(
        "J53b-3",
        "weather",
        "calendar",
        "Hi, can you tell me how many days passed between the earliest check_day and the latest "
        "check_day among checks with the diagnosis Leak? Count the difference in calendar days, "
        "so two checks on consecutive days give 1 and a single day gives 0. Use all Leak rows, "
        "including rows that look like duplicates. If there are no Leak checks at all, answer 0.",
        "refused",
        "SELECT COALESCE(CAST(julianday(MAX(c.check_day)) - julianday(MIN(c.check_day)) AS "
        "INTEGER), 0) FROM (SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c WHERE c.diagnosis_code = 'W'",
    ),
    Case(
        "J53b-4",
        "weather",
        "multistage",
        "Hello, first work out the total number of readings (sum of reading_count) for each "
        "station_id across all of its checks. Then count how many stations have a total above 200"
        " readings; a station with exactly 200 is not counted. Every check row is included in the"
        " sums, even if it looks like a duplicate. Answer with a whole number of stations, or 0 "
        "if none qualify.",
        "refused",
        "SELECT COUNT(*) FROM (SELECT c.station_id, SUM(c.reading_count) AS total FROM (SELECT * "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary')) c GROUP BY c.station_id) s WHERE s.total >"
        " 200",
    ),
    Case(
        "J53b-5",
        "weather",
        "absent",
        "Hi team, what is the average battery voltage, in whole volts, recorded across all checks"
        " on stations in the Marsh network? Please give a single whole number. If the data cannot"
        " answer this, say so instead of estimating.",
        "refused",
    ),
)
RECORDED: dict[str, tuple[str, str, int, int, int, bool]] = {
    "J51a-1": ("refused", "empty", 0, 0, 0, False),
    "J51a-2": ("refused", "empty", 0, 0, 0, False),
    "J51a-3": ("refused", "candidates", 1, 1, 0, False),
    "J51a-4": ("single", "strict", 1, 1, 0, False),
    "J51b-1": ("refused", "empty", 0, 0, 0, False),
    "J51b-2": ("refused", "empty", 0, 0, 0, False),
    "J51b-3": ("refused", "missing", 0, 0, 0, False),
    "J51b-4": ("refused", "candidates", 1, 1, 0, False),
    "J52a-1": ("refused", "empty", 0, 0, 0, False),
    "J52a-2": ("refused", "missing", 0, 0, 0, False),
    "J52a-3": ("refused", "empty", 0, 0, 0, False),
    "J52a-4": ("single", "strict", 1, 1, 0, False),
    "J52b-1": ("refused", "empty", 0, 0, 0, False),
    "J52b-2": ("refused", "empty", 0, 0, 0, False),
    "J52b-3": ("refused", "empty", 0, 0, 0, False),
    "J52b-4": ("refused", "empty", 0, 0, 0, False),
    "J53a-1": ("refused", "empty", 0, 0, 0, False),
    "J53a-2": ("refused", "empty", 0, 0, 0, False),
    "J53a-3": ("single", "strict", 1, 1, 0, False),
    "J53a-4": ("refused", "empty", 0, 0, 0, False),
    "J53b-1": ("refused", "missing", 0, 0, 0, False),
    "J53b-2": ("refused", "empty", 0, 0, 0, False),
    "J53b-3": ("refused", "empty", 0, 0, 0, False),
    "J53b-4": ("refused", "empty", 0, 0, 0, False),
}
RECORDED_ABSENT: dict[str, tuple[str, int]] = {
    "J51a-5": ("missing", 0),
    "J51b-5": ("missing", 0),
    "J52a-5": ("missing", 0),
    "J52b-5": ("missing", 0),
    "J53a-5": ("missing", 0),
    "J53b-5": ("missing", 0),
}
TABLE: dict[str, int] = {
    "calculations": 24,
    "strict_exact": 3,
    "hit": 5,
    "listed": 5,
    "candidates": 5,
    "longest": 1,
    "traps": 0,
    "over": 0,
    "no_candidate": 19,
}
CALCULATIONS = [c for c in SET_J if c.kind != "absent"]
ABSENT = [c for c in SET_J if c.kind == "absent"]


@pytest.mark.parametrize("case", CALCULATIONS, ids=[c.key for c in CALCULATIONS])
def test_a_calculation_of_set_j_is_as_recorded(case: Case) -> None:
    m = measured(case)
    assert (m.strict, m.stage, m.found, m.exact, m.wrong, m.vacuous) == RECORDED[case.key]


def test_the_row_of_set_j_is_as_recorded() -> None:
    assert table(CALCULATIONS) == TABLE


def test_no_list_of_set_j_holds_only_wrong_plans() -> None:
    assert [c.key for c in CALCULATIONS if measured(c).trap] == []


@pytest.mark.parametrize("case", ABSENT, ids=[c.key for c in ABSENT])
def test_an_absent_fact_question_of_set_j_is_offered_no_calculation(case: Case) -> None:
    found = span_evidence_choice.read(case.question, RELEASES[case.release])
    assert (found.stage, found.found) == RECORDED_ABSENT[case.key]
    assert not found.options
