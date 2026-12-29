"""The missing facts the candidate path may offer.

The candidate path inherits its missing branch from the strict reader and from the span path. Both
name runs of words the reader left unread, and some of those runs name no fact at all: an
adjective ("real", "thin"), an idiom ("side by side"), a superlative of a held quantity ("longest
run"), a quantifier before a held noun ("several bleachings"), a word the question defines in
terms the release holds ("thin ..., meaning a Power fault check with fewer than 15 readings"). A
small model that is offered such a phrase may name it, and the product then says that a fact is
missing where the release holds it or where nothing was ever a fact.

A phrase is offered only when it can name a fact of a business: a phrase of the question that
holds a fact word and is not refused by one of these rules, checked in this order. A hyphen
counts as a space and a possessive "'s" is passed over, in the phrase and in the question.

    absent      a word of the phrase is not written in the question
    idiom       a word repeated around a small word ("side by side", "head to head")
    no fact     no word of the phrase can name a fact: every word is a word or a stem of the
                release, a number, a word of framing, of the reader's own vocabulary, of polarity
                or condition, a quantifier or a word of a portion ("part of", "the bulk of"), a
                noun of the schema ("marker", "field"), a particle ("down", "else"), a word of
                how a value is given ("as written"), a word of an example, an adverb in -ly or a
                verb form in -ed
    note        the phrase ends in the head noun of the free-text note field, or its last fact
                word stands directly before the words of that field: what a note says is held,
                and how good it is is no fact ("no real note", "a proper technician note")
    defined     every fact word of the phrase is defined by the question in terms of the release:
                behind a verb of naming ("call a check thin when", "treat an operation as long",
                "let's say a heavy batch is"), before a word of meaning ("thin ..., meaning",
                "a big job means"), or before "when" or "if" in a sentence that does not ask; the
                rest of that sentence after the defining word holds a term of the release
    modifier    a one-word phrase that stands directly before a term of the release wherever it
                stands: it qualifies that term and names nothing alone ("an urgent Drift check");
                a new word before a term is offered with it by the strict reader ("suite rooms")
    predicate   a one-word phrase directly behind a form of "be" that ends its clause: an
                adjective, not a noun phrase ("if they are level", "to be exact")
    relation    a one-word phrase directly before a preposition that leads to a term of the
                release or ends its clause: a verb that links two terms ("rows belong to the same
                work order", "cover over 400 metres", "the work order it belongs to")
    verb        a phrase of one fact word that opens directly behind a subject pronoun, or a
                one-word phrase directly behind a modal or "to": a verb ("I only care about the
                ones", "to finish")
    not asked   every occurrence stands in a sentence that does not ask: no question mark, no
                asking word, no verb of request ("A day with several bleachings counts once")

One name is added from the question's structure: a number before a unit of duration (seconds,
minutes, hours) that no field of the release is measured in names a duration the release does not
hold ("longer than 45 minutes" on checks without a duration). It is offered as "duration in" the
unit, only where the request offers no calculation.

When in doubt a phrase is refused: a refused phrase leaves the skip, the honest "cannot answer";
an offered phrase that names no fact makes the product say what is false.

No model, no data.
"""

from __future__ import annotations

from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_evidence_facts import _OWN, released_words, stems
from trial.span_evidence_guard import FRAMING, meaning
from trial.span_evidence_items import GENERAL
from trial.span_evidence_terms import P, lex
from trial.span_staged_terms import BAD, DATE, NUM, WORD

