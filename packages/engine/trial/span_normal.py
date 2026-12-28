"""Opt-in lexical front end of the span path: source-preserving normal forms before grounding.

The span path grounds its own reading of a question. Before that, this stage rewrites closed
English constructions whose meaning is fixed by grammar, or by the checked release's own labels,
into the forms the grounding already reads. Every rewrite is one occurrence with its source
range, role, binding and justification. It never adds a domain synonym and never removes or
neutralizes an unknown word, a negation, an exclusion or a quantifier it does not prove: anything
it does not prove is left exactly as written, so the question grounds (or fails to) as before.

Roles:

- "count": a multiplicative count of one event phrase with an explicit comparator.

      recorded a Drift check at least twice          ->  recorded at least 2 Drift check
      recorded Drift checks more than once           ->  recorded more than 1 Drift checks
      recorded Drift at least twice                  ->  recorded at least 2 Drift check
      had a Rinsed treatment on two or more occasions ->  had at least 2 Rinsed treatment
      recorded a Leak check two or more times        ->  recorded at least 2 Leak check

  Multipliers: once, twice, thrice, "N times", "N or more times", "on N occasions" (with its
  comparator inside or before it). Comparators: at least, at most, no more than, not more
  than, no fewer / no less / not fewer / not less than, more than, fewer than, less than,
  exactly; or more, or fewer, or less after the number. The counted phrase is either the
  phrase introduced by "a" / "an" right before the count, or the longest run right before it
  of released values and the event noun (with "at"/"in"/"from" before a place). It must link,
  with the release's own linker, to exactly one event noun, or to exactly one released status
  (a status is the status of one event, so the release's own event noun is written after it),
  and to no entity, number or operator cue. The word before the phrase may not be an operator,
  a determiner, a conjunction or a number ("no Drift checks more than once" and "a Leak check
  and Drift checks at least twice" are left as written).
- "quantifier": "multiple" before an event phrase is "at least 2" (more than one).
- "comparator": "not more than N" is "at most N"; "not fewer than N" and "not less than N" are
  "at least N" (a negated strict bound is the complementary closed bound).
- "field-label": the release's own day field written with its other day word ("check dates",
  "check days" for a released "check_day") is that day field; never after a value or a
  number ("the Drift check date" is the date of a Drift check and is left as written).
- "possessive": a plural possessive mark ("stations' checks") names the same noun.
- "whole-population": a quantifier over every released entity or place ("across all
  networks", "over every weather station") names no grouping key and restricts nothing (the
  release scope is that population), so it is removed with its source range. Another
  determiner, a following qualifier, a value or the day keeps it as written. A coordinated
  list of distinct released unit nouns ("across all checks, networks, and weather stations")
  is one modifier; a value, another term, a grouping word or an unreleased noun in the list
  keeps it as written, and the event noun is read only inside a list.
- "occurrence": a verb of occurrence in a connector position ("stations that held four Drift
  checks", "Leak checks held at stations", "did not hold") is the matching form of "record".
- "restated-existential": "at least once", "at least one time" or "on at least one occasion"
  right after an existential one-day phrase of a qualified population is removed: it restates
  that such a day exists.
- "measure-total": after a peak word, "single-day" before the release's amount or quantity label
  is its one-day grain, and "summed", "added up" or "in total" after it restates the total
  ("the highest single-day reading count summed" -> "the highest total reading count on a
  single day").
- "count" after a one-day phrase: "recorded a Drift check on a single day more than once" is
  "recorded more than 1 Drift check on a single day", only for one event phrase at the end of its
  clause, with no negation in the clause and no peak word (`day-count-scope` otherwise).
- "whole-population" without "all": "across the whole network", "across the entire fleet",
  "network-wide", and a clause-final "overall", "in all" or "across the board", over the
  release's entity or place noun or a closed collective that is not a release term.

The first pass (before every role above) reads the frame of the question and its restatements:
"question-frame", "detached-population" and "total-phrase" (span_fronted), and "restatement"
(span_restate: sign, unit, endpoint and emphatic restatements that agree with the reading; one
that contradicts it is named `contradicting-restatement` and refused on every wire).

Left unchanged, each with a named reason in `Normal.refused`: a bare multiplier ("recorded a
Drift check twice": exact or at least?), two comparators for one count, a multiplier of an
amount ("twice the charge"), a count whose phrase is not one linked event phrase, a phrase led
by an operator, "occasions" qualified by an adjective ("separate occasions" may mean days), and
two rewrites over one span.

The normalized text drives the span path's reading, its plan checks and its guards. The
original question keeps controlling identity, the request, hazards, named gaps and admission.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.semantic_terms import _NUMBERS, _name
from trial.stage_graph import NEUTRAL
from trial.synth_ground import CUES, known

_MULTIPLIERS = {"once": 1, "twice": 2, "thrice": 3}
_BEFORE = (
    (("no", "more", "than"), "le"),
    (("not", "more", "than"), "le"),
    (("no", "fewer", "than"), "ge"),
    (("not", "fewer", "than"), "ge"),
    (("no", "less", "than"), "ge"),
    (("not", "less", "than"), "ge"),
    (("at", "least"), "ge"),
    (("at", "most"), "le"),
    (("more", "than"), "gt"),
    (("fewer", "than"), "lt"),
    (("less", "than"), "lt"),
    (("exactly",), "eq"),
)
_AFTER = ((("or", "more"), "ge"), (("or", "fewer"), "le"), (("or", "less"), "le"))
# A negated strict bound before a number: the complementary closed bound.
_NEGATED_BOUND: dict[tuple[str, ...], str] = {
    ("more", "than"): "le",
    ("fewer", "than"): "ge",
    ("less", "than"): "ge",
}
_WRITTEN = {"ge": "at least", "le": "at most", "gt": "more than", "lt": "fewer than", "eq": "exactly"}
# Words after a multiplier that make it a multiplier of an amount, never a count.
_AMOUNT_NEXT = frozenset({"the", "as", "that", "this", "their", "its", "more", "less", "larger", "higher"})
_ARTICLES = frozenset({"a", "an"})
_OCCASIONS = frozenset({"occasion", "occasions"})
_OCCASION_ADJECTIVES = frozenset({"separate", "different", "distinct", "individual", "unique"})
# Words that may not lead a counted phrase: an operator, a determiner or a quantifier owns it,
# or a conjunction may share the count with an earlier phrase ("a Drift check and Leak checks at
# least twice"). An article before an article-less run would be left behind by the rewrite.
_LEAD_STOP = CUES | frozenset(
    "the this that these those their its his her our your both some any no each every all a an and "
    "but".split()
)
# Inside an article-less phrase: released values, the event noun, and a preposition before a place.
_PHRASE_TOKEN = re.compile(r"@(?:event|[sar][0-9]+)")
_PLACE = re.compile(r"@[ar][0-9]+")
_PLACE_PREPOSITIONS = frozenset({"at", "in", "from"})
_STATUS = re.compile(r"@s[0-9]+")
_DAY_ENDINGS = ("day", "days", "date", "dates")
_MAX_PHRASE = 6

# Verbs of occurrence: a finite verb, a participle or a passive that only links an entity to its
# events, or an event to where it took place ("stations that held four Drift checks", "Leak
# checks held at stations"). None of them names a fact of its own, so each has the role of the
# release's neutral connector "record". A verb that carries a fact ("cancelled", "rescheduled",
# "failed") is not in the class. The chart and the missing-fact reader use the same class.
# Transitive forms link an entity to its events or an event to its place; the intransitive ones
# ("occurred", "took place") only follow their events.
OCCURRENCE_PAST = frozenset("held ran organized organised conducted staged hosted performed".split())
OCCURRENCE_ING = frozenset(
    "holding running organizing organising conducting staging hosting performing".split()
)
OCCURRENCE_PRESENT = frozenset("holds runs organizes organises conducts stages hosts performs".split())
OCCURRENCE_BASE = frozenset("hold run organize organise conduct stage host perform".split())
OCCURRENCE_EVENT = frozenset("occurred happened occurring happening occurs happens occur happen".split())
# Two-word forms, by tense: "carried out by", and the intransitive "took place at".
OCCURRENCE_PHRASES: dict[tuple[str, str], str] = {
    ("carried", "out"): "past",
    ("carrying", "out"): "ing",
    ("carries", "out"): "present",
    ("carry", "out"): "base",
}
OCCURRENCE_EVENT_PHRASES = frozenset(
    {("took", "place"), ("taken", "place"), ("taking", "place"), ("takes", "place"), ("take", "place")}
)
OCCURRENCE = (
    OCCURRENCE_PAST
    | OCCURRENCE_ING
    | OCCURRENCE_PRESENT
    | OCCURRENCE_BASE
    | OCCURRENCE_EVENT
    | frozenset(w for pair in [*OCCURRENCE_PHRASES, *OCCURRENCE_EVENT_PHRASES] for w in pair)
)
# A verb of occurrence is a connector only between these words: after the entity, an event, a
# value, a relative word, an auxiliary or a negation, and before what a condition or a place
# starts with. Anything else ("held back", "a run", "on hold") is left as written.
_OCCURRENCE_BEFORE = frozenset(
    "that which who never not also ever and , were was been be being is are have has had did do does".split()
)
_OCCURRENCE_AFTER = frozenset(
    "a an any some no zero at more fewer less exactly multiple both the by in on from during".split()
)
# Existential one-day phrases: a preposition, one of these determiners, an optional "calendar",
# and "day" or "date". The chart reads the same closed form.
_ONE_DAY_PREP = frozenset({"on", "in", "during"})
EXISTENTIAL_DAY: tuple[tuple[str, ...], ...] = (
    ("the", "same"),
    ("a", "single"),
    ("any", "single"),
    ("any", "one"),
    ("one", "single"),
    ("at", "least", "one"),
    ("one",),
    ("a",),
    ("any",),
)
# Restatements of an existential: that such a day exists at least once.
_AT_LEAST_ONCE: tuple[tuple[str, ...], ...] = (
    ("at", "least", "once"),
    ("at", "least", "one", "time"),
    ("on", "at", "least", "one", "occasion"),
)
_PEAK_WORDS = frozenset(
    "most largest highest maximum peak busiest greatest biggest fewest least smallest lowest minimum".split()
)
_MAX_PEAK = frozenset("highest largest greatest maximum biggest".split())
_TOTAL_AFTER: tuple[tuple[str, ...], ...] = (("summed",), ("added", "up"), ("in", "total"))
_AUX_BE_HAVE = frozenset("were was been be being is are have has had".split())
_NEGATIONS = frozenset({"no", "not", "never", "without", "none", "neither", "nor"})
_TERM = re.compile(r"@(?:entity|event|[sar][0-9]+)")
_VALUE_TERM = re.compile(r"@(?:event|[sar][0-9]+)")


@dataclass(frozen=True)
class Edit:
    """One rewrite: the original source range, its replacement, and why it is the same."""

    start: int  # character offsets into the original question
    end: int
    source: str
    text: str
    role: str
    binding: str
    justification: str


@dataclass(frozen=True)
class Normal:
    question: str
    text: str
    edits: tuple[Edit, ...] = ()
    refused: tuple[str, ...] = ()
    # The text is the chart's typed restatement (span_chart), not a splice of the edits: each
    # edit is then the source range and role of one typed constituent.
    chart: bool = False


@dataclass(frozen=True)
class _Word:
    text: str
    low: str
    start: int
    end: int


@dataclass(frozen=True)
class _Count:
    value: int
    start: int  # word index of the first word of the count
    end: int  # word index past its last word
    op: str | None  # a comparator written inside the count ("two or more times")


def _words(question: str) -> list[_Word]:
    return [
        _Word(m.group(0), m.group(0).casefold(), m.start(), m.end())
        for m in re.finditer(r"[A-Za-z]+|[0-9]+|[^\sA-Za-z0-9]", question)
    ]


def _number(w: str) -> int | None:
    if w.isdigit():
        return int(w)
    value = _NUMBERS.get(w)
    return int(value) if value is not None else None


def _after(lows: tuple[str, ...], k: int) -> str | None:
    return next((op for words, op in _AFTER if lows[k : k + len(words)] == words), None)


def _ahead(lows: tuple[str, ...], k: int) -> tuple[str, int] | None:
    """A comparator starting at word k: (op, its end index)."""
    for words, op in _BEFORE:
        if lows[k : k + len(words)] == words:
            return op, k + len(words)
    return None


def _count(lows: tuple[str, ...], k: int) -> _Count | str | None:
    """The count starting at word k, the reason it is refused, or None when there is none."""
    w = lows[k]
    if w in _MULTIPLIERS:
        return _Count(_MULTIPLIERS[w], k, k + 1, None)
    n = _number(w)
    if n is not None and k + 1 < len(lows):
        if lows[k + 1] in ("times", "time"):
            if (n == 1) != (lows[k + 1] == "time"):
                return None  # "1 times", "2 time": not a closed form
            return _Count(n, k, k + 2, None)
        op = _after(lows, k + 1)
        if op is not None and lows[k + 3 : k + 4] == ("times",):
            return _Count(n, k, k + 4, op)  # "two or more times"
    if w != "on":
        return None
    # "on at least two occasions", "on two or more occasions", "on more than one occasion"
    j = k + 1
    ahead = _ahead(lows, j)
    op = None
    if ahead is not None:
        op, j = ahead
    n = _number(lows[j]) if j < len(lows) else None
    if n is None:
        return None
    j += 1
    later = _after(lows, j)
    if later is not None:
        if op is not None:
            return "two-comparators"
        op, j = later, j + 2
    if j < len(lows) and lows[j] in _OCCASION_ADJECTIVES:
        return "occasions-qualified" if j + 1 < len(lows) and lows[j + 1] in _OCCASIONS else None
    if j >= len(lows) or lows[j] not in _OCCASIONS:
        return None
    if (lows[j] == "occasion") != (n == 1 and later is None):
        return None  # "on two occasion", "on one occasions": not a closed form
    return _Count(n, k, j + 1, op)


def _before(lows: tuple[str, ...], n: int) -> tuple[str, int] | None:
    """The comparator ending right before word n: (op, its first word index)."""
    for words, op in _BEFORE:
        m = len(words)
        if n - m >= 0 and lows[n - m : n] == words:
            return op, n - m
    return None


def _linked(text: str, r: Release) -> list[str] | None:
    try:
        return link(text.casefold(), r).split()
    except _ERRORS:
        return None


def _event_phrase(text: str, r: Release) -> str:
    """Why this text is not exactly one linked event phrase, or the empty string."""
    tokens = _linked(text, r)
    if tokens is None:
        return "phrase-unlinked"
    if tokens.count("@event") != 1:
        return "phrase-not-one-event"
    if "@entity" in tokens or any(re.fullmatch(r"[+-]?[0-9]+", w) for w in tokens):
        return "phrase-with-entity-or-number"
    if any(w in CUES for w in tokens):
        return "phrase-with-cue"
    return ""


def _head(r: Release) -> str:
    """The release's own event noun, singular: the last word of its item label."""
    e = r.detail if isinstance(r, RelatedRelease) else r
    return _name(e.item).split()[-1]


