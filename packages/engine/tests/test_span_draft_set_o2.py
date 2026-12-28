"""Set O2: eighteen day spans with a sentence on several rows of one day, by the builder of the
route, written before any of them was drafted.

Every question holds a sentence of the form "several <rows> on the same day count as one day": a
day with several rows is one day of the list of days. It says nothing of the end days of a number
of days.

    span        the number of days from the earliest day to the latest day of something
    consecutive the days between consecutive distinct days of a sorted list
    both        the question also says that both end days count, that a single day is a span
                of 1, that the first day is day 1, or asks for the length of a run

The reading of every question was decided from its words before any draft: the difference of the
dates for span and consecutive, the difference plus 1 or the days of the run for both. `KIND`
holds the class of every question.
"""

from __future__ import annotations

import re

from tests.test_span_draft_set_o import _C, _CD, _O, _OD, _T, _TD, _days, _run, _span
from tests.test_span_evidence_breadth import Case


def _distinct(day: str, source: str, where: str, per: str, outer: str = "MAX(g)", keep: str = "") -> str:
    """A figure over the days between consecutive distinct days of each group."""
    return (
        f"WITH d AS (SELECT DISTINCT {per} AS k, {day} AS d FROM {source} WHERE {where}) SELECT "
        f"COALESCE({outer}, 0) FROM (SELECT CAST(julianday(d) - julianday(LAG(d) OVER (PARTITION BY k "
        f"ORDER BY d)) AS INTEGER) AS g FROM d) WHERE g IS NOT NULL{keep}"
    )


def _per_span(day: str, source: str, where: str, per: str, plus: str = "") -> str:
    """The longest number of days from the first to the last day of a group."""
    return (
        f"SELECT COALESCE(MAX(s), 0) FROM (SELECT CAST(julianday(MAX({day})) - julianday(MIN({day})) AS "
        f"INTEGER){plus} AS s FROM {source} WHERE {where} GROUP BY {per})"
    )


