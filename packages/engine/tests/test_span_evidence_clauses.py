"""Clarifications read as whole clauses, conditions written as clauses, and the plans chosen by a
count, by a gap between days and by a state that never occurs.

A clarification adds no content: it says how the calculation treats signed amounts, repeated
rows, a boundary, ties, an empty set or the form of the answer. It keeps a plan only when what it
says is true of that plan. Each topic is tried on two plans that give different figures on the
same rows, so a statement that is true of one is false of the other: it keeps the first, and the
second is not offered. A negated statement never keeps the plan the plain statement keeps, and a
clause the reader does not understand refuses the question.

Every figure is computed here from the rows, never typed in.
"""

from __future__ import annotations

from collections import Counter
from datetime import date

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import _checked
from trial import span_evidence, span_evidence_path, span_path
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_staged_eval import detail, execute, parent

WEATHER = _checked(binding(53))
assert isinstance(WEATHER, EventRelease)
DRIFT = next(code for name, code in WEATHER.states if name == "Drift")
LEAK = next(code for name, code in WEATHER.states if name == "Leak")
PASSED = next(code for name, code in WEATHER.states if name == "Passed")
ROWS = [
    detail(1, "2024-01-01", DRIFT, "Dune", 9, 500, True),
    detail(1, "2024-01-02", DRIFT, "Dune", 10, -200),
    detail(1, "2024-01-20", LEAK, "Dune", 12, 30),
    detail(2, "2024-01-03", DRIFT, "Marsh", 11, 40, True),
    detail(2, "2024-01-04", LEAK, "Marsh", 10, 7000),
    detail(2, "2024-02-15", DRIFT, "Marsh", 10, -900),
    detail(3, "2024-01-05", LEAK, "Ridge", 30, 1),
    detail(3, "2024-01-06", DRIFT, "Ridge", 600, 0, True),
    detail(5, "2024-01-09", DRIFT, "Ridge", 8, 300, True),
    detail(5, "2024-03-01", PASSED, "Ridge", 8, -500),
    detail(6, "2024-01-11", PASSED, "Prairie", 10, 120),
    detail(4, "2024-01-07", DRIFT, "Elsewhere", 700, 900),
]
SEEN = [x for x in ROWS if x["area"] in WEATHER.permitted_areas]
DRIFTS = [x for x in SEEN if x["status"] == DRIFT]
PLACES = tuple(WEATHER.permitted_areas)


def _read(question: str) -> span_evidence.Evidence:
    return span_evidence.read(question, WEATHER)


def _one(question: str) -> span_evidence.Option:
    found = _read(question)
    assert found.stage == "single", (question, found.reason)
    (option,) = found.options
    assert screen(option.sql, WEATHER) is None
    return option


def _figure(question: str) -> int:
    return execute(_one(question).sql, WEATHER, ROWS)


def _per_place(rows: list[dict]) -> Counter:
    return Counter(x["area"] for x in rows)


def _per_station(rows: list[dict]) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = {}
    for x in rows:
        out.setdefault(x["entity"], []).append(x)
    return out


SUM = "What is the total adjustment cents of Drift checks?"
SUM_POSITIVE = "How many Drift checks have an adjustment of more than 0 cents?"
ROW_COUNT = "How many Drift checks are there?"
STATION_COUNT = "How many weather stations have at least one Drift check?"
AT_LEAST = "How many Drift checks have a reading count of at least 10?"
MORE_THAN = "How many Drift checks have a reading count of more than 10?"
PEAK = "What is the largest number of Drift checks in any network?"
TOP = "In the network with the most Drift checks, how many Drift checks have the exact hold marker?"
FIRST = " If networks tie, take the one that comes first alphabetically."
LAST = " If networks tie, take the one that comes last alphabetically."
SPREAD = (
    "What is the difference between the highest and the lowest number of Drift checks across the networks?"
)
FILLED = " A network without Drift checks counts as 0."
LEFT_OUT = " A network without Drift checks is left out."
GAP = "How many more Drift checks are there in the Dune network than in the Marsh network?"