def _bare(tokens: list[str]) -> bool:
    """Released values, the event noun and a preposition right before a place, led by a value
    or the event noun."""
    if not tokens or not _PHRASE_TOKEN.fullmatch(tokens[0]):
        return False
    for i, w in enumerate(tokens):
        if _PHRASE_TOKEN.fullmatch(w):
            continue
        if w in _PLACE_PREPOSITIONS and i + 1 < len(tokens) and _PLACE.fullmatch(tokens[i + 1]):
            continue
        return False
    return True


def _led(ws: list[_Word], start: int) -> bool:
    """Whether the word before a phrase is an operator, a determiner or a number that owns it."""
    if start == 0:
        return False
    w = ws[start - 1].low
    return w in _LEAD_STOP or _number(w) is not None


def _phrase(
    question: str, ws: list[_Word], lows: tuple[str, ...], stop: int, r: Release
) -> tuple[str | None, int | None, str, str]:
    """The counted phrase ending right before word `stop`: (first word index, phrase, text to
    count) or the reason there is none."""
    article = next(
        (j for j in range(stop - 1, max(-1, stop - 1 - _MAX_PHRASE), -1) if lows[j] in _ARTICLES),
        None,
    )
    reason = "no-event-phrase"
    if article is not None and all(ws[j].text.isalnum() for j in range(article + 1, stop)):
        if article + 1 < stop:
            phrase = question[ws[article + 1].start : ws[stop - 1].end]
            reason = _event_phrase(phrase, r)
            if not reason:
                return ("phrase-led-by-operator" if _led(ws, article) else None), article, phrase, phrase
    # The longest run of released values and the event noun right before the count.
    for start in range(max(0, stop - _MAX_PHRASE), stop):
        if not all(ws[j].text.isalnum() for j in range(start, stop)):
            continue
        phrase = question[ws[start].start : ws[stop - 1].end]
        tokens = _linked(phrase, r)
        if tokens is None or not _bare(tokens):
            continue
        if _led(ws, start):
            return "phrase-led-by-operator", start, phrase, phrase
        if tokens.count("@event") == 1:
            return None, start, phrase, phrase
        statuses = [w for w in tokens if _STATUS.fullmatch(w)]
        if "@event" not in tokens and len(statuses) == 1:
            # A released status is the status of one event: the release's own event noun.
            counted = f"{phrase} {_head(r)}"
            if not _event_phrase(counted, r):
                return None, start, phrase, counted
        break  # the longest run decides; a shorter run would split a value
    return reason, None, "", ""


