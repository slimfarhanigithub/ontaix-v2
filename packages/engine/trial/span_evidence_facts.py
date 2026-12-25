"""Absent facts of a refused question, as business noun phrases in the question's own words.

The evidence reader refuses a question on its residual words: the words of the main content that
are no evidence and no general word. Some of them name data the release does not hold: "shipped
to the customer", "metres of elevation", "suite rooms". `facts` turns the residual words into the
phrases that may be offered as a missing fact:

- residual words that stand together, with only small words or a number between them, are one
  run: "inspector whose name starts with the letter m";
- words of the reader's own vocabulary (comparison, order, quantity, arithmetic, clarification
  words), numbers and marks are cut from both ends of a run; a unit stays in front of "of"
  ("litres of water");
- a run is a fact only when one of its words is new (no word of the release, of the reader or of
  the closed lists of frequent verbs and words of degree) and stands where a noun stands: after
  an article, a preposition or a verb of having, or directly before or after a noun of the
  release;
- one new word directly before a noun of the release is offered with that noun ("suite rooms").

Words of a clarification are never residual, so they are never facts. A sentence that does not
ask and holds a word of a clarification topic (a credit, a tie, an empty result, the form of the
answer) speaks of how the calculation is done: its words are never facts either. A question
without such a run names no fact.
"""

from __future__ import annotations

from trial.span_evidence_clauses import (
    _BLOCK,
    _COUNTS,
    _EFFECT,
    _HAVING,
    _IN,
    _MONEY,
    _NEGATORS,
    _OUT,
    _PLAIN,
    _PREPOSITIONS,
    _THINGS,
    _TIE_MARKS,
    MARKS,
)
from trial.span_evidence_items import GENERAL
from trial.span_evidence_terms import P
from trial.span_staged_gaps import _DEGREE, _META, _VERBS
from trial.span_staged_terms import BAD, ENT, ITEM, NUM, ROW, WORD, Tok

MAX_FACTS = 4
MAX_WORDS = 9
_GAP = 3
_INNER = frozenset("of the a an to than per in by with for on at from whose that date day name and".split())
_MEASURED = frozenset(
    """
    cent cents dollar dollars euro euros pound pounds metre metres meter meters kilometre kilometres
    kilometer kilometers gram grams kilogram kilograms kg litre litres liter liters hour hours minute
    minutes week weeks month months year years
    """.split()
)
_BEFORE = (_THINGS | _PREPOSITIONS | _HAVING) - frozenset("that which who whose this these those".split())
_CALENDAR = frozenset(
    "leap year years month months week weeks quarter quarters calendar weekday weekend".split()
)
_ASKS = frozenset("how what which who".split())
_DESCRIBES = frozenset("total net overall whole entire full combined average".split())
_OWN = (
    _BLOCK
    | _PLAIN
    | GENERAL
    | _NEGATORS
    | _MONEY
    | _TIE_MARKS
    | _EFFECT
    | _IN
    | _OUT
    | _COUNTS
    | _VERBS
    | _DEGREE
    | _META
    | _INNER
    | _CALENDAR
)


def facts(main: list[tuple[Tok, int]], residual: list[int]) -> tuple[str, ...]:
    """The noun phrases among the residual words at the given positions of the main content."""
    toks = [t for t, _ in main]
    asking = {s for t, s in main if t.kind == WORD and t.text in _ASKS}
    stated = {s for t, s in main if t.kind == WORD and t.text in MARKS} - asking
    marks = sorted(set(i for i in residual if 0 <= i < len(toks) and main[i][1] not in stated))
    if not marks:
        return ()
    released = {w for t in toks if t.kind not in (WORD, NUM, P, BAD) for w in t.text.split()}
    runs: list[list[int]] = [[marks[0]]]
    for i in marks[1:]:
        between = toks[runs[-1][-1] + 1 : i]
        joined = len(between) <= _GAP and all(
            t.kind == NUM or (t.kind == WORD and (t.text in _INNER or isinstance(t.value, int)))
            for t in between
        )
        if joined:
            runs[-1].append(i)
        else:
            runs.append([i])
    out: list[str] = []
    for run in runs:
        phrase = _phrase(toks, run, released)
        if phrase and phrase not in out:
            out.append(phrase)
    return tuple(out[:MAX_FACTS])


def _new(t: Tok, released: set[str]) -> bool:
    return (
        t.kind == WORD
        and t.text.replace("-", "").isalpha()
        and len(t.text) >= 3
        and t.text not in _OWN
        and t.text not in released
        and not isinstance(t.value, int)
    )


def _phrase(toks: list[Tok], run: list[int], released: set[str]) -> str:
    first, last = run[0], run[-1]

    def cut(i: int, front: bool) -> bool:
        t = toks[i]
        if t.kind != WORD or isinstance(t.value, int):
            return True
        if front and t.text in _MEASURED and i + 1 <= last and toks[i + 1].text == "of":
            return False
        return not _new(t, released)

    while first <= last and cut(first, True):
        first += 1
    while last >= first and cut(last, False):
        last -= 1
    if first > last or last - first >= MAX_WORDS:
        return ""
    fresh = [i for i in range(first, last + 1) if _new(toks[i], released)]
    after = toks[last + 1] if last + 1 < len(toks) else None
    before_noun = after is not None and after.kind in (ENT, ITEM, ROW)

    def placed(i: int) -> bool:
        k = i - 1
        while k >= first and _new(toks[k], released):
            k -= 1  # the words of the run before this one
        if k >= 0 and toks[k].kind == WORD and toks[k].text in _DESCRIBES:
            k -= 1  # "the total repair cost"
        prev = toks[k] if k >= 0 else None
        if prev is not None and prev.kind in (ENT, ITEM, ROW):
            return True  # "patients aged 65 or older"
        return prev is not None and prev.kind == WORD and prev.text in _BEFORE

    if not fresh or not (any(placed(i) for i in fresh) or before_noun):
        return ""
    words = [t.text for t in toks[first : last + 1] if t.kind in (WORD, NUM)]
    if before_noun and len(fresh) == 1 and first == last and after is not None:
        words.append(after.text)
    return " ".join(words)
