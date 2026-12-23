"""Canonical operator clauses: closed constructions rewritten to existing operator cues before grounding.

- "how many|much more|fewer|less A than B ..." asks for the difference of two
  quantities, not for a comparison test: the comparative follows the head cue
  directly, with no noun between them ("how many fabric batches had more A
  than B" is a comparison and is never rewritten). It becomes
  "how many|much A minus B ...". The order is fixed by the comparative:
  "more A than B" is A - B, and "fewer A than B" or "less A than B" is B - A
  (`reverse`), so the reported number is positive when the wording is true.
- "[a|the] count|number of A exceeded|was greater than ... the count|number of
  B" is the comparison "more A than B"; with "was lower than", "fell below"
  and the like it is "fewer A than B". Only the measure words and the verb
  change; A and B keep their written scope.

"the difference between A and B" fixes neither the order nor the sign, and
where its operands end is not written, so it raises and is never read.

Every other word, value and number stays where it was written, so grounding,
the closed vocabulary and every check still read the whole question. The
original question is kept for routing, the wording obligations, the guards,
admission and the identity of every option.

No construction: the question is returned unchanged. A construction that is
not exactly one of these forms raises, so the question keeps its earlier path.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require

_COMPARATIVE = re.compile(r"\b(how\s+(?:many|much)\s+)(more|fewer|less)\s+", re.I)
_BETWEEN = re.compile(r"\bdifference\s+between\b", re.I)
_THAN = re.compile(r"\bthan\b", re.I)
_SUBTRACT = re.compile(r"\b(?:minus|differences?|subtract\w*|deduct\w*)\b", re.I)
_CLAUSE = re.compile(r"[,;.?!:]")
_OPERAND = re.compile(r"\s*[A-Za-z]")

_OF = r"(?:(?:a|an|the|their|its)\s+)?(?:count|number)\s+of\s+"
_GREATER = r"(?:exceeded|exceeds|exceed|outnumbered|outnumbers|(?:greater|higher|larger|more)\s+than|above)"
_LOWER = r"(?:(?:lower|smaller|less|fewer)\s+than|below|fell\s+below)"
_COUNTS = re.compile(
    _OF
    + r"(?P<a>(?:(?!\b(?:count|number|than|of)\b)[^,;.?!:])+?)\s+"
    + r"(?:(?:that|which)\s+)?(?:(?:was|were|is|are)\s+)?"
    + r"(?:(?P<greater>"
    + _GREATER
    + r")|(?P<lower>"
    + _LOWER
    + r"))\s+"
    + _OF,
    re.I,
)


@dataclass(frozen=True)
class Canon:
    """The text that is grounded, the rule that produced it and the words it consumed."""

    question: str
    rule: str = ""  # "", "comparative" or "counts"
    reverse: bool = False  # the second operand is the minuend
    evidence: tuple[str, ...] = ()


def _comparative(q: str) -> Canon | None:
    found = list(_COMPARATIVE.finditer(q))
    if not found:
        return None
    require(len(found) == 1)
    m = found[0]
    thans = list(_THAN.finditer(q))
    require(len(thans) == 1 and thans[0].start() >= m.end())
    than = thans[0]
    operand = q[m.end() : than.start()]
    # The first operand is written, in the same clause; the second is a phrase, never a number.
    require(bool(operand.strip()) and _CLAUSE.search(operand) is None)
    require(re.match(r"\s+[A-Za-z]", q[than.end() :]) is not None)
    require(_SUBTRACT.search(q) is None)
    text = q[: m.end(1)] + operand.rstrip() + " minus" + q[than.end() :]
    word = m[2].casefold()
    return Canon(text, "comparative", word != "more", (" ".join(m[1].split()).casefold(), word, "than"))


def _counts(q: str) -> Canon | None:
    found = list(_COUNTS.finditer(q))
    if not found:
        return None
    require(len(found) == 1)
    m = found[0]
    operand = m["a"].strip()
    require(bool(operand) and _OPERAND.match(q[m.end() :]) is not None)
    # No other comparison or subtraction is written beside it.
    require(_THAN.search(q[: m.start()] + q[m.end() :]) is None and _SUBTRACT.search(q) is None)
    word = "more" if m["greater"] else "fewer"
    text = q[: m.start()] + f"{word} {operand} than " + q[m.end() :].lstrip()
    verb = " ".join((m["greater"] or m["lower"]).split()).casefold()
    return Canon(text, "counts", False, ("count of", verb, "count of"))


def canonical(question: str) -> Canon:
    """The canonical text of one question. Raises on a partial, doubled or unordered construction."""
    require(isinstance(question, str) and bool(question.strip()))
    if _BETWEEN.search(question):
        raise ValueError("'the difference between' fixes neither the order, the sign nor the operands")
    found = [c for c in (_comparative(question), _counts(question)) if c is not None]
    require(len(found) <= 1)
    return found[0] if found else Canon(question)