def _counts(
    question: str, ws: list[_Word], lows: tuple[str, ...], r: Release, refused: list[str]
) -> list[Edit]:
    edits: list[Edit] = []
    k = 0
    while k < len(ws):
        found = _count(lows, k)
        if found is None:
            k += 1
            continue
        if isinstance(found, str):
            refused.append(found)
            k += 1
            continue
        end = found.end
        nxt = lows[end] if end < len(ws) else ""
        if nxt in _AMOUNT_NEXT or (nxt and _number(nxt) is not None):
            refused.append("multiplier-of-amount")
            k = end
            continue
        before = _before(lows, found.start)
        after = _after(lows, end)
        written = [op for op in (found.op, before[0] if before else None, after) if op is not None]
        if len(written) > 1:
            refused.append("two-comparators")
            k = end
            continue
        if not written:
            refused.append("bare-multiplier")
            k = end
            continue
        op = written[0]
        stop = before[1] if before else found.start
        finish = end + (2 if after else 0)
        day = _day_before(lows, stop)
        if day is not None:
            dated = _day_count(question, ws, lows, r, day, stop, finish, op, found.value)
            if isinstance(dated, str):
                refused.append(dated)
            else:
                edits.append(dated)
            k = finish
            continue
        reason, first, _, counted = _phrase(question, ws, lows, stop, r)
        if reason or first is None:
            refused.append(reason or "no-event-phrase")
            k = finish
            continue
        source = question[ws[first].start : ws[finish - 1].end]
        edits.append(
            Edit(
                ws[first].start,
                ws[finish - 1].end,
                source,
                f"{_WRITTEN[op]} {found.value} {counted}",
                "count",
                f"{op} {found.value} over '{counted}'",
                "a multiplier or a number of occasions with an explicit comparator counts the "
                "events of one linked event phrase; the number and its comparator are written "
                "before that phrase",
            )
        )
        k = finish
    return edits


