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
- it is a purpose framing the shared scope reader already removes.

The model may still only name one listed run exactly, or skip. Naming a run
yields a gap, never a number. The earlier names are always kept.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import compose_scope, intent_path
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.stage_ground import _NOT_LABELS
from trial.synth_ground import _ARTICLES, _MEASURED, _QUANTITY, unknown_spans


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


def missing(question: str, release: Release) -> tuple[str, ...]:
    """Every unread run that may name a missing business fact, sorted. Empty when none or unreadable."""
    r = _checked(release)
    try:
        spans = unknown_spans(question, r)
        t = _tokens(question, r)
    except _ERRORS:
        return ()
    out: set[str] = set()
    for text, qualifies in spans:
        words = text.split()
        if not words or compose_scope.framing(question, text):
            continue
        if qualifies:
            out.add(text)
            continue
        if set(words) & _NOT_LABELS or all(w in _QUANTITY for w in words) or _heads_amount(t, words):
            continue
        out.add(text)
    return tuple(sorted(out))
