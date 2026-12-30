"""Clarifications read by their structure, the plan shapes beside them, and missing facts.

A form keeps a plan only when what it says is true of that plan. Each form is tried on a plan it
is true of and on a plan it is false of, and a form with a word outside its structure refuses the
question. Every figure is computed here from the rows, never typed in.
"""

from __future__ import annotations

from collections import Counter

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import _checked
from tests.test_span_evidence_clauses import (
    AT_LEAST,
    DRIFT,
    DRIFTS,
    FILLED,
    FIRST,
    GAP,
    LAST,
    LEAK,
    LEFT_OUT,
    PLACES,
    ROW_COUNT,
    ROWS,
    SEEN,
    SPREAD,
    STATION_COUNT,
    SUM,
    SUM_POSITIVE,
    TOP,
    WEATHER,
)
from trial import span_evidence
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_staged_eval import detail, execute, parent

ORDERS = _checked(binding(52))
assert isinstance(ORDERS, RelatedRelease)
ZONES = ORDERS.permitted_zones
DONE = next(code for name, code in ORDERS.detail.states if name == "Completed")
OPEN = next(code for name, code in ORDERS.detail.states if name == "Queued")
PARENTS = [
    parent(1, "2024-01-01", 5000, "Basin"),
    parent(2, "2024-01-02", -700, "Basin"),
    parent(3, "2024-01-03", 900, "Orchard"),
    parent(4, "2024-01-04", 100, "Heath"),
    parent(5, "2024-01-05", 4000, "Heath"),
    parent(6, "2024-01-06", 9999, "Nowhere"),
]
DETAILS = [
    detail(1, "2024-02-01", DONE, "Spindle", 30, 4000),
    detail(1, "2024-02-02", DONE, "Pulley", 20, 1500),
    detail(2, "2024-02-03", OPEN, "Spindle", 10, -900),
    detail(3, "2024-02-04", DONE, "Piston", 60, 800),
    detail(4, "2024-02-05", DONE, "Spindle", 5, 250),
    detail(4, "2024-02-06", OPEN, "Pulley", 5, -100),
    detail(6, "2024-02-07", DONE, "Spindle", 5, 50000),
]
OWNERS = {p["entity"]: p for p in PARENTS if p["region"] in ZONES}
CHARGED = {k: sum(x["cents"] for x in DETAILS if x["entity"] == k) for k in OWNERS}


def _read(question: str) -> span_evidence.Evidence:
    return span_evidence.read(question, WEATHER)


def _figure(question: str) -> int:
    found = _read(question)
    assert found.stage == "single", (question, found.reason)
    (option,) = found.options
    assert screen(option.sql, WEATHER) is None
    return execute(option.sql, WEATHER, ROWS)


def _orders(question: str) -> int:
    found = span_evidence.read(question, ORDERS)
    assert found.stage == "single", (question, found.reason)
    (option,) = found.options
    assert screen(option.sql, ORDERS) is None
    return execute(option.sql, ORDERS, DETAILS, PARENTS)


def _refused(question: str) -> bool:
    found = _read(question)
    return found.stage == "refused" and not found.options


def _stations(rows: list[dict]) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = {}
    for x in rows:
        out.setdefault(x["entity"], []).append(x)
    return out


NEVER = "How many weather stations have at least one Drift check but never a Leak check?"
MORE = "How many weather stations have more Drift checks than Leak checks?"
# Station 1 has more Drift than Leak checks, station 2 fewer, station 3 as many, and the
# networks differ in their totals: Dune 250 with two checks, Marsh -400 with three, Ridge 250.
MIXED = [
    detail(1, "2024-03-01", DRIFT, "Dune", 4, 300),
    detail(1, "2024-03-02", DRIFT, "Dune", 4, -50),
    detail(1, "2024-03-03", LEAK, "Dune", 4, 900),
    detail(2, "2024-03-04", DRIFT, "Marsh", 4, -100),
    detail(2, "2024-03-05", LEAK, "Marsh", 4, 10),
    detail(2, "2024-03-06", LEAK, "Marsh", 4, 10),
    detail(3, "2024-03-07", DRIFT, "Marsh", 4, -200),
    detail(3, "2024-03-08", LEAK, "Marsh", 4, 10),
    detail(4, "2024-03-09", DRIFT, "Marsh", 4, -100),
    detail(5, "2024-03-10", DRIFT, "Ridge", 4, 250),
]


