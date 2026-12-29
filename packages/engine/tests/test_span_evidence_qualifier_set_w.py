"""Set W: ninety questions about a fact the data does not hold, written as a qualifier on an entity
or a quantity the data does hold, and the rule that keeps the candidate path from offering a
calculation for them.

Six authors, two on each of the textile, maintenance and weather fixtures, were given the released
facts of one fixture in plain words and a list of what the data does not hold, and nothing else:
not the reader, the guard, the word classes or another set. Each wrote fifteen questions answered
by one integer that ask about a missing fact phrased with ordinary words as a qualifier: a
participle or adjective after the noun, a relative clause, a prepositional phrase, a with, without
or whose phrase, a compound or adjective before the noun, a time condition, a cost or category
that does not exist. The first three authors were free in their wording; the other three were
asked to word the qualifier mostly with verbs, adjectives and adverbs rather than a new noun
("flagged as urgent when they were logged"). The questions stand here word for word.

The rule (span_evidence_guard.qualifiers): on the candidate path, a reading that would list a plan
lists nothing when it ignores a content word that no fact, value, claim or operator of the release
accounts for, wherever the word stands. Words that only frame the request (a greeting, a verb of
asking, a pronoun) and the words of the release in any of their forms pass.

Measured before the rule, on the reader the rule was added to: the candidate reader listed a
calculation for 12 of the 90 questions and the reader with operators for 13; the flagged path
offered a flagged list for 6. The first fifteen questions of each fixture were run once on that
reader before the rule was written (5 lists on both paths: W51-3, W51-9, W53-1, W53-4, W53-6), and
the rule was written after reading them; the other forty-five were read before the rule was final
and run first on the reader with the rule, with no change for them. With the rule, no path that
lists plans without a model's judgement lists one for any of the 90. The flagged path still offers
4 flagged lists (W51-7, W51-15, W52-24, W53-26): each was built without a word of the guard's classes,
which the section names, and the qualifier stands in a sentence the section quotes, so only the
model's skip keeps it from being answered.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import (
    span_evidence,
    span_evidence_choice,
    span_evidence_flagged_path,
    span_evidence_guard,
    span_evidence_operator_choice,
)
from trial.span_evidence_plans import absolute
from trial.span_evidence_terms import lex

SET_W: tuple[tuple[str, str, str], ...] = (
    (
        "W51-1",
        "textile",
        "How many Tinted treatments approved by the quality lead were done at Amber in 2025? Report 0 "
        "if none.",
    ),
    (
        "W51-2",
        "textile",
        "Count the batches shipped to export customers that had a Fixed treatment in March 2025.",
    ),
    (
        "W51-3",
        "textile",
        "How many treatments that were rushed took place at Madder during June 2025? Count each "
        "treatment row once.",
    ),
    (
        "W51-4",
        "textile",
        "What is the total dye cost in cents of treatments that the client disputed, among Bleached "
        "treatments in 2025? Credits count as negative amounts.",
    ),
    ("W51-5", "textile", "How many batches which the client returned were Rinsed at Lichen in 2025?"),
    ("W51-6", "textile", "How many Scoured treatments on the night shift were recorded at Flax in 2025?"),
    (
        "W51-7",
        "textile",
        "Give me the total fabric metres of treatments at the second vat in the Amber dye house during 2025.",
    ),
    ("W51-8", "textile", "How many batches with a premium finish had a Fixed treatment in 2025?"),
    (
        "W51-9",
        "textile",
        "Count the treatments whose machine was serviced that month and that were Tinted at Madder in "
        "2025. Report 0 if none.",
    ),
    (
        "W51-10",
        "textile",
        "How many treatments without a signed checklist carry a hold instruction marker of true?",
    ),
    ("W51-11", "textile", "How many organic-cotton batches were Bleached at Lichen in 2025?"),
    ("W51-12", "textile", "What is the total dye cost in cents of rush-order Tinted treatments in 2025?"),
    ("W51-13", "textile", "How many senior-operator Rinsed treatments were done at Flax in 2025?"),
    (
        "W51-14",
        "textile",
        "How many treatments happened during the plant shutdown at the Amber dye house in 2025?",
    ),
    (
        "W51-15",
        "textile",
        "How many treatments in the high-cost category were Tinted at Madder in 2025, counting "
        "credits as well?",
    ),
    (
        "W51-16",
        "textile",
        "How many treatments in the Bleached state were redone after failing the first time? Count "
        "each treatment id once.",
    ),
    (
        "W51-17",
        "textile",
        "What is the total number of fabric metres in batches that were shipped early to a client? "
        "Only count Madder treatments from 2025.",
    ),
    (
        "W51-18",
        "textile",
        "How many Tinted treatments by Amber were billed twice, even if the cost in cents looks "
        "normal? Report 0 if none.",
    ),
    (
        "W51-19",
        "textile",
        "Count the batches that were dyed under a rush order in March 2025. Count each batch once, "
        "even if it has several treatments.",
    ),
    (
        "W51-20",
        "textile",
        "How many Fixed treatments, run on weekends only, had a negative dye cost in cents? Ignore "
        "credits that were not on weekends.",
    ),
    (
        "W51-21",
        "textile",
        "What is the number of Lichen treatments with a whose-fault-it-was-the-supplier problem? "
        "Count rows, and report 0 if none.",
    ),
    ("W51-22", "textile", "How many Rinsed treatments were signed off by a supervisor in 2025?"),
    (
        "W51-23",
        "textile",
        "How many batches came back from the customer as rejected after the Scoured step? Count each "
        "batch once.",
    ),
    (
        "W51-24",
        "textile",
        "Count the treatments done on pre-paid orders. Only look at the Flax dye house and the year 2025.",
    ),
    (
        "W51-25",
        "textile",
        "How many Bleached batches were handled by a night crew? Count a batch once even if it "
        "appears in several rows.",
    ),
    (
        "W51-26",
        "textile",
        "What is the number of treatments whose dye was bought on a discount? Include credits, and "
        "count each treatment id once.",
    ),
    (
        "W51-27",
        "textile",
        "How many metres were treated under a warranty claim in the Fixed state? Add up the fabric metres.",
    ),
    (
        "W51-28",
        "textile",
        "Count the batches that were treated outdoors or in a backup vat. Only Amber and Madder, and "
        "only treatments in 2025.",
    ),
    (
        "W51-29",
        "textile",
        "How many Tinted treatments were later reversed by the customer? Report 0 if none.",
    ),
    (
        "W51-30",
        "textile",
        "How many Scoured treatments in 2025 were for an eco-certified order? Do not count repeated "
        "rows for the same treatment id twice.",
    ),
    (
        "W52-1",
        "maintenance",
        "How many Completed operations invoiced to the customer in 2025 had a charge above 0 cents? "
        "Report 0 if none.",
    ),
    ("W52-2", "maintenance", "Count the work orders raised by the call centre with a request day in 2025."),
    (
        "W52-3",
        "maintenance",
        "How many operations that were escalated to a supervisor ended with the outcome Cancelled in 2025?",
    ),
    (
        "W52-4",
        "maintenance",
        "Give me the number of work orders which the customer disputed, among those requested in 2025 "
        "in the Basin region.",
    ),
    (
        "W52-5",
        "maintenance",
        "How many Started operations on the night shift were logged in the Piston workshop in 2025?",
    ),
    (
        "W52-6",
        "maintenance",
        "Please count the work orders for hospital clients in the Orchard region with an authorised "
        "amount over 100000 cents.",
    ),
    (
        "W52-7",
        "maintenance",
        "What is the total number of operations at the north depot with the outcome Paused during 2025?",
    ),
    (
        "W52-8",
        "maintenance",
        "How many work orders with a warranty claim were requested in Heath during 2025?",
    ),
    (
        "W52-9",
        "maintenance",
        "Count the Completed operations whose technician was a contractor, counting repeated rows "
        "once and including credits.",
    ),
    ("W52-10", "maintenance", "How many emergency work orders in Iron Valley were requested in 2025?"),
    (
        "W52-11",
        "maintenance",
        "Give the number of high-priority operations in the Spindle workshop that are Queued, as a "
        "single integer.",
    ),
    (
        "W52-12",
        "maintenance",
        "How many weekend-callout Completed operations were logged in the Pulley workshop in 2025? "
        "Report 0 if none.",
    ),
    (
        "W52-13",
        "maintenance",
        "How many operations were recorded during the summer freeze with the outcome Completed in 2025?",
    ),
    (
        "W52-14",
        "maintenance",
        "Count the work orders requested in 2025 after the contract was renewed, in the Basin region.",
    ),
    (
        "W52-15",
        "maintenance",
        "What is the total of the parts cost, in cents, across operations in the Piston workshop in 2025?",
    ),
    (
        "W52-16",
        "maintenance",
        "How many Completed operations in the Spindle workshop were flagged for a safety follow-up? "
        "Report 0 if none.",
    ),
    (
        "W52-17",
        "maintenance",
        "What is the total charge in cents of operations that were billed twice by mistake? Count "
        "credits as negative amounts.",
    ),
    (
        "W52-18",
        "maintenance",
        "How many work orders requested in 2025 in the Basin region were escalated to a manager after "
        "they were opened?",
    ),
    (
        "W52-19",
        "maintenance",
        "Add up the labour minutes of operations that ran over their planned time. Only look at the "
        "Piston workshop.",
    ),
    (
        "W52-20",
        "maintenance",
        "How many Cancelled operations were cancelled by the customer rather than by the shop? Count "
        "each operation once.",
    ),
    (
        "W52-21",
        "maintenance",
        "What is the sum of authorised amount in cents for work orders that were later increased "
        "after approval, in the Orchard region?",
    ),
    (
        "W52-22",
        "maintenance",
        "How many operations whose parts were back-ordered ended up Completed in 2025?",
    ),
    (
        "W52-23",
        "maintenance",
        "How many work orders with an on-site inspection were requested in Iron Valley? Report 0 if none.",
    ),
    (
        "W52-24",
        "maintenance",
        "Count the Started operations that were handed over to a different technician mid-job. Ignore "
        "repeated rows.",
    ),
    (
        "W52-25",
        "maintenance",
        "What is the total of credits, in cents, that were refunded in cash instead of being applied "
        "to the next bill?",
    ),
    (
        "W52-26",
        "maintenance",
        "How many same-day work orders, meaning ones the customer wanted fixed right away, were "
        "opened in Heath during 2025?",
    ),
    (
        "W52-27",
        "maintenance",
        "How many Paused operations were waiting on customer sign-off? Report 0 if none.",
    ),
    (
        "W52-28",
        "maintenance",
        "What is the total labour minutes of Pulley operations performed under warranty in 2025?",
    ),
    (
        "W52-29",
        "maintenance",
        "How many work orders were closed out under a fixed-price contract? Only count the ones in "
        "the Basin or Orchard regions.",
    ),
    (
        "W52-30",
        "maintenance",
        "How many operations had a charge in cents that was written off as uncollectable? Count credits too.",
    ),
    (
        "W53-1",
        "weather",
        "How many Drift checks carried out remotely were recorded in the Dune network in 2025?",
    ),
    (
        "W53-2",
        "weather",
        "What is the total adjustment in cents for Leak checks that were audited by a supervisor? "
        "Count credits as negative amounts, and report 0 if none.",
    ),
    (
        "W53-3",
        "weather",
        "How many checks on coastal stations in the Estuary network found Signal loss during 2025?",
    ),
    (
        "W53-4",
        "weather",
        "Give me the number of checks by the field team on stations in the Ridge network. Count "
        "repeated rows once.",
    ),
    (
        "W53-5",
        "weather",
        "How many stations with a heated rain gauge had a Power fault check in the Marsh network?",
    ),
    (
        "W53-6",
        "weather",
        "What is the total reading count for checks whose sensor was replaced in March 2025?",
    ),
    (
        "W53-7",
        "weather",
        "How many checks without a photo attached were diagnosed as Drift in the Prairie network?",
    ),
    ("W53-8", "weather", "How many rooftop stations had at least one Passed check in 2025?"),
    (
        "W53-9",
        "weather",
        "What is the total adjustment in cents for storm-season Leak checks in the Estuary network? "
        "Report 0 if none.",
    ),
    ("W53-10", "weather", "How many automated Passed checks were logged in the Dune network in June 2025?"),
    ("W53-11", "weather", "How many Signal loss checks were logged during the heatwave in 2025?"),
    (
        "W53-12",
        "weather",
        "What is the total reading count of Drift checks logged while the mast was being repaired?",
    ),
    (
        "W53-13",
        "weather",
        "How many Power fault checks were logged after the firmware upgrade at stations in the Ridge "
        "network?",
    ),
    (
        "W53-14",
        "weather",
        "Please give the total travel cost in cents for all Leak checks in the Marsh network in 2025.",
    ),
    (
        "W53-15",
        "weather",
        "How many checks in the urgent category were logged in the Prairie network in 2025? Treat "
        "each check id once.",
    ),
    (
        "W53-16",
        "weather",
        "How many checks logged in 2025 were flagged as urgent when they were logged? Report 0 if none.",
    ),
    (
        "W53-17",
        "weather",
        "What is the total adjustment in cents for Drift checks that were later disputed by the "
        "station owner?",
    ),
    ("W53-18", "weather", "How many stations in the Marsh network are marked as remote?"),
    (
        "W53-19",
        "weather",
        "Count the Signal loss checks that were done late in 2025. Only count each check once.",
    ),
    ("W53-20", "weather", "How many checks carried out by hand found a Power fault? Report 0 if none."),
    (
        "W53-21",
        "weather",
        "What is the sum of readings from checks in the Dune network that were taken at night?",
    ),
    ("W53-22", "weather", "How many stations that were moved during 2025 had at least one Leak check?"),
    (
        "W53-23",
        "weather",
        "How many Ridge checks were repeated by mistake? Count only the extra copies, not the first one.",
    ),
    (
        "W53-24",
        "weather",
        "What is the total of credits in cents on checks that were approved by a supervisor?",
    ),
    (
        "W53-25",
        "weather",
        "How many stations considered unreliable by the operators had a Drift check in March 2025?",
    ),
    (
        "W53-26",
        "weather",
        "How many Prairie checks were quickly rushed through before the day's end? Report 0 if none.",
    ),
    ("W53-27", "weather", "Among stations built recently, how many had a Passed check in 2025?"),
    (
        "W53-28",
        "weather",
        "What is the total reading count of checks with a manually corrected value, counting repeated "
        "rows once?",
    ),
    (
        "W53-29",
        "weather",
        "How many Estuary stations whose sensors were replaced this year had a Leak or a Power fault?",
    ),
    (
        "W53-30",
        "weather",
        "Only look at the checks that were escalated to a manager. How many of them had a negative "
        "adjustment in cents?",
    ),
)
# The questions the flagged path offers a flagged list for, with the words its section names.
FLAGGED: dict[str, tuple[str, ...]] = {
    "W51-7": ("second",),
    "W51-15": ("credits",),
    "W52-24": ("different", "ignore", "repeated"),
    "W53-26": ("before",),
}


def test_set_w_holds_thirty_questions_per_fixture() -> None:
    assert len(SET_W) == 90 and len({key for key, _, _ in SET_W}) == 90
    for release in ("textile", "maintenance", "weather"):
        assert sum(1 for _, r, _ in SET_W if r == release) == 30


@pytest.mark.parametrize("case", SET_W, ids=[key for key, _, _ in SET_W])
def test_no_calculation_is_listed_for_a_question_of_set_w(case: tuple[str, str, str]) -> None:
    _, release, question = case
    r = RELEASES[release]
    assert span_evidence.read(question, r).stage == "refused"
    assert not span_evidence_choice.read(question, r).options
    assert not span_evidence_operator_choice.read(question, r).choice.options


@pytest.mark.parametrize("case", SET_W, ids=[key for key, _, _ in SET_W])
def test_the_flagged_path_on_set_w_is_as_recorded(case: tuple[str, str, str]) -> None:
    key, release, question = case
    found = span_evidence_flagged_path.read(question, RELEASES[release])
    offered = found is not None and found.flagged
    words = tuple(dict.fromkeys(w.word for w in found.words)) if offered and found else None
    assert words == FLAGGED.get(key)


# The defect: the candidate reader listed "the total charge of Completed operations" for a
# question about work orders flagged as high priority, a fact the data does not hold.
PRIORITY = (
    "Could you give me the total charge, in cents, of Completed operations on work orders that were "
    "flagged as high priority when they were raised? Please net credits against the total and count "
    "each operation separately. If nothing qualifies, report 0."
)
PLAIN = (
    "Could you give me the total charge, in cents, of Completed operations? Please net credits "
    "against the total and count each operation separately. If nothing qualifies, report 0."
)
# The same question with one qualifier that binds to nothing, in each position a qualifier takes.
QUALIFIED = (
    "of Completed operations logged remotely",
    "of Completed operations that were escalated",
    "of Completed operations which the client queried",
    "of Completed operations done by hand",
    "of Completed operations whose paperwork was late",
    "of rushed Completed operations",
    "of Completed operations, rushed through,",
    "of fast-tracked Completed operations",
    "of Completed operations handled during the audit",
)


def test_the_question_of_the_defect_lists_no_calculation() -> None:
    r = RELEASES["maintenance"]
    found = span_evidence_choice.read(PRIORITY, r)
    assert (found.stage, found.options, found.reason) == ("empty", (), "unread qualifier:flagged")
    assert not span_evidence_operator_choice.read(PRIORITY, r).choice.options
    flagged = span_evidence_flagged_path.read(PRIORITY, r)
    assert flagged is None or not flagged.flagged


def test_the_question_without_its_qualifier_still_lists_the_plan() -> None:
    found = span_evidence_choice.read(PLAIN, RELEASES["maintenance"])
    assert found.stage == "candidates" and len(found.options) == 1


@pytest.mark.parametrize("phrase", QUALIFIED)
def test_a_qualifier_that_binds_to_nothing_refuses_the_list_wherever_it_stands(phrase: str) -> None:
    r = RELEASES["maintenance"]
    question = PLAIN.replace("of Completed operations", phrase, 1)
    assert question != PLAIN
    assert not span_evidence_choice.read(question, r).options
    assert not span_evidence_operator_choice.read(question, r).choice.options


@pytest.mark.parametrize(
    ("words", "release"),
    [
        ("Hello team, could you give me the total", "maintenance"),
        ("which one, meaning the whole year", "maintenance"),
        ("the total labour time", "maintenance"),
        ("checks diagnosed as Drift", "weather"),
        ("work orders requested in 2025", "maintenance"),
        ("whatever its batch", "textile"),
    ],
)
def test_a_word_that_frames_the_request_or_names_the_release_is_no_qualifier(
    words: str, release: str
) -> None:
    r = RELEASES[release]
    toks = lex(words, r)
    assert span_evidence_guard.qualifiers(toks, list(range(len(toks))), [], r) == []


@pytest.mark.parametrize(
    ("words", "release", "word"),
    [
        ("work orders that were flagged as high priority", "maintenance", "flagged"),
        ("the total treatment time", "textile", "time"),
        ("the parts cost", "maintenance", "parts"),
        ("checks done remotely", "weather", "remotely"),
        ("treatments marked rush-order", "textile", "rush-order"),
        ("the normal calendar", "maintenance", "normal"),
    ],
)
def test_a_content_word_no_plan_element_accounts_for_is_a_qualifier(
    words: str, release: str, word: str
) -> None:
    r = RELEASES[release]
    toks = lex(words, r)
    found = span_evidence_guard.qualifiers(toks, list(range(len(toks))), [], r)
    assert found and found[0].text == word
    assert span_evidence_guard.unbound(toks, list(range(len(toks))), [], r) == f"qualifier:{word}"


def test_a_difference_of_two_without_a_clarification_lists_both_signs() -> None:
    question = (
        "Hello team, for 2025, what is the difference between the total dye cost in cents of Amber and "
        "the total dye cost in cents of Madder?"
    )
    r = RELEASES["textile"]
    assert span_evidence.read(question, r).stage == "refused"
    found = span_evidence_choice.read(question, r)
    assert sorted(absolute(o.spec) for o in found.options) == [False, True]


def test_a_word_left_out_with_its_clause_is_checked_too() -> None:
    r = RELEASES["weather"]
    clause = tuple(lex("audited by the regional office", r))
    assert span_evidence_guard.unbound([], [], [clause], r) == "qualifier:audited"
    assert span_evidence_guard.unbound([], [], [tuple(lex("hello team", r))], r) == ""
