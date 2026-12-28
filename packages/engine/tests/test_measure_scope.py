"""Unsupported conditions must not disappear when an operation is selected."""

import pytest

from ontaix_engine.analytics import entity_terms as terms
from ontaix_engine.analytics.entity_measures import Suggestion
from trial.integer_requests import binding


class Choice:
    def __init__(self, key):
        self.key = key

    def complete_json(self, system, user):
        return {"choice": self.key}


RANK = "Sum balances in cents on each bike's longest Hired session. Earliest day then smallest ID wins."
COUNT = "How many consignments had a hold line before the booking day?"
PEAK = "What was the highest total of session minutes at a station on one day?"


@pytest.mark.parametrize(("d", "op", "q"), [(40, "max:H", RANK), (39, "before", COUNT), (40, "peak", PEAK)])
def test_supported_controls_reach_a_reviewable_operation(d, op, q):
    assert isinstance(terms.select(q, binding(d), Choice(op)), Suggestion)


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (40, "max:H", RANK.replace("Hired", "Hired or T")),
        (40, "max:H", RANK.replace("Hired", "Hired and S")),
        (40, "max:H", RANK.replace("session.", "session in February.")),
        (40, "max:H", RANK.replace("session.", "session lasting more than ten minutes.")),
        (40, "peak", PEAK.replace("session minutes", "waiting minutes")),
        (40, "peak", PEAK.replace("session minutes", "repair minutes")),
        (40, "peak", PEAK.replace("one day", "one day last month")),
        (40, "peak", PEAK.replace("session minutes", "session minutes in 2024")),
        (39, "before", COUNT.replace("had", "had at least 10 manifest entries with")),
        (39, "before", COUNT.replace("had", "had at least ten manifest entries with")),
        (39, "before", COUNT.replace("before", "at least one week before")),
        (39, "before", COUNT.replace("before", "one day before")),
        (39, "before", COUNT.replace("before", "over 30 days before")),
        (39, "before", COUNT.replace("before", "one business day before")),
        (39, "before", COUNT.replace("before", "in March before")),
        (38, "peak", "What is the highest total of broken tiles on one day at any kiln?"),
    ],
)
def test_unbound_unit_status_calendar_or_threshold_does_not_get_an_answer(d, op, q):
    assert not isinstance(terms.select(q, binding(d), Choice(op)), Suggestion)


@pytest.mark.parametrize(
    ("d", "q"),
    [
        (38, "How many different lots went through multiple kilns?"),
        (39, "Of all consignments, how many are missing from the manifest?"),
    ],
)
def test_unresolved_syntax_cannot_be_reported_as_proof_of_a_missing_field(d, q):
    result = terms.select(q, binding(d), Choice("places"))
    assert result is None


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (38, "places", "How many lots had steps at more than one kiln?"),
        (40, "places", "How many bikes visited at least 2 stations?"),
        (40, "places", "How many bikes had sessions at two or more stations?"),
        (
            39,
            "after",
            "How many consignments had at least one manifest entry with a hold line after the booking day?",
        ),
        (
            38,
            "peak",
            "What was the highest daily tile total for any one kiln, "
            "adding up the tiles from all its steps that day?",
        ),
    ],
)
def test_exact_count_location_and_quantity_operands_remain_eligible(d, op, q):
    result = terms.select(q, binding(d), Choice(op))
    assert isinstance(result, Suggestion) and result.plan == terms.em.options(binding(d))[op][0]