def _mixed(question: str) -> int:
    found = _read(question)
    assert found.stage == "single", (question, found.reason)
    return execute(found.options[0].sql, WEATHER, MIXED)


# --- the empty-set rule ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "tail",
    [
        " If no check qualifies under these rules, report 0.",
        " Where nothing matches, say 0.",
        " Return 0 when there are no such checks.",
        " If no Drift check exists at all, the answer is 0.",
        " If the filtered list ends up with no rows, give 0.",
        " The answer is 0 if none remain.",
    ],
)
def test_an_empty_set_rule_agrees_with_a_plan_that_gives_zero_on_nothing(tail: str) -> None:
    assert _figure(ROW_COUNT + tail) == len(DRIFTS)
    assert execute(_read(ROW_COUNT + tail).options[0].sql, WEATHER, []) == 0


@pytest.mark.parametrize(
    "tail",
    [
        " If no Leak check exists, the answer is 0.",
        " If no check has more than 5 readings, the answer is 0.",
        " If no check qualifies, the answer is 1.",
        " If no check qualifies, the answer is not 0.",
        " If no supervisor signed, the answer is 0.",
        " If no check is urgent, the answer is 0.",
        " If no check is overdue yet, the answer is 0.",
        " If no check qualifies except a Leak, the answer is 0.",
    ],
)
def test_an_empty_set_rule_with_content_the_plan_lacks_or_another_result_is_refused(tail: str) -> None:
    assert _refused(ROW_COUNT + tail)


def test_an_empty_set_rule_naming_one_side_of_a_difference_is_refused() -> None:
    counts = Counter(x["area"] for x in DRIFTS)
    assert _figure(GAP + " If neither Dune nor Marsh has any, answer 0.") == counts["Dune"] - counts["Marsh"]
    assert _refused(GAP + " If Marsh has none, answer 0.")
    # With no Drift check in Marsh the plan gives the Dune count, which is not 0.
    option = _read(GAP).options[0]
    assert execute(option.sql, WEATHER, [x for x in ROWS if x["area"] != "Marsh"]) == counts["Dune"] != 0


def test_an_empty_set_rule_naming_a_value_beside_a_bound_that_zero_meets_is_refused() -> None:
    per = _stations(SEEN)
    kept = [
        k
        for k, rows in per.items()
        if any(x["status"] == DRIFT for x in rows) and not any(x["status"] == LEAK for x in rows)
    ]
    assert _figure(NEVER + " If no station qualifies, the answer is 0.") == len(kept)
    assert _refused(NEVER + " If no station has a Leak check, the answer is 0.")
    # Without any Leak check the plan counts every station with a Drift check, which is not 0.
    without = [x for x in ROWS if x["status"] != LEAK]
    assert execute(_read(NEVER).options[0].sql, WEATHER, without) != 0


def test_fewer_than_two_groups_give_zero_only_where_empty_groups_take_no_part() -> None:
    tail = " If fewer than two networks have Drift checks, the answer is 0."
    counts = Counter(x["area"] for x in DRIFTS)
    assert _figure(SPREAD + LEFT_OUT + tail) == max(counts.values()) - min(counts.values())
    assert _refused(SPREAD + FILLED + tail)
    one = [x for x in ROWS if x["area"] == "Dune"]
    assert execute(_read(SPREAD + LEFT_OUT).options[0].sql, WEATHER, one) == 0
    assert execute(_read(SPREAD + FILLED).options[0].sql, WEATHER, one) != 0


def test_a_level_result_stated_as_zero_agrees_with_a_difference_only() -> None:
    counts = Counter(x["area"] for x in DRIFTS)
    assert _figure(GAP + " If they recorded the same number, answer 0.") == counts["Dune"] - counts["Marsh"]
    assert _refused(ROW_COUNT + " If they recorded the same number, answer 0.")


# --- the form of the answer -----------------------------------------------------------------------
def test_the_form_of_the_answer_is_read_inside_the_question() -> None:
    assert _figure("How many Drift checks are there, as a single integer?") == len(DRIFTS)
    assert _figure("How many Drift checks are there as an integer?") == len(DRIFTS)
    assert _figure("Report the number of Drift checks as a whole number of checks.") == len(DRIFTS)
    assert _refused("Report the number of Drift checks as a whole number of stations.")


