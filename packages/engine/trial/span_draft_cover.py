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
               words, or, where it measures no time from one day to another, asks for the
               length of a run of days or the days covered, or the days are those of a written
               period; an inclusion written right after a period or a range of numbers, and a
               clause that makes several rows of one day one day of a list of days ("several
               checks on the same day count as one day"), say nothing of a number of days. A
               question that says both end days count has no plan that only takes gaps, and the
               reason quotes its words. The convention is the gap: the same day is 0, the next
               day 1
    left_out   where the question asks that every listed place or region takes part (it asks
               for those with none, names two or more of them, or names the list by its size),
               no smallest value, average or pick of the smallest is taken over those that
               occur among the rows, unless the plan itself counts how many occur; otherwise a
               smallest value over those that occur is the reading
    pairs      no count of rows that hold an entity once per place it has rows at, unless the
               question asks for pairs or combinations
    repeated   no sum and no average of a value of the parent record over detail rows, where a
               record with several rows counts several times
    one_row    no count of the rows of a step that keeps the first row of an order: such a
               count is 0 or 1
    spread     an average or a count across groups is taken as `groups` asks of a pick: over the
               groups the question says take part
    groups     an order or a largest or smallest value over groups (places, regions, the things
               the rows belong to) is taken over the groups the question says take part: only
               those with a matching record, or every listed one with one without a record as
               0. A question that says neither, or both, has no plan with such a pick; a plan
               whose groups are partly the one and partly the other is refused too
    negative   a rounding of a value that can be below 0 (an average, a share or a quotient of
               signed amounts) stands only where the question says how a value below 0 is
               rounded: rounded down, half up and the like name another whole number for -2.5
               or -2.4 under each of two defensible readings
    backward   no number of days from a later day to an earlier one, a day of the row after it to
               a day or a day to that of the row before it in their order, where the question
               speaks of no day before another: such a number is never above 0
    years      a pick among the years that occur among the rows stands only where the question does
               not say that every year of a range takes part, also one without any row: such a
               question starts from the listed years
    shifted    a day some years or months after another stands only where the question says where a
               day of the month that the month reached lacks goes (29 February one year on, 31
               January one month on), and the plan takes it there: the last day of that month, or
               the first day of the next
    months     a number of whole months stands only where the question says how a month that has
               no such day counts (31 January to 28 February); a number of calendar months only
               where the question speaks of calendar months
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
from trial.span_draft_catalog import catalog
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
    "groups",
    "negative",
    "spread",
    "months",
    "backward",
    "shifted",
    "years",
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
_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
# A qualifier that says both ends are included. Written right after a period or a range of
# numbers ("1 to 31 March, both days included", "1 to 30 days later, both ends included") it
# says so of that period or range, not of a number of days.
_INCLUDED = re.compile(
    r"(?i)\binclusive(?:ly)?\b"
    r"|\bboth(?:\s+of)?(?:\s+(?:the|these|those))?\s+(?:end\s+)?(?:days?|dates?|ends?|endpoints?)\b"
    r"[^.?!;]{0,30}\b(?:included|counted|count|counts|counting)\b"
    r"|\b(?:days?|dates?)\b[^.?!;,]{0,40}\bboth\s+(?:included|counted|count)\b"
    r"|\bboth\s+included\b"
)
# Words that say both end days of a number of days count, wherever they stand.
_BOTH_COUNTED = re.compile(
    r"(?i)\b(?:counting|including|count|include)\s+both\s+(?:the\s+|its\s+|their\s+)?"
    r"(?:days?|dates?|ends?|endpoints?|first|start\w*|earliest|day\s+of)\b"
    r"|\bcount\w*\s+the\s+(?:first|start\w*|earliest)\b[^.?!;,]{0,25}\band\b[^.?!;,]{0,25}"
    r"\b(?:last|end\w*|latest|final)\b"
    r"|\bboth\s+the\s+(?:first|start\w*|earliest)\b[^.?!;]{0,40}\band\s+the\s+(?:last|end\w*|latest|final)\b"
    r"[^.?!;]{0,30}\b(?:included|counted|count|counts|counting|inclusive)\b"
    r"|\b(?:is|as|being)\s+day\s+(?:1|one)\b"
    # A day's position in its period, as an ordinal: "3 February is day 34 of its quarter".
    r"|\b(?:is|as|being)\s+day\s+\d+\s+of\s+(?:its|the|that|their)\s+(?:calendar\s+)?(?:quarter|month|year|week)\b"
    r"|\bsame\s+day\b[^.?!;,()]{0,25}\b(?:is|as|gives?|counts?)\s+(?:as\s+)?(?:1|one)\b"
    r"|\b(?:span|length|period|duration|count)\s+of\s+(?:1|one)\b(?!\s+(?:week|month|year|hour))"
    # A span from a day that is not written as a date up to and including another day: "from the
    # day after its pledge's day up to and including the parcel's own day".
    rf"|\bfrom\s+(?!\d|(?:{_MONTHS})\b)[^.?!;]{{0,80}}?\bup\s+to\s+and\s+including\b"
)
# A clause that makes several rows of one day one day of a list of days ("several checks on the
# same day count as one day"): it says nothing of the end days of a number of days, unless it
# speaks of the first or the last day itself.
_ONE_DAY = re.compile(
    r"(?i)\bon\s+(?:the\s+same|one|a\s+single|that)\s+day\b[^.?!;()]{0,40}?"
    r"\bcount(?:s|ed|ing)?\s+(?:as\s+|only\s+)?(?:one|a\s+single|once)\b"
)
_END_WORDS = re.compile(r"(?i)\b(?:first|last|earliest|latest|start\w*|end\w*|begin\w*|final)\b")
# The end of a text that is a day, a month or a year, before punctuation.
_DATED_END = re.compile(
    rf"(?i)(?:\d{{4}}-\d{{2}}-\d{{2}}|\b\d{{1,4}}(?:st|nd|rd|th)?|\b(?:{_MONTHS})\.?)[\s,;:()\-\u2013\u2014]*$"
)
# A range of numbers or months that ends shortly before the end of a text.
_RANGE_END = re.compile(
    rf"(?i)(?:\b\d+(?:st|nd|rd|th)?|\b(?:{_MONTHS}))\s+(?:to|and|through|until|till|-|\u2013)\s+"
    rf"(?:\d+|(?:{_MONTHS}))\b[^.?!;\d]{{0,20}}$"
)
# Words that ask for the length of a run of days, or for the days covered: every day counts.
_RUN = re.compile(r"(?i)\b(?:runs?|streaks?|in a row|consecutive|unbroken|back[- ]to[- ]back)\b")
_COVERED = re.compile(r"(?i)\bdays\s+(?:on\s+which|when)\b|\bcover(?:s|ed|ing)?\b")
# Words that measure the time from one day to another: the difference of two days.
_INTERVAL = re.compile(
    rf"(?i)\bbetween\b(?![^.?!;]{{0,12}}(?:\d|\b(?:{_MONTHS})\b))"
    r"|\b(?:gaps?|apart|elapsed|since|intervals?|wait\w*|passed|separat\w*|next|previous|preceding)\b"
)
# Words that ask for the listed places or regions with none among them, or for all of them.
_WITH_NONE = re.compile(
    r"(?i)\b(?:with|having|has|had)\s+(?:no|none|nothing|zero)\b[^.?!;]{0,50}"
    r"\b(?:counts?|counted|counting|as|takes?\s+part|included?)\b"
    r"|\b(?:counts?|counted|counting|taken?|treat(?:ed)?)\s+as\s+(?:0|zero|having\s+(?:0|zero|none|no))\b"
    r"|\b(?:including|even)\s+(?:those|any|one|ones|the\s+ones?|a|an)\b[^.?!;]{0,40}"
    r"\b(?:no|none|nothing|zero|without)\b"
)
_LIST_SIZE = re.compile(
    r"(?i)\b(?:the|our|all|both|each\s+of\s+the|all\s+of\s+the|any\s+of\s+the)\s+"
    r"(two|three|four|five|six|seven|eight|nine|ten|\d+)\b"
)
_SIZES = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten".split())}
_PAIRS = re.compile(r"(?i)\b(?:pairs?|combinations?|separately|once (?:per|for each|in each))\b")
# The reason of the rule `groups` where the question does not say which groups take part: no plan
# answers such a question, so the reply does not go back to the model.
UNSAID = "the question does not say whether"
# Words that speak of ties, and of one day before another.
_TIE_WORDS = re.compile(
    r"(?i)\bties?\b|\btied\b|\blevel\b|\bequal\b|\bsame\b|\balphabetical\w*\b"
    r"|\b(?:lowest|highest|smallest|largest|lower|higher|smaller|larger|first)\s+(?:\w+\s+)?(?:id|identifier|number)\b"
)
_BEFORE_WORDS = re.compile(r"(?i)\bbefore\b|\bearlier\b|\bnegative\b|\bprecede\w*\b")
# Words of the name of a column that name no kind of thing.
# Words that say how a month without the day of the month of the first day counts.
_MONTH_END = re.compile(
    r"(?i)\blast day of (?:the|that|a|its) (?:shorter |target )?month\b|\bend of (?:the|that|a) month\b"
    r"|\bmonth[- ]ends?\b|\bshorter month\b|\bsame day of the month\b|\b31 January\b[^.?!;]{0,60}\bFebruary\b"
    r"|\bon its last day\b|\bshorter than the (?:29th|30th|31st)\b"
)
# Words that say a day the month reached lacks goes to the first day of the next month, or to the
# last day of that month.
_LACKS_NEXT = re.compile(
    r"(?i)\b1(?:st)?\s+(?:of\s+)?March\b|\bMarch\s+1(?:st)?\b|\bfirst day of the (?:next|following) month\b"
)
_LACKS_END = re.compile(r"(?i)\b28(?:th)?\s+(?:of\s+)?February\b|\bFebruary\s+28(?:th)?\b")
# Not followed by a value that is compared: "with a strictly higher total" names no record.
_NO_VALUE = (
    r"(?!\s+(?:strictly\s+|much\s+|far\s+)?(?:higher|lower|larger|smaller|greater|bigger|better|worse|"
    r"total|sum|count|value|amount|rank|share|number|score|average|figure)\b)"
)
# Words that say every year of a range takes part, also one without any row.
# A run of two or more qualifiers of the rows counted ("of every status, in every year and at every
# hall"): they say which rows count, not which years compete.
_QUALIFIER = r"(?:of|in|at|on|from|for|across)\s+(?:every|any|each|all)\s+\w+(?:\s+(?!and\b)\w+)?"
_SCOPE_RUN = re.compile(rf"(?i)\b{_QUALIFIER}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){_QUALIFIER})+")
_EVERY_YEAR = re.compile(
    r"(?i)\b(?:a|any|each)\s+year\s+(?:with\s+(?:no|none|nothing)|without)\b"
    r"|\bevery\s+(?:one\s+of\s+the\s+\w+\s+)?years?\b|\beach\s+of\s+(?:these|the)\s+(?:\w+\s+)?years\b"
)
# Words that say how a value below 0 is rounded: a verb of rounding (round, truncate, or the verb
# cut, never a word that begins with it) and a direction or a written negative example.
_NEGATIVE_ROUNDING = re.compile(
    r"(?i)\b(?:round\w*|truncat\w*|cut|cuts)\b(?:[^.?!;]|(?<=\d)\.(?=\d)){0,120}(?:\b(?:negative|below\s+zero|less\s+than\s+zero|"
    r"minus|towards?\s+zero|away\s+from\s+zero|towards?\s+the\s+(?:lower|higher|smaller|larger))\b|(?<![\w-])[-\u2212]\d)"
    r"|\b(?:negative|below\s+zero|less\s+than\s+zero)\b(?:[^.?!;]|(?<=\d)\.(?=\d)){0,120}\b(?:round|truncat)\w*"
)
_NOT_NOUNS = frozenset({"name", "code", "id", "day", "cents"})
# Up to two words; the words that say a group has no record; the rest of its clause; a negation.
_FEW = r"(?:[\w'-]+\s+){0,2}"
_WITHOUT = (
    r"(?:with\s+(?:no|none|nothing|zero)|without|having\s+(?:no|none)|that\s+(?:has|have|had)\s+(?:no|none)"
    r"|that\s+never\s+(?:has|have|had)"
    r"|which\s+(?:has|have|had)\s+(?:no|none))\b"
)
_CLAUSE = r"[^.?!;]{0,60}?"
_NEGATED = re.compile(r"(?i)\b(?:not|never|cannot)\b|n't\b")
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
        # A question that names the whole list by its number names each of its values.
        whole = kind != "state" and not named and used == every and _numbered(question, release, kind)
        if not whole:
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
        # 1 January and 31 December of a year the question names are that year written as a day.
        if d[5:] in ("01-01", "12-31") and int(d[:4]) in numbers:
            continue
        if not any(_near(d, day) for day in days) and not any(_inside(d, a, b) for a, b in windows):
            out.append(
                f"dated: the plan writes the day {d}, which the question does not give; a day counted "
                'from a given day is ["add", day, n] or ["sub", day, n]'
            )
    if features.signed and _DIFFERENCE.search(question) and not _DIRECTION.search(question):
        out.append("direction: a difference without a direction is answered with a sign")
    said = both_words(question)
    both = bool(said)
    loose = not _INTERVAL.search(question) and bool(_RUN.search(question) or _COVERED.search(question))
    if "both" in features.ends and not both and not loose:
        out.append(
            "ends: the plan counts both end days of a number of days and the question does not say that "
            'both count; a number of days from one day to another is the gap, ["days", d1, d2, "gap"], '
            "unless the question says otherwise"
        )
    closed = "between" in features.ops or {"ge", "le"} <= features.ops
    if both and features.ends == {"gap"} and not closed:
        out.append(
            f'ends: the question says that both end days count ("{said}") and the plan takes only gaps'
        )
    region = _region(release)
    for what in features.left_out:
        over = "region" if region and f"over the {region} values" in what else "place"
        if all_take_part(question, release, over, areas if over == "place" else regions):
            out.append(
                f"left_out: {what}; the question asks for every listed one: start from the listed {over}s"
            )
    out += _groups(question, release, features)
    text = " ".join(question.split())
    if features.months & {"clamped", "day"} and not _MONTH_END.search(text):
        out.append(
            f"months: a number of whole months, and {UNSAID} a month that has no such day of the month "
            "ends on its last day or is not reached, so it gives no figure"
        )
    if features.shifts:
        nxt = _LACKS_NEXT.search(text) is not None
        end = _LACKS_END.search(text) is not None or _MONTH_END.search(text) is not None
        if not (nxt or end) or (nxt and end):
            out.append(
                f"shifted: a day some years or months after another, and {UNSAID} a day of the month "
                "that the month reached lacks goes to the last day of that month or to the first day "
                "of the next, so it gives no figure"
            )
        elif features.shifts != {"next" if nxt else "clamped"}:
            out.append(
                "shifted: the question takes a day the month reached lacks to "
                + ("the first day of the next month" if nxt else "the last day of that month")
                + ", and the plan does not"
            )
    if "pick:year" in features.ops and _EVERY_YEAR.search(_SCOPE_RUN.sub(" ", text)):
        out.append(
            "years: a pick among the years that occur among the rows, and the question has every year "
            'take part, also one without any row: start from {"years": [Y1, Y2]}'
        )
    if features.backward and not _BEFORE_WORDS.search(text):
        out.append(
            f"backward: {features.backward[0]} run from the later day to the earlier one in their "
            "order, so they are never above 0"
        )
    if "calendar" in features.months and not re.search(r"(?i)\bcalendar months?\b", text):
        out.append(
            f"months: a number of calendar months, and {UNSAID} whole months or calendar months are "
            "counted, so it gives no figure"
        )
    out += [w.replace("groups:", "spread:", 1) for w in _groups(question, release, features, features.spread)]
    if features.rounded and not _NEGATIVE_ROUNDING.search(" ".join(question.split())):
        out.append(
            f"negative: {features.rounded[0]} can be below 0, and {UNSAID} a value below 0 is rounded "
            "up or down, towards zero or away from it, so it gives no figure"
        )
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


def both_words(question: str) -> str:
    """The words by which the question says that both end days of a number of days count, ""
    where it does not: words of counting both ends anywhere, or an inclusion that does not
    follow a period or a range. A clause that makes several rows of one day one day of a list
    of days is not read."""
    text = _without_one_day(question)
    found = _BOTH_COUNTED.search(text)
    if found:
        return " ".join(found[0].split())
    for found in _INCLUDED.finditer(text):
        before = text[: found.start()]
        clause = re.split(r"[.?!;\n]", before)[-1][-60:]
        if not (_DATED_END.search(clause) or _RANGE_END.search(clause)):
            return " ".join(found[0].split())
    return ""


def all_take_part(question: str, release: Release, over: str, named: set[str]) -> bool:
    """Whether the question asks that every listed place or region (`over`) takes part, also
    one with no row: it asks for those with none, names two or more of them, or names the list
    by its size ("the four", "all three")."""
    if _WITH_NONE.search(question) or len(named) >= 2:
        return True
    event = release.detail if isinstance(release, RelatedRelease) else release
    size = len(
        release.permitted_zones
        if over == "region" and isinstance(release, RelatedRelease)
        else event.permitted_areas
    )
    for found in _LIST_SIZE.finditer(question):
        word = found[1].lower()
        if _SIZES.get(word, int(word) if word.isdigit() else -1) == size:
            return True
    return False


def taking_part(question: str, release: Release, over: str) -> str:
    """Which groups of a kind (`over`: "place", "region" or "entity") the question says take part
    in a pick: "matched" where it says that only those with a matching record take part, "every"
    where it says that every listed one takes part and one without a record counts as 0, "both"
    where it says both and "" where it says neither. Only words about that kind of thing count,
    and only words that say so: a default for when nothing matches says neither."""
    nouns = _nouns(release, over)
    if not nouns:
        return ""
    text = " ".join(question.split())
    g = "(?:" + "|".join(nouns) + ")"
    matched = any(
        re.search(p, text, re.I)
        for p in (
            rf"\bonly\s+(?:(?:consider|count|include|take|rank|compare|use|keep|look\s+at)\s+)?"
            rf"(?:the\s+|those\s+)?{_FEW}{g}\s+(?:that|which|with|having|where)\b",
            # "Of the parishes with a matching row", but not "the number of parishes with a higher
            # total": a value compared is no matching record.
            # "Among the proposals of that programme that have at least one": the clause is the
            # proposals', where only that or each and one noun stand between.
            rf"\b(?:among|of|from)\s+(?:the\s+|those\s+)?{_FEW}{g}\s+(?:of\s+(?:that|each)\s+\w+\s+)?"
            rf"(?:that|which|with|having|where)\s+"
            rf"{_FEW}(?:at\s+least\s+(?:one|1)|one\s+or\s+more|any|some|a|an)\b{_NO_VALUE}",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:do(?:es)?\s+not|don't|doesn't|is\s+not|are\s+not|isn't|aren't|never|"
            rf"cannot|can't)\s+(?:\w+\s+){{0,2}}?(?:count|take|compete|qualify|considered|included|ranked|part|"
            rf"eligible)",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:is|are)\s+(?:left\s+out|excluded|ignored|skipped|dropped|"
            rf"not\s+considered|not\s+counted)\b",
            rf"\b(?:each|every)\s+{_FEW}{g}\s+(?:with|that\s+has|that\s+have|having)\s+"
            rf"(?:at\s+least\s+(?:one|1)|one\s+or\s+more)\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:has|have|gets?|receives?)\s+no\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:takes?|taking)\s+no\s+part\b",
            rf"\b(?:each|every|any|an?|the)\s+{g}\s+(?:where|at\s+which|in\s+which)\s+(?:it|they|the\s+\w+)\s+"
            rf"(?:has|have|had)\s+(?:at\s+least\s+(?:one|1)|one\s+or\s+more)\b",
            rf"\b(?:ignore|exclude|leave\s+out|skip|disregard|drop)\s+(?:any\s+|the\s+|those\s+|all\s+)?"
            rf"{_FEW}{g}\s+{_WITHOUT}",
        )
    )
    said = [
        found
        for p in (
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:counts?|counted|counting|is\s+counted|are\s+counted|taken|"
            rf"treated|scores?|stands?)\s+(?:as\s+|at\s+)?(?:0|zero)\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:has|have|having)\s+(?:a\s+|an\s+)?(?:[\w-]+\s+)?"
            rf"(?:(?:total|count|sum)s?\s+of\s+)?(?:0|zero)\b",
            rf"\b(?:all|every|each)\b[^.?!;]{{0,30}}\b{g}\s+(?:takes?|taking)\s+part\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\bha(?:s|ve)\s+(?:a\s+|an\s+)?(?:\w+\s+){{0,2}}?(?:total|count|sum|"
            rf"figure|amount|value)s?\s+of\s+(?:0|zero)\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:still|also)\s+(?:takes?\s+part|taking\s+part|counts?|competes?|"
            rf"ranks?|is\s+ranked|are\s+ranked|is\s+included|are\s+included)\b",
            rf"\b{g}\s+{_WITHOUT}{_CLAUSE}\b(?:takes?|taking)\s+part\s+(?:as|at|with)\s+"
            rf"(?:(?:a|an|the)\s+)?(?:[\w-]+\s+){{0,2}}?(?:of\s+)?(?:0|zero)\b",
            rf"\b(?:including|even|also)\s+(?:any\s+|those\s+|the\s+|a\s+|an\s+|every\s+)?{_FEW}{g}\s+{_WITHOUT}",
            rf"\b(?:counting|count|counted|treating|treat|taking|take)\s+(?:a|an|any|each|every|the)\s+{g}\s+"
            rf"{_WITHOUT}{_CLAUSE}\bas\s+(?:0|zero)\b",
        )
        for found in re.finditer(p, text, re.I)
    ]
    # A negation outside the words for "without" ("does not count as 0") says the opposite.
    every = any(not _NEGATED.search(re.sub(_WITHOUT, " ", found[0], flags=re.I)) for found in said)
    # Every listed one named one by one takes part, also one with none.
    listed = over in ("place", "region") and _listed_all(text, release, over)
    if matched and listed and not every:
        # What the question says of one without a matching record decides over the list it names.
        return "matched"
    every = every or listed
    if matched and every:
        return "both"
    return "matched" if matched else "every" if every else ""


def convention(clause: str, rendering: str, question: str) -> bool:
    """Whether the words of a calculation that a comparison names as differing are a convention of
    the plan language the question does not address: the words stand in the rendering as written,
    and they are a tie rule by a further column where the question speaks of no tie, or the 0 of a
    number of days counted with both end days where the later day comes first and the question
    speaks of no day before another."""
    words = " ".join(clause.split()).strip(" .;,")
    if not words or words not in " ".join(rendering.split()):
        return False
    text = " ".join(question.split())
    ties = re.fullmatch(
        r"then\s+[a-z_]+\s+(?:ascending|descending)(?:,?\s*then\s+[a-z_]+\s+(?:ascending|descending))*", words
    )
    if ties and not _TIE_WORDS.search(text):
        return True
    # "Both included" stands with a number of days only where the question says both end days
    # count (the rule `ends`), so the words that differ there are the 0 alone.
    floor = re.fullmatch(r"(?:both included\s*)?\(?0 when the second day is before the first\)?", words)
    return floor is not None and not _BEFORE_WORDS.search(text)


def _groups(
    question: str, release: Release, features: Features, picks: list[tuple[str, str, str]] | None = None
) -> list[str]:
    """The reasons of the rule `groups` for every pick of a plan over groups, or for `picks`."""
    out: list[str] = []
    cat = catalog(release)
    for shape, over, what in features.picks if picks is None else picks:
        said = taking_part(question, release, over)
        noun = {
            "place": cat.role("area").name,
            "region": cat.role("region").name if cat.related else "region",
            "entity": cat.entity,
        }[over].replace("_", " ")
        if said in ("", "both"):
            out.append(
                f"groups: {what}; {UNSAID} a {noun} with no matching record takes part in it, so it gives "
                "no figure"
            )
        elif shape == "mixed" or (said, shape) == ("every", "matched"):
            start = {
                "place": "start from the listed places",
                "region": "start from the listed regions",
                "entity": 'start from the parents with ["rows", AGG]'
                if cat.related
                else "put the condition inside the aggregate over every row",
            }[over]
            if said == "every":
                out.append(
                    f"groups: {what}; the question says every listed {noun} takes part, also one with no "
                    f"matching record, as 0: {start}"
                )
            else:
                out.append(
                    f"groups: {what}; the question says only those with one take part: group the rows "
                    "that match and nothing else"
                )
        elif (said, shape) == ("matched", "every"):
            out.append(
                f"groups: {what}; the question says only those with one take part: group the rows that "
                "match and nothing else"
            )
    return out


def _nouns(release: Release, over: str) -> list[str]:
    """The words a question uses for a kind of group, each with its plural, as patterns: the head
    word of the name of its column, and for a region or an entity the word itself."""
    cat = catalog(release)
    if over == "region" and not cat.related:
        return []
    names = {
        "place": [cat.role("area").name],
        "region": [cat.role("region").name, "region"] if cat.related else [],
        "entity": [cat.role("entity").name, cat.entity.replace(" ", "_")],
    }[over]
    heads = []
    for name in names:
        words = [w for w in name.lower().split("_") if w and w not in _NOT_NOUNS]
        if words and words[-1] not in heads:
            heads.append(words[-1])
    return [_plural(w) for w in heads]


def _plural(word: str) -> str:
    w = re.escape(word)
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return re.escape(word[:-1]) + "(?:y|ies)"
    if word.endswith(("s", "x", "ch", "sh")):
        return w + "(?:es)?"
    return w + "s?"


def _numbered(question: str, release: Release, over: str) -> bool:
    """Whether the question names the listed places or regions (`over`) by their number and their
    noun ("our four service regions", "all three workshops")."""
    cat = catalog(release)
    size = len(cat.places if over == "place" else cat.regions)
    nouns = _nouns(release, over)
    if not size or not nouns:
        return False
    g = "(?:" + "|".join(nouns) + ")"
    text = " ".join(question.split())
    for found in re.finditer(rf"(?i){_LIST_SIZE.pattern[4:]}\s+{_FEW}{g}\b", text):
        word = found[1].lower()
        if _SIZES.get(word, int(word) if word.isdigit() else -1) == size:
            return True
    return False


def _listed_all(text: str, release: Release, over: str) -> bool:
    """Whether the question names every listed place or region one by one: each of them is then
    one of the groups it compares, with or without a record."""
    cat = catalog(release)
    listed = cat.places if over == "place" else cat.regions
    told = _without_codes(text, listed)
    return bool(listed) and all(
        re.search(rf"(?<![\w-]){re.escape(value)}(?![\w-])", told) for value in listed
    )


def _without_codes(text: str, values: tuple[str, ...]) -> str:
    """The question without the words that give a listed value a number as the answer ("answer 1 for
    Pulley, 2 for Piston", "Pulley = 1"): such a list says how to report a value, not which take
    part."""
    names = "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True))
    if not names:
        return text
    code = r"[-\u2212]?\d+"
    found = re.sub(
        rf"(?i)\b{code}\s+(?:for|if\s+it\s+is|when\s+it\s+is|means|stands\s+for)\s+(?:the\s+)?(?:{names})\b",
        " ",
        text,
    )
    return re.sub(rf"(?i)\b(?:{names})\s*(?:=|:|->|\u2192|is\s+coded(?:\s+as)?|as)\s*{code}\b", " ", found)


def _without_one_day(question: str) -> str:
    """The question with every clause that makes several rows of one day one day blanked out,
    unless the clause speaks of a first or a last day."""
    out = question
    for found in _ONE_DAY.finditer(question):
        start = max((question.rfind(c, 0, found.start()) for c in ".?!;(),\n"), default=-1) + 1
        ends = [i for i in (question.find(c, found.end()) for c in ".?!;(),\n") if i >= 0]
        end = min(ends) if ends else len(question)
        if not _END_WORDS.search(question[start:end]):
            out = out[:start] + " " * (end - start) + out[end:]
    return out


def _region(release: Release) -> str:
    """The column of the listed regions, "" where the release has none."""
    return catalog(release).role("region").name if isinstance(release, RelatedRelease) else ""


def _near(a: str, b: str) -> bool:
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days) <= 1


def _inside(day: str, first: str, last: str) -> bool:
    d = date.fromisoformat(day)
    return date.fromisoformat(first) - timedelta(days=1) <= d <= date.fromisoformat(last) + timedelta(days=1)
