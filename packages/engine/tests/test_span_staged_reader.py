"""The staged reader on the weather and maintenance fixtures, class by class.

Each read question is checked three ways on hand-built rows: the number worked out by hand, the
admitted statement run in SQLite, and the specification evaluated directly in Python. The rows
are directed: the nearest other readings (no stage, the bound on rows instead of entities, a
missing zero area, the other end of a span) give other numbers, shown by asking those readings in
their own words. Rows outside the release (the network Mesa, the region Nowhere) are present and
must not count.

A mutation that drops a sentence, contradicts the calculation or adds an unread sentence must
leave no plan.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.scoped_draft import _checked
from trial import span_staged
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_staged_eval import detail, execute, parent, reference

WEATHER = _checked(binding(53))
MAINTENANCE = _checked(binding(52))


def _jan(day: int) -> str:
    return f"2024-01-{day:02d}"


def value(q: str, r, details: list[dict], parents: list[dict] | None = None) -> int:
    """The number of a read question, the same from the statement and from the specification."""
    found = span_staged.read(q, r)
    assert found.stage == "plan", (found.stage, found.reason)
    assert found.spec is not None
    assert screen(found.sql, r) is None
    ran = execute(found.sql, r, details, parents)
    assert ran == reference(found.spec, r, details, parents)
    return ran


def unread(q: str, r) -> str:
    """Why a question has no plan."""
    found = span_staged.read(q, r)
    assert found.stage in ("refused", "none"), found.typed
    assert found.typed is None or found.sql == ""
    return found.reason


# Station sums: 1 is 2100, 2 is 2000, 3 is 1500, 4 is 2500 (its Leak check is in Mesa).
STAGED = [
    detail(1, _jan(1), "W", "Dune", 0, 1500),
    detail(1, _jan(2), "W", "Dune", 0, 600),
    detail(1, _jan(3), "W", "Marsh", 0, 0),
    detail(1, _jan(4), "D", "Dune", 0, 0),
    detail(2, _jan(1), "W", "Ridge", 0, 2000),
    detail(3, _jan(1), "W", "Ridge", 0, 3000),
    detail(3, _jan(2), "V", "Ridge", 0, -1500),
    detail(4, _jan(1), "V", "Prairie", 0, 2500),
    detail(4, _jan(2), "W", "Mesa", 0, 0),
]
DEFINE = "For each weather station, add up the adjustment cents of all its checks; "
SIGN = "credits are negative and lower the sum. "
KEEP = "Keep the stations whose sum is strictly above 2000 cents. "
ASK = "Among the kept stations, how many Leak checks are there? "
TAIL = "Count every check row. Answer 0 if no station is kept."


def test_a_staged_selection_counts_rows_of_the_kept_entities() -> None:
    assert value(DEFINE + SIGN + KEEP + ASK + TAIL, WEATHER, STAGED) == 3


def test_the_rows_separate_the_staged_reading_from_its_neighbours() -> None:
    every = "How many Leak checks are there?"
    on_rows = "How many Leak checks have adjustment_cents strictly above 2000?"
    loose = DEFINE + SIGN + "Keep the stations whose sum is at least 2000 cents. " + ASK
    entities = DEFINE + KEEP + "How many of the kept stations have at least one Leak check?"
    kept = DEFINE + KEEP + "How many stations are kept?"
    swapped = DEFINE + KEEP + "Among the kept stations, how many Drift checks are there?"
    assert value(every, WEATHER, STAGED) == 5
    assert value(on_rows, WEATHER, STAGED) == 1
    assert value(loose, WEATHER, STAGED) == 4
    assert value(entities, WEATHER, STAGED) == 1
    assert value(kept, WEATHER, STAGED) == 2
    assert value(swapped, WEATHER, STAGED) == 1


def test_a_second_stage_may_sum_a_measure_with_a_row_bound() -> None:
    rows = [
        detail(1, _jan(1), "D", "Dune", 0),
        detail(1, _jan(2), "D", "Dune", 0),
        detail(1, _jan(3), "W", "Dune", 7),
        detail(1, _jan(4), "W", "Dune", 0),
        detail(1, _jan(5), "W", "Dune", -2),
        detail(2, _jan(1), "D", "Marsh", 0),
        detail(2, _jan(2), "W", "Marsh", 100),
    ]
    q = (
        "First, for each weather station, count its Drift checks. Second, keep the stations whose count is "
        "at least 2. Among the kept stations, what is the total reading_count of Leak checks whose "
        "reading_count is strictly greater than 0?"
    )
    assert value(q, WEATHER, rows) == 7


@pytest.mark.parametrize(
    "q",
    [
        DEFINE + SIGN + ASK,  # the keeping sentence is dropped
        KEEP + ASK,  # the quantity is dropped
        DEFINE + ASK + KEEP,  # the answer before the stage it names
        DEFINE + KEEP + "How many Leak checks are there?",  # the answer ignores the stage
        DEFINE + SIGN + "Ignore credits. " + KEEP + ASK,  # an unread sentence
        DEFINE + KEEP + ASK + "Count each station once.",  # rows are counted, not stations
        DEFINE + "Keep the stations whose sum is strictly above 2000 cents (2000 itself counts). " + ASK,
        DEFINE + "Keep the stations whose sum is at least 2000 cents; exactly 2000 does not count. " + ASK,
        DEFINE + "Keep the stations whose count is strictly above 2000. " + ASK,  # the sum is no count
        DEFINE + "Keep the stations whose sum is strictly above 2000 readings. " + ASK,  # another unit
        DEFINE + "negative reading counts lower the sum. " + KEEP + ASK,  # another field's sign
        DEFINE + KEEP + ASK + "Answer 0 if no station qualifies for the bonus.",
    ],
)
def test_a_mutated_staged_question_has_no_plan(q: str) -> None:
    unread(q, WEATHER)


WINDOW = [
    detail(1, _jan(4), "V", "Dune", 100),
    detail(1, _jan(5), "V", "Dune", 1),
    detail(2, _jan(10), "D", "Marsh", 2, 0, True),
    detail(2, _jan(12), "D", "Marsh", -4),
    detail(3, _jan(20), "W", "Ridge", 8),
    detail(3, _jan(21), "W", "Ridge", 1000),
    detail(3, _jan(12), "W", "Mesa", 50),
]
LOOK = "Looking only at checks made "
REST = " and not marked with the exact hold marker, what is the sum of reading_count?"


def test_a_literal_date_window_keeps_its_stated_ends() -> None:
    both = LOOK + "from 5 January 2024 to 20 January 2024, both days included," + REST
    assert value(both + " Negative readings lower the sum.", WEATHER, WINDOW) == 5
    assert value(LOOK + "from 2024-01-05 to 2024-01-20, both days included," + REST, WEATHER, WINDOW) == 5
    assert value(LOOK + "from January 5, 2024 to January 20, 2024" + REST, WEATHER, WINDOW) == 5
    assert (
        value(LOOK + "from 5 January 2024 to 20 January 2024, both days excluded," + REST, WEATHER, WINDOW)
        == -4
    )
    assert value(LOOK + "on or after 5 January 2024 and before 20 January 2024" + REST, WEATHER, WINDOW) == -3
    assert (
        value(
            LOOK + "between 5 January 2024 and 20 January 2024 (inclusive at both ends)" + REST,
            WEATHER,
            WINDOW,
        )
        == 5
    )
    assert (
        value(
            LOOK + "after 2024-01-05 and before 2024-01-20, with both of those days excluded," + REST,
            WEATHER,
            WINDOW,
        )
        == -4
    )
    assert value("How many checks were made on 2024-01-12?", WEATHER, WINDOW) == 1


@pytest.mark.parametrize(
    "q",
    [
        "How many checks were made between 5 January 2024 and 20 January 2024?",  # ends not stated
        "How many checks were made after 5 January 2024 and before 20 January 2024, both days included?",
        "How many checks were made on or after 5 January 2024 and on or before 20 January 2024, both days "
        "excluded?",
        "How many checks were made from 20 January 2024 to 5 January 2024?",  # an empty window
        "How many checks were made since 5 January 2024?",
        "How many checks were made from 5 January 2024 to 20 January 2024 in the old calendar?",
    ],
)
def test_an_unstated_or_contradicted_window_has_no_plan(q: str) -> None:
    unread(q, WEATHER)


BOUND = [
    detail(1, _jan(1), "E", "Dune", 10, 100),
    detail(1, _jan(2), "E", "Dune", 12, -30),
    detail(2, _jan(1), "E", "Marsh", 9, 1000),
    detail(2, _jan(2), "D", "Marsh", 10, 7),
    detail(3, _jan(1), "D", "Ridge", 11, 0),
    detail(3, _jan(2), "E", "Mesa", 50, 5000),
]


def test_a_row_bound_on_a_measure_names_its_column() -> None:
    q = (
        "What is the total adjustment_cents over Power fault checks whose reading_count is 10 or more "
        "(10 itself counts)?"
    )
    assert value(q, WEATHER, BOUND) == 70
    assert value(q.replace("10 or more (10 itself counts)", "strictly above 10"), WEATHER, BOUND) == -30
    assert value("What is the total adjustment_cents over Power fault checks?", WEATHER, BOUND) == 1070
    counted = (
        "How many diagnosis_code Drift checks have a reading_count of at least 10 "
        "(inclusive, so exactly 10 counts)?"
    )
    assert value(counted + " Ties do not matter here. Return a single integer.", WEATHER, BOUND) == 2
    assert value("How many Drift checks have more than 10 readings?", WEATHER, BOUND) == 1


@pytest.mark.parametrize(
    "q",
    [
        "What is the total adjustment_cents over Power fault checks whose reading_count is 10 or more (10 "
        "itself does not count)?",
        "What is the total adjustment_cents over Power fault checks whose reading_count is strictly at "
        "least 10?",
        "What is the total adjustment_cents over Power fault checks whose reading_count is above 10 cents?",
        "How many Drift checks have a reading_count of at least 10? Exactly 11 counts.",  # no bound on 11
        "How many Drift checks have a reading_count of at least 10? Count each station once.",
    ],
)
def test_a_contradicted_row_bound_has_no_plan(q: str) -> None:
    unread(q, WEATHER)


# Stations with a Passed check: Dune 2 (four rows), Marsh 1, Ridge 0, Prairie 3, Estuary 0; five
# stations in Mesa, outside the release.
SPREAD = [
    detail(1, _jan(1), "V", "Dune"),
    detail(1, _jan(2), "V", "Dune"),
    detail(1, _jan(3), "V", "Dune"),
    detail(2, _jan(1), "V", "Dune"),
    detail(3, _jan(1), "V", "Marsh"),
    detail(4, _jan(1), "D", "Ridge"),
    detail(5, _jan(1), "V", "Prairie"),
    detail(6, _jan(1), "V", "Prairie"),
    detail(7, _jan(1), "V", "Prairie"),
    *(detail(10 + n, _jan(1), "V", "Mesa") for n in range(5)),
]
PER_NETWORK = "Count, for each network, the stations with at least one Passed check there. "
GAP = "What is the gap between the largest and the smallest of these counts? "
FILL = "Include every network, with 0 when it has none."


def test_a_spread_counts_every_permitted_area_with_zero() -> None:
    assert value(PER_NETWORK + GAP + FILL, WEATHER, SPREAD) == 3
    assert value(PER_NETWORK + GAP, WEATHER, SPREAD) == 3
    # Rows instead of stations give another number.
    rows = "Count, for each network, the Passed checks. " + GAP
    assert value(rows, WEATHER, SPREAD) == 4
    # With a station in every network the smallest count is a real one.
    full = [*SPREAD, detail(4, _jan(2), "V", "Ridge"), detail(8, _jan(1), "V", "Estuary")]
    assert value(PER_NETWORK + GAP + FILL, WEATHER, full) == 2


def test_a_spread_in_one_clause_and_a_choice_of_two_states() -> None:
    rows = [
        detail(1, _jan(1), "D", "Dune"),
        detail(1, _jan(2), "W", "Dune"),
        detail(2, _jan(1), "W", "Dune"),
        detail(3, _jan(1), "D", "Marsh"),
        detail(4, _jan(1), "V", "Marsh"),
    ]
    q = (
        "How many more stations with at least one Drift or Leak check does the network with the most have "
        "than the one with the fewest?"
    )
    assert value(q, WEATHER, rows) == 2


@pytest.mark.parametrize(
    "q",
    [
        GAP,  # nothing was counted
        PER_NETWORK + "What is the difference between the highest and the lowest regional count?",
        PER_NETWORK + GAP + "Leave out every network that has none.",
        PER_NETWORK + GAP + "A network with no Drift check counts as 0.",  # other rows than counted
        PER_NETWORK + "What is the gap between the largest and the smallest of these sums?",
        PER_NETWORK + "Which network has the most?",
    ],
)
def test_a_spread_that_is_not_fully_read_has_no_plan(q: str) -> None:
    unread(q, WEATHER)


SPAN = [
    detail(1, _jan(1), "D", "Dune"),
    detail(1, _jan(1), "D", "Dune"),
    detail(1, _jan(30), "V", "Dune"),
    detail(2, _jan(3), "D", "Marsh"),
    detail(2, _jan(10), "D", "Marsh"),
    detail(2, _jan(1), "V", "Marsh"),
    detail(2, _jan(31), "V", "Marsh"),
    detail(3, _jan(5), "D", "Ridge"),
    detail(3, _jan(6), "D", "Ridge"),
    detail(3, _jan(25), "W", "Ridge"),
    detail(4, _jan(1), "D", "Mesa"),
    detail(4, _jan(29), "D", "Mesa"),
]
QUALIFY = "For every station with Drift checks on two or more different days, "
TAKE = "take the number of days from its first to its last Drift check_day. "
LARGEST = "What is the largest of these numbers? "
NONE = "Give 0 when no station qualifies."


def test_a_calendar_span_per_entity_and_its_largest() -> None:
    assert value(QUALIFY + TAKE + LARGEST + NONE, WEATHER, SPAN) == 7
    # A station with two Drift checks on one day does not qualify, and nothing left gives 0.
    assert value(QUALIFY + TAKE + LARGEST + NONE, WEATHER, SPAN[:3]) == 0
    # The span over every check of a station is another number.
    overall = (
        "For each weather station, take the number of days from its first to its last check_day. " + LARGEST
    )
    assert value(overall, WEATHER, SPAN) == 30
    smallest = QUALIFY + TAKE + "What is the smallest of these numbers?"
    assert value(smallest, WEATHER, SPAN) == 1


@pytest.mark.parametrize(
    "q",
    [
        QUALIFY + LARGEST,  # no span was defined
        QUALIFY
        + "take the number of days from its first Drift check_day to its last Leak check_day. "
        + LARGEST,
        QUALIFY + TAKE + "What is the largest of these sums?",
        QUALIFY + TAKE + LARGEST + "Count working days only.",
    ],
)
def test_a_span_that_is_not_fully_read_has_no_plan(q: str) -> None:
    unread(q, WEATHER)


# Work order 4 is in a region outside the release; work order 5 has no operation; Heath has no
# work order.
ORDERS = [
    parent(1, _jan(1), 1000, "Iron Valley"),
    parent(2, _jan(5), 500, "Iron Valley"),
    parent(3, _jan(10), 300, "Basin"),
    parent(4, _jan(2), 9999, "Nowhere"),
    parent(5, _jan(3), 200, "Orchard"),
]
OPERATIONS = [
    detail(1, _jan(11), "C", "Spindle", 0, 100),
    detail(1, _jan(20), "C", "Spindle", 0, 0),
    detail(1, _jan(2), "Q", "Spindle", 0, -200, True),
    detail(2, _jan(6), "A", "Pulley", 0, 50),
    detail(3, _jan(12), "C", "Piston", 0, 0, True),
    detail(3, _jan(11), "K", "Piston", 0, 0),
    detail(4, _jan(3), "C", "Spindle", 0, 1),
]
WAIT = (
    "For each work order with a Completed operation, take the days from its request day to its first "
    "Completed operation day. What is the longest such wait in days?"
)
REGIONS = (
    "Add up authorised cents by service region, each work order once. What is the difference between the "
    "highest and the lowest regional sum?"
)
ORDER_SUM = "For each work order, add up the charge cents of all its maintenance operations. "
ORDER_KEEP = "Keep the work orders whose sum is at most 0 cents. "


def test_a_wait_from_the_parent_day_to_the_first_matching_detail_day() -> None:
    assert value(WAIT, MAINTENANCE, OPERATIONS, ORDERS) == 10
    started = WAIT.replace("Completed", "Queued")
    assert value(started, MAINTENANCE, OPERATIONS, ORDERS) == 1


def test_parent_amounts_are_summed_once_per_parent_and_spread_over_every_region() -> None:
    # Iron Valley 1500, Basin 300, Orchard 200, Heath 0.
    assert value(REGIONS, MAINTENANCE, OPERATIONS, ORDERS) == 1500
    # With a work order in Heath the lowest region is a real one.
    assert value(REGIONS, MAINTENANCE, OPERATIONS, [*ORDERS, parent(6, _jan(1), 250, "Heath")]) == 1300


def test_a_staged_selection_over_parents_includes_parents_without_details() -> None:
    flagged = (
        "How many of the kept work orders have at least one undocumented operation? "
        "Count each work order once."
    )
    assert value(ORDER_SUM + ORDER_KEEP + flagged, MAINTENANCE, OPERATIONS, ORDERS) == 2
    # Work orders 1, 3 and 5 are kept; 5 has no operation and a sum of 0.
    assert (
        value(ORDER_SUM + ORDER_KEEP + "How many work orders are kept?", MAINTENANCE, OPERATIONS, ORDERS) == 3
    )
    budget = "Add up the authorised cents of the kept work orders, each work order once."
    assert value(ORDER_SUM + ORDER_KEEP + budget, MAINTENANCE, OPERATIONS, ORDERS) == 1500
    assert (
        value("How many work orders have no maintenance operation at all?", MAINTENANCE, OPERATIONS, ORDERS)
        == 1
    )


@pytest.mark.parametrize(
    "q",
    [
        ORDER_SUM
        + ORDER_KEEP
        + "How many of the kept work orders have at least one undocumented operation? "
        + "Count every operation row.",
        ORDER_SUM + "How many work orders are kept?",
        REGIONS + " Count each maintenance operation once.",
        WAIT + " Use working days only.",
        "Add up authorised cents by workshop, each work order once. What is the difference between the "
        "highest and the lowest of these sums?",
    ],
)
def test_a_parent_question_that_is_not_fully_read_has_no_plan(q: str) -> None:
    unread(q, MAINTENANCE)


def test_a_parent_quantity_is_refused_on_a_release_without_a_parent() -> None:
    q = (
        "For each weather station, take the days from its request day to its first Drift check day. "
        "What is the longest such wait?"
    )
    unread(q, WEATHER)


def test_the_reading_is_the_same_for_every_spelling_of_spaces_and_case_of_closed_words() -> None:
    q = DEFINE + SIGN + KEEP + ASK + TAIL
    first = span_staged.read(q, WEATHER)
    second = span_staged.read(q.replace("Keep the", "KEEP   the"), WEATHER)
    assert first.stage == second.stage == "plan"
    assert first.typed == second.typed
