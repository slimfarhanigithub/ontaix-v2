"""Business operations on scoped events must preserve the identity, predicate and tie order."""

import sqlite3
from contextlib import closing

import pytest

from ontaix_engine.analytics import entity_measures as em
from trial.integer_policy import screen
from trial.integer_requests import binding, linked, release


def evaluate(sql, tables):
    with closing(sqlite3.connect(":memory:")) as db:
        for name, fields, rows in tables:
            db.execute(f"CREATE TABLE {name} ({', '.join(fields)})")
            db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' for _ in fields)})", rows)
        [[value]] = db.execute(sql.replace("memory.ops.", "")).fetchall()
        return value


def test_repeated_hits_count_one_parent_and_keep_missing_parents():
    r = linked(39)
    rows = [
        (10, 1, 1, "L", 4, 12, None, "Sable", 1),
        (11, 1, 2, "L", 2, 3, None, "Sable", 1),
        (12, 1, 2, "I", 8, 5, None, "Spruce", 1),
        (13, 2, 2, "I", 3, 6, None, "Sable", 0),
        (14, 2, 0, "I", 0, 6, None, "Sable", 1),
    ]
    tables = [
        ("consignments", r.parent_fields, [(1, 1, 20, "Canal"), (2, 1, 0, "Canal"), (3, 1, 0, "Canal")]),
        ("consignment_entries", r.detail.fields, rows),
    ]
    for op, want in [("after", 1), ("before", 1), ("empty", 1), ("places", 1), ("peak", 8)]:
        sql = em.compile_measure(em.Measure.model_validate({"op": op}), r)
        assert screen(sql, 39) is None
        assert evaluate(sql, tables) == want


@pytest.mark.parametrize(("op", "want"), [("max", 5), ("min", 19)])
def test_zero_can_win_and_signed_amount_comes_from_one_row_even_when_tied(op, want):
    r = release(40)
    rows = [
        (2, 1, 1, "H", 0, -6, None, "Park", 0),
        (1, 1, 1, "H", 0, 12, None, "Park", 0),
        (3, 1, 2, "H", 0, 99, None, "Park", 1),
        (4, 2, 1, "H", 5, 7, None, "Forum", 0),
        (5, 2, 2, "H", 6, -7, None, "Park", 1),
        (6, 2, 2, "T", 20, 42, None, "Forum", 0),
    ]
    sql = em.compile_measure(em.Measure(op=op, code="H"), r)
    assert screen(sql, 40) is None
    for sample, expected in [(rows, want), (rows[::-1], want), ([], 0)]:
        assert evaluate(sql, [("rental_sessions", r.fields, sample)]) == expected


def test_no_free_sql_unknown_code_unapproved_join_or_tampered_release():
    for plan in [
        dict(op="max"),
        dict(op="peak", code="F"),
        dict(op="places", sql="SELECT 0"),
        dict(op="min", code="H'"),
        dict(op="min", code="F"),
        dict(op="empty"),
        dict(op="after"),
    ]:
        with pytest.raises(ValueError):
            em.compile_measure(em.Measure.model_validate(plan), release(40))
    plan = em.Measure(op="places")
    with pytest.raises(ValueError):
        em.compile_measure(plan, release(38).model_copy(update={"table": "bad source"}))
    with pytest.raises(ValueError):
        em.compile_measure(plan.model_copy(update={"op": "test"}), release(38))


def test_identity_veto_precedes_a_model_proposal():
    class Never:
        def complete_json(self, system, user):
            raise AssertionError("Missing identity cannot be replaced by an available one")

    for noun, d in [("riders", 40), ("drivers", 39), ("workers", 38)]:
        question = f"How many distinct {noun} had at least two different locations?"
        result = em.propose(question, binding(d), Never())
        assert isinstance(result, em.MissingIdentity)
        assert result.subject == noun


