"""Source-linked lexical evidence: every span typed and linked to its source, unknowns kept.

Questions are invented for QA over the synthetic release bindings, in the three released domains
(textile treatments, maintenance operations of work orders, weather station checks). The linker,
the gap reader and the vocabulary are the real modules; nothing is patched.

Linkage is audit only: a linked question is not thereby answerable and an unlinked span is not an
abstention. The last test checks that the evidence never decides.
"""

import pytest

from trial import span_path, stage_path
from trial.portable_fixtures import binding
from trial.span_examples import ABSENT, PEAK, SCOPED, UNPUNCTUATED
from trial.span_lexicon import evidence, summary

SUPPORTED = (
    (SCOPED[0][0], SCOPED[0][1]),
    (PEAK[1][0], PEAK[1][1]),
    (ABSENT[0][0], ABSENT[0][1]),
    *((d, q) for d, _, q in UNPUNCTUATED),
)


def _tiles(found, n: int) -> bool:
    at = 0
    for x in found.items:
        if x.start != at or x.end <= x.start:
            return False
        at = x.end
    return at == n


@pytest.mark.parametrize("d,q", SUPPORTED)
def test_a_linked_question_names_the_source_of_every_span(d, q):
    r = binding(d)
    found = evidence(q, r)
    assert found.linkage == "linked" and found.notes == () and found.listed == ()
    assert _tiles(found, len(stage_path._tokens(q, r)))
    values = [x for x in found.items if x.kind == "value"]
    assert values and all(x.source.startswith("released ") for x in values)
    fields = [x for x in found.items if x.kind == "field"]
    assert fields and all(x.source.startswith("released field ") for x in fields)


UNLINKED = (
    (53, "What is the average adjustment of Drift checks at Ridge?", "operation", "average"),
    (51, "What share of Tinted treatments were recorded at Amber?", "operation", "share"),
    (51, "How many Tinted treatments were recorded last month?", "time", "month"),
    (52, "How many Completed operations were logged since the first Paused operation?", "time", "since"),
    (53, "How many weather stations with a solar panel had at least 2 Drift checks?", "unread", "solar"),
    (52, "How many work orders with a crane permit had at least 2 Completed operations?", "unread", "crane"),
)


@pytest.mark.parametrize("d,q,note,word", UNLINKED)
def test_an_unlinked_span_is_named_with_its_note_and_never_erased(d, q, note, word):
    r = binding(d)
    found = evidence(q, r)
    assert found.linkage == "unlinked" and note in found.notes
    assert _tiles(found, len(stage_path._tokens(q, r)))
    named = [x for x in found.items if word in x.words.split()]
    assert len(named) == 1 and named[0].linkage == "unlinked" and named[0].note == note
    # The released values beside it are still linked with their sources.
    assert any(x.kind == "value" and x.linkage == "linked" for x in found.items)


@pytest.mark.parametrize("d,q", [(53, UNLINKED[4][1]), (52, UNLINKED[5][1])])
def test_an_unknown_run_is_kept_whole_and_its_listing_is_only_recorded(d, q):
    r = binding(d)
    found = evidence(q, r)
    runs = [x for x in found.items if x.kind == "unknown"]
    assert len(runs) == 1 and len(runs[0].words.split()) == 2
    assert runs[0].note == "unread" and runs[0].listed == any(runs[0].words == f for f in found.listed)


@pytest.mark.parametrize("d,q", [*SUPPORTED[:3], *((d, q) for d, q, _, _ in UNLINKED)])
def test_the_audit_carries_the_evidence_beside_the_roles_that_decide(d, q):
    r = binding(d)
    audited = span_path.audit(q, r)
    assert audited["evidence"] == summary(evidence(q, r))
    # The decision-relevant reading is the roles, reported separately.
    assert "qualified" in audited["roles"]
