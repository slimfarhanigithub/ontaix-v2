"""Missing facts as business noun phrases, in the question's own words.

A missing fact names data the release does not hold. The earlier readers name candidates: unread
runs of the question. `names` turns them into what may be offered:

- a candidate of several words that names something is offered as it is ("quality rating");
- a candidate that is one word of a noun phrase of the question is replaced by that phrase
  ("older", "years" become "instruments older than five years");
- any other candidate is offered unless it is no fact at all: only words about the answer or the
  table, units, months, verbs, words of degree, superlatives, "-ing" forms, release terms and
  closed grammar words, or one word that only opens a sentence (an instruction: "Group ...").

With no candidate left there is no name, and the caller offers only the skip. A noun phrase is
never offered on its own: a question the earlier readers find no candidate in names no fact.

A noun phrase of the question:

- it follows a preposition, a determiner or a verb of having ("on instruments older than five
  years", "the calibration certificate", "had humidity");
- its first word is a word that neither the release nor the closed grammar knows, and it runs to
  the last such word before a verb, a clause word, a release term or punctuation, keeping the
  small words in between ("older than five");
- it is not a word about the answer or the table (integer, answer, row, table, sign), a unit
  ("500 grams", "two square metres"), a month, or an "-ing" form.

A word that only modifies a release noun or "one" ("the quietest one") starts no phrase.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_staged_grammar
from trial.relation_path import _ERRORS
from trial.span_staged_terms import NUM, WORD, Tok, month_words, tokens

_PREPOSITIONS = frozenset(
    """
    on in at of for with by from per over under about against during within without after before into onto
    upon via through across among between beside near
    """.split()
)
_DETERMINERS = frozenset(
    "the a an its their each every no any some this that these those our my your whose".split()
)
# Words that end a noun phrase: verbs of being and having, clause words and conjunctions.
_STOPS = frozenset(
    """
    is are was were be been being has have had do does did will would can could should may might must
    that which who whom whose where when while if then and or but so because how what why
    """.split()
)
# Small words a noun phrase may hold between two of its own words.
_INNER = frozenset("of than per to and or the a an".split()) | _PREPOSITIONS
# Words about the answer, the table or the calculation: never a business fact.
_META = frozenset(
    """
    table tables row rows record records column columns field fields integer integers answer answers
    sign signs number numbers figure figures value values result results total totals sum sums count
    counts amount amounts question data dataset database list output query calculation step steps stage
    stages correction corrections credit credits refund refunds debit debits rebate rebates tie ties
    case cases time times repeated repeat repeats duplicate duplicates duplicated
    """.split()
)
_UNITS = frozenset(
    """
    cent cents dollar dollars euro euros pound pounds penny pence pennies minute minutes min mins hour hours
    second seconds day days week weeks month months year years metre metres meter meters kilometre kilometres
    kilometer kilometers gram grams kilogram kilograms kg litre litres liter liters square cubic percent
    unit units item items piece pieces
    """.split()
)
_HAVING = frozenset("have has had having".split())
# Frequent verbs that carry no fact of their own.
_VERBS = frozenset(
    """
    go goes went gone come comes came get gets got become becomes became take takes took make makes made
    give gives gave see sees saw show shows showed stay stays stayed happen happens happened occur occurs
    occurred weigh weighs weighed need needs needed require requires required contain contains contained
    remain remains remained seem seems seemed appear appears appeared missing keep keeps kept
    """.split()
)
# Words of degree and distance: they compare, they name nothing.
_DEGREE = frozenset(
    """
    far apart away close near long short big small high low much many more less most least often rarely
    older newer younger bigger smaller higher lower longer shorter larger fewer greater
    """.split()
)
# Nouns that end like a superlative.
_EST_NOUNS = frozenset(
    "test request interest guest forest harvest west rest chest contest protest nest".split()
)
MAX_WORDS = 6
MAX_NAMES = 6


def names(question: str, r: Release, earlier: tuple[str, ...]) -> tuple[str, ...]:
    """The missing facts that may be offered for a question, from the candidates the earlier
    readers name. Sorted; empty when no candidate names a fact."""
    try:
        toks = tokens(question, r)
    except _ERRORS:
        return ()
    closed = span_staged_grammar.vocabulary() | _PREPOSITIONS | _DETERMINERS
    linked = {w for t in toks if t.kind not in (WORD, NUM, "p", "bad") for w in t.text.split()}
    phrases = [" ".join(p) for p in _phrases(toks)]
    opening = _opening(toks)
    out: set[str] = set()
    for name in earlier:
        words = re.findall(r"[a-z][a-z'-]*", name.casefold())
        fact = any(not _empty(w, closed, linked) for w in words)
        fact = fact and not (len(words) == 1 and words[0] in opening)
        if len(words) > 1 and fact:
            out.add(name)
            continue
        covering = [p for p in phrases if set(words) & set(p.split())]
        if covering:
            out.update(covering)
        elif fact:
            out.add(name)
    return tuple(sorted(out))[:MAX_NAMES]


def _opening(toks: list[Tok]) -> set[str]:
    """Words that occur only as the first word of a sentence."""
    first: set[str] = set()
    later: set[str] = set()
    start = True
    for t in toks:
        if t.kind == WORD:
            (first if start else later).add(t.text)
        start = t.kind == "p" and t.text in ".?!;:"
    return first - later


def _empty(word: str, closed: frozenset[str], linked: set[str]) -> bool:
    """Whether a word of a candidate names nothing by itself."""
    return (
        _known(word, closed)
        or word in linked
        or word in _UNITS
        or word in _VERBS
        or word in _DEGREE
        or word.endswith("ing")
        or (word.endswith("est") and len(word) > 4 and word not in _EST_NOUNS)
    )


def _phrases(toks: list[Tok]) -> list[tuple[str, ...]]:
    closed = span_staged_grammar.vocabulary() | _PREPOSITIONS | _DETERMINERS
    out: list[tuple[str, ...]] = []

    def fresh(t: Tok) -> bool:
        return (
            t.kind == WORD
            and re.fullmatch(r"[a-z][a-z'-]*", t.text) is not None
            and not _known(t.text, closed)
        )

    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        opens = t.kind == WORD and (t.text in _PREPOSITIONS or t.text in _DETERMINERS or t.text in _HAVING)
        if not opens:
            i += 1
            continue
        j = i + 1
        while j < n and toks[j].kind == WORD and toks[j].text in _DETERMINERS:
            j += 1
        if j >= n or not fresh(toks[j]) or toks[j].text.endswith("ing") or toks[j].text in _UNITS:
            i += 1
            continue
        last = j
        k = j + 1
        while k < n and k - j < MAX_WORDS:
            u = toks[k]
            if fresh(u):
                last = k
            elif not (
                u.kind == NUM
                or (u.kind == WORD and (u.text in _INNER or isinstance(u.value, int) or u.text in _UNITS))
            ):
                break
            if u.kind == WORD and u.text in _STOPS:
                break
            k += 1
        after = toks[last + 1] if last + 1 < n else None
        words = tuple(x.text for x in toks[j : last + 1])
        if after is not None and (after.kind not in (WORD, NUM, "p", "bad") or after.text in ("one", "ones")):
            # A phrase directly before a release noun or "one" only modifies it.
            i = last + 1
            continue
        if any(w not in _UNITS and w not in _INNER for w in words if not w.isdigit()):
            out.append(words)
        i = last + 1
    return out


def _known(word: str, closed: frozenset[str]) -> bool:
    return word in closed or word in _META or word in _STOPS or word in month_words()
