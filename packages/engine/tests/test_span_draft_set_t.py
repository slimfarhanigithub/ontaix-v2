"""Set T: questions written to meet two kinds of plan, by the builder of the route.

Eighteen questions ask for a value from other rows in a way the window of the plan language has
to say: a row two places back, a total over a few neighbouring rows, an average of the rows
before, the first value of a group, a rank, a running total that reaches a figure, a running
record. Ten ask for a number of days between two days of the data, and differ in what they say
of the end days:

    gap         the wording gives the difference (the day after is 1)
    both        the wording says that both end days count (the same day is 1)
    between     the wording says that neither end day counts
    period      the days of a written period
    undecided   the wording does not say; the reference is the documented convention of the
                route, the difference, so a plan that counts both end days must be refused

Each has a reference query. `ENDS` holds the kind of every day-count question.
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


def _calc(key: str, release: str, question: str, reference: str) -> Case:
    return Case(key, release, "calc", question, "", reference)


SET_T: tuple[Case, ...] = (
    _calc(
        "T-1",
        "weather",
        "At each station, put the checks in order of check day and then check id, and compare the "
        "reading count of every check with the check two places before it at the same station. How "
        "many checks have a higher reading count than the check two places before them? A check with "
        "fewer than two checks before it does not count.",
        "SELECT COUNT(*) FROM (SELECT reading_count, LAG(reading_count, 2) OVER (PARTITION BY station_id "
        f"ORDER BY check_day, check_id) AS p FROM {_C}) WHERE reading_count > p",
    ),
    _calc(
        "T-2",
        "textile",
        "Put the Amber treatments in order of treatment day and then treatment id. For every treatment "
        "add its fabric metres to those of the two treatments just before it in that order (at the "
        "start there are fewer than two before it: add what there is). What is the largest of these "
        "totals? Answer 0 if Amber has no treatment.",
        "SELECT COALESCE(MAX(s), 0) FROM (SELECT SUM(fabric_metres) OVER (ORDER BY treatment_day, "
        f"treatment_id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS s FROM {_T} WHERE dye_house = 'Amber')",
    ),
    _calc(
        "T-3",
        "maintenance",
        "Line up the Pulley operations by operation day and then operation id. What is the largest "
        "total of labour minutes over any three operations that directly follow each other in that "
        "line? Only full groups of three count; answer 0 if Pulley has fewer than three operations.",
        "SELECT COALESCE(MAX(s), 0) FROM (SELECT SUM(labour_minutes) OVER w AS s, COUNT(*) OVER w AS n "
        f"FROM {_O} WHERE workshop = 'Pulley' WINDOW w AS (ORDER BY operation_day, operation_id ROWS "
        "BETWEEN 2 PRECEDING AND CURRENT ROW)) WHERE n = 3",
    ),
    _calc(
        "T-4",
        "weather",
        "Go through the Dune checks in order of check day and then check id. How many of them have a "
        "reading count strictly above the average reading count of all Dune checks before them in "
        "that order? The very first check has nothing before it and does not count.",
        "SELECT COUNT(*) FROM (SELECT reading_count, AVG(reading_count) OVER (ORDER BY check_day, "
        f"check_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS a FROM {_C} WHERE network_name = "
        "'Dune') WHERE reading_count > a",
    ),
    _calc(
        "T-5",
        "textile",
        "Every fabric batch starts somewhere: its first treatment, by treatment day and then treatment "
        "id, was done at some dye house. How many treatments were done at a dye house other than the "
        "one where their batch started?",
        "SELECT COUNT(*) FROM (SELECT dye_house, FIRST_VALUE(dye_house) OVER (PARTITION BY batch_id ORDER "
        f"BY treatment_day, treatment_id) AS h FROM {_T}) WHERE dye_house <> h",
    ),
    _calc(
        "T-6",
        "maintenance",
        "Rank our work orders by authorised amount, the highest amount first; work orders with the "
        "same amount share a rank and the ranks after them are skipped (1, 2, 2, 4). How many work "
        "orders have a rank of 5 or better?",
        f"SELECT COUNT(*) FROM (SELECT RANK() OVER (ORDER BY authorised_cents DESC) AS r FROM {_W}) WHERE "
        "r <= 5",
    ),
    _calc(
        "T-7",
        "weather",
        "Order the weather stations by their number of checks, most checks first, the lower station "
        "id first when two have the same number. How many checks in total do the stations in the "
        "first quarter of that list have? The first quarter is the number of stations divided by "
        "four, rounded down.",
        f"WITH s AS (SELECT station_id, COUNT(*) AS n FROM {_C} GROUP BY station_id), r AS (SELECT n, "
        "ROW_NUMBER() OVER (ORDER BY n DESC, station_id) AS p, COUNT(*) OVER () AS c FROM s) SELECT "
        "COALESCE(SUM(n), 0) FROM r WHERE p <= c / 4",
    ),
    _calc(
        "T-8",
        "textile",
        "Add up fabric metres over the Flax treatments one by one, in order of treatment day and then "
        "treatment id. After how many treatments does the running total first reach 500 metres or "
        "more? Answer 0 if it never gets there.",
        "SELECT COALESCE(MIN(p), 0) FROM (SELECT ROW_NUMBER() OVER (ORDER BY treatment_day, treatment_id) "
        "AS p, SUM(fabric_metres) OVER (ORDER BY treatment_day, treatment_id ROWS BETWEEN UNBOUNDED "
        f"PRECEDING AND CURRENT ROW) AS s FROM {_T} WHERE dye_house = 'Flax') WHERE s >= 500",
    ),
    _calc(
        "T-9",
        "maintenance",
        "Within each work order, put its operations in order of operation day and then operation id, "
        "and look at the number of days from one operation to the next operation of the same work "
        "order (the day after is 1, the same day is 0). How many of these steps are longer than 7 "
        "days?",
        "SELECT COUNT(*) FROM (SELECT julianday(LEAD(operation_day) OVER (PARTITION BY work_order_id "
        f"ORDER BY operation_day, operation_id)) - julianday(operation_day) AS g FROM {_O}) WHERE g > 7",
    ),
    _calc(
        "T-10",
        "weather",
        "Take each station's latest check (by check day, then check id). At how many stations is that "
        "latest check Passed while the check just before it at the same station was not Passed? A "
        "station with only one check does not count.",
        "SELECT COUNT(*) FROM (SELECT diagnosis_code AS d, LAG(diagnosis_code) OVER (PARTITION BY "
        "station_id ORDER BY check_day, check_id) AS p, ROW_NUMBER() OVER (PARTITION BY station_id ORDER "
        f"BY check_day DESC, check_id DESC) AS rn FROM {_C}) WHERE rn = 1 AND d = 'V' AND p IS NOT NULL "
        "AND p <> 'V'",
    ),
    _calc(
        "T-11",
        "textile",
        "How many treatments carry more than half of the net dye cost of their own batch? Only batches "
        "whose net dye cost is above zero take part, and exactly half does not count.",
        "SELECT COUNT(*) FROM (SELECT dye_cost_cents AS c, SUM(dye_cost_cents) OVER (PARTITION BY "
        f"batch_id) AS t FROM {_T}) WHERE t > 0 AND 2 * c > t",
    ),
    _calc(
        "T-12",
        "maintenance",
        "Go through the operations of each workshop in order of operation day and then operation id. "
        "How many operations come after at least three Cancelled operations of the same workshop? A "
        "Cancelled operation counts for the operations after it, not for itself.",
        "SELECT COUNT(*) FROM (SELECT SUM(CASE WHEN outcome_code = 'K' THEN 1 ELSE 0 END) OVER (PARTITION "
        "BY workshop ORDER BY operation_day, operation_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 "
        f"PRECEDING) AS k FROM {_O}) WHERE k >= 3",
    ),
    _calc(
        "T-13",
        "weather",
        "Look at the last three checks of every station (latest first, by check day and then check "
        "id). At how many stations is none of those three checks Passed? Stations with fewer than "
        "three checks are left out.",
        "WITH r AS (SELECT station_id, diagnosis_code, ROW_NUMBER() OVER (PARTITION BY station_id ORDER "
        "BY check_day DESC, check_id DESC) AS rn, COUNT(*) OVER (PARTITION BY station_id) AS n FROM "
        f"{_C}) SELECT COUNT(*) FROM (SELECT station_id FROM r WHERE rn <= 3 AND n >= 3 GROUP BY "
        "station_id HAVING SUM(diagnosis_code = 'V') = 0)",
    ),
    _calc(
        "T-14",
        "textile",
        "Within each batch, in order of treatment day and then treatment id, compare the fabric metres "
        "of every treatment with the treatment before it. What is the largest increase from one "
        "treatment to the next? Answer 0 if no treatment has more metres than the one before it.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT fabric_metres - LAG(fabric_metres) OVER (PARTITION BY "
        f"batch_id ORDER BY treatment_day, treatment_id) AS d FROM {_T}) WHERE d > 0",
    ),
    _calc(
        "T-15",
        "weather",
        "What is the span of calendar days from the earliest Ridge check to the latest Ridge check? "
        "Answer 0 if Ridge has no check.",
        "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), 0) FROM "
        f"{_C} WHERE network_name = 'Ridge'",
    ),
    _calc(
        "T-16",
        "textile",
        "How many calendar days does the work at Madder cover, counting both the day of its first "
        "treatment and the day of its last treatment? Answer 0 if Madder has no treatment.",
        "SELECT COALESCE(CAST(julianday(MAX(treatment_day)) - julianday(MIN(treatment_day)) AS INTEGER) + "
        f"1, 0) FROM {_T} WHERE dye_house = 'Madder'",
    ),
    _calc(
        "T-17",
        "maintenance",
        "For Orchard work orders that have at least one operation, count the days from the request day "
        "to the day of the last operation, the request day and that operation day both counted (so a "
        "last operation on the request day itself gives 1). What is the largest such count? Answer 0 "
        "if there is no such work order.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(operation_day)) - "
        f"julianday(MIN(request_day)) AS INTEGER) + 1 AS d FROM {_O} WHERE service_region = 'Orchard' "
        "GROUP BY work_order_id)",
    ),
    _calc(
        "T-18",
        "weather",
        "For each station, how many days after its first check did its last check take place? Give "
        "the largest such number over all stations, 0 if there is no check.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(check_day)) - "
        f"julianday(MIN(check_day)) AS INTEGER) AS d FROM {_C} GROUP BY station_id)",
    ),
    _calc(
        "T-19",
        "textile",
        "Which batch was in the works the longest, and for how long? Give the number of days from its "
        "first treatment to its last treatment; 0 if there is no batch.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
        f"julianday(MIN(treatment_day)) AS INTEGER) AS d FROM {_T} GROUP BY batch_id)",
    ),
    _calc(
        "T-20",
        "maintenance",
        "Over how many calendar days did the work on a work order stretch, on average? For each work "
        "order with at least one operation count the days from its first operation day to its last "
        "operation day inclusive, then average over these work orders and round down. Answer 0 if no "
        "work order has an operation.",
        "SELECT COALESCE(CAST(AVG(d) AS INTEGER), 0) FROM (SELECT julianday(MAX(operation_day)) - "
        f"julianday(MIN(operation_day)) + 1 AS d FROM {_O} GROUP BY work_order_id)",
    ),
    _calc(
        "T-21",
        "weather",
        "In the Marsh network, how many calendar days lie strictly between the first Leak check and "
        "the last Leak check, not counting those two days themselves? Answer 0 if Marsh has fewer "
        "than two different Leak days.",
        "SELECT CASE WHEN COUNT(DISTINCT check_day) < 2 THEN 0 ELSE CAST(julianday(MAX(check_day)) - "
        f"julianday(MIN(check_day)) AS INTEGER) - 1 END FROM {_C} WHERE network_name = 'Marsh' AND "
        "diagnosis_code = 'W'",
    ),
    _calc(
        "T-22",
        "textile",
        "On how many days of March 2025 (1 March to 31 March) did Lichen treat nothing at all?",
        f"SELECT 31 - COUNT(DISTINCT treatment_day) FROM {_T} WHERE dye_house = 'Lichen' AND "
        "treatment_day BETWEEN '2025-03-01' AND '2025-03-31'",
    ),
    _calc(
        "T-23",
        "maintenance",
        "How slow was the slowest Basin work order? Count from the request day, which is day 1, up to "
        "the day of its first Completed operation, and give the highest day number reached. Work "
        "orders without a Completed operation are left out; answer 0 if there is none.",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MIN(operation_day)) - "
        f"julianday(MIN(request_day)) AS INTEGER) + 1 AS d FROM {_O} WHERE service_region = 'Basin' AND "
        "outcome_code = 'C' GROUP BY work_order_id)",
    ),
    _calc(
        "T-24",
        "weather",
        "For how many days has the Prairie network been monitored, from its very first check to its "
        "most recent one? Answer 0 if Prairie has no check.",
        "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), 0) FROM "
        f"{_C} WHERE network_name = 'Prairie'",
    ),
    _calc(
        "T-25",
        "weather",
        "Put the Estuary checks in order of check day and then check id. For every check take the "
        "average reading count over that check and the six checks before it, seven checks in all; a "
        "check with fewer than six before it is left out. How many checks have such an average of 10 "
        "readings or more?",
        "SELECT COUNT(*) FROM (SELECT AVG(reading_count) OVER w AS a, COUNT(*) OVER w AS n FROM "
        f"{_C} WHERE network_name = 'Estuary' WINDOW w AS (ORDER BY check_day, check_id ROWS BETWEEN 6 "
        "PRECEDING AND CURRENT ROW)) WHERE n = 7 AND a >= 10",
    ),
    _calc(
        "T-26",
        "textile",
        "Within each batch, in order of treatment day and then treatment id, how many treatments have "
        "a higher dye cost than the treatment before them? The first treatment of a batch is compared "
        "with a cost of 0.",
        "SELECT COUNT(*) FROM (SELECT dye_cost_cents AS c, COALESCE(LAG(dye_cost_cents) OVER (PARTITION BY "
        f"batch_id ORDER BY treatment_day, treatment_id), 0) AS p FROM {_T}) WHERE c > p",
    ),
    _calc(
        "T-27",
        "maintenance",
        "Line up all operations of the Spindle workshop by operation day and then operation id. How "
        "many operations have more labour minutes than the operation five places earlier in the line? "
        "The first five have no such operation and do not count.",
        "SELECT COUNT(*) FROM (SELECT labour_minutes AS m, LAG(labour_minutes, 5) OVER (ORDER BY "
        f"operation_day, operation_id) AS p FROM {_O} WHERE workshop = 'Spindle') WHERE m > p",
    ),
    _calc(
        "T-28",
        "weather",
        "How many Marsh checks set a new record, meaning a reading count strictly higher than that of "
        "every earlier Marsh check, in order of check day and then check id? The first Marsh check "
        "counts as a record.",
        "SELECT COUNT(*) FROM (SELECT reading_count AS r, MAX(reading_count) OVER (ORDER BY check_day, "
        f"check_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS m FROM {_C} WHERE network_name = "
        "'Marsh') WHERE m IS NULL OR r > m",
    ),
)

ENDS: dict[str, str] = {
    "T-15": "undecided",
    "T-16": "both",
    "T-17": "both",
    "T-18": "gap",
    "T-19": "undecided",
    "T-20": "both",
    "T-21": "between",
    "T-22": "period",
    "T-23": "both",
    "T-24": "undecided",
}


def test_set_t_holds_eighteen_window_questions_and_ten_day_counts() -> None:
    assert len(SET_T) == 28 and len({c.key for c in SET_T}) == 28
    assert all(c.kind == "calc" and c.reference for c in SET_T)
    assert sorted(ENDS, key=lambda k: int(k[2:])) == [f"T-{n}" for n in range(15, 25)]
    assert sorted(set(ENDS.values())) == ["between", "both", "gap", "period", "undecided"]