# Words that count or portion a set of things, or name its extremes: no fact of their own.
QUANTIFIERS = frozenset(
    """
    several multiple few some all any many numerous various couple handful bulk majority minority
    lot lots plenty dozen dozens bunch pair most rest whole part portion maxima minima extremes
    """.split()
)
# Nouns that name a part of a data set, not a fact of a business.
SCHEMA = frozenset(
    """
    field fields column columns marker markers flag flags indicator indicators attribute attributes
    table tables code codes status statuses entry
    """.split()
)
# Particles and closed adverbs of place: "rounded down", "anywhere else".
PARTICLES = frozenset("up down out off over back away else along".split())
# Words of how a value is given ("as written") and of an example ("for example").
AS_GIVEN = frozenset("given recorded stored written entered shown listed logged".split())
EXAMPLES = frozenset("example examples instance instances".split())
# Verbs of naming: the words behind them name what the question defines. A verb that also names
# an act ("treated", "considered") defines only with "as" between it and the word.
NAMING = frozenset("call calls called calling say define defines defined label labels labelled".split())
NAMING_AS = frozenset("treat treats treated treating consider considers considered regard regarded".split())
# Words of meaning: the words before them name what the question defines.
MEANING = frozenset("meaning means mean namely i.e ie".split())
# Conditions that define what stands before them in a sentence that does not ask.
CONDITIONS = frozenset("when whenever if".split())
# Units of a duration and the name of the fact a number in one of them speaks of.
DURATIONS = {
    "second": "seconds",
    "seconds": "seconds",
    "minute": "minutes",
    "minutes": "minutes",
    "hour": "hours",
    "hours": "hours",
}

_SMALL = frozenset("by to and in on for after from of or".split())
_SUBJECTS = frozenset("i we you they he she 'd 'll i'd we'd you'd they'd i'll we'll you'll they'll".split())
_MODALS = frozenset("to do does did will would can could should may might must shall".split())
# Words that may stand between a subject and its verb: "I only care", "we just need".
_ADVERBIAL = frozenset("only just also still really actually even usually always never often".split())
_BE = frozenset("be is are was were been being".split())
_CLAUSE_ENDS = frozenset("and or but so".split())
_LINKS = frozenset("to by with over from into onto under".split())
# Words that may stand between a preposition and the term it leads to.
_LEADING = frozenset("the a an same its their this that these those one".split())
_ASKS = frozenset("how what which who whom".split())
_REQUESTS = frozenset(
    "tell give show list count find report need needs want wants like please calculate compute".split()
)
# Verbs of request only before their particle: "work out", "figure out", "look at".
_REQUESTS_WITH = {"work": "out", "figure": "out", "look": "at"}
_POSSESSIVE = frozenset({"'s", "s'"})
_ENDS = frozenset(".?!")
_DEFINED_REACH = 6
_LINK_REACH = 3
_MAX_STEMS = 3
_PLAIN = frozenset({WORD, P, NUM, DATE, BAD})


@dataclass(frozen=True)
class _Unit:
    """One word of the question: its text, the kind of the token it stands in, its sentence."""

    text: str
    kind: str
    sentence: int


def offered(question: str, r: Release, names: tuple[str, ...]) -> tuple[str, ...]:
    """The names that may be offered as missing facts of a question, in their order."""
    units = _units(question, r)
    if units is None:
        return ()
    return tuple(n for n in names if not _refused(n, units, r))


def refused(phrase: str, question: str, r: Release) -> str:
    """Why a phrase may not be offered as a missing fact of a question; "" when it may."""
    units = _units(question, r)
    if units is None:
        return "lex"
    return _refused(phrase, units, r)


def durations(question: str, r: Release) -> tuple[str, ...]:
    """The names of the durations a question measures in a unit no field of the release holds."""
    units = _units(question, r)
    if units is None:
        return ()
    measured = {w for f in _fields(r) for w in f.casefold().split("_")}
    out: list[str] = []
    for prev, unit in zip(units, units[1:], strict=False):
        name = DURATIONS.get(unit.text)
        if prev.kind != NUM or unit.kind != WORD or name is None:
            continue
        if name in measured or name.rstrip("s") in measured:
            continue
        phrase = "duration in " + name
        if phrase not in out:
            out.append(phrase)
    return tuple(out)


