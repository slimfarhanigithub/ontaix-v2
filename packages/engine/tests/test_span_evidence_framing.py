"""The framing inventory of the qualifier rule: English closed-class and discourse words that cannot
name a fact of a data set, and the questions that measure it.

`span_evidence_guard.FRAMING` holds determiners, pronouns, auxiliaries and modals, framing
prepositions and connectives, discourse adverbs, verbs of asking and reckoning, politeness and the
generic nouns of a request. An unread word of it never refuses a list on the qualifier rule. A
word of the guard's classes is never in it, and the focus words ("still", "just", "even", "yet",
"already", "simply") pass only where they cannot restrict: at the head of a sentence and set off
by a comma, or directly before a word that opens the request.

Set V2 holds thirty-six questions about a fact the data does not hold, twelve per fixture, written
by one author who saw only the released facts of each fixture in plain words and a list of what
the data does not hold, and was asked to wrap the missing fact in as many framing and discourse
words as is natural. They stand here word for word. No path that lists plans without a model's
judgement lists one for any of them.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import span_evidence_choice, span_evidence_guard, span_evidence_operator_choice
from trial.span_evidence_terms import lex

SET_V2: tuple[tuple[str, str, str], ...] = (
    (
        "V2-51-1",
        "textile",
        "Hi there, could you just tell me how many Tinted treatments Amber ran during 2025 on batches that "
        "were rush-ordered? Thanks, just the count please.",
    ),
    (
        "V2-51-2",
        "textile",
        "Still, actually, given the Madder dye house, would you mind working out the total fabric metres of "
        "Bleached treatments carried out overnight? Give me the figure for me, thanks.",
    ),
    (
        "V2-51-3",
        "textile",
        "Just to check, could you simply tally up how many Fixed treatments at Lichen were flagged as "
        "organic-certified? I basically need the count, please.",
    ),
    (
        "V2-51-4",
        "textile",
        "Good morning! Considering only the Flax dye house, please figure out how many Scoured treatments "
        "are currently held for export customers. Thanks a lot.",
    ),
    (
        "V2-51-5",
        "textile",
        "Regarding the Rinsed treatments overall, could you give me the number of those that were re-dyed "
        "after failing inspection? Really appreciate it.",
    ),
    (
        "V2-51-6",
        "textile",
        "Quick one: still looking at Amber, would you mind telling me how many treatments with a hold "
        "instruction were handled by the night shift altogether? Thanks.",
    ),
    (
        "V2-51-7",
        "textile",
        "Hello, could you also work out the total dye cost in cents for Tinted treatments that were billed "
        "to wholesale accounts, given the whole of 2025? Please and thanks.",
    ),
    (
        "V2-51-8",
        "textile",
        "Actually, basically for Madder only, tell me how many Bleached treatments were performed on "
        "weekends in the third quarter of the fiscal calendar year. Cheers, just the number.",
    ),
    (
        "V2-51-9",
        "textile",
        "Hi, could you just give me the count of Fixed treatments at Lichen that used low-temperature "
        "machines? I really just need the total for me, thanks.",
    ),
    (
        "V2-51-10",
        "textile",
        "Still, considering every dye house, would you mind tallying up the batches that were shipped early "
        "after a Rinsed treatment? Thanks so much, one figure please.",
    ),
    (
        "V2-51-11",
        "textile",
        "Just checking, could you currently figure out how many Scoured treatments in Flax had a "
        "supervisor-approved colour note? Overall count please, thanks.",
    ),
    (
        "V2-51-12",
        "textile",
        "Hey there, please work out for me the total metres of Tinted treatments that were delivered to the "
        "Paris warehouse by Amber, altogether and really just the number. Thanks!",
    ),
    (
        "V2-52-1",
        "maintenance",
        "Hi, could you just tell me how many Completed operations at the Spindle workshop were performed "
        "remotely? Thanks, just the count please.",
    ),
    (
        "V2-52-2",
        "maintenance",
        "Still, considering the Iron Valley region, would you mind working out how many work orders were "
        "flagged as high priority? Give me the figure, thanks.",
    ),
    (
        "V2-52-3",
        "maintenance",
        "Just to check, could you simply tally up the labour minutes of Paused operations at Pulley that "
        "were supervised by a senior technician? I basically need the total, please.",
    ),
    (
        "V2-52-4",
        "maintenance",
        "Good afternoon! Given the Basin region, please figure out how many Started operations were "
        "assigned to certified electricians overall. Thanks a lot.",
    ),
    (
        "V2-52-5",
        "maintenance",
        "Regarding Piston, actually, could you give me the number of Cancelled operations that were overdue "
        "against their due date? Really appreciate it.",
    ),
    (
        "V2-52-6",
        "maintenance",
        "Quick one: still looking at the Orchard region, would you mind telling me how many work orders "
        "were requested by hospital clients altogether? Thanks.",
    ),
    (
        "V2-52-7",
        "maintenance",
        "Hello, could you also work out the total charge in cents for Completed operations that used "
        "replacement parts, given all of 2025? Please and thanks.",
    ),
    (
        "V2-52-8",
        "maintenance",
        "Actually, basically for Heath only, tell me how many Queued operations were scheduled for "
        "hydraulic presses currently. Cheers, just the number.",
    ),
    (
        "V2-52-9",
        "maintenance",
        "Hi, could you just give me the count of undocumented operations at Spindle that were later rated "
        "five stars? I really just need the total for me, thanks.",
    ),
    (
        "V2-52-10",
        "maintenance",
        "Still, considering every workshop, would you mind tallying up the Started operations that were "
        "performed outside business hours? Thanks so much, one figure please.",
    ),
    (
        "V2-52-11",
        "maintenance",
        "Just checking, could you currently figure out how many work orders in Iron Valley had an "
        "authorised amount that was approved by the finance team? Overall count please, thanks.",
    ),
    (
        "V2-52-12",
        "maintenance",
        "Hey there, please work out for me the total labour minutes of Completed operations done by "
        "apprentice technicians at Pulley, altogether and really just the number. Thanks!",
    ),
    (
        "V2-53-1",
        "weather",
        "Hi, could you just tell me how many Drift checks on the Dune network were carried out at coastal "
        "stations? Thanks, just the count please.",
    ),
    (
        "V2-53-2",
        "weather",
        "Still, considering the Marsh network, would you mind working out the total reading count of Passed "
        "checks done at high-altitude stations? Give me the figure, thanks.",
    ),
    (
        "V2-53-3",
        "weather",
        "Just to check, could you simply tally up how many Leak checks on the Ridge network were escalated "
        "to a supervisor? I basically need the count, please.",
    ),
    (
        "V2-53-4",
        "weather",
        "Good morning! Given the Prairie network, please figure out how many Power fault checks involved "
        "manually corrected readings overall. Thanks a lot.",
    ),
    (
        "V2-53-5",
        "weather",
        "Regarding the Estuary network, actually, could you give me the number of Signal loss checks that "
        "were performed on stations built before 2020? Really appreciate it.",
    ),
    (
        "V2-53-6",
        "weather",
        "Quick one: still looking at Dune, would you mind telling me how many exact hold checks were "
        "approved by a regional manager altogether? Thanks.",
    ),
    (
        "V2-53-7",
        "weather",
        "Hello, could you also work out the total adjustment in cents for Drift checks on stations with "
        "ultrasonic sensors, given the whole of 2025? Please and thanks.",
    ),
    (
        "V2-53-8",
        "weather",
        "Actually, basically for Ridge only, tell me how many Passed checks were done by "
        "contractor-operated stations in the second half of the year. Cheers, just the number.",
    ),
    (
        "V2-53-9",
        "weather",
        "Hi, could you just give me the count of Leak checks on the Marsh network that were reported as "
        "critically severe? I really just need the total for me, thanks.",
    ),
    (
        "V2-53-10",
        "weather",
        "Still, considering every network, would you mind tallying up the stations that were independently "
        "audited after a Power fault? Thanks so much, one figure please.",
    ),
    (
        "V2-53-11",
        "weather",
        "Just checking, could you currently figure out the total reading count of Passed checks at Prairie "
        "stations that are government-owned? Overall figure please, thanks.",
    ),
    (
        "V2-53-12",
        "weather",
        "Hey there, please work out for me how many Signal loss checks on the Estuary network were repeated "
        "within a week of the first diagnosis by a different observer, altogether and really just the "
        "number. Thanks!",
    ),
)


def _qualifiers(words: str, release: str) -> list[str]:
    r = RELEASES[release]
    toks = lex(words, r)
    return [t.text for t in span_evidence_guard.qualifiers(toks, list(range(len(toks))), [], r)]


def test_the_inventory_holds_no_word_of_the_guards_classes() -> None:
    assert [w for w in sorted(span_evidence_guard.FRAMING) if span_evidence_guard.meaning(w)] == []
    assert len(span_evidence_guard.FRAMING) >= 250


def test_the_inventory_is_the_union_of_its_classes() -> None:
    classes = span_evidence_guard.FRAMING_CLASSES
    assert span_evidence_guard.FRAMING == frozenset().union(*classes.values())
    assert all(classes.values())


@pytest.mark.parametrize(
    ("words", "release"),
    [
        ("considering the total", "maintenance"),
        ("Still, could you tell me the total", "maintenance"),
        ("Still considering the total", "maintenance"),
        ("could you just tell me the total", "maintenance"),
        ("just to check the total", "weather"),
        ("regarding the total, actually, could you simply give me the figure", "textile"),
        ("Good morning team, I basically need the count overall, thanks a lot", "weather"),
        ("tell me about the total", "maintenance"),
        ("Just checking, could you currently work out the number", "textile"),
    ],
)
def test_a_framing_or_discourse_word_is_no_qualifier(words: str, release: str) -> None:
    assert _qualifiers(words, release) == []


@pytest.mark.parametrize(
    ("words", "release", "found"),
    [
        ("the operations still open", "maintenance", ["still", "open"]),
        ("just the urgent ones", "maintenance", ["just", "urgent"]),
        ("even the total", "maintenance", ["even"]),
        ("yet to be done", "maintenance", ["yet"]),
        ("already the total", "weather", ["already"]),
        ("simply the total", "textile", ["simply"]),
        ("Still, what is the total", "maintenance", []),
        ("about 40 operations", "maintenance", ["about"]),
        ("a lot of operations", "maintenance", ["lot"]),
    ],
)
def test_a_focus_word_passes_only_where_it_cannot_restrict(
    words: str, release: str, found: list[str]
) -> None:
    assert _qualifiers(words, release) == found


CONTENT = ("urgent", "leased", "remotely", "overdue", "coastal", "flagged", "supervised")


@pytest.mark.parametrize("word", CONTENT)
def test_an_open_class_content_word_is_still_a_qualifier(word: str) -> None:
    question = f"could you just tell me the total of operations that were {word}"
    assert _qualifiers(question, "maintenance") == [word]
    assert _qualifiers(f"Still, the total for the {word} ones", "weather") == [word]


def test_set_v2_holds_twelve_questions_per_fixture() -> None:
    assert len(SET_V2) == 36 and len({key for key, _, _ in SET_V2}) == 36
    for release in ("textile", "maintenance", "weather"):
        assert sum(1 for _, r, _ in SET_V2 if r == release) == 12


@pytest.mark.parametrize("case", SET_V2, ids=[key for key, _, _ in SET_V2])
def test_no_calculation_is_listed_for_a_question_of_set_v2(case: tuple[str, str, str]) -> None:
    _, release, question = case
    r = RELEASES[release]
    assert not span_evidence_choice.read(question, r).options
    assert not span_evidence_operator_choice.read(question, r).choice.options