def test_the_two_plans_of_each_topic_give_different_figures_on_these_rows() -> None:
    assert _figure(SUM) == sum(x["cents"] for x in DRIFTS)
    assert _figure(SUM_POSITIVE) == sum(1 for x in DRIFTS if x["cents"] > 0)
    assert sum(x["cents"] for x in DRIFTS) != sum(x["cents"] for x in DRIFTS if x["cents"] > 0)
    rows, stations = _figure(ROW_COUNT), _figure(STATION_COUNT)
    assert (rows, stations) == (len(DRIFTS), len({x["entity"] for x in DRIFTS})) and rows != stations
    closed, strict = _figure(AT_LEAST), _figure(MORE_THAN)
    assert closed == sum(1 for x in DRIFTS if x["units"] >= 10)
    assert strict == sum(1 for x in DRIFTS if x["units"] > 10) and closed != strict
    counts = _per_place(DRIFTS)
    filled, left = _figure(SPREAD + FILLED), _figure(SPREAD + LEFT_OUT)
    assert filled == max(counts.values()) - min(counts[p] for p in PLACES)
    assert left == max(counts.values()) - min(counts.values()) and filled != left


def _top(pick) -> int:
    counts = _per_place(DRIFTS)
    best = max(counts.values())
    place = pick(p for p in counts if counts[p] == best)
    return sum(1 for x in DRIFTS if x["area"] == place and x["flag"])


def test_a_group_chosen_by_a_count_takes_the_stated_side_of_a_tie() -> None:
    counts = _per_place(DRIFTS)
    assert sorted(counts.values())[-1] == sorted(counts.values())[-2], "the rows hold a tie for the top"
    first, last = _figure(TOP + FIRST), _figure(TOP + LAST)
    assert (first, last) == (_top(min), _top(max)) and first != last


@pytest.mark.parametrize(
    "tail",
    [
        "",
        " Ties change nothing here.",
        FIRST + LAST,
        " If networks tie, do not take the one that comes first alphabetically.",
        " If networks tie, take the one with more stations.",
        " If networks tie, take both.",
        " If networks tie, take the one with the smallest station id.",
    ],
)
def test_a_group_chosen_by_a_count_is_refused_without_one_rule_for_ties_that_the_plan_states(
    tail: str,
) -> None:
    found = _read(TOP + tail)
    assert found.stage == "refused" and not found.options


def test_a_group_chosen_by_a_count_of_other_rows_than_it_reports_is_refused() -> None:
    # With no Drift check at all every network ties at 0, and the plan would then report 0
    # where the question reports the checks of the first network.
    question = "In the network with the most Drift checks, how many checks are there?" + FIRST
    assert _read(question).stage == "refused"


def test_an_entity_chosen_by_a_count_takes_the_smallest_identifier_on_a_tie() -> None:
    question = (
        "For the station with the most checks (if stations tie, the one with the lowest station id), "
        "how many of its checks are Drift?"
    )
    per = _per_station(SEEN)
    best = max(len(v) for v in per.values())
    tied = [k for k, v in per.items() if len(v) == best]
    assert len(tied) > 1, "the rows hold a tie for the top"
    assert _figure(question) == sum(1 for x in per[min(tied)] if x["status"] == DRIFT)
    assert _read("For each station, how many of its checks are Drift?").stage == "refused"


def _gaps(rows: list[dict]) -> list[int]:
    days = sorted({date.fromisoformat(x["day"]) for x in rows})
    return [(b - a).days for a, b in zip(days, days[1:], strict=False)]


def test_the_longest_gap_between_consecutive_days_is_taken_per_entity_or_over_all_rows() -> None:
    per_station = (
        "What is the longest gap, in days, between two consecutive check days of the same weather station?"
    )
    overall = "What is the longest gap in days between two consecutive check days?"
    drift = "What is the longest gap in days between consecutive Drift checks of one station?"
    inside = max(g for rows in _per_station(SEEN).values() for g in _gaps(rows))
    assert _figure(per_station) == inside
    assert _figure(overall) == max(_gaps(SEEN)) and inside != max(_gaps(SEEN))
    assert _figure(drift) == max(g for rows in _per_station(DRIFTS).values() for g in _gaps(rows))
    assert execute(_one(per_station).sql, WEATHER, []) == 0
    assert execute(_one(per_station).sql, WEATHER, ROWS[:1]) == 0