def _day_before(lows: tuple[str, ...], stop: int) -> int | None:
    """The first word of an existential one-day phrase that ends right before word `stop`."""
    for d in range(stop - 1, max(-1, stop - 8), -1):
        if one_day_end(lows, d) == stop:
            return d
    return None


def _day_count(
    question: str,
    ws: list[_Word],
    lows: tuple[str, ...],
    r: Release,
    day: int,
    stop: int,
    finish: int,
    op: str,
    value: int,
) -> Edit | str:
    """A count written after the one-day phrase of its event ("recorded a Drift check on a single
    day more than once"): the count of that event on that day, or the reason its scope is not
    clear.

    The scope is clear only for one linked event phrase right before the day phrase, at the end
    of its clause, in a question about entities, with no negation in the clause and no peak word
    before. "at least once" there restates the existential day (lexical role
    "restated-existential") and is never a count.
    """
    if op == "ge" and value == 1:
        return "day-count-existential"
    if finish < len(ws) and lows[finish] not in (".", "?", ",", ";", "!"):
        return "day-count-scope"
    reason, first, _, counted = _phrase(question, ws, lows, day, r)
    if reason or first is None:
        return "day-count-scope"
    clause = first
    while clause > 0 and lows[clause - 1] not in (",", ";", ".", "?"):
        clause -= 1
    if set(lows[clause:first]) & _NEGATIONS:
        return "day-count-scope"
    if any(w in _PEAK_WORDS and not (i > 0 and lows[i - 1] == "at") for i, w in enumerate(lows[:first])):
        return "day-count-scope"
    if "@entity" not in (_linked(question[: ws[first].start], r) or []):
        return "day-count-scope"
    phrase = question[ws[day].start : ws[stop - 1].end]
    return Edit(
        ws[first].start,
        ws[finish - 1].end,
        question[ws[first].start : ws[finish - 1].end],
        f"{_WRITTEN[op]} {value} {counted} {phrase}",
        "count",
        f"{op} {value} over '{counted}' per day",
        "a count written after the one-day phrase of one event phrase bounds the events of that phrase on "
        "that day; the number and its comparator are written before the phrase",
    )


def _quantifiers(
    question: str, ws: list[_Word], lows: tuple[str, ...], r: Release, refused: list[str]
) -> list[Edit]:
    edits: list[Edit] = []
    for k, w in enumerate(lows):
        if w != "multiple":
            continue
        if _led(ws, k):
            refused.append("quantifier-led-by-operator")
            continue
        best = None
        for stop in range(k + 2, min(len(ws), k + 1 + _MAX_PHRASE) + 1):
            if not all(ws[j].text.isalnum() for j in range(k + 1, stop)):
                break
            phrase = question[ws[k + 1].start : ws[stop - 1].end]
            tokens = _linked(phrase, r)
            if tokens is not None and _bare(tokens) and tokens.count("@event") == 1:
                best = phrase
        if best is None:
            refused.append("quantifier-without-event")
            continue
        edits.append(
            Edit(
                ws[k].start,
                ws[k].end,
                ws[k].text,
                "at least 2",
                "quantifier",
                f"ge 2 over '{best}'",
                "multiple events of one linked event phrase are more than one of them",
            )
        )
    return edits


def _bounds(ws: list[_Word], lows: tuple[str, ...]) -> list[Edit]:
    edits: list[Edit] = []
    for k, w in enumerate(lows):
        if w != "not" or k + 3 >= len(ws):
            continue
        op = _NEGATED_BOUND.get(lows[k + 1 : k + 3])
        if op is None or _number(lows[k + 3]) is None:
            continue
        edits.append(
            Edit(
                ws[k].start,
                ws[k + 2].end,
                " ".join(x.text for x in ws[k : k + 3]),
                _WRITTEN[op],
                "comparator",
                f"{op} {lows[k + 3]}",
                "a negated strict bound before a number is the complementary closed bound",
            )
        )
    return edits


def _qualified(ws: list[_Word], k: int, r: Release) -> bool:
    """Whether a value, the event noun or a number stands right before word k."""
    lead = " ".join(w.text for w in ws[max(0, k - 2) : k] if w.text.isalnum())
    if not lead:
        return False
    tokens = _linked(lead, r)
    if tokens is None:
        return True
    return any(re.fullmatch(r"@(?:[sar][0-9]+|flag|event)|[+-]?[0-9]+", w) for w in tokens)


