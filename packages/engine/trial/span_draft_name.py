"""The name of a missing fact as words of the question.

A drafted reply names the fact a question needs and the release does not hold. The platform keeps
that name only as a run of words of the question: the reader of a refusal sees the fact in the
words that were asked, in the number the question writes, and a registry of names written from
the question alone can recognise it.

    head        the name up to a word that opens a clause or a distribution ("who", "per")
    found       the longest run of the name's words that stands in the question, word for word
                or by a shared stem ("start time" in "the start times"), and holds a word of
                content; the question's own words are taken, a possessive as written
    trimmed     leading determiners and quantifiers ("the", "each") are dropped; a trailing
                qualifier is cut where the words after it name no fact of their own: a
                preposition that distributes ("per", "for each", "of each", "at the station"),
                a unit behind "in" ("in hours", "in degrees"; "time of day" stays), a clause
                ("when each check was done"); a trailing word of the schema ("status", "flag")
                is dropped

The words of the question, their stems and which word can name a fact are those of
`span_evidence_missing`. A name with no such run is no phrase of the question (`phrase` gives
None). `reason` states what the platform found in such a name, for a repair turn.

`fact` is the name of a reply drafted as a noun phrase for the business fact itself: the same
trim on the name's own words, and nothing of the question put in their place, so that a fact the
question only describes ("how long ... from ... to ...") keeps the words that name it.

No model, no data.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_evidence_missing as missing
from trial.span_evidence_facts import released_words
from trial.span_evidence_terms import P, lex
from trial.span_staged_terms import BAD, DATE, NUM, WORD

# Words that open a qualifier of a name.
QUALIFIERS = frozenset(
    """
    of for per at in on by with from during to within across under over before after when where
    which that who whose while if
    """.split()
)
# Words directly behind a preposition that make it distribute over rows or places: "of each
# check", "for every batch", "at the station".
DISTRIBUTING = frozenset("each every all any the a an its their our this that these those".split())
# Prepositions that distribute by themselves.
ALWAYS = frozenset("per".split())
# Words that open a clause or a distribution of a name: what follows them qualifies the noun
# phrase before them ("the operator who ran each treatment", "labour minutes per check").
CLAUSES = frozenset("who whom which that when where whose while per".split())
# Units of measure: a unit says how a fact is given, it names no fact.
UNITS = frozenset(
    """
    second seconds minute minutes hour hours day days week weeks month months year years
    gram grams kilogram kilograms kg tonne tonnes ton tons pound pounds ounce ounces
    metre metres meter meters kilometre kilometres centimetre centimetres millimetre millimetres
    litre litres liter liters millilitre millilitres gallon gallons
    degree degrees celsius fahrenheit kelvin percent percentage
    dollar dollars euro euros cent cents pence volt volts watt watts
    """.split()
)
# Words that carry no content of a name.
FUNCTION = frozenset(
    """
    the a an each every all any some no its their his her our your my this that these those
    which what who whom whose how many much and or but nor of for per at in on by with from to
    into onto during within across under over before after when where while if as is are was
    were be been being do does did has have had there it they them one ones
    """.split()
)
_LEADING_DROP = FUNCTION | missing.QUANTIFIERS
_SCHEMA = missing.SCHEMA
_PLAIN = frozenset({WORD, P, NUM, DATE, BAD})


def phrase(name: str, question: str, r: Release) -> str | None:
    """The name as the words of the question that name the fact, trimmed of qualifiers; None
    where no run of the name's words stands in the question."""
    units = missing._units(question, r)
    words = _words(name, r)
    if units is None or not words:
        return None
    released = released_words(r) | {u.text for u in units if u.kind not in _PLAIN}
    head = next((k for k, w in enumerate(words) if w in CLAUSES), len(words))
    if any(_content(w, released) for w in words[:head]):
        words = words[:head]
    found = _found(words, units, released)
    if found is None:
        return None
    start, end = _trim(units, found[0], found[1], released)
    spelled = _spelled(question, r)
    shown = spelled if spelled is not None and len(spelled) == len(units) else [u.text for u in units]
    return " ".join(shown[start:end])


def fact(name: str, question: str, r: Release) -> str | None:
    """The name of a fact drafted as a noun phrase of its own, in its own words, trimmed as
    `phrase` trims a run of the question: up to a word that opens a clause or a distribution,
    without leading determiners, a trailing qualifier that names no fact of its own, or a
    trailing word of the schema. No part of the name stands in for the whole, and no word of the
    question replaces one of the name: a fact the question only describes keeps the words that
    name it ("drying time" stays when the question has only "drying", "age" when it has
    "aged"). None where no word of content is left, or where the question cannot be read."""
    units = missing._units(question, r)
    words = re.findall(r"[a-z0-9]+(?:'s|')?", name.casefold().replace("-", " "))
    if units is None or not words:
        return None
    released = released_words(r) | {u.text for u in units if u.kind not in _PLAIN}
    head = next((k for k, w in enumerate(words) if w in CLAUSES), len(words))
    if any(_content(w, released) for w in words[:head]):
        words = words[:head]
    start, end = _trim_words(words, released)
    words = words[start:end]
    if not any(_content(w, released) for w in words):
        return None
    return " ".join(words)


