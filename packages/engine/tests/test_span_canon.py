"""Canonical operator clauses. Pure text; no release, model or data."""

import pytest

from trial.span_canon import Canon, canonical


def test_how_many_more_a_than_b_is_a_difference():
    found = canonical("How many more Tinted treatments than Rinsed treatments were recorded at Amber?")
    assert found == Canon(
        "How many Tinted treatments minus Rinsed treatments were recorded at Amber?",
        "comparative",
        False,
        ("how many", "more", "than"),
    )


@pytest.mark.parametrize("word", ["fewer", "less"])
def test_fewer_or_less_takes_the_second_operand_as_minuend(word):
    found = canonical(f"How many {word} Rinsed treatments than Tinted treatments were recorded?")
    assert found.question == "How many Rinsed treatments minus Tinted treatments were recorded?"
    assert found.rule == "comparative" and found.reverse
    assert found.evidence == ("how many", word, "than")


def test_how_much_more_keeps_every_other_word_in_place():
    q = (
        "How much more dye cost did Rinsed treatments have than Fixed treatments "
        "in fabric batches with at least 2 Tinted treatments?"
    )
    found = canonical(q)
    assert found.question == (
        "How much dye cost did Rinsed treatments have minus Fixed treatments "
        "in fabric batches with at least 2 Tinted treatments?"
    )
    assert not found.reverse


@pytest.mark.parametrize(
    "q,word,verb",
    [
        (
            "How many weather stations had a count of Drift checks that exceeded the count of Leak checks?",
            "more",
            "exceeded",
        ),
        (
            "How many weather stations had a number of Drift checks greater than the number of Leak checks?",
            "more",
            "greater than",
        ),
        (
            "How many weather stations had a count of Leak checks that fell below the count of Drift checks?",
            "fewer",
            "fell below",
        ),
    ],
)
def test_a_count_compared_with_a_count_is_a_comparison_of_the_written_operands(q, word, verb):
    found = canonical(q)
    a, b = ("Drift", "Leak") if word == "more" else ("Leak", "Drift")
    assert found.question == f"How many weather stations had {word} {a} checks than {b} checks?"
    assert found.rule == "counts" and not found.reverse
    assert found.evidence == ("count of", verb, "count of")


@pytest.mark.parametrize(
    "q",
    [
        # A comparison of each entity is a test, never a difference: a noun stands between.
        "How many fabric batches had more Tinted treatments than Rinsed treatments?",
        "What is the total dye cost of Tinted treatments minus Rinsed treatments?",
        "How many Tinted treatments cost more than 5000 cents?",
        # A count compared with a number is a bound, not a comparison of two counts.
        "How many weather stations had a count of Drift checks above 3?",
    ],
)
def test_other_wording_is_unchanged(q):
    assert canonical(q) == Canon(q)


@pytest.mark.parametrize(
    "q",
    [
        # "the difference between" fixes neither the order nor the sign, nor where B ends.
        "What is the difference between the number of Tinted treatments and the number of Rinsed treatments?",
        "What is the difference between Tinted treatments and Rinsed treatments at Amber?",
        # Two "than": which one closes the first operand is not written.
        "How many more Tinted treatments costing more than 100 cents than Rinsed treatments were recorded?",
        # A number after "than" is a bound, not an operand.
        "How many more than 5 Tinted treatments were recorded?",
        "How many more Tinted treatments than 5 were recorded?",
        # A second subtraction word.
        "How many more Tinted treatments than Rinsed treatments, minus Fixed treatments, were recorded?",
        # The first operand crosses a clause mark.
        "How many more Tinted treatments, at Amber, than Rinsed treatments were recorded?",
        # No second operand is written.
        "How many more Tinted treatments were recorded?",
        # A count comparison beside another comparison.
        "How many weather stations had a count of Drift checks that exceeded the count of Leak checks "
        "and more Passed checks than Leak checks?",
        # Two count comparisons.
        "How many weather stations had a count of Drift checks that exceeded the count of Leak checks "
        "and a count of Passed checks that exceeded the count of Leak checks?",
    ],
)
def test_a_partial_or_unordered_construction_raises(q):
    with pytest.raises(ValueError):
        canonical(q)


def test_only_text_is_read():
    for q in ("", "   ", None, 5):
        with pytest.raises(ValueError):
            canonical(q)  # type: ignore[arg-type]
