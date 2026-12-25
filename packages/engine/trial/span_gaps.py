"""Possible missing facts of a question the release cannot read, with no run called context.

synth_ground.unknown_spans offers an unread run as a missing fact only when it
reaches a counted noun, a value or a number across closed connectors. Any other
run was treated as context. That misses facts written apart from the noun they
qualify: equipment a job needs ("required a crane"), or an unreleased date that
an adjective implies ("after a rescheduled appointment").

Here every unread run is a possible missing fact unless it is provably not a
fact:

- it contains an operation word (average, rate, share, between, ...): an
  unsupported calculation, never an absent fact;
- it is the head of a released amount ("dye cost variance", "variance of dye
  cost"): an operation on that amount;
- it is only a closed quantity word (once, several);
- it is a purpose framing the shared scope reader already removes;
- every word is a closed function word, a verb of occurrence ("held", "organized by"), the
  preposition "including", or a sign word of a released amount (`fact`).

The model may still only name one listed run exactly, or skip. Naming a run
yields a gap, never a number. Every earlier name that may name data (`fact`) is kept.

A named run is a noun phrase: prepositions, adverbs, particles, ordinal suffixes ("1st") and
participles that only say a value was given are trimmed from its edges, and a run with no word
left is never offered. Words of a recognized restatement (span_restate) or of a whole-population
restatement are read first and never named. The operand of an operation over a measure ("the
average quality rating") is offered when it is a noun phrase the release does not hold; the
operation itself never is, and neither is a generic measure noun alone ("wait time").
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import compose_scope, intent_path, span_normal, span_restate
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.span_normal import OCCURRENCE
from trial.stage_graph import NEUTRAL
from trial.stage_ground import _NOT_LABELS, DAY_WORDS
from trial.synth_ground import (
    _ARTICLES,
    _MEASURED,
    _QUANTITY,
    CUES,
    EARLIER,
    ENDPOINT_WORDS,
    EXTRA,
    LATER,
    _forms,
    _stems,
    unknown_spans,
)

# Closed operator cues and neutral connectives, with their regular inflections.
_CLOSED_FORMS = _forms(CUES | NEUTRAL | EXTRA)
_FUNCTION = CUES | NEUTRAL | EXTRA | _ARTICLES

# Closed modifiers that name no fact: "including" before what a total covers, and the signs of a
# released amount.
_MODIFIERS = frozenset({"including"})
_SIGNS = frozenset({"negative", "positive", "negatives", "positives"})

# Unit words of a measure or a distance: alone they name no business fact.
_UNIT_WORDS = frozenset(
    {"calendar", "day", "days", "daily", "date", "dates", "cent", "cents", "unit", "units"}
)

# Words that never begin or end a named fact: prepositions, adverbs and particles, ordinal
# suffixes ("1st", "14th"), and participles that only say a value was given. A run is trimmed of
# them at both edges; a run with no word left names nothing.
_EDGE = frozenset(
    """
    as inside outside within without into onto upon via like than rather instead also only just even
    still then there here very quite too so such both either each about around roughly approximately
    nearly almost per from st nd rd th given assigned received reported recorded logged noted made
    taken shown listed provided entered
    """.split()
)
# Operations over a measure: the operand after one may be a fact the release does not hold
# ("the average quality rating"), while the operation itself is never one.
_MEASURE_OPERATIONS = frozenset({"average", "mean", "median", "typical"})
# Generic measure nouns: alone they name what is computed, not a business fact.
_GENERIC_MEASURES = frozenset(
    """
    time times duration interval gap delay wait number count amount total value values figure level
    frequency length period
    """.split()
)


def _tokens(question: str, r: Release) -> list[str]:
    """The linked tokens, normalized exactly as synth_ground.unknown_spans reads them."""
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    return link(_normalized(q), r).split()


def _heads_amount(t: list[str], words: list[str]) -> bool:
    n = len(words)
    for i in range(len(t) - n + 1):
        if t[i : i + n] != words:
            continue
        if i > 0 and t[i - 1] in _MEASURED:
            return True
        k = i + n
        if k < len(t) and t[k] == "of":
            k += 1
            while k < len(t) and t[k] in _ARTICLES:
                k += 1
            if k < len(t) and t[k] in _MEASURED:
                return True
    return False


def fact(name: str, question: str, release: Release) -> bool:
    """Whether a named run may name data the release does not hold.

    Not a fact when every word is a closed function word, a verb of occurrence ("held",
    "organized by", "took place at": it only links an entity to its events,
    span_normal.OCCURRENCE), the preposition "including", or a sign word ("negative",
    "positive") in a question that names a released amount (it states the sign of that amount).
    A noun naming an unreleased fact ("capacity", "rejection reason") and a verb that carries a
    fact of its own ("cancelled", "failed") keep the run a possible fact.
    """
    words = _trimmed(re.findall(r"[a-z]+", name.casefold()))
    if not words:
        return False
    try:
        r = _checked(release)
        tokens = _tokens(question, r)
        restated = {
            w
            for a, b in span_restate.ranges(question, r)
            for w in re.findall(r"[a-z]+", question[a:b].casefold())
        }
    except _ERRORS:
        tokens, restated = [], set()
    if set(words) <= restated:
        return False  # a word of a recognized restatement (span_restate) names no data
    amount = any(t in _MEASURED for t in tokens) or bool({"amount", "amounts"} & set(tokens))
    for w in words:
        if (
            w in OCCURRENCE
            or w in _MODIFIERS
            or w in _FUNCTION
            or w in _UNIT_WORDS
            or _stems(w) & _CLOSED_FORMS
        ):
            continue
        if amount and w in _SIGNS:
            continue
        return True
    return False


def missing(question: str, release: Release) -> tuple[str, ...]:
    """Every unread run that may name a missing business fact, sorted. Empty when none or unreadable."""
    r = _checked(release)
    try:
        read = _without_restatements(question, r)
        spans = unknown_spans(read, r)
        t = _tokens(read, r)
    except _ERRORS:
        return ()
    out: set[str] = set()
    ranged = any(w in DAY_WORDS for w in t) and any(w in LATER | EARLIER for w in t)
    for text, qualifies in _operands(spans):
        words = _trimmed(text.split())
        text = " ".join(words)
        if not words or compose_scope.framing(question, text):
            continue
        if set(words) <= _GENERIC_MEASURES:
            continue  # a generic measure noun alone names what is computed
        if ranged and set(words) <= ENDPOINT_WORDS:
            # "inclusive", "both endpoints included" beside a day range: it restates which
            # endpoints the range includes. The opt-in grounding reads it; it is no business fact.
            continue
        if set(words) <= _UNIT_WORDS:
            continue  # a measure unit alone names no fact
        if all(_stems(w) & _CLOSED_FORMS for w in words):
            # Every word is a regular inflection of a closed operator cue or neutral connective
            # (an operator verb in another tense): a grammatical fragment, never a business fact.
            # The question still does not ground, so nothing is answered from it.
            continue
        if not fact(text, question, r):
            continue
        if qualifies:
            out.add(text)
            continue
        if set(words) & _NOT_LABELS or all(w in _QUANTITY for w in words) or _heads_amount(t, words):
            continue
        out.add(text)
    return tuple(sorted(out))


def _trimmed(words: list[str]) -> list[str]:
    """The words of a run without edge words (span `_EDGE`, closed function words, articles), or
    no word when none of them is a content word."""
    a, b = 0, len(words)
    while a < b and (words[a] in _EDGE or words[a] in _FUNCTION):
        a += 1
    while b > a and (words[b - 1] in _EDGE or words[b - 1] in _FUNCTION):
        b -= 1
    return words[a:b]


def _operands(spans: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    """The unread runs, with each run that holds an operation over a measure ("average quality
    rating given") replaced by the operand after it ("quality rating given"). The operation is an
    unsupported calculation and never a fact; its operand may still name data the release lacks.
    """
    out: list[tuple[str, bool]] = []
    for text, qualifies in spans:
        words = text.split()
        cuts = [i for i, w in enumerate(words) if w in _MEASURE_OPERATIONS]
        if not cuts:
            out.append((text, qualifies))
            continue
        for i, k in enumerate(cuts):
            stop = cuts[i + 1] if i + 1 < len(cuts) else len(words)
            operand = words[k + 1 : stop]
            if operand and not set(operand) & _NOT_LABELS:
                out.append((" ".join(operand), False))
    return out


def _without_restatements(question: str, r: Release) -> str:
    """The question with every recognized restatement (span_restate) and every whole-population
    restatement of the lexical front end ("network-wide", "across the whole network") blanked in
    place: their words restate the reading and name no data."""
    found = list(span_restate.ranges(question, r))
    try:
        found += [
            (e.start, e.end) for e in span_normal.lexical(question, r).edits if e.role == "whole-population"
        ]
    except _ERRORS:
        pass
    out = question
    for a, b in found:
        out = out[:a] + " " * (b - a) + out[b:]
    return out