@pytest.mark.parametrize(
    "question",
    [
        "What is the shortest gap in days between two consecutive check days of the same station?",
        "What is the longest run of days without any check?",
        "What is the average gap in days between two consecutive check days of the same station?",
    ],
)
def test_another_reading_of_consecutive_days_is_refused(question: str) -> None:
    assert _read(question).stage == "refused"


def test_an_entity_with_one_state_and_never_another_is_a_stage() -> None:
    per = _per_station(SEEN)
    kept = [
        k
        for k, rows in per.items()
        if any(x["status"] == DRIFT for x in rows) and not any(x["status"] == LEAK for x in rows)
    ]
    only = [k for k, rows in per.items() if any(x["status"] == DRIFT for x in rows)]
    assert 0 < len(kept) < len(only)
    assert _figure("How many weather stations have at least one Drift check but never a Leak check?") == len(
        kept
    )
    assert _figure("How many weather stations have at least one Drift check and no Leak check?") == len(kept)
    total = (
        "Among weather stations with at least one Drift check and never a Leak check, what is the total "
        "adjustment cents?"
    )
    assert _figure(total) == sum(x["cents"] for k in kept for x in per[k])
    never = [k for k, rows in per.items() if not any(x["status"] == LEAK for x in rows)]
    assert _figure("How many weather stations have never had a Leak check?") == len(never)


@pytest.mark.parametrize(
    ("question", "keep"),
    [
        ("How many checks have a reading count greater than or equal to 10?", lambda x: x["units"] >= 10),
        ("How many checks have a reading count that is strictly greater than 10?", lambda x: x["units"] > 10),
        ("How many checks have a reading count of 10 or more (10 counts)?", lambda x: x["units"] >= 10),
        ("How many checks where exact hold is true are there?", lambda x: x["flag"]),
        ("How many checks with exact hold = true are there?", lambda x: x["flag"]),
        ("How many checks have the exact hold marker set to yes?", lambda x: x["flag"]),
        (
            "The limit is 10 readings. How many checks have a reading count strictly under this limit?",
            lambda x: x["units"] < 10,
        ),
        (
            "The limit is 10 readings. How many checks have a reading count at or above this limit?",
            lambda x: x["units"] >= 10,
        ),
    ],
)
def test_a_condition_written_as_a_clause_is_read_as_the_condition(question: str, keep) -> None:
    assert _figure(question) == sum(1 for x in SEEN if keep(x))
    assert 0 < sum(1 for x in SEEN if keep(x)) < len(SEEN)


def test_a_limit_that_no_condition_points_to_is_refused() -> None:
    assert _read("The limit is 10 readings. How many checks are there?").stage == "refused"


def test_a_total_per_entity_compared_with_zero_by_its_sign_is_a_bound() -> None:
    per = _per_station(SEEN)
    below = [k for k, rows in per.items() if sum(x["cents"] for x in rows) < 0]
    assert 0 < len(below) < len(per)
    assert _figure("How many weather stations have a total adjustment that is negative?") == len(below)


AGREEING = [
    (SUM, " Credits are negative, so they bring the total down."),
    (SUM, " Negative amounts reduce the total."),
    (SUM, " Count negative adjustments as negative."),
    (SUM, " Negative amounts are not left out."),
    (SUM, " Do not leave credits out."),
    (SUM, " Refunds are not ignored."),
    (SUM, " The answer may be negative."),
    (SUM, " Give the answer in whole cents."),
    (ROW_COUNT, " Each check counts, even two for the same station."),
    (ROW_COUNT, " Count every check row."),
    (ROW_COUNT, " The answer is a non-negative integer."),
    (ROW_COUNT, " If nothing matches, say 0."),
    (ROW_COUNT, " An empty result is 0."),
    (ROW_COUNT, " Give one whole number."),
    (STATION_COUNT, " A station with three such checks still counts once."),
    (STATION_COUNT, " Count each station once."),
    (STATION_COUNT, " A station is never counted twice."),
    (AT_LEAST, " A check with exactly 10 readings qualifies."),
    (AT_LEAST, " 10 is included."),
    (AT_LEAST, " The bounds are inclusive."),
    (MORE_THAN, " 10 itself does not count."),
    (MORE_THAN, " The comparison is strict."),
    (PEAK, " Ties change nothing here."),
    (PEAK, " Ties do not matter."),
    (GAP, " Give a negative number if Marsh has more."),
]