def _refused(phrase: str, units: list[_Unit], r: Release) -> str:
    words = [w for w in phrase.casefold().replace("-", " ").split() if w not in _POSSESSIVE]
    at = _occurrences(words, units)
    if not words or not at:
        return "absent"
    n = len(words)
    if _idiom(words) or any(_idiom([u.text for u in units[max(0, i - 2) : i + n + 2]]) for i in at):
        return "idiom"
    released = released_words(r) | {u.text for u in units if u.kind not in _PLAIN}
    fact = [
        w for k, w in enumerate(words) if _fact(w, released) and all(units[i + k].kind in _PLAIN for i in at)
    ]
    if not fact:
        return "no fact"
    note = _note(r)
    if note and (words[-1] == note[-1] or all(_before_note(words, units, i, note, fact) for i in at)):
        return "note"
    if all(_defined(w, units, released) for w in fact):
        return "defined"
    if n == 1 and all(_before_term(units, i + 1, released) for i in at):
        return "modifier"
    if n == 1 and all(_predicate(units, i) for i in at):
        return "predicate"
    if n == 1 and all(_relation(units, i, released) for i in at):
        return "relation"
    if all(_verb(units, i, n, len(fact)) for i in at):
        return "verb"
    if not any(_asks(units, units[i].sentence) for i in at):
        return "not asked"
    return ""


def _units(question: str, r: Release) -> list[_Unit] | None:
    """The words of a question with their kind and sentence; a hyphen splits a word, and a
    possessive "'s" is left out."""
    try:
        toks = lex(question, r)
    except ValueError:
        return None
    out: list[_Unit] = []
    sentence = 0
    for t in toks:
        for part in t.text.casefold().replace("-", " ").split():
            if part not in _POSSESSIVE:
                out.append(_Unit(part, t.kind, sentence))
        if t.kind == P and t.text in _ENDS:
            sentence += 1
    return out


def _occurrences(words: list[str], units: list[_Unit]) -> list[int]:
    n = len(words)
    return [i for i in range(len(units) - n + 1) if [u.text for u in units[i : i + n]] == words]


def _idiom(words: list[str]) -> bool:
    """A word repeated around one small word: "side by side", "neck and neck"."""
    return any(
        words[k] == words[k + 2] and words[k + 1] in _SMALL and words[k].isalpha()
        for k in range(len(words) - 2)
    )


def _fact(word: str, released: set[str]) -> bool:
    """Whether a word may name a fact of a business: a word no closed class and no release holds."""
    if len(word) < 3 or not word.replace("'", "").isalpha():
        return False
    if word in GENERAL or word in FRAMING or word in QUANTIFIERS or word in SCHEMA or word in PARTICLES:
        return False
    if word in AS_GIVEN or word in EXAMPLES or meaning(word) is not None:
        return False
    if word.endswith("ly") and len(word) > 5:
        return False  # an adverb: "properly", "repeatedly"
    if word.endswith("ed") and len(word) >= 5 and not word.endswith("eed"):
        return False  # a verb form: "closed", "serviced"
    forms = _stems(word)
    if forms & _OWN or forms & released:
        return False
    return not any(len(s) >= 6 and any(w.startswith(s) for w in released) for s in forms)


def _stems(word: str) -> set[str]:
    """A word and what is left of it without up to three regular endings ("bleachings")."""
    out = {word}
    frontier = {word}
    for _ in range(_MAX_STEMS):
        frontier = {s for w in frontier for s in stems(w)} - out
        out |= frontier
    return out


def _fields(r: Release) -> list[str]:
    event = r.detail if isinstance(r, RelatedRelease) else r
    out = list(event.fields)
    if isinstance(r, RelatedRelease):
        out += list(r.parent_fields)
    return out


