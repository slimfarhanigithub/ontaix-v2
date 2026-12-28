"""Coverage of a drafted plan: what the question names, the plan must use, and the other way round.

The question is cut into tokens by the lexer of the evidence reader, which types the terms of the
release: states, places, parent regions, the marker, numbers, days, periods and weekdays. The plan
reports what it names (`span_draft_plan.Features`). Each rule compares one class of the two and
gives a reason where they disagree. No model, no data.

    value      a state, a place or a region the question names is used by the plan, unless the
               question names all of them; a state written in another form counts as named
    invented   a state, a place or a region of the plan is named by the question
    day        a day or a period of the question is met by a day of the plan, within one day
               (a bound written the other way round moves by one day), or by a year or month
               test
    dated      a day of the plan lies in or beside a day or period of the question: the plan
               writes no day the question does not give, so no day stands in for today
    direction  a question that asks for a difference or a gap and says nothing of which side is
               taken from which has a plan whose answer is not a bare subtraction
    ends       a number of days counts both its end days only where the question says so in
               words, or asks for the length of a run of days, or the days are those of a
               written period; a question that says both end days count has no plan that only
               takes gaps. The convention is the gap: the same day is 0, the next day 1
    left_out   no smallest value, average or pick of the smallest is taken over the listed
               places or regions that occur among the rows, where one with nothing has no row,
               unless the plan itself counts how many occur
    pairs      no count of rows that hold an entity once per place it has rows at, unless the
               question asks for pairs or combinations
    repeated   no sum and no average of a value of the parent record over detail rows, where a
               record with several rows counts several times
    one_row    no count of the rows of a step that keeps the first row of an order: such a
               count is 0 or 1
    weekday    the question names a weekday or a weekend if and only if the plan tests weekdays
    number     a number of the plan other than 0, 1 and 100 is written in the question, also as
               a hundredth (an amount given in major units) or one beside it (a bound written
               the other way round)
    unused     a number of the question other than 0 and 1 is used by the plan in the same way,
               unless it is the count of the listed places, regions or states or the length of
               a year or of a month
    marker     a question that names the marker has a plan that reads it
    negation   a word of negation or exclusion in the question is met by a negative construct of
               the plan: not, is not, a count that must be 0, a difference, an undefined value
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial import span_evidence_guard
from trial.span_draft_plan import Features
from trial.span_evidence_terms import WDAY, WINDOW, lex
from trial.span_staged_terms import AREA, DATE, FLAG, FLAGADJ, NUM, STATE, WORD, ZONE

RULES = (
    "value",
    "invented",
    "day",
    "dated",
    "direction",
    "ends",
    "left_out",
    "pairs",
    "repeated",
    "one_row",
    "weekday",
    "number",
    "unused",
    "marker",
    "negation",
)
# Words that say which side of a difference is taken from which, or that only one sign can occur.
_DIRECTION = re.compile(
    r"(?i)\b(?:more|less|fewer|than|exceeds?|exceeded|minus|subtract\w*|negative|positive|ahead|behind|"
    r"beats?|above|below|over|under|highest|lowest|largest|smallest|biggest|most|fewest|least|"
    r"earliest|latest|first|last|longest|shortest|before|after|later|earlier|from)\b"
)
_DIFFERENCE = re.compile(r"(?i)\b(?:difference|gap)\b")
# Words that say both end days of a number of days count.
_BOTH_ENDS = re.compile(
    r"(?i)\binclusive(?:ly)?\b"
    r"|\bboth(?:\s+of)?(?:\s+(?:the|these|those))?\s+(?:end\s+)?(?:days?|dates?|ends?|endpoints?)\b"
    r"[^.?!;]{0,30}\b(?:included|counted|count|counts|counting)\b"
    r"|\b(?:counting|including|count|include)\s+both\b"
    r"|\b(?:days?|dates?)\b[^.?!;,]{0,40}\bboth\s+(?:included|counted|count)\b"
    r"|\bcount\w*\s+the\s+(?:first|start\w*|earliest)\b[^.?!;,]{0,25}\band\b[^.?!;,]{0,25}"
    r"\b(?:last|end\w*|latest|final)\b"
    r"|\b(?:is|as)\s+day\s+(?:1|one)\b"
    r"|\bsame\s+day\b[^.?!;,()]{0,25}\b(?:is|as|gives?|counts?)\s+(?:as\s+)?(?:1|one)\b"
)
# Words that ask for the length of a run of days: every day of a run counts.
_RUN = re.compile(r"(?i)\b(?:runs?|streaks?|in a row|consecutive|unbroken|back[- ]to[- ]back)\b")
_PAIRS = re.compile(r"(?i)\b(?:pairs?|combinations?|separately|once (?:per|for each|in each))\b")
_COUNT_WORDS = {"once": 1, "twice": 2, "double": 2, "pair": 2, "second": 2, "half": 2, "third": 3}
_CALENDAR = frozenset({7, 12, 24, 28, 29, 30, 31, 52, 60, 365, 366})
_FREE = frozenset({0, 1, 100})
_NEGATIVE = frozenset({"not", "ne", "sub", "null", "zero"})


def uncovered(question: str, release: Release, features: Features) -> tuple[str, ...]:
    """The reasons a plan does not cover its question, each as "rule: detail"; () where every
    rule holds. A question the lexer cannot cut gives the reason "lexer"."""
    try:
        toks = lex(question, release)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return ("lexer: the question is not read",)
    event = release.detail if isinstance(release, RelatedRelease) else release
    zones = release.permitted_zones if isinstance(release, RelatedRelease) else ()
    codes = {code: name for name, code in event.states}
    states, areas, regions = set(), set(), set()
    numbers: set[int] = set()
    days: set[str] = set()
    windows: list[tuple[str, str]] = []
    weekdays = marker = negated = False
    for t in toks:
        if t.kind == STATE and isinstance(t.value, str):
            states.add(t.value)
        elif t.kind == AREA and isinstance(t.value, str):
            areas.add(t.value)
        elif t.kind == ZONE and isinstance(t.value, str):
            regions.add(t.value)
        elif t.kind == DATE and isinstance(t.value, str):
            days.add(t.value)
        elif t.kind == WINDOW and isinstance(t.value, tuple):
            windows.append((t.value[0], t.value[1]))
        elif t.kind == WDAY:
            weekdays = True
        elif t.kind in (FLAG, FLAGADJ):
            marker = True
        elif t.kind == NUM and isinstance(t.value, int):
            numbers.add(t.value)
        elif t.kind == WORD:
            if isinstance(t.value, int):
                numbers.add(t.value)
            if t.text in _COUNT_WORDS:
                numbers.add(_COUNT_WORDS[t.text])
            if span_evidence_guard.meaning(t.text) == "polarity":
                negated = True
            form = span_evidence_guard.state_named(t.text, release)
            if form is not None:
                states.add(form[1])
    out: list[str] = []
    for kind, named, used, every in (
        ("state", states, features.states, set(codes)),
        ("place", areas, features.places, set(event.permitted_areas)),
        ("region", regions, features.regions, set(zones)),
    ):
        if named != every:
            out += [f"value: {kind} {codes.get(v, v)} is named and not used" for v in sorted(named - used)]
        out += [f"invented: {kind} {codes.get(v, v)} is used and not named" for v in sorted(used - named)]
    calendar = bool(features.ops & {"year", "month"})
    plan_days = sorted(features.dates)
    for day in sorted(days):
        if not calendar and not any(_near(day, d) for d in plan_days):
            out.append(f"day: {day} is named and not used")
    for first, last in windows:
        if not calendar and not any(_inside(d, first, last) for d in plan_days):
            out.append(f"day: the period {first} to {last} is named and not used")
    for d in plan_days:
        if not any(_near(d, day) for day in days) and not any(_inside(d, a, b) for a, b in windows):
            out.append(
                f"dated: the plan writes the day {d}, which the question does not give; a day counted "
                'from a given day is ["add", day, n] or ["sub", day, n]'
            )
    if features.signed and _DIFFERENCE.search(question) and not _DIRECTION.search(question):
        out.append("direction: a difference without a direction is answered with a sign")
    both = _BOTH_ENDS.search(question) is not None
    if "both" in features.ends and not both and not _RUN.search(question):
        out.append(
            "ends: the plan counts both end days of a number of days and the question does not say that "
            'both count; a number of days from one day to another is the gap, ["days", d1, d2, "gap"], '
            "unless the question says otherwise"
        )
    closed = "between" in features.ops or {"ge", "le"} <= features.ops
    if both and features.ends == {"gap"} and not closed:
        out.append("ends: the question says that both end days count and the plan takes only gaps")
    out += [f"left_out: {what}; start from the listed places or regions" for what in features.left_out]
    if features.pairs and not _PAIRS.search(question):
        out += [f"pairs: {what}" for what in features.pairs[:1]]
    out += [
        f"repeated: {what}; a value of a record is read over the records, each once"
        for what in features.repeated[:1]
    ]
    out += [
        f"one_row: {what}; a count of things reads every one of them, and the first of each is a "
        'first value within a group or a window with "per"'
        for what in features.one_row[:1]
    ]
    if weekdays != features.weekdays:
        out.append("weekday: " + ("named and not tested" if weekdays else "tested and not named"))
    written = numbers | {n * 100 for n in numbers} | {n + d for n in numbers for d in (-1, 1)}
    for n in sorted(set(features.numbers)):
        if abs(n) not in _FREE and n not in written and abs(n) not in written:
            out.append(f"number: {n} is used and not written")
    used_numbers = set(features.numbers)
    reach = (
        used_numbers
        | {n // 100 for n in used_numbers if n % 100 == 0}
        | {n + d for n in used_numbers for d in (-1, 1)}
    )
    sizes = {len(event.permitted_areas), len(zones), len(event.states)}
    for n in sorted(numbers):
        if n in _FREE or n in reach or n in sizes or n in _CALENDAR or 1900 <= n <= 2100:
            continue
        out.append(f"unused: {n} is written and not used")
    if marker and not features.flag:
        out.append("marker: named and not read")
    if negated and not (features.ops & _NEGATIVE):
        out.append("negation: a word of negation and no negative construct")
    return tuple(out)


def _near(a: str, b: str) -> bool:
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days) <= 1


def _inside(day: str, first: str, last: str) -> bool:
    d = date.fromisoformat(day)
    return date.fromisoformat(first) - timedelta(days=1) <= d <= date.fromisoformat(last) + timedelta(days=1)
