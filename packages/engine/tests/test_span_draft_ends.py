"""The request "ends" and the rules on end days and on places with nothing, on the saved replies.
Nothing here calls a model; a reply that is not saved is no reply.

Under "ends" a number of days is the difference of its two days unless the question says in words
that both end days count, and a smallest value or an average over places or regions is taken over
those with a matching row unless the question asks that every listed one takes part. Drafted
under it: sets O and V (and under the earlier request "words" as well), the fresh set F3 once, and
the 159 calculations of the development sets whose reference takes a difference of days or lists
the places, or whose question asks for a smallest value or an average over places (`SELECTED`).
"""

from __future__ import annotations

import re
from functools import cache

import pytest

from tests.span_draft_sets import Row, drafted_under, measure, refused, sets, tally
from tests.test_span_draft_set_f3 import SPANS
from tests.test_span_draft_set_o import KIND
from tests.test_span_draft_set_o2 import KIND as O2_KIND
from tests.test_span_draft_set_v import ALL
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.span_draft_cover import both_words
from trial.span_draft_model import Saved
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks

SAVED = Saved()
ORDER = ("calc", "exact", "wrong", "unanswered", "false_missing", "absent", "named", "skipped", "calculated")
_DAYS = re.compile(r"(?i)julianday|daynum")
_SMALL = re.compile(r"(?i)\b(fewest|smallest|lowest|least|minimum|quietest|average|mean)\b")
_PLACE = re.compile(r"(?i)\b(dye houses?|houses?|workshops?|regions?|networks?)\b")
_NEW = ("O", "V", "F3", "O2", "G2")


def _selected(case) -> bool:
    return case.kind != "absent" and bool(
        _DAYS.search(case.reference or "")
        or "UNION ALL" in (case.reference or "")
        or (_SMALL.search(case.question) and _PLACE.search(case.question))
    )


SELECTED = tuple(c for name, cases in sets().items() if name not in _NEW for c in cases if _selected(c))

# Per group: without a check, the rules of the one call, the one call with the repair turn, the
# chosen checks, the chosen checks with the repair turn.
FIGURES = {
    "O": (
        (36, 34, 1, 1, 0, 0, 0, 0, 0),
        (36, 34, 0, 2, 0, 0, 0, 0, 0),
        (36, 36, 0, 0, 0, 0, 0, 0, 0),
        (36, 34, 0, 2, 0, 0, 0, 0, 0),
        (36, 35, 0, 1, 0, 0, 0, 0, 0),
    ),
    # V-5 under the chosen checks: the comparison names the networks without a Drift check, and
    # the second look, saved after this table was first written, says the same: a wrong figure.
    "V": (
        (12, 10, 2, 0, 0, 0, 0, 0, 0),
        (12, 10, 2, 0, 0, 0, 0, 0, 0),
        (12, 10, 2, 0, 0, 0, 0, 0, 0),
        (12, 8, 1, 3, 0, 0, 0, 0, 0),
        (12, 8, 1, 3, 0, 0, 0, 0, 0),
    ),
    "F3": (
        (30, 28, 1, 1, 0, 6, 6, 0, 0),
        (30, 28, 1, 1, 0, 6, 6, 0, 0),
        (30, 29, 1, 0, 0, 6, 6, 0, 0),
        (30, 28, 0, 2, 0, 6, 6, 0, 0),
        (30, 29, 0, 1, 0, 6, 6, 0, 0),
    ),
    "selected": (
        (159, 154, 1, 4, 0, 0, 0, 0, 0),
        (159, 154, 1, 4, 0, 0, 0, 0, 0),
        (159, 158, 1, 0, 0, 0, 0, 0, 0),
        (159, 148, 1, 10, 0, 0, 0, 0, 0),
        (159, 152, 1, 6, 0, 0, 0, 0, 0),
    ),
}
CONFIGS = ((Checks(), False), (ONE_CALL, False), (ONE_CALL, True), (CHOSEN, False), (CHOSEN, True))


@cache
def rows(group: str, repair: bool, naming: str = "ends") -> tuple[Row, ...]:
    cases = SELECTED if group == "selected" else sets()[group]
    return tuple(measure(case, SAVED, repair=repair, naming=naming) for case in cases)  # type: ignore[arg-type]


@pytest.mark.parametrize("group", list(FIGURES))
def test_the_figures_of_the_run_under_the_request_ends(group: str) -> None:
    assert all(row.outcome != "none" for row in rows(group, False)), "a draft reply is not saved"
    found = tuple(tuple(tally(list(rows(group, turn)), checks)[k] for k in ORDER) for checks, turn in CONFIGS)
    assert found == FIGURES[group]


def test_the_selection_is_the_one_drafted() -> None:
    assert len(SELECTED) == 159


def test_no_plan_that_counts_both_end_days_passes_where_the_question_does_not_say_so() -> None:
    # Set O under both requests: a plan of a span or of consecutive days that counts both end days
    # is refused by the rules of the one call, and no plan that takes the gap is refused by `ends`.
    both_seen = 0
    for naming in ("words", "ends"):
        for case, row in zip(sets()["O"], rows("O", False, naming), strict=True):
            r = RELEASES[case.release]
            assert span_draft_prompt.draft(case.question, r, naming=naming)  # the request exists
            ends = [w for w in row.cover if w.startswith("ends:")]
            if KIND[case.key] == "both":
                assert not ends or row.outcome != "exact", case.key
                continue
            if row.outcome == "wrong":
                both_seen += 1
                assert ends and refused(row, ONE_CALL), case.key
            if row.outcome == "exact":
                assert not ends, case.key
    assert both_seen == 5