def _field_labels(ws: list[_Word], lows: tuple[str, ...], r: Release, refused: list[str]) -> list[Edit]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    words = _name(e.fields[2]).split()
    if len(words) < 2 or words[-1] not in ("day", "date"):
        return []
    prefix = tuple(words[:-1])
    m = len(prefix)
    edits: list[Edit] = []
    for k in range(len(ws) - m):
        if lows[k : k + m] != prefix or lows[k + m] not in _DAY_ENDINGS:
            continue
        ending = lows[k + m]
        if ending == "day":
            continue  # the linker reads the released label itself
        if _qualified(ws, k, r):
            refused.append("field-label-qualified")
            continue
        edits.append(
            Edit(
                ws[k].start,
                ws[k + m].end,
                " ".join(x.text for x in ws[k : k + m + 1]),
                ws[k + m].text,
                "field-label",
                e.fields[2],
                "the release's own day field written with its other day word",
            )
        )
    return edits


# Whole-population modifiers: a quantifier over every released entity or place. The chart reads
# the same closed form (span_chart._Parser.whole).
_WHOLE_PREP = frozenset({"across", "over", "throughout", "among", "from", "for", "in"})
_WHOLE_TAIL = frozenset({"combined", "together", "altogether"})
_WHOLE_BLOCK = frozenset({"that", "which", "who", "whose", "with", "having", "where", "without"})
_SCOPE_WORDS = frozenset({"visible", "permitted"})
# Words after a list separator that make a whole-population list something else: a grouping, a
# key or another determiner.
LIST_STOP = frozenset("each per by every any one a an the all some its their single".split())
# Closed collectives: on a release that does not hold the word, "the whole network" or
# "company-wide" is the whole population.
COLLECTIVES = frozenset(
    "network organisation organization company group estate portfolio system fleet".split()
)
PUNCT_END = frozenset({",", ";", ".", "?", "!"})


def _whole_unit(question: str, ws: list[_Word], j: int, r: Release) -> tuple[int, str] | None:
    """(words, token) of the release's entity, place or event noun starting at word j, or None."""
    for m in (3, 2, 1):
        if j + m > len(ws) or not all(w.text.isalpha() for w in ws[j : j + m]):
            continue
        linked = _linked(question[ws[j].start : ws[j + m - 1].end], r)
        if linked in (["@entity"], ["@area"], ["@event"]):
            assert linked is not None
            return m, linked[0]
    return None


def whole_list(
    question: str, ws: list[_Word], lows: tuple[str, ...], j: int, r: Release
) -> tuple[int, list[str]] | None:
    """The coordinated released nouns of a whole-population modifier from word j: (index past the
    last noun, their tokens), or None when the list is not one.

    "networks and weather stations", "checks, networks, and weather stations": distinct unit
    nouns of the release joined by commas or "and", each optionally after "all" again. A
    separator followed by a value, another release term, a determiner or a grouping word ("and
    Ridge stations", "and each station", "and by network") makes it no list at all. The event
    noun names every event only beside another unit ("across all checks" alone may quantify a
    condition over every event), so it is read only in a list.
    """
    unit = _whole_unit(question, ws, j, r)
    if unit is None:
        return None
    units = [unit[1]]
    end = j + unit[0]
    while end < len(ws):
        k = end
        if lows[k] == ",":
            k += 1
        if lows[k : k + 1] == ("and",):
            k += 1
        if k == end or k >= len(ws):
            break
        if lows[k] in ("all", "every"):
            k += 1
            if k >= len(ws):
                return None
        nxt = _whole_unit(question, ws, k, r)
        if nxt is None:
            word = ws[k].text
            linked = (_linked(word, r) or []) if word.isalpha() else []
            if lows[k] in LIST_STOP or any(x.startswith("@") for x in linked):
                return None  # a value, another term or a grouping word inside the list
            if word.isalpha() and not known(lows[k], r):
                return None  # a noun the release does not hold ("and observers")
            break
        if nxt[1] in units:
            return None
        units.append(nxt[1])
        end = k + nxt[0]
    if "@event" in units and len(units) < 2:
        return None
    return end, units


