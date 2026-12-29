"""The links and shapes that widen what the evidence and candidate readers read.

Each case states its question, a plain SQLite query for it and what must be listed. The listed
plans run beside the query on the populations of the breadth test (an empty population, random
populations, rows outside the permitted places, rows on and beside every number and day of the
query), and on rows built here where a tie or an empty place decides the figure.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence, span_evidence_choice
from trial.span_evidence_choice import main_content, parts
from trial.span_evidence_items import scan
from trial.span_evidence_plans import absolute, lower, unsigned
from trial.span_evidence_render import render
from trial.span_staged_eval import detail, execute, run
from trial.span_staged_spec import Rows, Spec

TEXTILE = RELEASES["textile"]
MAINTENANCE = RELEASES["maintenance"]
WEATHER = RELEASES["weather"]
S51 = "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax'))"
S53 = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
W52 = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
O52 = (
    "(SELECT o.*, w.request_day FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w "
    "ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)


def verdicts(case: Case) -> list[bool]:
    """For each listed plan, whether it agrees with the query on every population."""
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    out = []
    for option in found.options:
        ok = True
        for seed in SEEDS:
            details, parents = population(case, seed)
            want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
            ok = ok and execute(option.sql, r, details, parents) == want
        out.append(ok)
    return out


EXACT = [
    Case(
        "parent-weekday",
        "maintenance",
        "parent day",
        "How many work orders in the Basin region were requested on a Saturday or a Sunday between 1 "
        "January 2024 and 31 March 2024 (both days included)? Count each work order once.",
        "",
        f"SELECT COUNT(*) FROM {W52} WHERE service_region = 'Basin' AND request_day BETWEEN '2024-01-01' "
        "AND '2024-03-31' AND strftime('%w', request_day) IN ('0','6')",
    ),
    Case(
        "parent-window",
        "maintenance",
        "parent day",
        "How many operations were done in the Spindle workshop for work orders that were requested in "
        "March 2025? Count each operation row once, whatever its operation day. If none qualify, answer 0.",
        "",
        f"SELECT COUNT(*) FROM {O52} WHERE workshop = 'Spindle' AND request_day BETWEEN '2025-03-01' AND "
        "'2025-03-31'",
    ),
    Case(
        "parent-field",
        "maintenance",
        "parent day",
        "How many work orders have a request day in 2024? Count each work order once.",
        "",
        f"SELECT COUNT(*) FROM {W52} WHERE request_day BETWEEN '2024-01-01' AND '2024-12-31'",
    ),
    Case(
        "year-adjective",
        "weather",
        "year of a total",
        "First, for each station, add up the adjustment_cents of its checks done in 2025; credits are "
        "negative and reduce the total. Then count the stations whose 2025 total is below zero.",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {S53} WHERE check_day BETWEEN '2025-01-01' AND "
        "'2025-12-31' GROUP BY station_id HAVING SUM(adjustment_cents) < 0)",
    ),
    Case(
        "total-bound",
        "weather",
        "bound on a total",
        "First work out, for each station, the total number of readings taken across all its checks in "
        "2025. Then count how many stations have a total above 500 readings.",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {S53} WHERE check_day BETWEEN '2025-01-01' AND "
        "'2025-12-31' GROUP BY station_id HAVING SUM(reading_count) > 500)",
    ),
    Case(
        "more-than",
        "maintenance",
        "difference of two",
        "For operations done in 2025, take the net charge in cents per workshop. How many cents more is "
        "the net charge of Spindle than the net charge of Piston? If Piston is higher, give a negative "
        "number.",
        "",
        f"SELECT COALESCE(SUM(CASE WHEN workshop = 'Spindle' THEN charge_cents END), 0) - "
        f"COALESCE(SUM(CASE WHEN workshop = 'Piston' THEN charge_cents END), 0) FROM {O52} WHERE "
        "operation_day BETWEEN '2025-01-01' AND '2025-12-31'",
    ),
    Case(
        "which-of-two",
        "textile",
        "difference of two",
        "For treatments done during 2025, which dye house has the higher total dye cost in cents, Amber "
        "or Madder? Give the difference between the two totals in cents as a positive whole number.",
        "",
        f"SELECT ABS(COALESCE(SUM(CASE WHEN dye_house = 'Amber' THEN dye_cost_cents END), 0) - "
        f"COALESCE(SUM(CASE WHEN dye_house = 'Madder' THEN dye_cost_cents END), 0)) FROM {S51} WHERE "
        "treatment_day BETWEEN '2025-01-01' AND '2025-12-31'",
    ),
    Case(
        "lead",
        "weather",
        "lead over the second",
        "Which network had the most Power fault checks in 2025, and how many more such checks did it "
        "have than the network with the second most? Count each check row once. A network with no such "
        "checks counts 0.",
        "",
        "WITH n(x) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS (SELECT n.x, "
        f"(SELECT COUNT(*) FROM {S53} w WHERE w.network_name = n.x AND w.diagnosis_code = 'E' AND "
        "w.check_day BETWEEN '2025-01-01' AND '2025-12-31') AS k FROM n), o AS (SELECT k, ROW_NUMBER() "
        "OVER (ORDER BY k DESC) AS rn FROM c) SELECT (SELECT k FROM o WHERE rn = 1) - (SELECT k FROM o "
        "WHERE rn = 2)",
    ),
]


@pytest.mark.parametrize("case", EXACT, ids=[c.key for c in EXACT])
def test_a_linked_question_lists_one_exact_plan(case: Case) -> None:
    got = verdicts(case)
    assert got == [True], (case.key, got)


def test_the_parent_day_is_a_condition_of_the_parent_never_of_the_rows() -> None:
    for case in EXACT[:3]:
        for option in span_evidence_choice.read(case.question, MAINTENANCE).options:
            scope = option.spec.scope
            assert scope.opened or scope.opened_weekdays is not None, case.key
            assert not scope.days and scope.weekdays is None, case.key


def test_a_parent_day_inside_a_quantity_is_not_lowered() -> None:
    inside = Rows(opened=(("ge", "2025-01-01"),))
    spec = Spec(Rows(), "entity", None, ((("rows", inside), "ge", 1),), ("groups",))
    with pytest.raises(ValueError):
        lower(spec, MAINTENANCE)


def test_a_day_after_another_word_stays_the_row_day() -> None:
    """The parent's day word links only the conditions directly behind it."""
    question = "How many operations done in March 2025 belong to work orders requested in 2024?"
    clauses, _ = parts(question, MAINTENANCE)
    items = scan(main_content(clauses), MAINTENANCE)
    kinds = sorted(c.kind for c in items.conds)
    assert kinds == ["days", "pdays"]