def test_the_rule_on_places_refuses_no_plan_over_places_with_a_row_where_the_question_does_not_ask() -> None:
    for naming in ("words", "ends"):
        for case, row in zip(sets()["V"], rows("V", False, naming), strict=True):
            held = [w for w in row.cover if w.startswith("left_out:")]
            if case.key not in ALL:
                assert not held, case.key


def test_every_day_span_of_the_fresh_set_but_one_is_exact_on_the_one_call() -> None:
    found = {row.key: row for row in rows("F3", False)}
    assert {key: found[key].outcome for key in SPANS if found[key].outcome != "exact"} == {"F3-23": "wrong"}
    assert refused(found["F3-23"], CHOSEN) and not refused(found["F3-23"], ONE_CALL)


def test_the_request_ends_differs_from_the_request_words_in_two_lines_only() -> None:
    r = RELEASES["textile"]
    words = span_draft_prompt.draft("q", r, naming="words")["messages"][0]["content"].splitlines()
    ends = span_draft_prompt.draft("q", r, naming="ends")["messages"][0]["content"].splitlines()
    assert len(words) == len(ends)
    differ = [(a, b) for a, b in zip(words, ends, strict=True) if a != b]
    assert len(differ) == 2
    assert differ[0][1].startswith("- The smallest, the fewest") and "a matching row" in differ[0][1]
    assert differ[1][1].startswith("- A number of days from one day to another") and '"gap"' in differ[1][1]


# Under the request "days", every question read from the first of "days", "ends", "words" and
# "own" under which it is drafted: sets O and O2 and the ten day spans of F3 are drafted under
# "days", the other questions of F3 under "ends".
FIGURES_DAYS = {
    "O": (
        (36, 36, 0, 0, 0, 0, 0, 0, 0),
        (36, 36, 0, 0, 0, 0, 0, 0, 0),
        (36, 36, 0, 0, 0, 0, 0, 0, 0),
        (36, 34, 0, 2, 0, 0, 0, 0, 0),
        (36, 34, 0, 2, 0, 0, 0, 0, 0),
    ),
    "O2": (
        (18, 17, 0, 1, 0, 0, 0, 0, 0),
        (18, 16, 0, 2, 0, 0, 0, 0, 0),
        (18, 18, 0, 0, 0, 0, 0, 0, 0),
        (18, 15, 0, 3, 0, 0, 0, 0, 0),
        (18, 17, 0, 1, 0, 0, 0, 0, 0),
    ),
    "F3": (
        (30, 27, 0, 3, 0, 6, 6, 0, 0),
        (30, 27, 0, 3, 0, 6, 6, 0, 0),
        (30, 30, 0, 0, 0, 6, 6, 0, 0),
        (30, 27, 0, 3, 0, 6, 6, 0, 0),
        (30, 30, 0, 0, 0, 6, 6, 0, 0),
    ),
}
# Set O2 under the request "ends" and the present rules.
O2_ENDS = (
    (18, 15, 0, 3, 0, 0, 0, 0, 0),
    (18, 14, 0, 4, 0, 0, 0, 0, 0),
    (18, 18, 0, 0, 0, 0, 0, 0, 0),
    (18, 13, 0, 5, 0, 0, 0, 0, 0),
    (18, 16, 0, 2, 0, 0, 0, 0, 0),
)


@cache
def latest_rows(group: str, repair: bool) -> tuple[Row, ...]:
    out = []
    for case in sets()[group]:
        naming = drafted_under(case, SAVED, ("days", "ends", "words", "own"))
        out.append(measure(case, SAVED, repair=repair, naming=naming))
    return tuple(out)


@pytest.mark.parametrize("group", list(FIGURES_DAYS))
def test_the_figures_of_the_run_under_the_request_days(group: str) -> None:
    found = tuple(
        tuple(tally(list(latest_rows(group, turn)), checks)[k] for k in ORDER) for checks, turn in CONFIGS
    )
    assert found == FIGURES_DAYS[group]


def test_set_o2_under_the_request_ends_and_the_present_rules() -> None:
    found = tuple(tuple(tally(list(rows("O2", turn)), checks)[k] for k in ORDER) for checks, turn in CONFIGS)
    assert found == O2_ENDS


def test_a_sentence_on_several_rows_of_one_day_says_nothing_of_the_end_days() -> None:
    for case in sets()["O2"]:
        said = both_words(case.question)
        assert bool(said) == (O2_KIND[case.key] == "both" and case.key != "O2-18"), (case.key, said)
    # No gap plan of a span or of consecutive days of O2 is refused by `ends`, under either request.
    for naming in ("ends", "days"):
        for case, row in zip(sets()["O2"], rows("O2", False, naming), strict=True):
            if O2_KIND[case.key] != "both" and row.outcome == "exact":
                assert not [w for w in row.cover if w.startswith("ends:")], (naming, case.key)


def test_the_request_days_adds_two_sentences_to_the_line_on_days_of_the_request_ends() -> None:
    r = RELEASES["weather"]
    ends = span_draft_prompt.draft("q", r, naming="ends")["messages"][0]["content"].splitlines()
    days = span_draft_prompt.draft("q", r, naming="days")["messages"][0]["content"].splitlines()
    differ = [(a, b) for a, b in zip(ends, days, strict=True) if a != b]
    assert len(differ) == 1 and differ[0][1].startswith(differ[0][0])
    assert "several checks on the same day count as one day" in differ[0][1]
    assert span_draft_prompt.draft("q", r) == span_draft_prompt.draft("q", r, naming="days")