def _whole_population(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """Modifiers that quantify over the whole authorized population of a released unit ("across
    all networks", "over every weather station", "in all of the permitted networks combined").

    The release's scope is the population every calculation already ranges over, so such a
    modifier names no grouping key and restricts nothing: it is restated away, with its source
    range. Never read, each left as written:
    - another determiner ("by any network" names a key, "in each network" a grouping);
    - a unit followed by a qualifier or a participle ("across all stations with a Drift check":
      a population), or by another release term;
    - a value inside the phrase ("across all Ridge networks");
    - the day ("every day" is a universal condition, span_invariants.universal_days).
    """
    edits: list[Edit] = _collective_wholes(question, ws, lows, r)
    k = 0
    while k < len(ws):
        if lows[k] not in _WHOLE_PREP or any(e.start <= ws[k].start < e.end for e in edits):
            k += 1
            continue
        j = k + 1
        if lows[j : j + 1] == ("the",):
            j += 1
        if lows[j : j + 1] not in (("all",), ("every",)):
            k += 1
            continue
        j += 1
        if lows[j : j + 2] == ("of", "the"):
            j += 2
        while j < len(ws) and lows[j] in _SCOPE_WORDS:
            j += 1
        listed = whole_list(question, ws, lows, j, r)
        if listed is None:
            k += 1
            continue
        end, units = listed
        if "@event" in units and k > 0 and _VALUE_TERM.fullmatch((_linked(ws[k - 1].text, r) or [""])[-1]):
            # A value or the event noun right before a list over every event ("Drift across all
            # checks and networks") may own it as a condition: left as written.
            k += 1
            continue
        unit = (end - j, "+".join(units))
        if end < len(ws) and lows[end] in _WHOLE_TAIL:
            end += 1
        nxt = lows[end] if end < len(ws) else ""
        participle = nxt.isalpha() and len(nxt) >= 6 and nxt.endswith("ing")
        term = nxt.isalpha() and any(w.startswith("@") for w in _linked(ws[end].text, r) or [])
        if nxt in _WHOLE_BLOCK or participle or term:
            k += 1
            continue
        start, stop = (ws[k - 1].end, ws[end - 1].end) if k > 0 else (ws[k].start, ws[end - 1].end)
        if k == 0 and nxt == ",":
            # A leading "Across all networks, how many ...": the comma goes with it.
            stop = ws[end + 1].start if end + 1 < len(ws) else ws[end].end
        edits.append(
            Edit(
                start,
                stop,
                question[start:stop],
                "",
                "whole-population",
                unit[1],
                "the release's scope is the whole population every calculation ranges over: "
                "quantifying over all of its units names no key and restricts nothing",
            )
        )
        k = end
    return edits


def _collective(question: str, ws: list[_Word], j: int, r: Release) -> tuple[int, str] | None:
    """(words, kind) of a singular noun at j that names the whole population: the release's own
    entity or place noun, or a closed collective ("network", "company", "fleet") that is not a
    release term."""
    unit = _whole_unit(question, ws, j, r)
    if unit is not None and unit[1] in ("@entity", "@area"):
        return unit[0], unit[1]
    if j >= len(ws) or ws[j].low not in COLLECTIVES:
        return None
    if any(t.startswith("@") for t in _linked(ws[j].text, r) or ["@"]):
        return None  # a release term keeps its released meaning
    return 1, "collective"


def _collective_wholes(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """Whole-population restatements with no "all": "across the whole network", "across the
    entire fleet", "network-wide", and a clause-final "overall", "in all" or "across the board".

    Each names no grouping key and restricts nothing, like "across all networks". The noun is
    the release's entity or place noun, or a closed collective that is not a release term. A
    value, a qualifier, "of" or another release term after the noun keeps it as written; so does
    "overall" anywhere but at the end of its clause or right before a peak or total word.
    """
    why = (
        "the release's scope is the whole population every calculation ranges over: a "
        "restatement of the whole names no key and restricts nothing"
    )
    edits: list[Edit] = []

    def put(start: int, stop: int, binding: str) -> None:
        if not any(start < e.end and e.start < stop for e in edits):
            edits.append(Edit(start, stop, question[start:stop], "", "whole-population", binding, why))

    def free(end: int) -> bool:
        if end >= len(ws):
            return True
        nxt = lows[end]
        if nxt in _WHOLE_BLOCK or nxt == "of":
            return False
        if nxt.isalpha() and (
            (len(nxt) >= 6 and nxt.endswith("ing"))
            or any(t.startswith("@") for t in _linked(ws[end].text, r) or [])
        ):
            return False
        return True

    def begin(i: int, end: int) -> int:
        """Where a restatement after word i starts: with the comma before it when it ends its
        clause ("..., fleet-wide?"), so no empty clause is left."""
        final = end >= len(ws) or lows[end] in PUNCT_END
        return ws[i].start if lows[i] == "," and final else ws[i].end

    for k in range(1, len(ws)):
        w = lows[k]
        if (
            w in _WHOLE_PREP
            and lows[k + 1 : k + 2] == ("the",)
            and lows[k + 2 : k + 3] in (("whole",), ("entire",))
        ):
            found = _collective(question, ws, k + 3, r)
            if found is not None and free(k + 3 + found[0]):
                put(begin(k - 1, k + 3 + found[0]), ws[k + 2 + found[0]].end, found[1])
            continue
        if w == "-" and lows[k + 1 : k + 2] == ("wide",) and k >= 1:
            found = _collective(question, ws, k - 1, r)
            if found is not None and found[0] == 1 and k >= 2:
                put(begin(k - 2, k + 2), ws[k + 1].end, found[1])
            continue
        final = k + 1 >= len(ws) or lows[k + 1] in PUNCT_END
        if w == "overall" and (final or lows[k + 1] in _PEAK_WORDS or lows[k + 1] in ("total", "number")):
            if final:
                put(begin(k - 1, k + 1), ws[k].end, "overall")
            else:
                put(ws[k].start, ws[k + 1].start, "overall")
            continue
        if lows[k : k + 2] == ("in", "all") and (k + 2 >= len(ws) or lows[k + 2] in PUNCT_END):
            put(begin(k - 1, k + 2), ws[k + 1].end, "in all")
            continue
        if lows[k : k + 3] == ("across", "the", "board") and (k + 3 >= len(ws) or lows[k + 3] in PUNCT_END):
            put(begin(k - 1, k + 3), ws[k + 2].end, "across the board")
    return edits


def one_day_end(lows: tuple[str, ...], k: int) -> int | None:
    """The index past an existential one-day phrase starting at word k ("on the same day", "in a
    single calendar day", "on at least one day"), or None. "every day" and "each day" are
    universal and never match."""
    if k >= len(lows) or lows[k] not in _ONE_DAY_PREP:
        return None
    for words in EXISTENTIAL_DAY:
        j = k + 1
        if lows[j : j + len(words)] != words:
            continue
        j += len(words)
        if lows[j : j + 1] == ("calendar",):
            j += 1
        return j + 1 if lows[j : j + 1] in (("day",), ("date",)) else None
    return None


def restatement_end(lows: tuple[str, ...], j: int) -> int | None:
    """The index past a restatement of an existential at word j ("at least once", "at least one
    time", "on at least one occasion"), or None. Any other frequency ("at least twice", "more
    than once", "every time") is not one."""
    for words in _AT_LEAST_ONCE:
        if lows[j : j + len(words)] == words:
            return j + len(words)
    return None


def _restated_existential(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """The restatement "at least once" after an existential one-day phrase of a population.

    "stations that recorded two Drift checks on the same day at least once": a day with two
    Drift checks exists, which is what the day phrase already says, so the restatement is
    removed with its source range. It is never a count bound. Read only after the population's
    entity, with no peak word before it, and only at the end of its clause (punctuation, "and",
    "but" or the end); a negation keeps its scope over the day phrase as written.
    """
    edits: list[Edit] = []
    for k in range(len(lows)):
        day = one_day_end(lows, k)
        if day is None:
            continue
        stop = restatement_end(lows, day)
        if stop is None:
            continue
        if stop < len(lows) and lows[stop] not in (".", "?", ",", ";", "and", "but"):
            continue
        before = lows[:k]
        if any(w in _PEAK_WORDS and not (i > 0 and before[i - 1] == "at") for i, w in enumerate(before)):
            continue
        if "@entity" not in (_linked(question[: ws[k].start], r) or []):
            continue
        start, end = ws[day - 1].end, ws[stop - 1].end
        edits.append(
            Edit(
                start,
                end,
                question[start:end],
                "",
                "restated-existential",
                "exists a day",
                "after an existential day phrase, at least once restates that such a day exists; "
                "it is no count bound",
            )
        )
    return edits


def measure_run(question: str, ws: list[_Word], j: int, r: Release) -> tuple[int, str] | None:
    """(words, token) of the release's own amount or quantity label starting at word j."""
    for m in (3, 2, 1):
        if j + m > len(ws) or not all(w.text.isalpha() for w in ws[j : j + m]):
            continue
        linked = _linked(question[ws[j].start : ws[j + m - 1].end], r)
        if linked in (["@units"], ["@cents"]):
            assert linked is not None
            return m, linked[0]
    return None


def total_end(lows: tuple[str, ...], j: int) -> int | None:
    """The index past a restatement of a total written after its measure ("summed", "added up",
    "in total"), or None."""
    for words in _TOTAL_AFTER:
        if lows[j : j + len(words)] == words:
            return j + len(words)
    return None


def _measure_totals(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """A peak's measure written with "single-day" before it or a total word after it.

    "the highest single-day reading count summed" -> "the highest total reading count on a single
    day": "single-day" before the measure is the one-day grain, and "summed", "added up" or "in
    total" after it restates the total. Read only right after a peak word, on the release's own
    amount or quantity label, and not before "of" (where the counted events follow the measure).
    Without a total word the measure keeps its own reading ("single-day" only moves).
    """
    edits: list[Edit] = []
    for k, w in enumerate(lows):
        if w not in _MAX_PEAK:
            continue
        j = k + 1
        single = lows[j : j + 3] == ("single", "-", "day")
        if single:
            j += 3
        total = lows[j : j + 1] == ("total",)
        if total:
            j += 1
        unit = measure_run(question, ws, j, r)
        if unit is None:
            continue
        end = j + unit[0]
        after = total_end(lows, end)
        if not single and after is None:
            continue
        stop = after if after is not None else end
        if lows[stop : stop + 1] == ("of",):
            continue
        label = question[ws[j].start : ws[end - 1].end]
        text = (
            ("total " if total or after is not None else "") + label + (" on a single day" if single else "")
        )
        edits.append(
            Edit(
                ws[k + 1].start,
                ws[stop - 1].end,
                question[ws[k + 1].start : ws[stop - 1].end],
                text,
                "measure-total",
                f"{'total ' if total or after is not None else ''}{unit[1]}{' per day' if single else ''}",
                "single-day before a peak's measure is its one-day grain, and summed, added up or in "
                "total after it restates the total",
            )
        )
    return edits


def _occurrences(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """Verbs of occurrence in a connector position, restated as the matching form of "record".

    "stations that held at least four Drift checks" -> "stations that recorded at least four
    Drift checks"; "Leak checks held at stations" -> "Leak checks recorded at stations"; "did
    not hold" -> "did not record". Forms the grounding already reads as closed vocabulary
    ("hosted", "performed", "occurred", "took place", "carried out") and release terms ("Held"
    as a status) are left as written, and so is a verb outside a connector position.
    """
    edits: list[Edit] = []
    single = OCCURRENCE_PAST | OCCURRENCE_ING | OCCURRENCE_PRESENT | OCCURRENCE_BASE | OCCURRENCE_EVENT
    for k, w in enumerate(lows):
        if w not in single or w in NEUTRAL or k == 0 or k + 1 >= len(ws):
            continue
        if any(t.startswith("@") for t in _linked(ws[k].text, r) or ["@"]):
            continue  # a release term, never a connector
        prev = lows[k - 1]
        before = _linked(question[: ws[k].start], r) or []
        last = before[-1] if before else ""
        if not (prev in _OCCURRENCE_BEFORE or _TERM.fullmatch(last)):
            continue
        if w in OCCURRENCE_EVENT and not _VALUE_TERM.fullmatch(last):
            continue  # "occurring at Ridge" follows its events, never an entity
        after = _linked(question[ws[k + 1].start :], r) or []
        nxt = after[0] if after else ""
        if not (
            lows[k + 1] in _OCCURRENCE_AFTER or _number(lows[k + 1]) is not None or _VALUE_TERM.fullmatch(nxt)
        ):
            continue
        if w in OCCURRENCE_ING:
            text = "recording"
        elif prev in _AUX_BE_HAVE or (_VALUE_TERM.fullmatch(last) and prev not in _OCCURRENCE_BEFORE):
            text = "recorded"  # a passive or a participle after its event: "checks held at"
        elif prev in ("did", "do", "does", "not") or w in OCCURRENCE_BASE:
            text = "record"
        elif w in OCCURRENCE_PRESENT:
            text = "records"
        else:
            text = "recorded"
        edits.append(
            Edit(
                ws[k].start,
                ws[k].end,
                ws[k].text,
                text,
                "occurrence",
                f"'{w}' links to its events",
                "a verb of occurrence only links an entity to its events, or an event to where it "
                "took place: the release's neutral connector, naming no fact of its own",
            )
        )
    return edits


def _possessives(question: str) -> list[Edit]:
    why = "a plural possessive names the same noun"
    return [
        Edit(m.start(), m.end(), m.group(0), "", "possessive", "", why)
        for m in re.finditer(r"(?<=[A-Za-z]s)['’](?=\s)", question)
    ]


def normalize(question: str, release: Release) -> Normal:
    """The text the span path reads, with its evidence.

    The lexical normal form (`lexical`), unless the typed chart (span_chart) reads the whole
    question and the earlier readers do not read its lexical form: then the chart's typed
    restatement, with one edit per typed constituent.
    """
    found = lexical(question, release)
    from trial import span_chart  # the chart builds on this module's lexical tables

    chart = span_chart.active(question, release, found.text)
    if chart is None:
        return found
    return Normal(question, chart.text, chart.edits, found.refused, chart=True)


def lexical(question: str, release: Release) -> Normal:
    """The question with every proven lexical normal form rewritten, and every refusal named.

    Two passes. The first restates the frame of the question (span_fronted: fronted and
    existential frames, detached population clauses, total phrases) and removes the
    restatements that agree with the reading (span_restate); the second reads the closed
    constructions below on that text. Every edit of the second pass that overlaps one of the
    first is merged with it into one edit of the question, so each edit is still a source range of
    the question itself. With nothing to restate in the first pass, the second reads the question;
    so it does, with `passes-not-composed` named, when the merged edits do not splice into the
    text of both passes.
    """
    from trial import span_fronted, span_restate  # both build on this module's tables

    r = _checked(release)
    ws = _words(question)
    lows = tuple(w.low for w in ws)
    refused: list[str] = []
    restated = span_restate.restatements(question, ws, lows, r)
    if restated.contradicts:
        refused.append(span_restate.REFUSED)
    first = _disjoint(
        [
            *span_fronted.frames(question, ws, lows, r),
            *span_fronted.detached(question, ws, lows, r),
            *span_fronted.totals(question, ws, lows, r),
            *restated.edits,
        ],
        refused,
    )
    middle = _splice(question, first)
    second = _second(middle, r, refused)
    edits = _merged(question, first, middle, second)
    out = _splice(question, edits)
    if out != _splice(middle, second):
        # The passes do not compose into edits of the question: the first pass is not used.
        refused = [span_restate.REFUSED] if restated.contradicts else []
        refused.append("passes-not-composed")
        edits = _second(question, r, refused)
        out = _splice(question, edits)
    return Normal(question, out, tuple(edits), tuple(refused))


def _disjoint(found: list[Edit], refused: list[str]) -> list[Edit]:
    """Earlier roles win; a later rewrite over the same characters is refused, never merged."""
    edits: list[Edit] = []
    for e in found:
        if any(e.start < x.end and x.start < e.end for x in edits):
            refused.append("overlapping-rewrite")
            continue
        edits.append(e)
    edits.sort(key=lambda e: e.start)
    return edits


def _splice(text: str, edits: list[Edit]) -> str:
    out = text
    for e in sorted(edits, key=lambda e: e.start, reverse=True):
        out = out[: e.start] + e.text + out[e.end :]
    return out


def _merged(question: str, first: list[Edit], middle: str, second: list[Edit]) -> list[Edit]:
    """The edits of both passes as edits of the question.

    `second` holds ranges of `middle` (the question with `first` applied). A second-pass edit
    that overlaps a first-pass replacement is merged with it: the merged edit covers both source
    ranges of the question, and its text is the final text of that range.
    """
    if not first:
        return second
    spans = []  # (middle start, middle end) of every first-pass edit
    shift = 0
    for e in first:
        a = e.start + shift
        spans.append((a, a + len(e.text)))
        shift += len(e.text) - (e.end - e.start)

    def touches(i: int, a: int, b: int) -> bool:
        s, t = spans[i]
        return a < t and s < b if t > s else a < s < b

    def to_question(pos: int, end: bool) -> int:
        delta = 0
        for (_, t), e in zip(spans, first, strict=True):
            if (t < pos) if end else (t <= pos):
                delta += len(e.text) - (e.end - e.start)
        return pos - delta

    groups: list[tuple[set[int], set[int]]] = []  # (first indices, second indices)
    for j, x in enumerate(second):
        hit = {i for i in range(len(first)) if touches(i, x.start, x.end)}
        joined = [g for g in groups if g[0] & hit]
        group = (set(hit), {j})
        for g in joined:
            group[0].update(g[0])
            group[1].update(g[1])
            groups.remove(g)
        groups.append(group)
    final = _splice(middle, second)
    out: list[Edit] = []
    used = set()
    for firsts, seconds in groups:
        used |= firsts
        if not firsts:
            (j,) = seconds
            x = second[j]
            start, end = to_question(x.start, False), to_question(x.end, True)
            out.append(Edit(start, end, question[start:end], x.text, x.role, x.binding, x.justification))
            continue
        members = [first[i] for i in sorted(firsts)] + [second[j] for j in sorted(seconds)]
        a = min([spans[i][0] for i in firsts] + [second[j].start for j in seconds])
        b = max([spans[i][1] for i in firsts] + [second[j].end for j in seconds])
        start = min(first[i].start for i in firsts)
        end = max(first[i].end for i in firsts)
        start = min(start, *(to_question(second[j].start, False) for j in seconds))
        end = max(end, *(to_question(second[j].end, True) for j in seconds))
        lead = sum(len(x.text) - (x.end - x.start) for x in second if x.end <= a)
        tail = sum(len(x.text) - (x.end - x.start) for x in second if x.end <= b)
        roles = list(dict.fromkeys(m.role for m in members))
        out.append(
            Edit(
                start,
                end,
                question[start:end],
                final[a + lead : b + tail],
                "+".join(roles),
                "; ".join(m.binding for m in members if m.binding),
                "; ".join(dict.fromkeys(m.justification for m in members)),
            )
        )
    out += [e for i, e in enumerate(first) if i not in used]
    return sorted(out, key=lambda e: e.start)


def _second(question: str, r: Release, refused: list[str]) -> list[Edit]:
    """The closed constructions of the second pass, read on the text of the first."""
    ws = _words(question)
    lows = tuple(w.low for w in ws)
    found = [
        *_restated_existential(question, ws, lows, r),
        *_measure_totals(question, ws, lows, r),
        *_occurrences(question, ws, lows, r),
        *_counts(question, ws, lows, r, refused),
        *_quantifiers(question, ws, lows, r, refused),
        *_bounds(ws, lows),
        *_field_labels(ws, lows, r, refused),
        *_whole_population(question, ws, lows, r),
        *_possessives(question),
    ]
    return _disjoint(found, refused)


def wording(question: str, release: Release) -> str:
    """The text the span path reads and checks: the question with its proven normal forms."""
    try:
        return normalize(question, release).text
    except _ERRORS:
        return question


def summary(found: Normal) -> dict:
    """The audit form: each rewrite with its source range, role, binding and justification."""
    return dict(
        text=found.text,
        chart=found.chart,
        edits=[
            dict(
                start=e.start,
                end=e.end,
                source=e.source,
                text=e.text,
                role=e.role,
                binding=e.binding,
                justification=e.justification,
            )
            for e in found.edits
        ],
        refused=list(found.refused),
    )
