"""The lenient reading of clarifications. For measurement only: nothing calls it but
`span_evidence_lenient_path`, and the strict reader (span_evidence) stays the default.

The strict reader refuses a clarification that holds one word it does not know. This reader reads
every clarification the strict reader reads, and one more kind of clause, by one rule. A clause
that the strict reader does not read is accepted, unknown ordinary words included, when all of
this holds:

    unknown words    read alone as main content it leaves a residual word, so the strict reader
                     refuses the question on it; a question the strict reader offers is read
                     the same here
    no new content   every release value, number and field it names is one the plan uses, a
                     word of totalling stands only beside a plan that sums, what it counts is
                     what the plan counts (`span_evidence_notes.agrees`, kind "free"), and it
                     holds no grouping, extreme, difference or order of its own
    a topic          it holds a word that marks a clarification: signed amounts, repeated rows,
                     ties, the form of the answer, an open dimension, a value on a bound
    no hazard        it holds no word of the closed list HAZARDS: negations and exceptions, words
                     that leave something out or merge rows, words of degree, fraction, order,
                     comparison, selection and arithmetic, and question words

What such a clause says is not checked: the reader assumes it restates what the plan does. That is
where a wrong figure can come from, and `tests/test_span_evidence_lenient.py` holds clauses that
show it. The measured reach and the wrong figures of this reader are recorded beside those of the
strict reader in `tests/test_span_evidence_breadth.py`.
"""

from __future__ import annotations

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import span_evidence
from trial.relation_path import _ERRORS
from trial.span_evidence import Evidence
from trial.span_evidence_clauses import _MONEY, _NEGATORS, _OUT, _OUT_VERBS, _TIE_MARKS
from trial.span_evidence_items import _SUMS, scan
from trial.span_evidence_notes import MAX, MIN, Note
from trial.span_evidence_terms import ROWID, WDAY, WINDOW, P, Unit
from trial.span_staged_terms import (
    AREA,
    AREAN,
    BUDGET,
    CENTS,
    DATE,
    DAY,
    ENT,
    FLAG,
    FLAGADJ,
    ITEM,
    NUM,
    REGIONN,
    ROW,
    STATE,
    STATUS,
    UNITS,
    UNITW,
    WORD,
    ZONE,
)

HAZARDS = (
    _NEGATORS
    | _OUT
    | _OUT_VERBS
    | MAX
    | MIN
    | frozenset(
        """
        none nothing nobody neither nor
        only solely merely alone except excepting unless but besides apart other others otherwise
        instead rather although whereas however
        out aside away off
        absolute magnitude unsigned positive
        partly partially half halve halves halved double doubled twice thrice triple most least
        mostly mainly nearly almost about roughly approximately some few part portion
        percent percentage share shares ratio rate proportion fraction average averaged mean median per
        first last earliest latest next previous prior consecutive successive adjacent before after
        since until till within during later earlier recent newest oldest
        more fewer less greater higher larger bigger longer lower smaller shorter over above below
        under beyond exceed exceeds exceeded exceeding than between
        minus plus times multiply multiplied divide divided round rounded rounding truncate truncated
        cap capped floor ceiling weighted scale scaled convert converted difference gap spread range
        distinct unique different
        same merged merge combined together collapsed collapse
        top bottom best worst rank ranked ranking sort sorted order ordered alphabetical alphabetically
        how what which who whom whose why
        if when where whenever whether
        """.split()
    )
)
TOPICS = (
    _MONEY
    | _TIE_MARKS
    | frozenset(
        """
        once separately individually repeated repeat duplicate duplicates several multiple row rows
        integer whole decimals digits
        whatever regardless irrespective any all every
        inclusive exclusive itself boundary
        """.split()
    )
)
_VALUES = (STATE, AREA, ZONE, FLAG, FLAGADJ, WDAY, DATE, WINDOW)
_NOUNS = (ENT, ITEM, ROW, ROWID, AREAN, REGIONN, DAY, STATUS)
_FIELDS = {UNITS: "units", CENTS: "cents", BUDGET: "budget"}

_CACHE: dict[tuple[str, str], Evidence] = {}
_CACHE_SIZE = 512


def read(question: str, release: Release) -> Evidence:
    """The lenient evidence reading of one question on one release."""
    r = _checked(release)
    if not isinstance(question, str):
        return Evidence("none", "lex:not-text")
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        try:
            _CACHE[key] = _read(question, r)
        except _ERRORS as exc:
            _CACHE[key] = Evidence("refused", "error:" + str(exc)[:60])
    return _CACHE[key]


def free(unit: Unit, r: Release) -> list[Note]:
    """The clause as a clarification whose statement is not checked, or nothing."""
    if unit.asks and unit.whole:
        return []
    numbers: set[int] = set()
    fields: set[str] = set()
    words: list[str] = []
    for t in unit.tokens:
        if t.kind == P:
            if t.text not in ",:-(":
                return []
        elif t.kind == WORD:
            words.append(t.text)
            if isinstance(t.value, int) and t.value > 3:
                numbers.add(t.value)
        elif t.kind == NUM:
            if not isinstance(t.value, int):
                return []
            numbers.add(t.value)
        elif t.kind in _FIELDS:
            fields.add(_FIELDS[t.kind])
        elif t.kind == UNITW:
            fields.add(str(t.value))
        elif t.kind not in (*_NOUNS, *_VALUES):
            return []
    if not words or any(w in HAZARDS for w in words) or not any(w in TOPICS for w in words):
        return []
    alone = scan([(t, 0) for t in unit.tokens], r)
    grouped = alone.each or alone.extremes or alone.diff or alone.first or alone.last or alone.next
    if not alone.residual or grouped or alone.top is not None or alone.versus:
        return []  # read in full as main content, or a stage of the calculation
    counted = {h.kind for h in alone.heads if h.kind != "sum"}
    if counted - {"rows", "entities", "days"}:
        return []
    sums = any(w in _SUMS for w in words) or any(h.kind == "sum" for h in alone.heads)
    values = tuple(t for t in unit.tokens if t.kind in _VALUES)
    payload = (tuple(sorted(numbers)), tuple(sorted(fields)), sums, tuple(sorted(counted)))
    return [Note("free", payload, values)]


def _stated(unit: Unit, joins: int, r: Release) -> list[Note]:
    return span_evidence._stated(unit, joins) or free(unit, r)


def _read(question: str, r: Release) -> Evidence:
    strict = span_evidence.read(question, r)
    if strict.stage != "refused":
        return strict  # the lenient rule only reads what the strict reader refuses
    try:
        main, found = span_evidence._split(question, r, lambda unit, joins: _stated(unit, joins, r))
    except ValueError as exc:
        return Evidence("none", "lex:" + str(exc)[:60])
    return span_evidence.settle(question, r, main, found)