def test_a_non_negative_answer_agrees_only_with_a_plan_that_cannot_go_below_zero() -> None:
    counts = Counter(x["area"] for x in DRIFTS)
    spread = SPREAD[:-1] + ", as a non-negative integer?" + FILLED
    assert _figure(spread) == max(counts.values()) - min(counts[p] for p in PLACES)
    assert _figure(ROW_COUNT[:-1] + ", as a non-negative integer?") == len(DRIFTS)
    assert _refused(GAP[:-1] + ", as a non-negative integer?")
    assert _refused(SUM[:-1] + ", as a non-negative integer?")
    assert sum(x["cents"] for x in DRIFTS if x["area"] == "Marsh") < 0, "a sum can be below zero"


# --- the sign, restated ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "question",
    [
        "What is the signed total adjustment cents of Drift checks?",
        SUM[:-1] + ", exactly as stored?",
        SUM[:-1] + " as they are recorded?",
        SUM[:-1] + ", with corrections included?",
        SUM[:-1] + ", with corrections subtracted?",
        SUM[:-1] + " considering signed values?",
        SUM + " Credits lower the total.",
        SUM + " Credits reduce the total.",
    ],
)
def test_a_restated_sign_agrees_with_a_plain_sum(question: str) -> None:
    assert _figure(question) == sum(x["cents"] for x in DRIFTS)


@pytest.mark.parametrize(
    "tail",
    [", exactly as stored?", ", with corrections included?", " considering signed values?"],
)
def test_a_restated_sign_is_refused_beside_a_bound_that_leaves_amounts_below_zero_out(tail: str) -> None:
    assert _read(SUM_POSITIVE).stage == "single"
    assert _refused(SUM_POSITIVE[:-1] + tail)


# --- rows and entities ----------------------------------------------------------------------------
ROW_FORMS = [
    " Every matching row counts once.",
    " Every matching row counts.",
    " They are counted as separate rows.",
    " Count every row, even when one station has several.",
]


@pytest.mark.parametrize("tail", ROW_FORMS)
def test_a_statement_that_rows_count_agrees_with_a_count_of_rows_only(tail: str) -> None:
    assert _figure(ROW_COUNT + tail) == len(DRIFTS)
    assert _refused(STATION_COUNT + tail)


def test_a_statement_that_an_entity_counts_once_agrees_with_a_count_of_entities_only() -> None:
    tail = " A station with several Drift checks still counts once."
    assert _figure(STATION_COUNT + tail) == len({x["entity"] for x in DRIFTS})
    assert _refused(ROW_COUNT + tail)


# --- ties -----------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "tail",
    [
        " If networks tie, the gap does not change.",
        " If networks tie, the difference does not change.",
        " If two networks tie, use that tied value.",
        " A tie does not change the answer.",
    ],
)
def test_a_tie_that_changes_nothing_agrees_with_a_spread_and_not_with_a_chosen_group(tail: str) -> None:
    counts = Counter(x["area"] for x in DRIFTS)
    assert _figure(SPREAD + FILLED + tail) == max(counts.values()) - min(counts[p] for p in PLACES)
    assert _refused(TOP + tail)


def _top(pick) -> int:
    counts = Counter(x["area"] for x in DRIFTS)
    best = max(counts.values())
    place = pick(p for p in counts if counts[p] == best)
    return sum(1 for x in DRIFTS if x["area"] == place and x["flag"])


@pytest.mark.parametrize(
    ("tail", "pick"),
    [
        (" If networks tie, pick the one whose name comes first alphabetically.", min),
        (" If networks tie, take the one whose name comes first in alphabetical order.", min),
        (" If networks tie, take the one whose name comes last in alphabetical order.", max),
    ],
)
def test_a_tie_rule_by_name_is_the_rule_of_the_chosen_group(tail: str, pick) -> None:
    assert _figure(TOP + tail) == _top(pick)
    assert _top(min) != _top(max)


# --- open dimensions ------------------------------------------------------------------------------
def test_an_open_dimension_agrees_with_a_plan_that_puts_no_condition_on_it() -> None:
    assert _figure("How many checks of any kind are there?") == len(SEEN)
    assert _figure("How many checks are there, whatever their diagnosis code?") == len(SEEN)
    assert _figure(ROW_COUNT[:-1] + ", regardless of reading count?") == len(DRIFTS)
    assert _figure(ROW_COUNT[:-1] + ", over all days?") == len(DRIFTS)
    assert _refused(ROW_COUNT[:-1] + ", whatever their diagnosis code?")
    assert _refused("How many Drift checks of any kind are there?")
    assert _refused(AT_LEAST[:-1] + ", regardless of reading count?")
    assert _refused("How many Drift checks are there on or after 5 January 2024, over all days?")