SET_O2: tuple[Case, ...] = (
    Case(
        "O2-1",
        "textile",
        "calc",
        "How many days are there from the earliest day Madder ran a Tinted treatment to the latest such "
        "day? Several Tinted treatments on the same day count as one day. Answer 0 if there is none.",
        "",
        _span(_TD, _T, "dye_house = 'Madder' AND process_code = 'T'"),
    ),
    Case(
        "O2-2",
        "weather",
        "calc",
        "For the Dune network, count the calendar days from its earliest Leak check day to its latest. "
        "Multiple Leak checks on one day count as one day. What is that span, in days? 0 if Dune has no "
        "Leak check.",
        "",
        _span(_CD, _C, "network_name = 'Dune' AND diagnosis_code = 'W'"),
    ),
    Case(
        "O2-3",
        "maintenance",
        "calc",
        "Quick one: Piston's Completed operations, number of days between the first completion day and "
        "the last one? Two or more completions on the same day count as a single day. 0 if none.",
        "",
        _span(_OD, _O, "workshop = 'Piston' AND outcome_code = 'C'"),
    ),
    Case(
        "O2-4",
        "textile",
        "calc",
        "For every fabric batch, count the calendar days from its earliest treatment day to its latest. "
        "Several treatments of a batch on the same day count as one day. What is the longest of these "
        "spans, in days? 0 if there are no treatments.",
        "",
        _per_span(_TD, _T, "1 = 1", "batch_id"),
    ),
    Case(
        "O2-5",
        "weather",
        "calc",
        "Each station in the Marsh network: take its distinct check days and the days from the first to "
        "the last of them. Checks on the same day count as one day. Report the largest of these spans in "
        "days, or 0.",
        "",
        _per_span(_CD, _C, "network_name = 'Marsh'", "station_id"),
    ),
    Case(
        "O2-6",
        "maintenance",
        "calc",
        "For Heath work orders, count the days from the first operation day to the last operation day of "
        "each order (several operations on one day count as one day). What is the longest such span? 0 "
        "if no Heath order has operations.",
        "",
        _per_span(_OD, _O, "service_region = 'Heath'", "work_order_id"),
    ),
    Case(
        "O2-7",
        "weather",
        "calc",
        "Considering only 2025 (1 January to 31 December, inclusive), how many days lie between the first "
        "and the last day on which Estuary recorded a Drift check? Several Drift checks on the same day "
        "count as one day. Answer 0 if there were none.",
        "",
        _span(
            _CD,
            _C,
            "network_name = 'Estuary' AND diagnosis_code = 'D' AND check_day BETWEEN '2025-01-01' AND "
            "'2025-12-31'",
        ),
    ),
    Case(
        "O2-8",
        "textile",
        "calc",
        "List the distinct days on which Amber ran a Bleached treatment, in order; several Bleached "
        "treatments on the same day count as one day. What is the longest gap, in whole days, between two "
        "consecutive days of that list? 0 if fewer than two days.",
        "",
        _days(_TD, _T, "dye_house = 'Amber' AND process_code = 'B'"),
    ),
    Case(
        "O2-9",
        "weather",
        "calc",
        "Sort the distinct days with a Power fault check in the Ridge network. Several checks on the same "
        "day count as one day. What is the longest gap in whole days between consecutive days? 0 if there "
        "are fewer than two.",
        "",
        _days(_CD, _C, "network_name = 'Ridge' AND diagnosis_code = 'E'"),
    ),
    Case(
        "O2-10",
        "maintenance",
        "calc",
        "Cancelled operations at Spindle: put the cancellation days in order, with several cancellations "
        "on the same day counting as one day. What is the largest number of days between one cancellation "
        "day and the next? Answer 0 if fewer than two such days.",
        "",
        _days(_OD, _O, "workshop = 'Spindle' AND outcome_code = 'K'"),
    ),
    Case(
        "O2-11",
        "textile",
        "calc",
        "Hi team, for Flax, take the days on which any treatment happened (more than one treatment on the "
        "same day counts as one day) and sort them. How many times is the gap between consecutive days "
        "more than 14 days?",
        "",
        _days(_TD, _T, "dye_house = 'Flax'", "SUM(g > 14)"),
    ),
    Case(
        "O2-12",
        "weather",
        "calc",
        "For each station, sort its distinct check days (several checks on the same day count as one day). "
        "What is the longest gap in whole days between two consecutive days of a station? 0 if no station "
        "has two check days.",
        "",
        _distinct(_CD, _C, "1 = 1", "station_id"),
    ),
    Case(
        "O2-13",
        "maintenance",
        "calc",
        "Within each work order, list the distinct operation days in order; several operations on the same "
        "day count as one day. What is the longest gap, in days, between consecutive operation days of the "
        "same work order? 0 if none.",
        "",
        _distinct(_OD, _O, "1 = 1", "work_order_id"),
    ),
    Case(
        "O2-14",
        "textile",
        "calc",
        "Over 2026 (1 January to 31 December 2026, both days included), list the days Lichen was active; "
        "two treatments on one day count as one day. Longest gap in whole days between consecutive active "
        "days? 0 if fewer than two.",
        "",
        _days(_TD, _T, "dye_house = 'Lichen' AND treatment_day BETWEEN '2026-01-01' AND '2026-12-31'"),
    ),
    Case(
        "O2-15",
        "weather",
        "calc",
        "For the Prairie network, how many calendar days does its Signal loss activity cover, from the "
        "first Signal loss day to the last, counting both the first and the last day? Several checks on "
        "the same day count as one day. 0 if none.",
        "",
        _span(_CD, _C, "network_name = 'Prairie' AND diagnosis_code = 'L'", " + 1"),
    ),
    Case(
        "O2-16",
        "textile",
        "calc",
        "For each batch, count its treatment period in days with both the first and the last treatment day "
        "included, so a batch treated on a single day has a span of 1. Several treatments on one day count "
        "as one day. What is the longest span? 0 if none.",
        "",
        _per_span(_TD, _T, "1 = 1", "batch_id", " + 1"),
    ),
    Case(
        "O2-17",
        "maintenance",
        "calc",
        "Treat the request day as day 1 and count up to the day of the last operation of the work order; "
        "several operations on that day count as one. For Orchard work orders, what is the highest day "
        "number reached? 0 if none.",
        "",
        "SELECT COALESCE(MAX(d), 0) FROM (SELECT CAST(julianday(MAX(operation_day)) - "
        f"julianday(MIN(request_day)) AS INTEGER) + 1 AS d FROM {_O} WHERE service_region = 'Orchard' "
        "GROUP BY work_order_id)",
    ),
    Case(
        "O2-18",
        "weather",
        "calc",
        "What is the longest run of consecutive calendar days on which Estuary had at least one check? "
        "Several checks on the same day count as one day. 0 if none.",
        "",
        _run(_CD, _C, "network_name = 'Estuary'"),
    ),
)

KIND: dict[str, str] = {
    **{f"O2-{n}": "span" for n in range(1, 8)},
    **{f"O2-{n}": "consecutive" for n in range(8, 15)},
    **{f"O2-{n}": "both" for n in range(15, 19)},
}


def test_set_o2_holds_fourteen_gaps_and_four_controls_each_with_a_sentence_on_one_day() -> None:
    assert len(SET_O2) == 18 and len({c.key for c in SET_O2}) == 18
    assert sorted(KIND) == sorted(c.key for c in SET_O2)
    assert all(c.kind == "calc" and c.reference for c in SET_O2)
    assert all(
        ("+ 1" in c.reference) == (KIND[c.key] == "both" and "ROW_NUMBER" not in c.reference) for c in SET_O2
    )
    one_day = re.compile(
        r"(?i)\b(?:on (?:the same|one|that) day)\b[^.?!]*\bcount\w*\s+as\s+(?:one|a single)\b"
    )
    assert all(one_day.search(c.question) for c in SET_O2)