@pytest.mark.parametrize(("question", "note"), AGREEING)
def test_a_clause_that_is_true_of_the_plan_keeps_it(question: str, note: str) -> None:
    found = _read(question + note)
    assert found.stage == "single" and found.notes, (found.reason, found.notes)
    assert found.options[0].sql == _one(question).sql


CONTRADICTING = [
    (SUM, " Leave credits out."),
    (SUM, " Negative amounts are ignored."),
    (SUM, " Negative amounts are not included."),
    (SUM, " The answer is a non-negative integer."),
    (SUM_POSITIVE, " Give the answer in cents."),
    (ROW_COUNT, " A station with three such checks still counts once."),
    (ROW_COUNT, " Count each station once."),
    (ROW_COUNT, " A station with two checks is never counted twice."),
    (ROW_COUNT, " Repeated checks of a station are merged."),
    (ROW_COUNT, " The answer may be negative."),
    (ROW_COUNT, " Give the answer in cents."),
    (STATION_COUNT, " Count every check row."),
    (STATION_COUNT, " Each check counts separately."),
    (STATION_COUNT, " A station with two checks counts twice."),
    (AT_LEAST, " 10 is not enough."),
    (AT_LEAST, " 10 is excluded."),
    (AT_LEAST, " A check with exactly 10 readings does not qualify."),
    (AT_LEAST, " The comparison is strict."),
    (MORE_THAN, " 10 counts."),
    (MORE_THAN, " A check with exactly 10 readings qualifies."),
    (MORE_THAN, " The bounds are inclusive."),
    (PEAK, " If two networks tie, the answer is 0."),
    (GAP, " Give a negative number if Dune has more."),
    (SPREAD + FILLED, LEFT_OUT),
    (SPREAD + LEFT_OUT, FILLED),
]


@pytest.mark.parametrize(("question", "note"), CONTRADICTING)
def test_a_clause_that_is_false_of_the_plan_offers_nothing(question: str, note: str) -> None:
    _one(question)
    found = _read(question + note)
    assert found.stage == "refused" and not found.options, (found.stage, found.notes)
    body = span_evidence_path.request(question + note, WEATHER)
    assert all("choice" not in form["properties"] for form in body["response_schema"]["oneOf"])


# Each pair: a clause that keeps the plan, and the same clause negated or turned round.
TURNED = [
    (SUM, " Negative amounts reduce the total.", " Negative amounts do not reduce the total."),
    (SUM, " Credits are negative, so they bring the total down.", " Credits never bring the total down."),
    (SUM, " Do not leave credits out.", " Leave credits out."),
    (SUM, " The answer may be negative.", " The answer cannot be negative."),
    (ROW_COUNT, " Count every check row.", " Do not count every check row."),
    (ROW_COUNT, " If nothing matches, say 0.", " If nothing matches, do not say 0."),
    (ROW_COUNT, " Give one whole number.", " The answer is not a whole number."),
    (STATION_COUNT, " A station is never counted twice.", " A station is counted twice."),
    (STATION_COUNT, " Count each station once.", " A station is not counted only once."),
    (AT_LEAST, " 10 is included.", " 10 is not included."),
    (MORE_THAN, " 10 itself does not count.", " 10 itself does count."),
    (MORE_THAN, " The comparison is strict.", " The comparison is not strict."),
    (PEAK, " Ties change nothing here.", " Ties change everything here."),
    (SPREAD, FILLED, " A network without Drift checks does not count as 0."),
    (SPREAD, LEFT_OUT, " A network without Drift checks is not left out."),
]