def _note(r: Release) -> tuple[str, ...]:
    """The words of the free-text note field, its head noun last."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    fields = list(event.fields)
    return tuple(fields[6].casefold().split("_")) if len(fields) > 6 else ()


def _before_note(
    words: list[str], units: list[_Unit], i: int, note: tuple[str, ...], fact: list[str]
) -> bool:
    """Whether the last fact word of the phrase at `i` stands directly before the words of the
    note field that end in its head noun, the words of that field inside the phrase included."""
    end = i + len(words)
    for j in range(1, len(note) + 1):
        tail = list(note[-j:])
        for start in range(i + 1, end + 1):
            if start + j >= end and [u.text for u in units[start : start + j]] == tail:
                return units[start - 1].text in fact
    return False


def _term(u: _Unit, released: set[str]) -> bool:
    """Whether a word of the question is a term of the release or a word of one."""
    if u.kind not in _PLAIN:
        return True
    return u.kind == WORD and bool(_stems(u.text) & released)


def _before_term(units: list[_Unit], i: int, released: set[str]) -> bool:
    return i < len(units) and units[i].sentence == units[i - 1].sentence and _term(units[i], released)


def _predicate(units: list[_Unit], i: int) -> bool:
    """Whether the word at `i` stands directly behind a form of "be" and ends its clause."""
    before = units[i - 1] if i else None
    after = units[i + 1] if i + 1 < len(units) else None
    ends = (
        after is None or after.kind == P or after.text in _CLAUSE_ENDS or after.sentence != units[i].sentence
    )
    return before is not None and before.text in _BE and ends


def _relation(units: list[_Unit], i: int, released: set[str]) -> bool:
    """Whether the word at `i` stands directly before a preposition that leads, over small words
    and numbers, to a term of the release."""
    if i + 1 >= len(units) or units[i + 1].text not in _LINKS:
        return False
    if i + 2 >= len(units) or units[i + 2].kind == P:
        return True  # a preposition left at the end of its clause: "the work order it belongs to"
    for u in units[i + 2 : i + 2 + _LINK_REACH]:
        if _term(u, released):
            return True
        if u.text not in _LEADING and u.kind != NUM:
            return False
    return False


def _verb(units: list[_Unit], i: int, n: int, facts: int) -> bool:
    """Whether the phrase at `i` is a verb: a phrase of one fact word directly behind a subject
    pronoun, or a one-word phrase directly behind a modal or "to", with only adverbs between."""
    k = i - 1
    while k >= 0 and units[k].text in _ADVERBIAL:
        k -= 1
    if k < 0 or units[k].kind != WORD:
        return False
    return (facts == 1 and units[k].text in _SUBJECTS) or (n == 1 and units[k].text in _MODALS)


def _defined(word: str, units: list[_Unit], released: set[str]) -> bool:
    """Whether the question defines a word in terms of the release at one of its occurrences."""
    for i, u in enumerate(units):
        if u.text != word:
            continue
        same = [k for k, v in enumerate(units) if v.sentence == u.sentence]
        for k in same:
            v = units[k]
            if v.text in NAMING and k < i and i - k <= _DEFINED_REACH:
                marker = k
            elif v.text in NAMING_AS and k < i and i - k <= _DEFINED_REACH and units[i - 1].text == "as":
                marker = k
            elif v.text in MEANING and i < k:
                marker = k
            elif v.text in CONDITIONS and i < k and not _asks(units, u.sentence):
                marker = k
            else:
                continue
            rest = [units[j] for j in same if j > marker]
            if any(_term(x, released) for x in rest):
                return True
    return False


def _asks(units: list[_Unit], sentence: int) -> bool:
    """Whether a sentence asks: a question mark, an asking word or a verb of request."""
    words = [u for u in units if u.sentence == sentence]
    for k, u in enumerate(words):
        if u.kind == P and u.text == "?":
            return True
        if u.kind != WORD:
            continue
        if u.text in _ASKS or u.text in _REQUESTS:
            return True
        particle = _REQUESTS_WITH.get(u.text)
        if particle and k + 1 < len(words) and words[k + 1].text == particle:
            return True
    return False
