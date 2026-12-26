"""The claims reader: clarification sentences read as typed claims, and the lists they leave.

Each clarification below is read on the textile, maintenance or weather fixture. What is checked:

    read        the claims of a sentence, in several wordings of one statement (verb and noun
                varied, active and passive, singular and plural, with and without brackets)
    unread      a sentence with a word the frames do not read ("only", "except", "instead",
                "partly", "unless", a release value in a claim) gives no claim and takes nothing
    lists       a question with a clarification that agrees with its plan lists the exact plan; the
                same question with a clarification that changes the figure lists nothing; every
                figure is computed from rows against a plain query
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence_choice, span_evidence_claims
from trial.span_staged_eval import execute, run


def _claims(text: str, release: str = "textile") -> list[tuple]:
    got = span_evidence_claims.read(text, RELEASES[release])
    return [(c.kind, *c.payload) for c in got.claims]


READ = (
    # sign
    ("Credits (negative amounts) reduce the total.", [("sign", "effect")]),
    ("The total is lowered by credits.", [("sign", "effect")]),
    ("Let credits pull the batch total down.", [("sign", "effect")]),
    ("Treat each credit as the negative amount it is.", [("sign", "in")]),
    ("Refunds are counted as they are.", [("sign", "in")]),
    ("Credits are left out.", [("sign_out",)]),
    ("A credit is excluded.", [("sign_out",)]),
    ("Credits are not included.", [("sign_out",)]),
    ("Credits are not left out.", [("sign", "in")]),
    ("A credit never reaches the bound, so it is never counted.", [("sign_out",)]),
    ("Credits are below the threshold.", [("sign_out",)]),
    # repeat
    ("Count each treatment row once.", [("rows",)]),
    ("Every row is a separate treatment.", [("rows",)]),
    ("Count repeated rows each time they appear.", [("rows",)]),
    ("Each batch counts once.", [("once",)]),
    ("Count each batch once.", [("once",)]),
    ("A batch with three treatments counts once.", [("once",)]),
    ("A batch with two such treatments counts twice.", [("rows",)]),
    ("Count treatment rows, not batches.", [("rows",)]),
    ("Count batches, not treatment rows.", [("once",)]),
    ("Repeated rows change nothing.", [("neutral",)]),
    ("Duplicate rows make no difference.", [("neutral",)]),
    ("Count each row once, even if the same batch appears in several rows.", [("rows",)]),
    # edge
    ("A treatment of exactly 500 metres counts.", [("edge", 500, True, "row", "units", None)]),
    ("A treatment of exactly 500 metres is not counted.", [("edge", 500, False, "row", "units", None)]),
    ("Exactly 500 does not count.", [("edge", 500, False, None, None, None)]),
    (
        "A batch whose total is exactly 0 or below does not count.",
        [("edge", 0, False, "total", None, "down")],
    ),
    ("A row at exactly 0 cents does not.", [("edge", 0, False, "row", "cents", None)]),
    # days and span
    ("Count both 1 March and 31 March as part of the window.", [("days_in", ((3, 1), (3, 31)))]),
    ("Both end dates count.", [("ends", "incl")]),
    ("The earliest day counts as day 0.", [("span", "minus")]),
    ("Do not add one for the first day.", [("span", "minus")]),
    ("Take the later date minus the earlier date.", [("span", "minus")]),
    ("Two treatments on the same day give 0.", [("span", "minus")]),
    # unit, scope, ties, empty
    ("Give the answer as a whole number of cents.", [("unit", "cents")]),
    ("Answer with one integer.", [("unit", None)]),
    ("Ignore the sign and size of the dye cost.", [("field_open", "cents")]),
    ("If two houses tie, just use their shared value.", [("ties", "use")]),
    ("If two batches tie, the smaller batch id wins.", [("ties", "break", ("id", "asc"))]),
    (
        "If two houses tie, take the one that comes first alphabetically.",
        [("ties", "break", ("name", "asc"))],
    ),
    ("If two days tie, take the later day.", [("ties", "day")]),
    ("If no treatment qualifies, answer 0.", [("empty", 0)]),
    ("Answer 0 if nothing qualifies.", [("empty", 0)]),
    ("If no treatment qualifies, answer -1.", [("empty_other", -1)]),
    ("A dye house with no rows has a total of 0.", [("fill", "area")]),
    ("If Madder has more, or the two are equal, answer 0.", [("clamp",)]),
)

UNREAD = (
    "Only credits reduce the total.",
    "Credits partly reduce the total.",
    "Credits are left out instead of reducing it.",
    "Credits reduce the total unless they are refunds.",
    "Count each row once except Rinsed ones.",
    "Each Bleached batch counts once.",
    "Count every row twice.",
    "A treatment of exactly 500 or 600 metres counts.",
    "Regardless of process, except Rinsed.",
    "Round the total to the nearest hundred.",
)


@pytest.mark.parametrize(("text", "want"), READ, ids=[t for t, _ in READ])
def test_a_clarification_is_read_into_its_claims(text: str, want: list[tuple]) -> None:
    assert _claims(text) == want


@pytest.mark.parametrize("text", UNREAD)
def test_a_clarification_with_a_word_no_frame_reads_gives_no_claim(text: str) -> None:
    got = span_evidence_claims.read(text, RELEASES["textile"])
    assert not got.claims
    assert not got.taken


def test_an_exception_behind_a_comma_stays_untaken_and_is_never_dropped() -> None:
    text = (
        "How many treatment rows have fabric_metres of at least 500? Count each row once, except Rinsed ones."
    )
    got = span_evidence_claims.read(text, RELEASES["textile"])
    after = text.index("except")
    assert all(start < after for start, _ in got.taken)
    # The scan reads the exception as a condition; no listed plan drops it.
    options = span_evidence_choice.read(text, RELEASES["textile"]).options
    assert all("not Rinsed" in o.text for o in options)


def test_a_main_clause_is_never_taken() -> None:
    text = "How many treatments were Bleached? Count each row once."
    got = span_evidence_claims.read(text, RELEASES["textile"])
    words = {t for t in got.taken}
    first = text.index("?")
    assert all(start > first for start, _ in words)


ROWS = (
    "SELECT COUNT(*) FROM (SELECT * FROM portable_51_dye_treatments WHERE dye_house IN "
    "('Amber','Madder','Lichen','Flax')) t WHERE t.fabric_metres >= 500"
)
SUMS = (
    "SELECT COALESCE(SUM(dye_cost_cents), 0) FROM (SELECT * FROM portable_51_dye_treatments WHERE "
    "dye_house IN ('Amber','Madder','Lichen','Flax')) t WHERE t.process_code = 'B'"
)
COUNT_Q = "How many treatment rows have fabric_metres of at least 500? "
SUM_Q = "What is the total dye cost in cents of the Bleached treatments? "
# (clarification, question, reference, whether the exact plan is listed)
LISTS = (
    ("A treatment of exactly 500 metres counts, and every row counts once.", COUNT_Q, ROWS, True),
    ("Count each row once, even if the same batch appears in several rows.", COUNT_Q, ROWS, True),
    ("A treatment of exactly 500 metres does not count.", COUNT_Q, ROWS, False),
    ("Each batch counts once.", COUNT_Q, ROWS, False),
    ("A batch with two such treatments counts once.", COUNT_Q, ROWS, False),
    ("If no treatment qualifies, answer -1.", COUNT_Q, ROWS, False),
    ("Ties go to the later day.", COUNT_Q, ROWS, False),
    ("Credits (negative amounts) reduce the total, and each row counts once.", SUM_Q, SUMS, True),
    ("Letting credits lower the total, count every row once.", SUM_Q, SUMS, True),
    ("Credits are left out.", SUM_Q, SUMS, False),
    ("Credits are not included in the total.", SUM_Q, SUMS, False),
    ("Ignore the sign of the dye cost.", SUM_Q, SUMS, False),
    ("Each batch counts once.", SUM_Q, SUMS, False),
)


def _listed(text: str, reference: str) -> tuple[int, int]:
    """(plans listed, exact plans) of one question on the textile fixture."""
    r = RELEASES["textile"]
    case = Case("claims", "textile", "filtered", text, "refused", reference)
    found = span_evidence_choice.read(text, r)
    agree = [True] * len(found.options)
    for seed in SEEDS:
        details, parents = population(case, seed)
        want = int(run(reference, r, details, parents))  # type: ignore[call-overload]
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    return len(agree), sum(agree)


@pytest.mark.parametrize(
    ("clarification", "question", "reference", "listed"), LISTS, ids=[c for c, *_ in LISTS]
)
def test_a_clarification_keeps_the_exact_plan_or_empties_the_list(
    clarification: str, question: str, reference: str, listed: bool
) -> None:
    count, exact = _listed(question + clarification, reference)
    if listed:
        assert (count, exact) == (1, 1)
    else:
        assert count == 0