def test_frozen_accepted_terms_still_select_the_same_operation():
    from trial.term_study import bank

    rows = [row for row in bank() if row["expected"] in {"min:W", "peak"}]
    assert len(rows) == 2
    for row in rows:
        b = binding(row["domain"])
        result = terms.select(row["question"], b, Choice(row["expected"]))
        assert isinstance(result, Suggestion) and result.plan == terms.em.options(b)[row["expected"]][0]


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (40, "peak", PEAK.replace("session minutes", "minutes of waiting")),
        (40, "peak", PEAK.replace("session minutes", "waiting session minutes")),
        (40, "peak", PEAK.replace("one day", "one day this quarter")),
        (40, "max:H", RANK.replace("Hired", "Hired/T")),
        (40, "places", "How many bikes had at least 2 sessions at two or more stations?"),
        (39, "before", COUNT.replace("had", "had ten or more entries with")),
        (39, "before", COUNT.replace("had", "had at least one dozen entries with")),
        (39, "before", COUNT.replace("before", "two business days before")),
        (39, "before", COUNT.replace("before", "a day before")),
        (39, "before", COUNT.replace("before", "one day earlier than")),
        (39, "before", COUNT.replace("before", "on Fridays before")),
    ],
)
def test_unmodeled_qualifications_are_stopped_before_inference(d, op, q):
    class Never:
        def complete_json(self, system, user):
            pytest.fail(f"{op} cannot express all the restrictions")

    assert terms.select(q, binding(d), Never()) is None


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (40, "peak", PEAK.replace("a station", "at least two stations")),
        (40, "peak", PEAK.replace("a station", "two or more stations")),
        (40, "peak", PEAK.replace("a station", "multiple stations")),
        (40, "max:H", RANK.replace("session.", "session at more than one station.")),
        (40, "max:H", RANK.replace("Hired", "T or Hired")),
        (39, "before", COUNT.replace("had", "had a total of two or more entries and")),
        (39, "empty", "How many consignments had no manifest entries at more than one quay?"),
        (39, "before", COUNT.replace("had", "had at least one manifest entry and two other entries with")),
    ],
)
def test_one_supported_operand_cannot_authorize_another(d, op, q):
    assert not isinstance(terms.select(q, binding(d), Choice(op)), Suggestion)


@pytest.mark.parametrize(
    ("d", "op", "q"),
    [
        (40, "peak", PEAK.replace("session minutes", "minutes for session repairs")),
        (40, "peak", PEAK.replace("session minutes", "minutes of the station's downtime")),
        (40, "places", "How many bikes had H sessions at two or more stations?"),
        (40, "max:H", RANK.replace("Hired", "T/Hired")),
        (40, "max:H", RANK.replace("Hired", "Hired or 'T'")),
        (40, "max:H", RANK + " Include bikes with sessions at two or more stations."),
        (39, "before", COUNT.replace("before", "the day before")),
        (39, "after", COUNT.replace("before", "the day after")),
    ],
)
def test_qualified_suffix_codes_and_exact_offsets_are_not_general_requests(d, op, q):
    assert not isinstance(terms.select(q, binding(d), Choice(op)), Suggestion)


@pytest.mark.parametrize(
    "mixed", ["A or Loaded", "I or Loaded", "A/Loaded", "I/Loaded", "Loaded or I", "Loaded or A"]
)
def test_codes_that_are_also_english_words_are_rejected_in_either_order(mixed):
    base = (
        "For each consignment, select the Loaded entry with the most crates. "
        "Use earliest day then smallest entry ID for ties. Sum the signed toll in cents."
    )
    b = binding(39)
    assert isinstance(terms.select(base, b, Choice("max:L")), Suggestion)
    assert terms.select(base.replace("Loaded", mixed), b, Choice("max:L")) is None


@pytest.mark.parametrize("code", ["A", "I"])
def test_single_code_on_a_detail_cannot_be_lost_by_location_count(code):
    q = f"How many consignments had {code} entries at two or more quays?"
    assert terms.select(q, binding(39), Choice("places")) is None


@pytest.mark.parametrize(
    ("op", "q"),
    [
        ("places", "How many consignments had entries with status A at two or more quays?"),
        ("places", "How many consignments had entries in category I at two or more quays?"),
        ("places", "How many consignments had entries at two or more quays during spring?"),
        ("before", COUNT.replace("before", "on an I entry before")),
        ("before", COUNT.replace("before", "on an A manifest entry before")),
        ("before", COUNT.replace("before", "on an entry with action a before")),
        ("before", COUNT.replace("before", "the evening before")),
    ],
)
def test_unmodeled_code_and_time_qualifications_are_withheld(op, q):
    assert terms.select(q, binding(39), Choice(op)) is None


def test_a_release_code_does_not_obscure_an_unambiguous_lowercase_article():
    q = COUNT.replace("before", "on a manifest entry before")
    assert isinstance(terms.select(q, binding(39), Choice("before")), Suggestion)
