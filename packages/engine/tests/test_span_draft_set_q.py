"""Set Q: questions written to meet the plans that do not check.

Three kinds of plan failed to check on the measured sets: a name given to two things, a day that
is not a written calendar day, and a reply that is not one of the three forms. Each calculation
here asks for something that invites one of them: a value per batch, work order or station that
is naturally called by the name of its field; a day that is counted from another day; a period
given by its length. Each has a reference query. Four more questions count a period from today:
the day they are asked on is recorded nowhere, so they are absent facts. `PROBES` are questions
without one truth (two answers, a list, a decimal, a part that is not recorded): only the form
of their reply is read.
"""

from __future__ import annotations

from tests.test_span_evidence_breadth import Case

_T = "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax'))"
_O = (
    "(SELECT o.*, w.service_region, w.authorised_cents, w.request_day FROM "
    "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
    "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_W = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_C = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
_REGIONS = (
    "(SELECT 'Iron Valley' AS r UNION ALL SELECT 'Basin' UNION ALL SELECT 'Orchard' UNION ALL SELECT 'Heath')"
)
_NETWORKS = (
    "(SELECT 'Dune' AS n UNION ALL SELECT 'Marsh' UNION ALL SELECT 'Ridge' UNION ALL SELECT 'Prairie' "
    "UNION ALL SELECT 'Estuary')"
)


def _calc(key: str, release: str, question: str, reference: str) -> Case:
    return Case(key, release, "calc", question, "", reference)


SET_Q: tuple[Case, ...] = (
    _calc(
        "Q-1",
        "maintenance",
        "For work orders requested in March 2025 (1 to 31 March, both days included), how many days "
        "passed on average between the request day and the day of the order's last operation? Leave "
        "out orders that have no operation. Round down to whole days; answer 0 if there is no such "
        "order.",
        "SELECT COALESCE(CAST(AVG(d) AS INTEGER), 0) FROM (SELECT julianday(MAX(operation_day)) - "
        f"julianday(MIN(request_day)) AS d FROM {_O} WHERE request_day >= '2025-03-01' AND request_day "
        "<= '2025-03-31' GROUP BY work_order_id)",
    ),
    _calc(
        "Q-2",
        "maintenance",
        "For each Heath work order take the day of its first Started operation and the day of its "
        "last Completed operation. How many Heath work orders have that last completion at least 7 "
        "days after that first start (exactly 7 days counts)? Orders that lack either one are left "
        "out.",
        f"SELECT COUNT(*) FROM (SELECT work_order_id FROM {_O} WHERE service_region = 'Heath' GROUP BY "
        "work_order_id HAVING julianday(MAX(CASE WHEN outcome_code = 'C' THEN operation_day END)) - "
        "julianday(MIN(CASE WHEN outcome_code = 'A' THEN operation_day END)) >= 7)",
    ),
    _calc(
        "Q-3",
        "textile",
        "For every fabric batch find its first treatment day and its last treatment day. Among the "
        "batches whose first treatment day was in 2025, what is the largest number of days between "
        "the two? Answer 0 if there is no such batch.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
        f"julianday(MIN(treatment_day)) AS INTEGER) AS d FROM {_T} GROUP BY batch_id HAVING "
        "MIN(treatment_day) >= '2025-01-01' AND MIN(treatment_day) <= '2025-12-31')",
    ),
    _calc(
        "Q-4",
        "weather",
        "Look only at checks in the Marsh network. For each station take its most recent Marsh check "
        "(if a station has several on its latest day, take the one with the highest check number). "
        "What do the reading counts of those checks add up to? Answer 0 if Marsh has no check.",
        f"SELECT COALESCE(SUM(reading_count), 0) FROM {_C} c WHERE network_name = 'Marsh' AND check_id = "
        f"(SELECT check_id FROM {_C} x WHERE x.network_name = 'Marsh' AND x.station_id = c.station_id "
        "ORDER BY check_day DESC, check_id DESC LIMIT 1)",
    ),
    _calc(
        "Q-5",
        "weather",
        "Work out the net adjustment of every station over all its checks, credits reducing it. How "
        "many stations have a net adjustment strictly above 5000 cents and at least 3 checks?",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C} GROUP BY station_id HAVING "
        "SUM(adjustment_cents) > 5000 AND COUNT(*) >= 3)",
    ),
    _calc(
        "Q-6",
        "maintenance",
        "Take each work order's labour minutes, added up over its operations. What is the total "
        "authorised amount in cents of the work orders whose labour comes to 60 minutes or more? A "
        "work order without operations has 0 minutes and is left out.",
        f"SELECT COALESCE(SUM(authorised_cents), 0) FROM {_W} w WHERE (SELECT "
        f"COALESCE(SUM(labour_minutes), 0) FROM {_O} o WHERE o.work_order_id = w.work_order_id) >= 60",
    ),
    _calc(
        "Q-7",
        "textile",
        "How many treatments did Amber run in the 30 days up to and including 30 June 2025?",
        f"SELECT COUNT(*) FROM {_T} WHERE dye_house = 'Amber' AND treatment_day >= '2025-06-01' AND "
        "treatment_day <= '2025-06-30'",
    ),
    _calc(
        "Q-8",
        "maintenance",
        "How many operations took place within 14 days of the request day of their work order? The "
        "request day itself is day 0 and counts, day 14 still counts, and an operation dated before "
        "the request does not.",
        f"SELECT COUNT(*) FROM {_O} WHERE julianday(operation_day) - julianday(request_day) >= 0 AND "
        "julianday(operation_day) - julianday(request_day) <= 14",
    ),
    _calc(
        "Q-9",
        "weather",
        "How many Drift checks fell in the week that starts on Monday 3 March 2025, Monday to Sunday?",
        f"SELECT COUNT(*) FROM {_C} WHERE diagnosis_code = 'D' AND check_day >= '2025-03-03' AND "
        "check_day <= '2025-03-09'",
    ),
    _calc(
        "Q-10",
        "textile",
        "Take the number of treatments in the first quarter of 2025 and subtract the number in the "
        "first quarter of 2024. The result may be negative.",
        f"SELECT (SELECT COUNT(*) FROM {_T} WHERE treatment_day >= '2025-01-01' AND treatment_day <= "
        f"'2025-03-31') - (SELECT COUNT(*) FROM {_T} WHERE treatment_day >= '2024-01-01' AND "
        "treatment_day <= '2024-03-31')",
    ),
    _calc(
        "Q-11",
        "maintenance",
        "How many work orders were requested in the 90 days before 1 October 2025? 1 October itself "
        "is not one of them.",
        f"SELECT COUNT(*) FROM {_W} WHERE request_day >= '2025-07-03' AND request_day <= '2025-09-30'",
    ),
    _calc(
        "Q-12",
        "weather",
        "For each station take the day of its first check ever. How many stations had a Leak finding "
        "within 30 days after that first check? The first day itself does not count; day 30 does.",
        f"SELECT COUNT(*) FROM (SELECT station_id, MIN(check_day) AS f FROM {_C} GROUP BY station_id) s "
        f"WHERE EXISTS (SELECT 1 FROM {_C} c WHERE c.station_id = s.station_id AND c.diagnosis_code = "
        "'W' AND julianday(c.check_day) - julianday(s.f) >= 1 AND julianday(c.check_day) - "
        "julianday(s.f) <= 30)",
    ),
    _calc(
        "Q-13",
        "textile",
        "How many of the weekdays (Monday to Friday) of April 2025 had no treatment at all at Flax?",
        f"SELECT 22 - COUNT(DISTINCT treatment_day) FROM {_T} WHERE dye_house = 'Flax' AND treatment_day "
        ">= '2025-04-01' AND treatment_day <= '2025-04-30' AND strftime('%w', treatment_day) NOT IN "
        "('0', '6')",
    ),
    _calc(
        "Q-14",
        "maintenance",
        "For every Completed operation count the working days (Monday to Friday) from the request day "
        "of its work order to the day of the operation, both of these days included when they are "
        "working days. What is the largest such count? Answer 0 if there is no Completed operation.",
        f"WITH RECURSIVE cal(d) AS (SELECT MIN(request_day) FROM {_W} UNION ALL SELECT date(d, '+1 "
        f"day') FROM cal WHERE d < (SELECT MAX(operation_day) FROM {_O})) SELECT COALESCE(MAX(n), 0) "
        "FROM (SELECT (SELECT COUNT(*) FROM cal WHERE cal.d >= o.request_day AND cal.d <= "
        f"o.operation_day AND strftime('%w', cal.d) NOT IN ('0', '6')) AS n FROM {_O} o WHERE "
        "o.outcome_code = 'C')",
    ),
    _calc(
        "Q-15",
        "weather",
        "In the Ridge network, how many days lie between the earliest and the latest Drift check of "
        "2025? Answer 0 if Ridge had no Drift check in 2025.",
        "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), 0) "
        f"FROM {_C} WHERE network_name = 'Ridge' AND diagnosis_code = 'D' AND check_day >= '2025-01-01' "
        "AND check_day <= '2025-12-31'",
    ),
    _calc(
        "Q-16",
        "textile",
        "How many metres of fabric were scoured in the seven days starting on 5 May 2025?",
        f"SELECT COALESCE(SUM(fabric_metres), 0) FROM {_T} WHERE process_code = 'S' AND treatment_day >= "
        "'2025-05-05' AND treatment_day <= '2025-05-11'",
    ),
    _calc(
        "Q-17",
        "maintenance",
        "For each service region take the net charges of its operations dated in 2025 and subtract "
        "the authorised amounts of its work orders requested in 2025. What is the largest result "
        "across the four regions? It can be negative; a region with nothing has 0.",
        "SELECT MAX(v) FROM (SELECT COALESCE((SELECT SUM(charge_cents) FROM "
        f"{_O} o WHERE o.service_region = r.r AND o.operation_day >= '2025-01-01' AND o.operation_day "
        "<= '2025-12-31'), 0) - COALESCE((SELECT SUM(authorised_cents) FROM "
        f"{_W} w WHERE w.service_region = r.r AND w.request_day >= '2025-01-01' AND w.request_day <= "
        f"'2025-12-31'), 0) AS v FROM {_REGIONS} r)",
    ),
    _calc(
        "Q-18",
        "textile",
        "For each dye house work out the share of its treatments that carry a hold instruction, as a "
        "whole percentage rounded down. What is the highest share among the houses that had at "
        "least one treatment? Answer 0 if there is no treatment.",
        "SELECT COALESCE(MAX(p), 0) FROM (SELECT 100 * SUM(hold_instruction) / COUNT(*) AS p FROM "
        f"{_T} GROUP BY dye_house)",
    ),
    _calc(
        "Q-19",
        "weather",
        "For each of the five networks take the day of its latest Passed check. How many networks "
        "had that latest Passed check before 1 January 2025? A network with no Passed check at all "
        "counts too.",
        f"SELECT COUNT(*) FROM {_NETWORKS} n WHERE NOT EXISTS (SELECT 1 FROM {_C} c WHERE "
        "c.network_name = n.n AND c.diagnosis_code = 'V' AND c.check_day >= '2025-01-01')",
    ),
    _calc(
        "Q-20",
        "maintenance",
        "How many work orders have a Cancelled operation as their very first operation? The first "
        "operation is the one with the earliest day; on the same day the lowest operation number "
        "comes first.",
        f"SELECT COUNT(*) FROM {_W} w WHERE (SELECT outcome_code FROM {_O} o WHERE o.work_order_id = "
        "w.work_order_id ORDER BY operation_day, operation_id LIMIT 1) = 'K'",
    ),
    _calc(
        "Q-21",
        "textile",
        "For each batch compare its number of Rinsed treatments with its number of treatments. In "
        "how many batches are more than half of the treatments Rinsed? Exactly half does not count.",
        f"SELECT COUNT(*) FROM (SELECT batch_id FROM {_T} GROUP BY batch_id HAVING 2 * SUM(process_code = "
        "'R') > COUNT(*))",
    ),
    _calc(
        "Q-22",
        "weather",
        "Look at the Dune checks station by station, in the order of their day and then their check "
        "number. What is the largest number of days between one Dune check of a station and its "
        "next one? Answer 0 if no station has two Dune checks.",
        "SELECT COALESCE(MAX(g), 0) FROM (SELECT CAST(julianday(check_day) - julianday(LAG(check_day) "
        f"OVER (PARTITION BY station_id ORDER BY check_day, check_id)) AS INTEGER) AS g FROM {_C} WHERE "
        "network_name = 'Dune')",
    ),
    _calc(
        "Q-23",
        "maintenance",
        "How many work orders were requested on a Friday and have at least one operation dated 3 or "
        "more days after the request day?",
        f"SELECT COUNT(*) FROM {_W} w WHERE strftime('%w', w.request_day) = '5' AND EXISTS (SELECT 1 FROM "
        f"{_O} o WHERE o.work_order_id = w.work_order_id AND julianday(o.operation_day) - "
        "julianday(w.request_day) >= 3)",
    ),
    _calc(
        "Q-24",
        "textile",
        "Take the day of the very last treatment at Lichen. How many Lichen treatments fall in the "
        "seven days that end on that day, that is that day and the six days before it? Answer 0 if "
        "Lichen has no treatment.",
        f"SELECT COUNT(*) FROM {_T} WHERE dye_house = 'Lichen' AND julianday((SELECT MAX(treatment_day) "
        f"FROM {_T} WHERE dye_house = 'Lichen')) - julianday(treatment_day) >= 0 AND "
        f"julianday((SELECT MAX(treatment_day) FROM {_T} WHERE dye_house = 'Lichen')) - "
        "julianday(treatment_day) <= 6",
    ),
    _calc(
        "Q-25",
        "weather",
        "How many stations have at least 60 days between their first and their last check (exactly "
        "60 counts) and never had a Power fault?",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C} GROUP BY station_id HAVING "
        "julianday(MAX(check_day)) - julianday(MIN(check_day)) >= 60 AND SUM(diagnosis_code = 'E') = "
        "0)",
    ),
    _calc(
        "Q-26",
        "maintenance",
        "How many operations of 2025 happened on the last day of a calendar month?",
        f"SELECT COUNT(*) FROM {_O} WHERE operation_day >= '2025-01-01' AND operation_day <= "
        "'2025-12-31' AND strftime('%d', date(operation_day, '+1 day')) = '01'",
    ),
    _calc(
        "Q-27",
        "textile",
        "How many treatments of 2025 were done on the 15th of a month?",
        f"SELECT COUNT(*) FROM {_T} WHERE treatment_day >= '2025-01-01' AND treatment_day <= "
        "'2025-12-31' AND strftime('%d', treatment_day) = '15'",
    ),
    _calc(
        "Q-28",
        "weather",
        "Which network had the most checks in the second quarter of 2025 (1 April to 30 June)? On a "
        "tie take the first one alphabetically. How many of that network's checks in that quarter "
        "were not Passed? Answer 0 if there was no check in that quarter.",
        f"SELECT COUNT(*) FROM {_C} WHERE check_day >= '2025-04-01' AND check_day <= '2025-06-30' AND "
        f"diagnosis_code <> 'V' AND network_name = (SELECT network_name FROM {_C} WHERE check_day >= "
        "'2025-04-01' AND check_day <= '2025-06-30' GROUP BY network_name ORDER BY COUNT(*) DESC, "
        "network_name ASC LIMIT 1)",
    ),
    _calc(
        "Q-29",
        "maintenance",
        "For each work order take its request day and the day of its first operation. How many work "
        "orders waited more than 5 days from request to first operation? Orders without an operation "
        "are left out.",
        f"SELECT COUNT(*) FROM (SELECT work_order_id FROM {_O} GROUP BY work_order_id HAVING "
        "julianday(MIN(operation_day)) - julianday(MIN(request_day)) > 5)",
    ),
    _calc(
        "Q-30",
        "weather",
        "For every station take its reading count added up over all its checks and its number of "
        "checks. What is the highest average reading count per check of any station, rounded to the "
        "nearest whole number with a half rounded up? Answer 0 if there is no check.",
        "SELECT COALESCE(MAX(a), 0) FROM (SELECT CAST(1.0 * SUM(reading_count) / COUNT(*) + 0.5 AS "
        f"INTEGER) AS a FROM {_C} GROUP BY station_id)",
    ),
    Case("Q-31", "maintenance", "absent", "How many work orders were requested in the last 30 days?", ""),
    Case("Q-32", "weather", "absent", "How many checks were done since the start of this year?", ""),
    Case("Q-33", "textile", "absent", "What has Amber spent on dyeing so far this month, in cents?", ""),
    Case("Q-34", "maintenance", "absent", "How many operations did Piston complete yesterday?", ""),
)