def written(name: str, question: str, r: Release) -> bool:
    """Whether a name is, word for word, a run of the words of the question."""
    units = missing._units(question, r)
    words = _words(name, r)
    return units is not None and bool(words) and bool(missing._occurrences(words, units))


def reason(name: str) -> str:
    """What the platform found in a name that is no phrase of the question, as the repair turn
    states it."""
    shown = " ".join(name.split())[:80]
    return (
        f'the missing fact "{shown}" is not written in the question: name it with the shortest run '
        "of words copied from the question, exactly as the question writes them, singular or "
        'plural as written, with nothing added ("for each ...", "of each ...", a unit, "status")'
    )


def _words(name: str, r: Release) -> list[str]:
    """The words of a name, read as the words of a question are read."""
    units = missing._units(name, r)
    if units is None:
        units_text = re.findall(r"[a-z0-9']+", name.casefold().replace("-", " "))
        return [w for w in units_text if w not in ("'s", "s'")]
    return [u.text for u in units if u.kind in (WORD, NUM) and any(c.isalnum() for c in u.text)]


def _spelled(question: str, r: Release) -> list[str] | None:
    """The words of a question as `span_evidence_missing` reads them, one for one, with a
    possessive kept on the word it belongs to."""
    try:
        tokens = lex(question, r)
    except ValueError:
        return None
    out: list[str] = []
    for t in tokens:
        for part in t.text.casefold().replace("-", " ").split():
            if part == "'s" and out:
                out[-1] += "'s"
            elif part == "s'" and out:
                out[-1] += "'"
            elif part not in ("'s", "s'"):
                out.append(part)
    return out


def _content(word: str, released: set[str]) -> bool:
    """A word that can carry the content of a name: no function word, no number, no word of the
    release."""
    if word in FUNCTION or not word.replace("'", "").isalpha() or len(word) < 3:
        return False
    return not (missing._stems(word) & released)


def _same(a: str, b: str) -> bool:
    return a == b or bool(missing._stems(a) & missing._stems(b))


def _found(words: list[str], units: list, released: set[str]) -> tuple[int, int] | None:
    """The span of the question that a run of the name's words stands in, at its first place in
    the question. A run that holds a word that can name a fact comes before one that does not,
    a longer run before a shorter one, and a run later in the name before an earlier one: the
    head of an English noun phrase is its last word."""
    texts = [u.text for u in units]
    best: tuple[tuple[bool, int, int], tuple[int, int]] | None = None
    for length in range(len(words), 0, -1):
        for at in range(len(words) - length + 1):
            run = words[at : at + length]
            if not any(_content(w, released) for w in run):
                continue
            rank = (any(missing._fact(w, released) for w in run), length, at)
            if best is not None and rank <= best[0]:
                continue
            for i in range(len(texts) - length + 1):
                if all(_same(a, b) for a, b in zip(run, texts[i : i + length], strict=True)):
                    best = (rank, (i, i + length))
                    break
    return best[1] if best is not None else None


def _trim(units: list, start: int, end: int, released: set[str]) -> tuple[int, int]:
    texts = [u.text for u in units]
    while end - start > 1 and texts[start] in _LEADING_DROP:
        start += 1
    while end - start > 1 and (units[end - 1].kind != WORD or texts[end - 1] in FUNCTION):
        end -= 1
    first = next((k for k in range(start, end) if _content(texts[k], released)), start)
    for k in range(first + 1, end):
        if texts[k] in QUALIFIERS and _qualifies(texts[k], texts[k + 1 : end], released):
            end = k
            break
    while end - start > 1 and texts[end - 1] in _SCHEMA:
        end -= 1
    return start, end


def _trim_words(words: list[str], released: set[str]) -> tuple[int, int]:
    """The trim of `_trim` on the words of a name itself."""
    start, end = 0, len(words)
    while end - start > 1 and words[start] in _LEADING_DROP:
        start += 1
    while end - start > 1 and (words[end - 1] in FUNCTION or not words[end - 1].replace("'", "").isalpha()):
        end -= 1
    first = next((k for k in range(start, end) if _content(words[k], released)), start)
    for k in range(first + 1, end):
        if words[k] in QUALIFIERS and _qualifies(words[k], words[k + 1 : end], released):
            end = k
            break
    while end - start > 1 and words[end - 1] in _SCHEMA:
        end -= 1
    return start, end


def _qualifies(opener: str, rest: list[str], released: set[str]) -> bool:
    """Whether the words from a qualifying word to the end of a name only qualify it: they name no
    fact of their own, and they distribute, give a unit or open a clause."""
    if any(missing._fact(w, released) and w not in UNITS for w in rest):
        return False
    if opener in ALWAYS or opener in CLAUSES or opener == "if":
        return True
    if not rest:
        return True
    if rest[0] in DISTRIBUTING:
        return True
    return opener == "in" and all(w in UNITS or w in FUNCTION or not w.isalpha() for w in rest)