@pytest.mark.parametrize(("question", "plain", "turned"), TURNED)
def test_a_negated_clause_never_keeps_the_plan_the_plain_clause_keeps(
    question: str, plain: str, turned: str
) -> None:
    kept = _one(question + plain).sql
    found = _read(question + turned)
    assert all(option.sql != kept for option in found.options), (found.stage, found.notes)


OFF_TOPIC = [
    (SUM, " Credits are waived for members."),
    (SUM, " Credits reduce the total after halving them."),
    (SUM, " Credits from suppliers reduce the total."),
    (SUM, " Credits count double."),
    (SUM, " Treat negative amounts as positive."),
    (SUM, " Use the absolute value of each amount."),
    (SUM, " Round to the nearest hundred."),
    (SUM, " Give the answer in dollars."),
    (ROW_COUNT, " Count each station once per month."),
    (ROW_COUNT, " A station with three such checks is counted three times."),
    (ROW_COUNT, " If nothing matches, say -1."),
    (ROW_COUNT, " If nothing matches, give no answer."),
    (ROW_COUNT, " An empty result is an error."),
    (ROW_COUNT, " Give the answer as a list."),
    (AT_LEAST, " 10 counts double."),
]


@pytest.mark.parametrize(("question", "note"), OFF_TOPIC)
def test_a_clause_the_reader_does_not_understand_refuses_the_question(question: str, note: str) -> None:
    _one(question)
    found = _read(question + note)
    assert found.stage == "refused" and not found.options, (found.stage, found.notes)


# A word the reader does not know turns the statement into another one or restricts its noun.
UNKNOWN_WORD = [
    (SUM, " Credits partly reduce the total."),
    (SUM, " Credits rarely reduce the total."),
    (SUM, " Credits supposedly reduce the total."),
    (SUM, " Credits issued recently reduce the total."),
    (SUM, " Credits reduce the total proportionally."),
    (SUM, " Credits reduce the total elsewhere."),
    (SUM, " Approved credits reduce the total."),
    (SUM, " Credits reduce the total unless disputed."),
    (ROW_COUNT, " Count every check row manually verified."),
    (ROW_COUNT, " Each check counts if verified."),
]


@pytest.mark.parametrize(("question", "note"), UNKNOWN_WORD)
def test_a_clause_with_one_unknown_word_is_no_clarification(question: str, note: str) -> None:
    _one(question)
    found = _read(question + note)
    assert found.stage == "refused" and not found.options, (found.stage, found.notes)


def test_a_group_without_rows_that_counts_as_another_number_than_zero_is_refused() -> None:
    assert _read(SPREAD).stage == "several"
    found = _read(SPREAD + " A network without Drift checks counts as 1.")
    assert found.stage == "refused" and not found.options


ABSENT = [
    ("How many checks were made by an observer with more than 5 years of experience?", "years of experience"),
    ("How many checks were made at stations above 1000 metres of elevation?", "metres of elevation"),
    ("How many Drift checks were reported to the regulator?", "regulator"),
    ("What is the total adjustment cents of checks on stations with a solar panel?", "solar panel"),
]


@pytest.mark.parametrize(("question", "fact"), ABSENT)
def test_a_business_noun_phrase_the_release_does_not_hold_is_offered_as_the_missing_fact(
    question: str, fact: str
) -> None:
    found = _read(question)
    assert found.stage == "refused" and not found.options
    assert any(fact in name for name in found.facts), found.facts
    forms = span_evidence_path.request(question, WEATHER)["response_schema"]["oneOf"]
    assert [sorted(form["properties"]) for form in forms] == [["missing"], ["skip"]]
    assert tuple(forms[0]["properties"]["missing"]["enum"]) == found.facts
    assert span_evidence_path.kind(question, WEATHER) != "span"


@pytest.mark.parametrize(("question", "note"), [*CONTRADICTING, *OFF_TOPIC, *[(q, t) for q, _, t in TURNED]])
def test_the_words_of_a_clarification_are_never_offered_as_a_missing_fact(question: str, note: str) -> None:
    assert _read(question + note).facts == ()
    # The reader adds nothing to what the span path alone asks.
    assert span_evidence_path.request(question + note, WEATHER) == span_path.request(question + note, WEATHER)