def test_model_choice_is_a_proposal_with_independently_checked_predicates():
    class Choice:
        def __init__(self, value):
            self.value = value

        def complete_json(self, system, user):
            return self.value

    q = (
        "Find each bike's shortest Tested session. Break ties by earliest day and then smallest ID. "
        "Sum the balances in cents."
    )
    exact = Choice({"choice": "min:T"})
    match = em.propose(q, binding(40), exact)
    assert isinstance(match, em.Suggestion) and match.plan == em.Measure(op="min", code="T")
    for choice in [
        {"choice": "min:H"},
        {"choice": "max:T"},
        {"choice": "empty"},
        {"choice": "skip"},
        {"choice": "min:T", "sql": "SELECT 0"},
        {"choice": "min:T", "filter": "positive"},
    ]:
        assert em.propose(q, binding(40), Choice(choice)) is None
    for change in [" Only at Atrium.", " Exclude zero durations.", " Only positive quantities."]:
        assert em.propose(q + change, binding(40), exact) is None
    assert em.propose(q.replace("earliest", "latest"), binding(40), exact) is None
    assert em.propose(q.replace("smallest ID", "largest ID"), binding(40), exact) is None
    assert em.propose(q.replace("Tested", "Hired"), binding(40), exact) is None


@pytest.mark.parametrize(
    ("d", "choice", "question"),
    [
        (39, "after", "How many entries had a hold line after the consignment booking day?"),
        (39, "before", "Count consignments without a hold line before booking day."),
        (39, "after", "How many distinct consignments had a hold line on or after booking day?"),
        (39, "after", "Count consignments with a hold line both before and after the booking day."),
        (40, "places", "How many bikes were rented exactly two times?"),
        (40, "places", "How many bikes have exactly two distinct stations?"),
        (38, "peak", "What is the maximum total variance in cents per kiln per day?"),
        (39, "empty", "Count consignments with no hold line."),
    ],
)
def test_mismatched_comparison_grain_or_measure_never_accepted(d, choice, question):
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": choice}

    assert em.propose(question, binding(d), Fixed()) is None


def test_same_day_is_not_an_authorized_relationship():
    assert "same" not in em.options(linked(39))
    with pytest.raises(ValueError):
        em.compile_measure(em.Measure.model_validate({"op": "same"}), linked(39))


@pytest.mark.parametrize(
    ("d", "choice", "question"),
    [
        (39, "empty", "Count consignments without a manifest entry after the booking day."),
        (40, "places", "How many bikes had at least two sessions at the same station?"),
        (39, "after", "Count consignments where every entry had a hold line after the booking day."),
        (39, "after", "How many distinct manifest entries had a hold line?"),
        (40, "places", "How many distinct stations are available?"),
        (
            40,
            "max:H",
            "For each rider, choose their longest Hired bike session. Break ties by earliest day "
            "and smallest ID. Sum the balances in cents.",
        ),
        (
            40,
            "max:H",
            "For each bike pick the Hired session with the greatest balance in cents. "
            "Break ties by earliest day and smallest ID. Sum the balances in cents.",
        ),
    ],
)
def test_unsupported_noun_or_restriction_goes_to_review(d, choice, question):
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": choice}

    assert em.propose(question, binding(d), Fixed()) is None


def test_suggestion_cannot_change_release_question_or_role():
    class Fixed:
        def complete_json(self, system, user):
            return {"choice": "places"}

    q = "How many bikes have sessions at two or more stations?"
    live = release(40)
    candidate = em.propose(q, live, Fixed())
    assert isinstance(candidate, em.Suggestion)
    assert screen(em.compile_suggestion(candidate, q, live), 40) is None
    for new in [
        release(38),
        live.model_copy(update={"scope": "other"}),
        live.model_copy(update={"revision": "superseded"}),
        live.model_copy(update={"permitted_areas": ("Park",)}),
    ]:
        with pytest.raises(ValueError):
            em.compile_suggestion(candidate, q, new)
    with pytest.raises(ValueError):
        em.compile_suggestion(candidate, q + " Excluding Sundays.", live)