def test_within_that_place_only_restates_the_chosen_group() -> None:
    question = (
        "Which network has the most Drift checks? Within that network only, how many Drift checks have "
        "the exact hold marker?"
    )
    assert _read(question).stage in ("refused", "none")  # the first sentence asks for a name
    stated = "Take the network with the most Drift checks." + FIRST
    stated += " Within that network only, how many Drift checks have the exact hold marker?"
    assert _figure(stated) == _top(min)


# --- a difference below zero, and two quantities that are level -------------------------------------
def test_the_place_that_makes_a_difference_negative_is_the_one_subtracted() -> None:
    counts = Counter(x["area"] for x in DRIFTS)
    assert (
        _figure(GAP + " If Marsh recorded more, give a negative number.") == counts["Dune"] - counts["Marsh"]
    )
    assert _refused(GAP + " If Dune recorded more, give a negative number.")
    assert _refused(GAP + " If Marsh never recorded more, give a negative number.")


def test_level_quantities_count_or_not_as_the_comparison_says() -> None:
    per = _stations(SEEN)

    def more(rows: list[dict]) -> int:
        return sum(x["status"] == DRIFT for x in rows) - sum(x["status"] == LEAK for x in rows)

    assert any(more(rows) == 0 for rows in per.values()), "the rows hold a station where both are level"
    assert _figure(MORE) == sum(1 for rows in per.values() if more(rows) > 0)
    excluded = " A station with equal numbers of Drift and Leak checks does not count."
    assert _figure(MORE + excluded) == sum(1 for rows in per.values() if more(rows) > 0)
    assert _refused(MORE + " A station with equal numbers of Drift and Leak checks counts.")


# --- an unknown word still refuses ------------------------------------------------------------------
@pytest.mark.parametrize(
    "tail",
    [
        " Every matching row obviously counts once.",
        " Credits partly reduce the total.",
        " If networks tie, the gap hardly changes.",
        " The answer is 0 if no check qualifies, roughly.",
        " Whatever their tricky diagnosis code.",
    ],
)
def test_a_form_with_a_word_outside_its_structure_refuses_the_question(tail: str) -> None:
    for base in (ROW_COUNT, SUM, SPREAD + FILLED):
        assert _refused(base + tail)


# --- plan shapes ----------------------------------------------------------------------------------
def test_places_kept_by_a_bound_on_their_total_then_a_count_over_their_rows() -> None:
    question = (
        "For each network, add up the adjustment cents of its checks. Looking only at the networks whose "
        "total is above zero, how many checks were recorded at those networks?"
    )
    totals = Counter()
    for x in SEEN:
        totals[x["area"]] += x["cents"]
    kept = {p for p in totals if totals[p] > 0}
    assert 0 < len(kept) < len(totals)
    assert _figure(question) == sum(1 for x in SEEN if x["area"] in kept)


def test_an_entity_with_more_rows_of_one_state_than_of_another_is_kept() -> None:
    def lead(rows: list[dict]) -> int:
        seen = Counter(x["status"] for x in rows)
        return seen[DRIFT] - seen[LEAK]

    per = _stations(MIXED)
    more = [k for k, rows in per.items() if lead(rows) > 0]
    fewer = [k for k, rows in per.items() if lead(rows) < 0]
    assert _mixed(MORE) == len(more) and _mixed(MORE.replace("more", "fewer")) == len(fewer)
    assert len(more) != len(fewer) and 0 < len(fewer)
    assert _figure(MORE) == sum(1 for rows in _stations(SEEN).values() if lead(rows) > 0)


def test_a_difference_between_two_states_subtracts_the_one_named_second() -> None:
    question = "How many more Drift checks than Leak checks are there in the Ridge network?"
    ridge = Counter(x["status"] for x in SEEN if x["area"] == "Ridge")
    assert _figure(question) == ridge[DRIFT] - ridge[LEAK]
    swapped = "How many more Leak checks than Drift checks are there in the Ridge network?"
    assert _figure(swapped) == ridge[LEAK] - ridge[DRIFT] != _figure(question)


def _top_by_sum(extreme, pick) -> int:
    drifts = [x for x in MIXED if x["status"] == DRIFT]
    totals: dict[str, int] = {}
    for x in drifts:
        totals[x["area"]] = totals.get(x["area"], 0) + x["cents"]
    best = extreme(totals.values())
    place = pick(p for p in totals if totals[p] == best)
    return sum(1 for x in drifts if x["area"] == place)