ORDERS = _checked(binding(52))
assert isinstance(ORDERS, RelatedRelease)
DONE = next(code for name, code in ORDERS.detail.states if name == "Completed")
DROPPED = next(code for name, code in ORDERS.detail.states if name == "Cancelled")
OPERATIONS = [
    detail(1, "2024-01-01", DONE, "Spindle", 30, 100),
    detail(1, "2024-01-09", DROPPED, "Spindle", 30, 100),
    detail(1, "2024-02-20", DONE, "Pulley", 30, 100),
    detail(2, "2024-01-02", DONE, "Pulley", 30, 100),
    detail(2, "2024-01-03", DONE, "Pulley", 30, 100),
    detail(2, "2024-01-04", DROPPED, "Piston", 30, 100),
    detail(3, "2024-01-05", DONE, "Piston", 30, 100),
    detail(4, "2024-01-01", DONE, "Spindle", 30, 100),
    detail(4, "2024-06-01", DONE, "Spindle", 30, 100),
    detail(4, "2024-06-02", DONE, "Spindle", 30, 100),
    detail(4, "2024-06-03", DONE, "Spindle", 30, 100),
    detail(5, "2024-01-01", DONE, "Elsewhere", 30, 100),
    detail(5, "2024-03-01", DONE, "Piston", 30, 100),
    detail(7, "2024-01-01", DONE, "Piston", 30, 100),
]
OWNERS = [
    parent(1, "2023-12-01", 500, "Basin"),
    parent(2, "2023-12-01", 500, "Orchard"),
    parent(3, "2023-12-01", 500, "Heath"),
    parent(4, "2023-12-01", 500, "Nowhere"),
    parent(5, "2023-12-01", 500, "Basin"),
    parent(6, "2023-12-01", 500, "Basin"),
]
RELEASED = {p["entity"] for p in OWNERS if p["region"] in ORDERS.permitted_zones}
VISIBLE = [x for x in OPERATIONS if x["area"] in ORDERS.detail.permitted_areas and x["entity"] in RELEASED]


def _order_figure(question: str) -> int:
    found = span_evidence.read(question, ORDERS)
    assert found.stage == "single", (question, found.reason)
    (option,) = found.options
    assert screen(option.sql, ORDERS) is None
    return execute(option.sql, ORDERS, OPERATIONS, OWNERS)


def test_the_new_plans_see_only_the_released_rows_of_a_parent_and_its_details() -> None:
    per = _per_station(VISIBLE)
    best = max(len(rows) for rows in per.values())
    tied = [k for k, rows in per.items() if len(rows) == best]
    assert len(tied) > 1
    by_order = (
        "For the work order with the most operations (if work orders tie, the one with the lowest work "
        "order id), how many of its operations are Completed?"
    )
    assert _order_figure(by_order) == sum(1 for x in per[min(tied)] if x["status"] == DONE)
    counts = _per_place(VISIBLE)
    top = max(counts.values())
    place = min(p for p in counts if counts[p] == top)
    by_place = (
        "In the workshop with the most operations, how many operations are Completed? If workshops tie, "
        "take the first alphabetically."
    )
    assert _order_figure(by_place) == sum(1 for x in VISIBLE if x["area"] == place and x["status"] == DONE)
    gap = "What is the longest gap, in days, between two consecutive operation days of the same work order?"
    assert _order_figure(gap) == max(g for rows in per.values() for g in _gaps(rows))
    assert max(g for rows in per.values() for g in _gaps(rows)) != max(
        g for rows in _per_station(OPERATIONS).values() for g in _gaps(rows)
    )
    never = "How many work orders have at least one Completed operation but never a Cancelled operation?"
    kept = [
        k
        for k, rows in per.items()
        if any(x["status"] == DONE for x in rows) and not any(x["status"] == DROPPED for x in rows)
    ]
    assert _order_figure(never) == len(kept) and 0 < len(kept) < len(per)
    without = "How many work orders have never had a Cancelled operation?"
    clean = [k for k in RELEASED if not any(x["status"] == DROPPED for x in per.get(k, []))]
    assert _order_figure(without) == len(clean) and len(clean) > len(kept)
