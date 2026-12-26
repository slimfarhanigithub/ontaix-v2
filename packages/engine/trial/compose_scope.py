"""Narrow what the compose path accepts. These checks can only refuse, never authorize.

A named place next to a released location noun must be one of the permitted
values. The noun comes from the released field name, also without a trailing
naming suffix such as "_name", and from its last word. A missing fact quoted
only from a purpose or context clause does not restrict the calculation.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.semantic_terms import _noun, terms

_SUFFIXES = (" name", " code", " id", " label", " key")
_PREFIX = r"(?i:\b(?:at|to|in|on|for|of|from|within|across|inside|outside|near|by)\s+(?:(?:the|a|an)\s+)?)"
_PROPER = r"([A-Z][\w-]*(?:\s+[A-Z][\w-]*){0,3})"
_QUOTED = r"""(?:"([^"\n]{1,128})"|'([^'\n]{1,128})'|‘([^’\n]{1,128})’|“([^”\n]{1,128})”)"""
_NAMED = r"(?i:\s+(?:(?:named|called)\s+)?)"
_CALLED = r"(?i:\s+(?:named|called)\s+)"
# A candidate name word in any case. Prepositions, auxiliaries and clause words
# end a candidate, so a match never runs across "in total by" or "ridge had".
_STOP = (
    "at|to|in|on|for|of|from|within|across|inside|outside|near|by|with|per|than|total|"
    "were|was|is|are|be|been|had|has|have|did|do|does|that|which|who|where|when|named|called|"
    "how|what|why|whose"
)
_WORD = r"(?!(?i:(?:" + _STOP + r"))\b)[^\W\d_][\w'’-]*"
# Up to four words, so a coordinated grouping ("each batch and woad dye house") reaches the name.
_BEFORE = r"(" + _WORD + r"(?:[ \t]+" + _WORD + r"){0,3}?)"
_AFTER = r"(" + _WORD + r"(?:[ \t]+" + _WORD + r"){0,2})"
# Quantifiers, determiners and number words. A run of only these is generic use.
_GENERIC = frozenset(
    "a an the each every any all both either neither single same one another other others different "
    "distinct unique separate several multiple many few more most least no only own their its our my "
    "your this that these those which what whichever given particular specific individual permitted "
    "approved released listed two three four five six seven eight nine ten".split()
)
_CALENDAR = frozenset(
    "monday tuesday wednesday thursday friday saturday sunday january february march april may june "
    "july august september october november december".split()
)
_CONTEXT = (
    r"(?:for|in|as part of|as|during|ahead of|regarding|about|within)\s+"
    r"(?:our|my|your|their|this|these)\b[^,;?.]*"
)
_LEAD = re.compile(r"^\s*(" + _CONTEXT + r"),", re.I)
_TAIL = re.compile(r",\s*(" + _CONTEXT + r")\s*[?.]?\s*$", re.I)


def _key(value: str) -> str:
    return " ".join(value.casefold().replace("_", " ").split())


def place_nouns(field: str) -> set[str]:
    name = _key(field)
    stripped = {name.removesuffix(s) for s in _SUFFIXES if name.endswith(s) and name != s.strip()}
    forms = {name} | stripped | {f.split()[-1] for f in stripped or {name}}
    return {n for form in forms if form for n in _noun(form)}


def _locations(r: Release) -> list[tuple[str, tuple[str, ...]]]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    fields = [(e.fields[7], e.permitted_areas)]
    if isinstance(r, RelatedRelease):
        fields.append((r.parent_fields[3], r.permitted_zones))
    return fields


def _known(name: str, values: set[str]) -> bool:
    """After the noun, a greedy capture may run into the following words.

    Only a leading run of words can be the place. A name written before the
    noun is complete, so "North Ridge" is never read as "Ridge".
    """
    words = _key(name).split()
    while words and words[0] in _GENERIC:
        words = words[1:]
    return any(" ".join(words[:n]) in values for n in range(1, len(words) + 1))


def _released_noun(text: str, r: Release) -> bool:
    """A conjunct such as "each batch" that links wholly to released nouns is a grouping."""
    try:
        linked = terms(text, r).split()
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        return False
    return bool(linked) and all(t.startswith("@") for t in linked)


def _unknown(name: str, allowed: set[str], other: set[str], r: Release) -> str | None:
    """Check each coordinated part before a noun. Return the first unreleased one."""
    for part in re.split(r"(?i)\s*(?:,|\band\b|\bor\b|\bnor\b)\s*", name):
        words = part.split()
        while words and words[0].casefold() in _GENERIC:
            words = words[1:]
        key = _key(" ".join(words))
        if not key or key in allowed or key in other or _released_noun(" ".join(words), r):
            continue
        return " ".join(words)
    return None


def foreign_place(question: str, release: Release) -> str | None:
    """Return a named place outside the permitted values, or None. Case is not evidence."""
    r = _checked(release)
    e = r.detail if isinstance(r, RelatedRelease) else r
    other = {_key(name) for name, _ in e.states} | _CALENDAR
    quotes = [m.span() for m in re.finditer(r"""(?<!\w)(?:"[^"]*"|'[^']*'|‘[^’]*’|“[^”]*”)""", question)]

    def inside(m: re.Match[str]) -> bool:
        return any(a < m.start() < b for a, b in quotes)

    for field, permitted in _locations(r):
        nouns = place_nouns(field)
        longest = sorted(nouns, key=len, reverse=True)
        noun = r"(?i:" + "|".join(re.escape(n).replace(r"\ ", r"[\s_]+") for n in longest) + r")\b"
        allowed = {_key(v) for v in permitted}
        # Words directly before the noun, in any case: "at woad dye house".
        for m in re.finditer(_PREFIX + _BEFORE + r"\s+(" + noun + r")", question):
            if inside(m):
                continue
            name, found = m[1], _key(m[2])
            words = _key(name).split()
            # A word that belongs to the noun itself ("dye" in "dye house") is not a name.
            if any(" ".join(words[k:] + [found]) in nouns for k in range(len(words))):
                continue
            bad = _unknown(name, allowed, other, r)
            if bad is not None:
                return bad
        # A name after the noun: capitalized, or introduced by "named" or "called" in any case.
        for pattern in (_PREFIX + noun + _NAMED + _PROPER + r"\b", noun + _CALLED + _AFTER):
            for m in re.finditer(pattern, question):
                if inside(m):
                    continue
                name = m[1]
                key = _key(name)
                if key in allowed or key in other or _known(name, allowed) or _known(name, other):
                    continue
                return name
        for pattern in (_PREFIX + _QUOTED + r"\s+" + noun, _PREFIX + noun + _NAMED + _QUOTED):
            for m in re.finditer(pattern, question):
                name = next(g for g in m.groups() if g is not None)
                if _key(name) not in allowed:
                    return name
    return None


def framing(question: str, name: str) -> bool:
    """True when every occurrence of the name lies in a leading or trailing context clause."""
    spans = [m.span(1) for pattern in (_LEAD, _TAIL) for m in pattern.finditer(question)]
    hits = [m.span() for m in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", question, re.I)]
    return bool(spans and hits) and all(any(a <= s and t <= b for a, b in spans) for s, t in hits)
