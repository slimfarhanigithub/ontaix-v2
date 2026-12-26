"""Ground one question for program synthesis: numbered values, bounded numbers and side clauses.

Values come only from the release vocabulary. Each integer written in the
question keeps exactly one comparator from the wording and one unit, read from
the noun it counts or the amount it bounds; a number without a unit raises.
Side clauses that only restate released semantics (a purpose clause, zero on
empty input, parents with no visible children, kept ties, kept signs, one
calendar day) are removed as whole clauses, exactly as the stage path does.
Every remaining word must be a released name, a closed neutral word or a
closed operator cue that the program language can express and whose use the
checker enforces. Any other word may be an unreleased fact, so it raises.
Nothing here chooses an operation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_path
from trial.compose_mentions import _AFTER, _BEFORE, _SIGNED, _WEEKDAYS, _daily, _marked, _phrase
from trial.compose_scope import foreign_place
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.stage_graph import NEUTRAL
from trial.stage_ground import (
    _NOT_LABELS,
    DAY_WORDS,
    KEEP_TIES,
    MAX_TOKENS,
    PUNCT,
    UNSUPPORTED,
    Number,
    _collapse,
    _labels,
    _numbers,
    _operands,
    _side,
    _tail_zero,
    context_hazard,
)

MAX_VALUES = 8
MAX_BOUNDS = 4

# Operator cues. Each set is closed; the checker ties every cue to an operator
# of the program and every operator to a cue (see synth_check).
FIRST = frozenset({"first", "earliest"})
LAST = frozenset({"last", "latest", "final"})
NEGATION = frozenset({"no", "not", "without", "never", "none", "excluding", "except", "outside", "non"})
ONLY = frozenset({"only", "exclusively", "solely"})
UNIVERSAL = ONLY | {"all", "every", "always", "entirely"}
OR = frozenset({"or", "either", "nor"})
DISTINCT = frozenset({"different", "distinct", "unique", "separate"})
MOST = frozenset({"most", "largest", "highest", "maximum", "peak", "busiest", "greatest", "biggest"})
FEWEST = frozenset({"fewest", "least", "smallest", "lowest", "minimum", "quietest"})
COMPARE = frozenset(
    """
    than exceed exceeds exceeded exceeding more fewer less greater higher lower larger smaller above below
    over under beyond outnumber outnumbers outnumbered outnumbering equal same
    """.split()
)
SUBTRACT = frozenset({"minus", "difference", "subtract", "subtracting", "subtracted", "deduct", "deducting"})
SUBTRACT_CUES = SUBTRACT | frozenset(
    "less exceed exceeds exceeded exceeding over above beyond excess remaining remain remains left".split()
)
# Directions of a qualitative comparison: "more A than B", "charges exceeded the amount".
GREATER = frozenset({"more", "greater", "higher", "larger"})
SMALLER = frozenset({"fewer", "less", "lower", "smaller"})
EXCEEDS = frozenset({"exceed", "exceeds", "exceeded", "exceeding", "above", "over", "beyond"})
BELOW = frozenset({"below", "under"})
# Strict temporal order. "on or after" and "on or before" are the inclusive forms.
LATER = frozenset({"after", "later", "following", "subsequent"})
EARLIER = frozenset({"before", "earlier", "prior", "preceding"})
# Either strict or inclusive depending on usage: never bound to a direction.
UNCLEAR_TIME = frozenset({"since", "until"})
AFTER = LATER | {"since"}
BEFORE = EARLIER | {"until"}
GROUPING = frozenset({"each", "every", "per"})
# Function words, connectives and neutral verbs beyond the stage path's closed list.
# None of them can carry a condition: every condition is a released value or number.
EXTRA = frozenset(
    """
    both than any all only same just ever also either neither nor whose when while then still
    other fell fall falls occur occurs happen happens landed show showed shows if whether so thus however
    though although additionally furthermore moreover likewise namely some ones return provide determine
    """.split()
)
NOUNS = frozenset({"@event", "@entity", "@area", "@region", "@cents", "@units", "@budget"})
CUES = (
    FIRST
    | LAST
    | NEGATION
    | UNIVERSAL
    | OR
    | DISTINCT
    | MOST
    | FEWEST
    | COMPARE
    | SUBTRACT_CUES
    | AFTER
    | BEFORE
    | GROUPING
)

# The unit a number or a head names when its noun follows it.
UNITS = {
    "@event": "rows",
    "@entity": "entities",
    "@area": "areas",
    "@cents": "cents",
    "@units": "units",
    "@budget": "budget",
    **dict.fromkeys(DAY_WORDS, "days"),
}
AMOUNTS = frozenset({"@cents", "@units", "@budget"})
_BETWEEN = frozenset(
    {"different", "distinct", "unique", "separate", "individual", "calendar", "total", "signed", "net"}
)
_LEADING = frozenset(
    """
    of is was were are with had have has their its the a an total signed net combined whose that in cost
    costs costing totalling totaling totalled totaled amounting to came worth sum summed spent charged
    """.split()
)
_HEAD_SKIP = frozenset(
    """
    the of their its distinct different unique separate individual calendar total net combined signed
    overall qualifying these those each every any all in
    """.split()
)
_ADD = frozenset({"total", "sum", "net", "combined", "signed", "overall", "summed"})
_SYMBOL = {"gt": ">", "ge": ">=", "lt": "<", "le": "<=", "eq": "=", "ne": "!="}


@dataclass(frozen=True)
class Value:
    """One released value the question names: pN."""

    key: str
    kind: str  # state, area, region, flag or weekday
    test: object  # the released row predicate
    label: str
    at: tuple[int, ...]


@dataclass(frozen=True)
class Bound:
    """One integer of the question with its comparator and unit: nN."""

    key: str
    op: str
    value: int
    unit: str  # rows, entities, areas, days, units, cents or budget
    label: str
    start: int
    end: int
    each: bool = False  # an amount written for every single row: "100 cents each"
    # Opt-in only (ground(..., windows=True)): a distance in days before a temporal cue, "within
    # 3 days after", bounding days between each row and its anchor. Never set by default.
    window: bool = False


@dataclass(frozen=True)
class Grounded:
    question: str
    text: str
    tokens: tuple[str, ...]
    free: tuple[bool, ...]  # not consumed by a value or a number
    values: tuple[Value, ...]
    bounds: tuple[Bound, ...]
    related: bool
    include_empty: bool = False
    empty_zero: bool = False
    ties: bool = False
    signed: bool = False
    daily: bool = False
    dedup: str = ""  # "count each batch once": the unit every object is counted once in
    scoped: tuple[int, ...] = ()  # scope adjectives that restate the release ("visible operations")
    # Opt-in only (windows=True): endpoint modifiers that restate an inclusive day range and were
    # removed as whole phrases ("inclusive", "both endpoints included"). Empty by default.
    restated: tuple[str, ...] = ()


def _human(name: str) -> str:
    return name.replace("_", " ")


def vocabulary(release: Release) -> frozenset[str]:
    """Every exact word that may remain unconsumed in a grounded question of this release."""
    return NEUTRAL | EXTRA | CUES | DAY_WORDS | NOUNS | PUNCT | _labels(_checked(release))


def _plurals(word: str) -> set[str]:
    """Singular forms of a regular plural noun."""
    out = set()
    if word.endswith("ies"):
        out.add(word[:-3] + "y")
    if word.endswith("es"):
        out.add(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        out.add(word[:-1])
    return out


def _stems(word: str) -> frozenset[str]:
    """Candidate bases of a regular plural, third person, past or progressive form."""
    if not word.isalpha() or len(word) < 4:
        return frozenset()
    out = _plurals(word)
    if word.endswith("ied"):
        out.add(word[:-3] + "y")
    # The remaining root must itself have three letters: "seed" is not "see", "thing" not "the".
    if word.endswith("ed") and len(word) >= 5:
        out |= {word[:-2], word[:-1]}
    if word.endswith("ing") and len(word) >= 6:
        out |= {word[:-3], word[:-3] + "e"}
    for stem in list(out):
        # A doubled final consonant: "logged", "logging" from "log".
        if len(stem) > 3 and stem[-1] == stem[-2] and stem[-1] not in "aeiouls":
            out.add(stem[:-1])
    return frozenset(s for s in out if len(s) >= 3)


def _forms(words) -> frozenset[str]:
    return frozenset(w for word in words for w in ({word} | _stems(word)))


def _value_words(r: Release) -> frozenset[str]:
    """Words of released values, the note, the verified condition and closed cues.

    An inflection of one of them may name a condition that was not linked, so it
    is never accepted as harmless.
    """
    e = r.detail if isinstance(r, RelatedRelease) else r
    names = [name for name, _ in e.states] + list(e.areas) + [e.flag, e.fields[6], e.fields[8]]
    if isinstance(r, RelatedRelease):
        names += list(r.permitted_zones)
    words = {w for name in names for w in re.split(r"[_\s-]+", name.casefold()) if w.isalpha()}
    return frozenset(words | CUES | _NOT_LABELS)


def known(word: str, release: Release) -> bool:
    """Whether a word is closed vocabulary, or a harmless regular variant of it.

    A plural of a released field-name noun, or an inflection of a closed
    neutral word or verb, carries no condition of its own. A variant of a
    released value, the note, the verified condition or an operator cue is
    never accepted: it could be a condition that was not linked.
    """
    r = _checked(release)
    if word in vocabulary(r):
        return True
    if _forms([word]) & _forms(_value_words(r)):
        return False
    neutral = (NEUTRAL | EXTRA) - CUES
    labels = _labels(r) - _value_words(r)
    return bool(_plurals(word) & labels or _stems(word) & _forms(neutral))


_COUNTED = frozenset({"@event", "@area"}) | DAY_WORDS
# Words that end a noun phrase: a number never counts a noun beyond them.
_PHRASE_END = frozenset({"and", "but", "or", "nor", "than", "that", "which", "who", "whose", "where", "when"})


def noun_after(tokens: list[str], end: int, at: set[int], hops: int = 3) -> int:
    """The position of the noun after a number or quantifier.

    Values, measure adjectives and at most `hops` closed neutral words (a
    participle such as "recorded", an article) may stand between; a cue, a
    connective, punctuation or any other word ends the phrase.
    """
    neutral = (NEUTRAL | EXTRA) - CUES - _PHRASE_END
    j, spent = end, 0
    while j < len(tokens) and tokens[j] not in PUNCT:
        if tokens[j] in _BETWEEN or j in at:
            j += 1
        elif tokens[j] in neutral and spent < hops:
            j += 1
            spent += 1
        else:
            break
    return j


def _zeros(tokens: list[str], skip: set[int], values: set[int] | None = None) -> list[int]:
    """A zero count before a counted noun: "zero Cancelled operations", "on 0 days", "no visible operations".

    A bare "no" counts zero only when no released value stands before its noun
    ("no Cancelled operation" is an absence test of that value) and it opens no
    comparator ("no more than").
    """
    values = skip if values is None else values
    out = []
    for i, token in enumerate(tokens):
        if token == "0":
            if _phrase(tokens, i, _BEFORE) is not None or tuple(tokens[i + 1 : i + 3]) in _AFTER:
                continue
        elif token != "no" or tokens[i + 1 : i + 2] in (["more"], ["fewer"], ["less"]):
            continue
        j = noun_after(tokens, i + 1, skip)
        if token == "no" and any(k in values for k in range(i + 1, j)):
            continue
        if j < len(tokens) and tokens[j] in _COUNTED:
            out.append(i)
    return out


# Adjectives that restate the release's own scope: every released row is visible and permitted.
_SCOPE = frozenset({"visible", "permitted"})


def _scoped(tokens: list[str], at: set[int], r: Release) -> set[int]:
    """Positions of a scope adjective directly before the noun it restates.

    "visible" or "permitted" before a counted noun or the entity, or a word of
    the release's scope name before the noun that name links to ("approved
    workshops" for a scope named approved-workshops). Anywhere else the word
    stays unread.
    """
    pairs: set[tuple[str, str]] = set()
    e = r.detail if isinstance(r, RelatedRelease) else r
    for scope in {r.scope, e.scope}:
        try:
            linked = link(re.sub(r"[_\-]+", " ", scope), r).split()
        except (ValueError, KeyError, IndexError, TypeError):
            continue
        steps = zip(linked, linked[1:], strict=False)
        pairs |= {(a, b) for a, b in steps if a.isalpha() and b.startswith("@")}
    out = set()
    for k, word in enumerate(tokens):
        j = k + 1
        while j < len(tokens) and (tokens[j] in _BETWEEN or j in at):
            j += 1
        following = tokens[j] if j < len(tokens) else ""
        if (word in _SCOPE and following in _COUNTED | {"@entity"}) or (word, following) in pairs:
            out.add(k)
    return out


_EXACT = frozenset({"just", "only", "exactly"})


def _ones(tokens: list[str], at: set[int]) -> list[tuple[int, int]]:
    """Spans of an exact single count before a counted noun: "just one", "only a single".

    "exactly 1" is a comparator the number reader owns. A bare "single" or
    "one" is ambiguous (one, or at least one) and is never read here.
    """
    out = []
    for i, token in enumerate(tokens):
        if token not in ("1", "single"):
            continue
        j = i - 1
        if token == "single" and j >= 0 and tokens[j] == "a":
            j -= 1
        if j < 0 or tokens[j] not in _EXACT or (token == "1" and tokens[j] == "exactly" and j == i - 1):
            continue
        n = noun_after(tokens, i + 1, at)
        if n < len(tokens) and tokens[n] in _COUNTED:
            out.append((j, i + 1))
    return out


def _dedup(tokens: list[str]) -> tuple[list[str], str]:
    """Remove "count each batch once": every counted object once, a restatement of a distinct count.

    The phrase must name a countable object after "each" or "every". Any
    other "once" stays and is never read.
    """
    for k, token in enumerate(tokens):
        if token != "once":
            continue
        j = k - 1
        while j >= 0 and tokens[j] in ("only", "just", "at", "most"):
            j -= 1
        if j < 1 or tokens[j - 1] not in ("each", "every"):
            continue
        noun = tokens[j]
        if noun not in ("@entity", "@area") and noun not in DAY_WORDS:
            continue
        lo = j - 1
        if lo >= 1 and tokens[lo - 1] in ("count", "counting", "counted"):
            lo -= 1
        return _collapse(tokens[:lo] + tokens[k + 1 :]), UNITS[noun]
    return tokens, ""


# "more negative than -100", "more positive than 50": a signed bound written with its direction.
def _ordered(tokens: list[str]) -> list[Number]:
    out = []
    for i in range(1, len(tokens) - 2):
        if tokens[i] not in _SIGN_WORDS or tokens[i + 1] != "than" or tokens[i - 1] not in ("more", "less"):
            continue
        require(re.fullmatch(r"[+-]?[0-9]+", tokens[i + 2]) is not None)
        # "less negative than" bounds a range on both sides: never read.
        require(tokens[i - 1] == "more")
        n = abs(int(tokens[i + 2]))
        op, value = ("lt", -n) if tokens[i] == "negative" else ("gt", n)
        out.append(Number(i + 2, i - 1, i + 3, op, value, " ".join(tokens[i - 1 : i + 3])))
    return out


def _suffix(tokens: list[str], end: int) -> int:
    """A magnitude restated after a signed bound: "100 cents in magnitude", "in absolute terms"."""
    k = end + 1 if tokens[end : end + 1] in (["@cents"], ["@units"]) else end
    for words in (["in", "magnitude"], ["in", "absolute", "terms"], ["in", "absolute", "value"]):
        if tokens[k : k + len(words)] == words:
            return k + len(words)
    return end


_PER_ROW = frozenset({"each", "apiece", "individually", "singly"})


def _per_row(tokens: list[str], x: Number) -> tuple[int, int] | None:
    """The span of an amount written for every single row: "100 cents each", "each costing over 100".

    Returns the widened span, or None. "each" before an object noun is a
    grouping, never this adverb.
    """
    k = x.end
    while k < len(tokens) and tokens[k] in ("@cents", "@units"):
        k += 1
    if k < len(tokens) and tokens[k] in _PER_ROW:
        nxt = tokens[k + 1] if k + 1 < len(tokens) else ""
        if nxt not in ("@entity", "@area", "@event") and nxt not in DAY_WORDS:
            return x.start, k + 1
    if tokens[k : k + 2] == ["per", "@event"]:
        return x.start, k + 2
    j, hops = x.start - 1, 0
    while j >= 0 and tokens[j] in _LEADING and hops < 2:
        j -= 1
        hops += 1
    if j >= 0 and tokens[j] in _PER_ROW:
        return j, x.end
    return None


# Between a sign and the number that gives its magnitude: "a negative adjustment of more than 100 cents".
_MAGNITUDE = frozenset(
    {"of", "by", "with", "a", "an", "the", "@cents", "@units", "value", "values", "amount"}
)
_SIGN_WORDS = frozenset({"negative", "positive"})


def _signed(numbers: list[Number], tokens: list[str], at: set[int]) -> list[tuple[Number, str]]:
    """Each number with its unit, a sign merged into the number that gives its magnitude.

    "negative ... more than N" is below -N and "negative ... at least N" at most -N;
    "positive ... more than N" is above N. A sign with an upper bound on its
    magnitude would be a range, so it raises. A negative bound below a negative
    number already implies the sign. A sign and a number of another unit,
    another value or a clause boundary between them stay separate.
    """
    signs = [x for x in numbers if x.label in _SIGN_WORDS and x.value == 0 and x.end == x.start + 1]
    plain = [x for x in numbers if x not in signs]
    units = {id(x): _unit(tokens, x.start, x.end, at) for x in numbers}
    merged: dict[int, Number] = {}
    out: list[tuple[Number, str]] = []
    for s in signs:
        near = []
        for x in plain:
            lo, hi = (s.end, x.start) if s.start < x.start else (x.end, s.start)
            between = tokens[lo:hi]
            # The sign's own amount, when it names one, is the number's amount.
            same = units[id(s)] in ("", units[id(x)])
            if same and not any(k in at for k in range(lo, hi)) and set(between) <= _MAGNITUDE:
                near.append(x)
        if not near:
            out.append((s, units[id(s)]))
            continue
        require(len(near) == 1 and id(near[0]) not in merged)
        x = near[0]
        unit = units[id(x)]
        require(unit in ("cents", "units"))
        negative = s.label == "negative"
        if x.value < 0 or (x.value == 0 and x.op in ("lt", "le")):
            require(negative and x.op in ("lt", "le"))
            op, value = x.op, x.value
        else:
            require(x.op in ("gt", "ge"))
            op, value = ({"gt": "lt", "ge": "le"}[x.op], -x.value) if negative else (x.op, x.value)
        start, end = min(s.start, x.start), _suffix(tokens, max(s.end, x.end))
        label = " ".join(tokens[start:end])
        merged[id(x)] = Number(x.index, start, end, op, value, label)
        out.append((merged[id(x)], unit))
    out += [(x, units[id(x)]) for x in plain if id(x) not in merged]
    return sorted(out, key=lambda item: item[0].start)


# A row-local definition: "A costly treatment means one that cost more than 5000 cents."
_DEFINE = frozenset({"means", "mean", "meaning", "denotes", "denote", "defined", "refers"})
_NAMING = frozenset({"called", "termed"})
_COPULA = frozenset({"is", "are"})
_DEFINE_LEAD = frozenset({"a", "an", "the", "is", "are", "@event", "@entity"})
# "one" is linked as the digit 1; here it is a pronoun, never a count.
_DEFINE_TAIL = frozenset({"as", "a", "an", "the", "1", "ones", "any", "to"})


def _form(tokens: list[str], lo: int, hi: int) -> tuple[list[str], int, int] | None:
    """The term and the body range of one definitional clause, or None.

    "T means / is defined as / refers to B", "T is B" and "B are called T".
    """

    def skip(j: int) -> int:
        while j < hi and tokens[j] in _DEFINE_TAIL:
            j += 1
        return j

    cue = [k for k in range(lo, hi) if tokens[k] in _DEFINE]
    if len(cue) == 1:
        d = cue[0]
        return [tokens[k] for k in range(lo, d) if tokens[k] not in _DEFINE_LEAD], skip(d + 1), hi
    named = [k for k in range(lo, hi) if tokens[k] in _NAMING]
    if len(named) == 1:
        k = named[0]
        return [tokens[i] for i in range(k + 1, hi) if tokens[i] not in _DEFINE_LEAD], lo, k
    copula = [k for k in range(lo, hi) if tokens[k] in _COPULA]
    if copula:
        d = copula[0]
        return [tokens[k] for k in range(lo, d) if tokens[k] not in _DEFINE_LEAD], skip(d + 1), hi
    return None


@dataclass(frozen=True)
class Definition:
    term: tuple[str, ...]
    test: object
    label: str


def _spans(tokens: list[str]) -> list[tuple[int, int]]:
    out, start = [], 0
    for i, token in enumerate(tokens):
        if token in PUNCT:
            out.append((start, i))
            start = i + 1
    out.append((start, len(tokens)))
    return [(a, b) for a, b in out if a < b]


def _definitions(tokens: list[str], r: Release) -> tuple[list[str], list[Definition]]:
    """Remove at most one definition clause and mark each later use of its term.

    The clause names a term of one to three words outside the vocabulary,
    one definitional verb, and a conjunction of released values and row
    amounts with their comparators, nothing else. No operator cue may occur
    in it. The term must be used outside the clause, where each use becomes
    one defined value. Anything else is not a definition.
    """
    found = []
    for lo, hi in _spans(tokens):
        form = _form(tokens, lo, hi)
        if form is None:
            continue
        term, b0, b1 = form
        if not 1 <= len(term) <= 3 or any(known(w, r) or w.startswith("@") for w in term):
            continue
        body = [w for w in tokens[b0:b1] if w not in _COPULA] if b0 == lo else tokens[b0:b1]
        operands = _operands(body, r)
        numbers = _numbers(body)
        at = {o.index for o in operands}
        consumed = at | {k for x in numbers for k in range(x.start, x.end)}
        words = [w for k, w in enumerate(body) if k not in consumed]
        require(all(known(w, r) and w not in CUES for w in words))
        require(bool(operands or numbers) and not any(o.kind == "region" for o in operands))
        parts: list = [o.test for o in operands]
        labels = [_label(o.kind, o.label, r) for o in operands]
        for x in numbers:
            unit = _unit(body, x.start, x.end, at)
            require(unit in ("cents", "units"))
            parts.append([x.op, unit, x.value])
            labels.append(f"{unit} {_SYMBOL[x.op]} {x.value}")
        test = parts[0] if len(parts) == 1 else ["and", *parts]
        found.append((lo, hi, Definition(tuple(term), test, " and ".join(labels))))
    if not found:
        return tokens, []
    require(len(found) == 1)
    lo, hi, definition = found[0]
    rest = tokens[:lo] + tokens[hi + 1 :] if hi < len(tokens) else tokens[:lo]
    n = len(definition.term)
    out: list[str] = []
    i, uses = 0, 0
    while i < len(rest):
        if tuple(rest[i : i + n]) == definition.term:
            # A defined term is row-local: used alone ("how many redos") it names the rows.
            following = rest[i + n] if i + n < len(rest) else ""
            out += ["@d0"] if following.startswith("@") else ["@d0", "@event"]
            i += n
            uses += 1
        else:
            out.append(rest[i])
            i += 1
    require(uses >= 1)
    return _collapse(out), [definition]


def defined_words(question: str, release: Release) -> frozenset[str]:
    """The words of a term the question itself defines, or none."""
    r = _checked(release)
    try:
        q = _normalized(intent_path._readable(question, r))
        _, found = _definitions(link(q, r).split(), r)
    except (ValueError, KeyError, IndexError, TypeError):
        return frozenset()
    return frozenset(w for d in found for w in d.term)


def _unit(tokens: list[str], start: int, end: int, at: set[int]) -> str:
    """What a number counts or bounds: the noun after it, else an amount just before it."""
    j = noun_after(tokens, end, at)
    if j < len(tokens) and tokens[j] == "@event":
        # "at least 2 movements in different places" counts places.
        tail = tokens[j + 1 : j + 4]
        if len(tail) == 3 and tail[0] in ("in", "at", "on", "across", "from") and tail[1] in DISTINCT:
            if tail[2] == "@area" or tail[2] in DAY_WORDS:
                return UNITS[tail[2]]
    if j < len(tokens) and tokens[j] in UNITS:
        return UNITS[tokens[j]]
    j = start - 1
    while j >= 0 and tokens[j] in _LEADING:
        j -= 1
    if j >= 0 and tokens[j] in AMOUNTS:
        return UNITS[tokens[j]]
    return ""


def _label(kind: str, label: str, r: Release) -> str:
    e = r.detail if isinstance(r, RelatedRelease) else r
    if kind == "state":
        return f"{_human(e.fields[3])} is {label}"
    if kind == "area":
        return f"{_human(e.fields[7])} is {label}"
    if kind == "region":
        if not isinstance(r, RelatedRelease):
            raise ValueError("No released regions")
        return f"parent {_human(r.parent_fields[3])} is {label}"
    if kind == "weekday":
        return f"day is {label}"
    require(kind == "flag")
    return f"{label} (true)"


# The operator each distance phrase states, by its own words: an upper bound stays an upper
# bound even at 1 ("within 1 day on or after" is 0..1, never exactly 1).
_WINDOW_OP = {
    ("no", "more", "than"): "le",
    ("at", "most"): "le",
    ("less", "than"): "le",
    ("fewer", "than"): "le",
    ("within",): "le",
    ("at", "least"): "ge",
    ("more", "than"): "ge",
    ("exactly",): "eq",
    (): "eq",
}
_ADJACENT_DAY = frozenset({"next", "previous", "following", "preceding"})


def _numeral(token: str) -> bool:
    return re.fullmatch(r"[0-9]+", token) is not None


def _windows(tokens: list[str]) -> list[Number]:
    """Opt-in: each day distance written directly before a temporal cue, as bounds in days.

    Read before "after", "before", "on or after", "on or before" and the other cue words:

    - one-sided, "[within|at most|no more than|less than|fewer than|at least|more than|exactly]
      N [calendar] day(s)": one bound;
    - two-sided, "between M and N", "from M to|through N", "M to|through N", "at least M [days]
      but|and at most|no more than N" days: a lower and an upper endpoint, both inclusive;
    - the adjacent day, "the [next|previous|following|preceding] day": exactly 1.

    The distances are read by relation_time._distance, the earlier time route's own reader, so
    the same words mean the same interval ("within N" is 1..N, "less than N" 1..N-1, "more
    than N" N+1 and up, M..N inclusive). The operator comes from the words, never from the
    values: an upper bound of 1 stays an upper bound. Anything else before the cue is not read.
    """
    from trial.relation_time import _distance  # local: the default grounding never imports it

    out: list[Number] = []
    for d, token in enumerate(tokens):
        if token not in ("day", "days", "date", "dates"):
            continue
        k = d + 1
        cue = tokens[k + 2 : k + 3] if tokens[k : k + 2] == ["on", "or"] else tokens[k : k + 1]
        if not cue or cue[0] not in LATER | EARLIER:
            continue
        j = d - 1
        if token in ("day", "date") and j >= 0 and not _numeral(tokens[j]):
            if tokens[j] in _ADJACENT_DAY:
                j -= 1
            if j >= 0 and tokens[j] == "the":
                out.append(Number(d, j, d + 1, "eq", 1, " ".join(tokens[j : d + 1])))
            continue
        if j >= 0 and tokens[j] == "calendar":
            j -= 1
        if j < 0 or not _numeral(tokens[j]):
            continue
        n = int(tokens[j])
        p = j - 1
        if p >= 1 and tokens[p] in ("and", "to", "through") and _numeral(tokens[p - 1]):
            # "between M and N", "from M to N", "M through N": both endpoints, inclusive.
            m = int(tokens[p - 1])
            lead = tokens[p - 2] if p >= 2 else ""
            require(tokens[p] != "and" or lead == "between")
            start = p - 2 if lead in ("between", "from") else p - 1
            _distance(f"{m} to {n} days")  # the earlier reader's own validation: 1 <= M <= N
            out.append(Number(p - 1, start, p, "ge", m, " ".join(tokens[start:p])))
            out.append(Number(j, p, d + 1, "le", n, " ".join(tokens[p : d + 1])))
            continue
        uppers = (("at", "most"), ("no", "more", "than"))
        upper = next((w for w in uppers if tuple(tokens[max(0, j - len(w)) : j]) == w), None)
        if upper is not None:
            q = j - len(upper) - 1
            if q >= 0 and tokens[q] in ("but", "and"):
                # "at least M [days] but at most N days": both endpoints, inclusive.
                e = q - 1 if q >= 1 and tokens[q - 1] in ("day", "days") else q
                require(e >= 3 and _numeral(tokens[e - 1]) and tokens[e - 3 : e - 1] == ["at", "least"])
                m = int(tokens[e - 1])
                _distance(f"{m} to {n} days")
                out.append(Number(e - 1, e - 3, q, "ge", m, " ".join(tokens[e - 3 : q])))
                out.append(Number(j, q, d + 1, "le", n, " ".join(tokens[q : d + 1])))
                continue
        words = next(
            (w for w in _WINDOW_OP if w and tuple(tokens[max(0, j - len(w)) : j]) == w),
            (),
        )
        start = j - len(words)
        # The upper end of an unread range ("between M or N days") is never one bound.
        require(not (start >= 1 and tokens[start - 1] in ("and", "but", "to", "through")))
        low, high = _distance(" ".join([*words, str(n), "days"]))
        op = _WINDOW_OP[words]
        value = n
        if op == "le":
            require(high is not None)
            value = high if high is not None else n
        elif op == "ge":
            value = low
        out.append(Number(j, start, d + 1, op, value, " ".join(tokens[start : d + 1])))
    return out


# Endpoint modifiers of a day range: they restate that both written endpoints are included,
# before or after the range or in a trailing clause. Longest first.
_INCLUSIVE = sorted(
    {
        ("inclusive",),
        ("inclusively",),
        ("inclusive", "of", "both", "endpoints"),
        ("inclusive", "of", "both", "ends"),
        ("inclusive", "of", "both", "days"),
        ("both", "endpoints", "included"),
        ("both", "ends", "included"),
        ("both", "days", "included"),
        ("both", "days", "inclusive"),
        ("endpoints", "included"),
        ("including", "both", "endpoints"),
        ("including", "the", "endpoints"),
        ("counting", "both", "endpoints"),
    },
    key=len,
    reverse=True,
)
# Modifiers that would exclude an endpoint: the range is then not the one the numbers state.
_EXCLUSIVE = frozenset({"exclusive", "exclusively", "excluding", "exclude", "excluded", "except"})
ENDPOINT_WORDS = frozenset(w for phrase in _INCLUSIVE for w in phrase) | {"endpoint", "end"}


def _endpoints(tokens: list[str]) -> tuple[list[str], tuple[str, ...]]:
    """Opt-in: the tokens without the endpoint modifiers of a day range, and the removed phrases.

    A modifier restates what the range already states (both written endpoints included), so it
    is removed as a whole phrase, with its own clause mark when it is a trailing clause. It is
    read only beside a day range with a temporal cue in the question; anywhere else, or beside
    a modifier that excludes an endpoint, it raises (the endpoints would not be the numbers').
    """
    out: list[str] = []
    removed: list[str] = []
    i = 0
    while i < len(tokens):
        phrase = next((p for p in _INCLUSIVE if tuple(tokens[i : i + len(p)]) == p), None)
        if phrase is None:
            out.append(tokens[i])
            i += 1
            continue
        require(not (_EXCLUSIVE & {*tokens[max(0, i - 3) : i + len(phrase) + 3]}))
        end = i + len(phrase)
        # A trailing clause ", inclusive" or ", both endpoints included": its mark goes with it.
        if out and out[-1] == "," and (end == len(tokens) or tokens[end] in PUNCT):
            out.pop()
        removed.append(" ".join(phrase))
        i = end
    if removed:
        require(len(removed) == 1)
        require(any(t in DAY_WORDS for t in out) and any(t in LATER | EARLIER for t in out))
    return out, tuple(removed)


def ground(question: str, release: Release, windows: bool = False, opened: bool = False) -> Grounded:
    """The grounded question.

    Both options default to off and leave the established grounding unchanged:
    - `windows` also reads anchored day windows;
    - `opened` also admits the parent's opening day as a field noun (`@opened`). The span path
      uses it only to place the roles of a clause relative to that day; no frame or program is
      read from such a grounding, and the day relation itself is proven by the order guard.
    """
    r = _checked(release)
    require(foreign_place(question, r) is None and context_hazard(question) is None)
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    # A plural possessive ("treatments' cost") names the same noun. Admission sees the original.
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    q = _normalized(q)
    text = link(q, r)
    raw = text.split()
    require(0 < len(raw) <= MAX_TOKENS)
    require(not set(raw) & (UNSUPPORTED - {"@opened"} if opened else UNSUPPORTED))
    used = [False] * len(raw)
    # "on the same day", "on any 1 day": one group per calendar day, never a threshold.
    daily = _daily(raw, used)
    for i in range(len(raw) - 1):
        # "on the same day as a Drift check": the comparison word belongs to the day phrase.
        if used[i] and raw[i] in ("day", "date") and raw[i + 1] == "as" and not used[i + 1]:
            used[i + 1] = True
    ties = _marked(raw, used, KEEP_TIES)
    # Before signs are read, so "keep negative values" never becomes a filter.
    signed = _marked(raw, used, _SIGNED)
    keep, include_empty, empty_zero = _side(raw, used)
    core, tail = _tail_zero(_collapse([t for t, k in zip(raw, keep, strict=True) if k]))
    tokens = _collapse(core)
    require(bool(tokens) and any(t not in PUNCT for t in tokens))
    tokens, definitions = _definitions(tokens, r)
    tokens, dedup = _dedup(tokens)
    require(bool(tokens) and any(t not in PUNCT for t in tokens))
    restated: tuple[str, ...] = ()
    if windows:
        tokens, restated = _endpoints(tokens)

    # (position, kind, test, label) of every released or defined value, in reading order.
    found = [(o.index, o.kind, o.test, _label(o.kind, o.label, r)) for o in _operands(tokens, r)]
    for d in definitions:
        label = f"{' '.join(d.term)} (defined: {d.label})"
        found += [(k, "defined", d.test, label) for k, t in enumerate(tokens) if t == "@d0"]
    found.sort(key=lambda item: item[0])
    at = {k for k, *_ in found}
    scoped = _scoped(tokens, at, r)
    # Values and restated scope adjectives may stand between a number and its noun.
    near = at | scoped
    zeros = _zeros(tokens, near, at)
    ones = _ones(tokens, near)
    ordered = _ordered(tokens)
    # A counted zero or an exact single count is an equality, a signed bound with its
    # direction is one bound; every other integer needs its comparator.
    special = set(zeros) | {k for a, b in ones for k in range(a, b)}
    special |= {k for x in ordered for k in range(x.start, x.end)}
    spans = [x for x in _windows(tokens) if not set(range(x.start, x.end)) & special] if windows else []
    special |= {k for x in spans for k in range(x.start, x.end)}
    masked = ["@read" if i in special else t for i, t in enumerate(tokens)]
    numbers = _numbers(masked) + [Number(i, i, i + 1, "eq", 0, tokens[i]) for i in zeros]
    numbers += [Number(b - 1, a, b, "eq", 1, " ".join(tokens[a:b])) for a, b in ones] + ordered
    measured = []
    for x, unit in _signed(numbers, tokens, near):
        end = _suffix(tokens, x.end) if x in ordered else x.end
        x = Number(x.index, x.start, end, x.op, x.value, x.label)
        span = _per_row(tokens, x) if unit in ("cents", "units") else None
        if span is not None:
            x = Number(x.index, span[0], span[1], x.op, x.value, x.label)
        measured.append((x, unit, span is not None))
    window_starts = {x.start for x in spans}
    if spans:
        measured = sorted([*measured, *((x, "days", False) for x in spans)], key=lambda m: m[0].start)
    consumed = near | {k for x, _, _ in measured for k in range(x.start, x.end)}
    free = tuple(k not in consumed for k in range(len(tokens)))
    for k, token in enumerate(tokens):
        if free[k] and not known(token, r) and not (opened and token == "@opened"):
            raise ValueError("Ungrounded word")

    values: list[Value] = []
    for k, kind, test, label in found:
        same = next((i for i, v in enumerate(values) if v.test == test and v.kind == kind), None)
        if same is None:
            values.append(Value(f"p{len(values) + 1}", kind, test, label, (k,)))
        else:
            v = values[same]
            values[same] = Value(v.key, v.kind, v.test, v.label, (*v.at, k))
    bounds: list[Bound] = []
    for x, unit, each in measured:
        require(bool(unit))
        window = x.start in window_starts and unit == "days"
        bounds.append(
            Bound(f"n{len(bounds) + 1}", x.op, x.value, unit, x.label, x.start, x.end, each, window)
        )
    require(len(values) <= MAX_VALUES and len(bounds) <= MAX_BOUNDS)
    if restated:
        # An endpoint modifier restates that both written endpoints of a range are included;
        # without a two-sided window it would have no written endpoints to restate.
        lows = {b.end for b in bounds if b.window and b.op == "ge"}
        require(any(b.window and b.op == "le" and b.start in lows for b in bounds))
    return Grounded(
        question=q,
        text=text,
        tokens=tuple(tokens),
        free=free,
        values=tuple(values),
        bounds=tuple(bounds),
        related=isinstance(r, RelatedRelease),
        include_empty=include_empty,
        empty_zero=empty_zero or tail,
        ties=ties,
        signed=signed,
        daily=daily,
        dedup=dedup,
        scoped=tuple(sorted(scoped)),
        restated=restated,
    )


def head(g: Grounded) -> str:
    """The unit the question asks for, from its first head cue. Raises when there is none."""
    t = g.tokens
    at = {k for v in g.values for k in v.at} | set(g.scoped)
    for i in range(len(t)):
        pair = list(t[i : i + 2])
        if pair in (["how", "many"], ["number", "of"], ["count", "of"]):
            j = i + 2
        elif t[i] == "count":
            j = i + 1
        else:
            j = -1
        if j >= 0:
            while j < len(t) and (t[j] in _HEAD_SKIP or j in at):
                j += 1
            require(j < len(t) and t[j] in UNITS)
            return UNITS[t[j]]
        if pair in (["how", "much"], ["add", "up"]) or t[i] in _ADD:
            j = i + (2 if pair in (["how", "much"], ["add", "up"]) else 1)
            hops = 0
            while j < len(t) and hops < 5 and t[j] not in AMOUNTS and (t[j] in _HEAD_SKIP or j in at):
                j += 1
                hops += 1
            if j < len(t) and t[j] in AMOUNTS:
                return UNITS[t[j]]
    raise ValueError("No requested measure")


def meanings(g: Grounded) -> list[str]:
    """One line per numbered meaning, in the order of the question."""
    lines = [f"{v.key}: {v.label}" for v in g.values]
    lines += [f"{b.key}: {_SYMBOL[b.op]} {b.value} ({b.unit})" for b in g.bounds]
    return lines


def fields(release: Release) -> list[str]:
    r = _checked(release)
    e = r.detail if isinstance(r, RelatedRelease) else r
    out = [
        f"rows: one {e.item} each",
        f"entity: {e.entity}",
        f"day: {_human(e.fields[2])}",
        f"area: {_human(e.fields[7])}",
        f"units: {_human(e.fields[4])}",
        f"cents: {_human(e.fields[5])}",
    ]
    if isinstance(r, RelatedRelease):
        out.append(f"budget: {_human(r.parent_fields[2])} of each {e.entity}")
    return out


_ARTICLES = frozenset({"a", "an", "the"})
# Closed quantity words that the grammar reads only in exact phrases (just one, count each X once).
_QUANTITY = frozenset(
    """
    single once twice thrice several multiple few couple dozen numerous various singly apiece
    individually
    """.split()
)


_NUMERAL = re.compile(r"[+-]?[0-9]+")
_MEASURED = frozenset({"@cents", "@units", "@budget"})
_CONNECT_HOPS = 4


def unknown_spans(question: str, release: Release) -> list[tuple[str, bool]]:
    """Runs of words no vocabulary reads, each with whether it may name a missing fact.

    A run is a missing business fact when it qualifies what is measured: it
    reaches a counted noun, a released value or a number within its clause,
    across closed connector words only ("work orders with a warranty",
    "batches were organic", "orders without a permit").

    A run is an unsupported calculation, never a fact, when it contains an
    operation word (average, rate, share), or when it is the head of a released
    amount: right after it ("the dye cost variance") or taking it as its "of"
    complement ("the variance of dye cost"). A run before an amount still
    qualifies it ("the warranty charge"). Any other run is context. Raises when
    the question cannot be linked.
    """
    r = _checked(release)
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    t = link(_normalized(q), r).split()
    defined = defined_words(question, r)
    scoped = _scoped(t, set(), r)
    connectors = _ARTICLES | _QUANTITY | NEGATION | ((NEUTRAL | EXTRA) - CUES)

    def readable(k: int) -> bool:
        w = t[k]
        return (
            w.startswith("@")
            or _NUMERAL.fullmatch(w) is not None
            or w in PUNCT
            or w in _WEEKDAYS
            or w in defined
            or k in scoped
            or known(w, r)
        )

    def related(k: int, step: int) -> bool:
        """Whether a noun, a value or a number is reached across connector words in the clause."""
        hops = 0
        while 0 <= k < len(t) and t[k] not in PUNCT and hops <= _CONNECT_HOPS:
            if t[k].startswith("@") or _NUMERAL.fullmatch(t[k]):
                return True
            if t[k] not in connectors:
                return False
            k += step
            hops += 1
        return False

    def heads_amount(i: int, j: int) -> bool:
        """The run is the head of a released amount: "dye cost variance", "variance of dye cost"."""
        if i > 0 and t[i - 1] in _MEASURED:
            return True
        k = j
        if k < len(t) and t[k] == "of":
            k += 1
            while k < len(t) and t[k] in _ARTICLES:
                k += 1
            return k < len(t) and t[k] in _MEASURED
        return False

    out: list[tuple[str, bool]] = []
    i = 0
    while i < len(t):
        if readable(i):
            i += 1
            continue
        if t[i] in _QUANTITY:
            # An unread quantity (once, single, several) is its own span and never a missing fact;
            # a fact beside it is still read as one.
            out.append((t[i], False))
            i += 1
            continue
        j = i
        while j < len(t) and not readable(j) and t[j] not in _QUANTITY:
            j += 1
        words = t[i:j]
        calculation = bool(set(words) & _NOT_LABELS) or heads_amount(i, j)
        out.append((" ".join(words), not calculation and (related(i - 1, -1) or related(j, 1))))
        i = j
    return out