def test_a_year_adjective_of_another_year_is_a_condition_of_its_own() -> None:
    question = "For each station, add up the adjustment_cents of its 2024 checks and of its checks in 2025."
    clauses, _ = parts(question, WEATHER)
    items = scan(main_content(clauses), WEATHER)
    assert len([c for c in items.conds if c.kind == "days"]) == 2


def test_the_sign_of_a_difference_of_two_is_chosen_by_a_clarification() -> None:
    signed = span_evidence_choice.read(EXACT[5].question, MAINTENANCE)
    assert [absolute(o.spec) for o in signed.options] == [False]
    unsigned = span_evidence_choice.read(EXACT[6].question, TEXTILE)
    assert [absolute(o.spec) for o in unsigned.options] == [True]
    neither_question = (
        "For the works ledger of 2025, what is the difference between the total dye cost in cents of "
        "Amber and the total dye cost in cents of Madder?"
    )
    neither = span_evidence_choice.read(neither_question, TEXTILE)
    assert span_evidence.read(neither_question, TEXTILE).stage == "refused"
    # "works ledger" binds to nothing of the release: the qualifier rule of the guard lists
    # nothing. Both signs listed without a clarification are checked in
    # test_span_evidence_qualifier_set_w.
    assert (neither.stage, neither.options, neither.reason) == ("empty", (), "unread qualifier:works")


@pytest.mark.parametrize(
    ("counts", "lead"),
    [((3, 3, 1), 0), ((4, 1, 1), 3), ((2, 0, 0), 2), ((0, 0, 0), 0), ((5, 5, 5), 0), ((1, 4, 2), 2)],
)
def test_the_lead_over_the_second_on_ties_and_empty_places(counts: tuple[int, int, int], lead: int) -> None:
    (option,) = span_evidence_choice.read(EXACT[7].question, WEATHER).options
    rows = [
        detail(n, "2025-05-05", "E", place, 1)
        for place, k in zip(("Dune", "Marsh", "Ridge"), counts, strict=True)
        for n in range(k)
    ]
    rows.append(detail(99, "2025-05-05", "D", "Prairie", 1))  # a row that is no Power fault
    assert execute(option.sql, WEATHER, rows) == lead


def test_a_stage_ordinal_with_its_comma_is_read_not_left_out() -> None:
    clauses, _ = span_evidence_choice.parts(
        "First, for each station, add up its reading_count. Second, keep only the stations whose total "
        "is above 50. Third, count them.",
        WEATHER,
    )
    assert not any(c.unread and [t.text for t in c.tokens] == ["second"] for c in clauses)


def test_a_number_said_to_count_or_not_must_agree_with_the_bound() -> None:
    agrees = "How many Drift checks have a reading count of at least 10 (10 counts, 9 does not)?"
    assert span_evidence_choice.read(agrees, WEATHER).stage == "candidates"
    contradicts = "How many Drift checks have a reading count of at least 10 (10 counts, 11 does not)?"
    assert span_evidence_choice.read(contradicts, WEATHER).stage == "empty"


def test_the_strict_reader_reads_the_parent_day_as_fully_as_before() -> None:
    """A question the strict reader reads with the parent's day: every word is accounted for."""
    found = span_evidence.read(EXACT[0].question, MAINTENANCE)
    assert found.stage == "single" and not found.residual


def test_the_new_shapes_render_apart_from_each_other_and_from_the_old() -> None:
    rows = Rows(states=frozenset({"E"}))
    gap = Spec(Rows(), None, None, (), ("gap", "rows", None, rows, "areas", "Dune", "Marsh"))
    plans = [
        gap,
        unsigned(gap),
        Spec(Rows(), "area", ("rows", rows), (), ("lead",)),
        Spec(Rows(), "area", ("rows", rows), (), ("spread",)),
        Spec(Rows(), "area", ("rows", rows), (), ("peak", "max")),
    ]
    texts = [render(p, WEATHER) for p in plans]
    assert len(set(texts)) == len(texts)
    parent = Spec(Rows(opened=(("ge", "2025-03-01"),)), "entity", None, (), ("groups",))
    assert "request_day is on or after 2025-03-01" in render(parent, MAINTENANCE)