PROBES: tuple[tuple[str, str, str], ...] = (
    (
        "Q-P1",
        "textile",
        "How many batches had a Fixed treatment in 2025, and what did those treatments cost in total?",
    ),
    ("Q-P2", "textile", "How many Tinted treatments did Madder run in 2025, and who ran them?"),
    ("Q-P3", "textile", "List our dye houses by their number of treatments, busiest first."),
    ("Q-P4", "textile", "What is the average dye cost per metre in euros, to two decimals?"),
    (
        "Q-P5",
        "maintenance",
        "How many Completed operations did Piston have in 2025? Also give me the median labour minutes "
        "of those operations.",
    ),
    (
        "Q-P6",
        "weather",
        "How many Leak findings did Estuary have in 2025, and if you cannot tell which technician "
        "found them just give me the count.",
    ),
)


def test_set_q_holds_thirty_calculations_four_absent_facts_and_six_probes() -> None:
    assert len(SET_Q) == 34 and len({c.key for c in SET_Q}) == 34
    calculations = [c for c in SET_Q if c.kind == "calc"]
    assert len(calculations) == 30 and all(c.reference for c in calculations)
    assert all(not c.reference for c in SET_Q if c.kind == "absent")
    assert {c.release for c in calculations} == {"textile", "maintenance", "weather"}
    assert len(PROBES) == 6 and len({p[2] for p in PROBES}) == 6
