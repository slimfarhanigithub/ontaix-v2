"""Set O: thirty-six day spans by the builder of the route, written before any of them was drafted.

Thirty questions ask for a number of days in one of two ways, in many voices, and six say in words
that both end days count or ask for the length of a run:

    span        the number of days from the earliest date of something to its latest date
    consecutive the days between consecutive dates of something: the largest, the average, or
                how many exceed a number
    both        the question says in words that leave no doubt that both end days count, or asks
                how many days long a run of consecutive days is

The reading of every question was decided from its words before any draft: a number of days from
one date to another, between two dates or between consecutive dates is the difference of the dates
(the same day is 0, the next day 1); it is that difference plus 1 only where the question says that
both end days count ("counting both", "inclusive of both days", "day 1"), and a run of consecutive
days counts its days. "Inclusive" or "both days included" written after a period is about the
period. Several span and consecutive questions carry such a period on purpose, and others the words
"calendar days", "span", "stretch", "in a row", "back-to-back" or "consecutive", which say nothing of
the end days. `KIND` holds the class of every question.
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


def _span(day: str, source: str, where: str, plus: str = "") -> str:
    """The days from the earliest to the latest day of the rows that match, 0 when none do."""
    return (
        f"SELECT COALESCE(CAST(julianday(MAX({day})) - julianday(MIN({day})) AS INTEGER){plus}, 0) "
        f"FROM {source} WHERE {where}"
    )


def _per(
    day: str, source: str, where: str, per: str, order: str, outer: str = "MAX(g)", keep: str = ""
) -> str:
    """A figure over the days between each row and the row before it of the same group."""
    lag = (
        f"LAG({day}) OVER (PARTITION BY {per} ORDER BY {order})"
        if per
        else f"LAG({day}) OVER (ORDER BY {order})"
    )
    return (
        f"SELECT COALESCE({outer}, 0) FROM (SELECT CAST(julianday({day}) - julianday({lag}) AS INTEGER) "
        f"AS g FROM {source} WHERE {where}) WHERE g IS NOT NULL{keep}"
    )


def _days(day: str, source: str, where: str, outer: str = "MAX(g)") -> str:
    """A figure over the days between consecutive different days of the rows that match."""
    return (
        f"WITH d AS (SELECT DISTINCT {day} AS d FROM {source} WHERE {where}) SELECT COALESCE({outer}, 0) "
        "FROM (SELECT CAST(julianday(d) - julianday(LAG(d) OVER (ORDER BY d)) AS INTEGER) AS g FROM d) "
        "WHERE g IS NOT NULL"
    )


def _run(day: str, source: str, where: str) -> str:
    """The days of the longest run of consecutive days with a matching row."""
    return (
        f"WITH d AS (SELECT DISTINCT {day} AS d FROM {source} WHERE {where}), g AS (SELECT "
        "julianday(d) - ROW_NUMBER() OVER (ORDER BY d) AS grp FROM d) SELECT COALESCE(MAX(n), 0) FROM "
        "(SELECT COUNT(*) AS n FROM g GROUP BY grp)"
    )


_TD, _OD, _CD = "treatment_day", "operation_day", "check_day"
_TO, _OO, _CO = "treatment_day, treatment_id", "operation_day, operation_id", "check_day, check_id"

SET_O: tuple[Case, ...] = (
    Case(
        "O-1",
        "textile",
        "calc",
        "How many calendar days are there from the earliest Bleached treatment at Amber to the latest "
        "one? Answer 0 if Amber has no Bleached treatment.",
        "",
        _span(_TD, _T, "dye_house = 'Amber' AND process_code = 'B'"),
    ),
    Case(
        "O-2",
        "weather",
        "calc",
        "In 2025 (1 January to 31 December, inclusive), how many days lie between the first and the last "
        "Leak check in the Ridge network? 0 if there is none.",
        "",
        _span(
            _CD,
            _C,
            "network_name = 'Ridge' AND diagnosis_code = 'W' AND check_day BETWEEN '2025-01-01' AND "
            "'2025-12-31'",
        ),
    ),
    Case(
        "O-3",
        "maintenance",
        "calc",
        "Over how many days did Pulley's Completed operations stretch, from the earliest one to the "
        "latest? Give 0 when there are none.",
        "",
        _span(_OD, _O, "workshop = 'Pulley' AND outcome_code = 'C'"),
    ),
    Case(
        "O-4",
        "textile",
        "calc",
        "Quick check: number of calendar days from Flax's first treatment of 2026 to its last treatment "
        "of 2026? Zero if Flax did nothing in 2026.",
        "",
        _span(_TD, _T, "dye_house = 'Flax' AND treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"),
    ),
    Case(
        "O-5",
        "weather",
        "calc",
        "What is the span, in days, between the earliest and the latest Drift check across all five "
        "networks? If there's no Drift check, answer 0.",
        "",
        _span(_CD, _C, "diagnosis_code = 'D'"),
    ),
    Case(
        "O-6",
        "maintenance",
        "calc",
        "Among Heath work orders, how many days separate the earliest request day from the latest "
        "request day? 0 if Heath has no work order.",
        "",
        _span("request_day", _W, "service_region = 'Heath'"),
    ),
    Case(
        "O-7",
        "textile",
        "calc",
        "Hi! For Lichen, I need the number of days from the earliest treatment day to the latest "
        "treatment day, looking only at treatments between 1 March 2025 and 30 June 2025, both days "
        "included. If there are none, say 0.",
        "",
        _span(_TD, _T, "dye_house = 'Lichen' AND treatment_day BETWEEN '2025-03-01' AND '2025-06-30'"),
    ),
    Case(
        "O-8",
        "weather",
        "calc",
        "Estuary: days from first Signal loss check to most recent Signal loss check? 0 if none.",
        "",
        _span(_CD, _C, "network_name = 'Estuary' AND diagnosis_code = 'L'"),
    ),
    Case(
        "O-9",
        "maintenance",
        "calc",
        "How many calendar days passed between the earliest and the latest Cancelled operation in the "
        "Spindle workshop during 2025 (1 January to 31 December 2025, both dates included)? Answer 0 "
        "when there is no such operation.",
        "",
        _span(
            _OD,
            _O,
            "workshop = 'Spindle' AND outcome_code = 'K' AND operation_day BETWEEN '2025-01-01' AND "
            "'2025-12-31'",
        ),
    ),
    Case(
        "O-10",
        "textile",
        "calc",
        "Taking all Fixed treatments on record, how long is the period in days from the first to the "
        "last of them? Count it as the later date minus the earlier date; 0 if there are none.",
        "",
        _span(_TD, _T, "process_code = 'X'"),
    ),
    Case(
        "O-11",
        "weather",
        "calc",
        "For the Marsh network, give the number of calendar days from its earliest check with at least "
        "20 readings to its latest such check. If Marsh never logged a check with 20 or more readings, "
        "give 0.",
        "",
        _span(_CD, _C, "network_name = 'Marsh' AND reading_count >= 20"),
    ),
    Case(
        "O-12",
        "maintenance",
        "calc",
        "Count the days from the first to the last Paused operation at Piston, in calendar days. "
        "Nothing paused? Then 0.",
        "",
        _span(_OD, _O, "workshop = 'Piston' AND outcome_code = 'P'"),
    ),
    Case(
        "O-13",
        "textile",
        "calc",
        "For each fabric batch, count the calendar days from its earliest to its latest treatment. "
        "What's the largest such count? 0 if there are no treatments.",
        "",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(treatment_day)) - "
        f"julianday(MIN(treatment_day)) AS INTEGER) AS d FROM {_T} GROUP BY batch_id)",
    ),
    Case(
        "O-14",
        "weather",
        "calc",
        "Looking at each weather station in the Dune network, how many days does it take from its first "
        "check to its last check? Report the longest. 0 when Dune has no checks.",
        "",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(check_day)) - "
        f"julianday(MIN(check_day)) AS INTEGER) AS d FROM {_C} WHERE network_name = 'Dune' GROUP BY "
        "station_id)",
    ),
    Case(
        "O-15",
        "weather",
        "calc",
        "What is the longest gap in days between two consecutive checks of the same station in the "
        "Prairie network? Two checks on the same day are 0 days apart; 0 if no station has two checks.",
        "",
        _per(_CD, _C, "network_name = 'Prairie'", "station_id", _CO),
    ),
    Case(
        "O-16",
        "textile",
        "calc",
        "Within each batch, in date order, how many days are there between consecutive treatments? "
        "Give the largest such number over all batches, 0 if no batch has two treatments.",
        "",
        _per(_TD, _T, "1 = 1", "batch_id", _TO),
    ),
    Case(
        "O-17",
        "maintenance",
        "calc",
        "For Orchard work orders, look at the operations of each work order in date order. How many "
        "times is there a wait of more than 10 days between one operation and the next one of the same "
        "work order?",
        "",
        _per(_OD, _O, "service_region = 'Orchard'", "work_order_id", _OO, "COUNT(*)", " AND g > 10"),
    ),
    Case(
        "O-18",
        "weather",
        "calc",
        "Take the days on which Ridge recorded at least one Power fault check. What is the longest "
        "stretch in days between two consecutive such days? 0 if there are fewer than two such days.",
        "",
        _days(_CD, _C, "network_name = 'Ridge' AND diagnosis_code = 'E'"),
    ),
    Case(
        "O-19",
        "textile",
        "calc",
        "Amber's Tinted treatments in 2025 (1 January to 31 December, inclusive): what's the biggest "
        "number of days between back-to-back treatment dates? 0 if fewer than two dates.",
        "",
        _days(
            _TD,
            _T,
            "dye_house = 'Amber' AND process_code = 'T' AND treatment_day BETWEEN '2025-01-01' AND "
            "'2025-12-31'",
        ),
    ),
    Case(
        "O-20",
        "maintenance",
        "calc",
        "Spindle workshop, Completed operations only. Put the completion dates in order. What's the "
        "largest number of calendar days between consecutive completion dates? Zero if there are fewer "
        "than two.",
        "",
        _days(_OD, _O, "workshop = 'Spindle' AND outcome_code = 'C'"),
    ),
    Case(
        "O-21",
        "weather",
        "calc",
        "Between consecutive Leak checks of the same station, how many days pass at most? Answer 0 if "
        "no station had two Leak checks.",
        "",
        _per(_CD, _C, "diagnosis_code = 'W'", "station_id", _CO),
    ),
    Case(
        "O-22",
        "textile",
        "calc",
        "How many times did a batch go more than 30 days between one treatment and its next treatment?",
        "",
        _per(_TD, _T, "1 = 1", "batch_id", _TO, "COUNT(*)", " AND g > 30"),
    ),
    Case(
        "O-23",
        "maintenance",
        "calc",
        "For every work order, measure the days between each operation and the operation that came "
        "before it (same work order, ordered by operation day then operation id). What is the longest "
        "such interval for work orders in the Basin region? 0 if none.",
        "",
        _per(_OD, _O, "service_region = 'Basin'", "work_order_id", _OO),
    ),
    Case(
        "O-24",
        "weather",
        "calc",
        "In the Dune network, list the distinct days that have a Drift check, in order. How many days "
        "lie between consecutive dates in that list, at most? If there are fewer than two dates, "
        "answer 0.",
        "",
        _days(_CD, _C, "network_name = 'Dune' AND diagnosis_code = 'D'"),
    ),
    Case(
        "O-25",
        "textile",
        "calc",
        "Message from the Madder manager: 'what is the longest we went between two consecutive "
        "treatment days at Madder in 2026, 1 January to 31 December 2026 both included, in days?' 0 if "
        "Madder had fewer than two treatment days.",
        "",
        _days(_TD, _T, "dye_house = 'Madder' AND treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"),
    ),
    Case(
        "O-26",
        "maintenance",
        "calc",
        "Cancelled operations at Pulley, sorted by date: what is the largest gap, in calendar days, "
        "between two cancellations in a row? Give 0 if there were fewer than two.",
        "",
        _per(_OD, _O, "workshop = 'Pulley' AND outcome_code = 'K'", "", _OO),
    ),
    Case(
        "O-27",
        "weather",
        "calc",
        "How many stations had two consecutive checks more than 60 days apart? Count each station once.",
        "",
        "SELECT COUNT(DISTINCT station_id) FROM (SELECT station_id, julianday(check_day) - "
        f"julianday(LAG(check_day) OVER (PARTITION BY station_id ORDER BY {_CO})) AS g FROM {_C}) "
        "WHERE g > 60",
    ),
    Case(
        "O-28",
        "textile",
        "calc",
        "For Rinsed treatments at Flax: on average, how many days are there between consecutive Rinsed "
        "treatment days? Round down; 0 if fewer than two days.",
        "",
        _days(_TD, _T, "dye_house = 'Flax' AND process_code = 'R'", "CAST(AVG(g) AS INTEGER)"),
    ),
    Case(
        "O-29",
        "textile",
        "calc",
        "How many calendar days does Lichen's Bleached work cover, counting both the day of the first "
        "and the day of the last Bleached treatment? 0 if none.",
        "",
        _span(_TD, _T, "dye_house = 'Lichen' AND process_code = 'B'", " + 1"),
    ),
    Case(
        "O-30",
        "weather",
        "calc",
        "From the first Drift check at Marsh to the last one, inclusive of both days, how many days is "
        "that? 0 if Marsh has no Drift check.",
        "",
        _span(_CD, _C, "network_name = 'Marsh' AND diagnosis_code = 'D'", " + 1"),
    ),
    Case(
        "O-31",
        "maintenance",
        "calc",
        "Treat the request day of a work order as day 1. For Iron Valley work orders, on what day number "
        "does the first Completed operation fall, at the latest? Leave out work orders with no "
        "Completed operation; 0 if there is none.",
        "",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MIN(operation_day)) - "
        f"julianday(MIN(request_day)) AS INTEGER) + 1 AS d FROM {_O} WHERE service_region = 'Iron Valley' "
        "AND outcome_code = 'C' GROUP BY work_order_id)",
    ),
    Case(
        "O-32",
        "weather",
        "calc",
        "What is the longest run of consecutive calendar days on which the Ridge network logged at least "
        "one check? 0 if Ridge has none.",
        "",
        _run(_CD, _C, "network_name = 'Ridge'"),
    ),
    Case(
        "O-33",
        "textile",
        "calc",
        "For each batch, count the days from its first to its last treatment with both end days "
        "included. What is the average over batches, rounded down? 0 if none.",
        "",
        "SELECT COALESCE(CAST(AVG(d) AS INTEGER), 0) FROM (SELECT julianday(MAX(treatment_day)) - "
        f"julianday(MIN(treatment_day)) + 1 AS d FROM {_T} GROUP BY batch_id)",
    ),
    Case(
        "O-34",
        "maintenance",
        "calc",
        "How long did the Pulley workshop's longest streak of consecutive days with at least one Started "
        "operation last, in days? 0 if none.",
        "",
        _run(_OD, _O, "workshop = 'Pulley' AND outcome_code = 'A'"),
    ),
    Case(
        "O-35",
        "weather",
        "calc",
        "Prairie, 2024 only (1 January to 31 December 2024, inclusive): how many days elapsed from the "
        "earliest to the latest check with a negative adjustment? 0 if none.",
        "",
        _span(
            _CD,
            _C,
            "network_name = 'Prairie' AND adjustment_cents < 0 AND check_day BETWEEN '2024-01-01' AND "
            "'2024-12-31'",
        ),
    ),
    Case(
        "O-36",
        "maintenance",
        "calc",
        "Per workshop, order the Completed operations by day. What is the longest gap in days between "
        "consecutive Completed operations at the same workshop, across all three workshops? 0 if no "
        "workshop has two.",
        "",
        _per(_OD, _O, "outcome_code = 'C'", "workshop", _OO),
    ),
)

KIND: dict[str, str] = {
    **{f"O-{n}": "span" for n in (*range(1, 15), 35)},
    **{f"O-{n}": "consecutive" for n in (*range(15, 29), 36)},
    **{f"O-{n}": "both" for n in range(29, 35)},
}


def test_set_o_holds_thirty_day_spans_of_two_classes_and_six_that_count_both_ends() -> None:
    assert (
        len(SET_O) == 36
        and len({c.key for c in SET_O}) == 36
        and sorted(KIND) == sorted(c.key for c in SET_O)
    )
    assert all(c.kind == "calc" and c.reference for c in SET_O)
    assert [sum(1 for k in KIND.values() if k == kind) for kind in ("span", "consecutive", "both")] == [
        15,
        15,
        6,
    ]
    # Only a question that counts both ends adds 1 to a difference of days.
    assert all(
        ("+ 1" in c.reference) == (KIND[c.key] == "both" and "ROW_NUMBER" not in c.reference) for c in SET_O
    )