def test_a_group_chosen_by_a_sum_takes_part_only_with_a_row_and_follows_the_tie_rule() -> None:
    asked = " total adjustment cents of Drift checks, how many Drift checks are there?"
    high = "In the network with the highest" + asked
    low = "In the network with the lowest" + asked
    assert _mixed(high + FIRST) == _top_by_sum(max, min)
    assert _mixed(high + LAST) == _top_by_sum(max, max)
    assert _mixed(low + FIRST) == _top_by_sum(min, min)
    assert len({_top_by_sum(max, min), _top_by_sum(max, max), _top_by_sum(min, min)}) == 3
    assert _refused(high)
    # A network without any Drift check has no total: it is never the lowest.
    only = [x for x in ROWS if not (x["status"] == DRIFT and x["area"] != "Dune")]
    option = _read(low + FIRST).options[0]
    assert execute(option.sql, WEATHER, only) == sum(1 for x in only if x["status"] == DRIFT)
    assert execute(option.sql, WEATHER, []) == 0


def test_a_total_compared_with_the_parent_amount_keeps_the_entity() -> None:
    above = "How many work orders have a total charge greater than their authorised cents?"
    below = "How many work orders have a total charge less than their own authorised cents?"
    assert _orders(above) == sum(1 for k, p in OWNERS.items() if CHARGED[k] > p["budget"])
    assert _orders(below) == sum(1 for k, p in OWNERS.items() if CHARGED[k] < p["budget"])
    assert _orders(above) != _orders(below) and _orders(above) > 0
    # A work order without operations has a total of 0, which is below its authorised cents.
    assert CHARGED[5] == 0 < OWNERS[5]["budget"]
    assert _orders(below + " A work order without operations has a total of 0.") == _orders(below)
    left_out = span_evidence.read(below + " A work order without operations is left out.", ORDERS)
    assert left_out.stage == "refused"
    counts = "How many work orders have more Completed operations than Queued operations?"
    kept = [
        k
        for k in OWNERS
        if sum(x["entity"] == k and x["status"] == DONE for x in DETAILS)
        > sum(x["entity"] == k and x["status"] == OPEN for x in DETAILS)
    ]
    assert _orders(counts) == _orders(counts + " A work order without operations is left out.") == len(kept)


def test_a_parent_amount_per_region_is_added_once_per_parent() -> None:
    regions = dict.fromkeys(ZONES, 0)
    for p in OWNERS.values():
        regions[p["region"]] += p["budget"]
    filled = " A service region with no work orders counts as 0."
    spread = (
        "Add up the authorised cents of the work orders in each service region, each work order once. "
        "What is the difference between the highest and the lowest regional total?"
    )
    assert _orders(spread + filled) == max(regions.values()) - min(regions.values())
    largest = "What is the largest total authorised cents of any service region?"
    assert _orders(largest + filled) == max(regions.values())
    found = span_evidence.read(largest, ORDERS)
    assert found.stage == "refused", "an empty region has no stated value"
    # Operations do not multiply the amount: work order 1 has two and is added once.
    assert sum(1 for x in DETAILS if x["entity"] == 1) == 2


# --- missing facts --------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "question",
    [
        "What is the median reading count of Drift checks?",
        "How many weather stations had three consecutive Drift checks?",
        "Sort the networks by their number of checks and give the count of the third one.",
        "How many checks of each kind were there on the busiest day?",
        "How many days does the longest streak of Drift checks span?",
        "How many checks is every matching row treated as?",
        "How many Passed diagnoses were recorded after the latest Leak?",
    ],
)
def test_a_calculation_the_family_cannot_express_names_no_missing_fact(question: str) -> None:
    found = _read(question)
    assert found.stage == "refused" and found.facts == ()


@pytest.mark.parametrize(
    ("question", "fact"),
    [
        ("How many checks were done by a technician with more than 5 years of experience?", "experience"),
        ("How many weather stations stand above 1000 metres of elevation?", "elevation"),
        ("What is the total repair cost in dollars of Drift checks?", "repair"),
        ("How many checks were approved by a supervisor?", "supervisor"),
    ],
)
def test_a_condition_or_quantity_the_release_cannot_supply_is_named(question: str, fact: str) -> None:
    found = _read(question)
    assert found.stage == "refused" and any(fact in phrase for phrase in found.facts), found.facts
