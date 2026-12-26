"""Link English spans to a checked release for an offline planning experiment.

The tokens have no meaning outside this release. Ambiguous phrases fail closed
and unknown words survive intact for the caller's coverage check. No fixture
labels, answer keys or physical table names are part of the linker.
"""

from __future__ import annotations

import re
from collections import defaultdict

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked

_NUMBERS = {
    word: str(i)
    for i, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven "
        "twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}


def _noun(label: str) -> set[str]:
    if label.endswith("ies"):
        return {label, label[:-3] + "y"}
    if label.endswith(("ches", "shes", "xes", "sses")):
        return {label, label[:-2]}
    if label.endswith(("ch", "sh", "x", "ss")):
        return {label, label + "es"}
    if label.endswith("s"):
        return {label, label[:-1]}
    if label.endswith("y") and len(label) > 1 and label[-2] not in "aeiou":
        return {label, label[:-1] + "ies"}
    return {label, label + "s"}


def _verb(label: str) -> set[str]:
    variants = _noun(label)
    if label.endswith("ed") and len(label) > 4:
        root = label[:-2]
        variants = {label, root + "ing", *_noun(root), *_noun(root + "e")}
    return variants


def _name(value: str) -> str:
    return re.sub(r"[_\s-]+", " ", value.casefold()).strip()


def _lexicon(release: Release) -> dict[str, set[str]]:
    index = defaultdict(set)

    def put(role: str, *labels: str):
        for label in labels:
            if label:
                index[_name(label)].add(role)

    def noun(role: str, *labels: str):
        for label in labels:
            put(role, *_noun(_name(label)))

    def currency(role: str, field: str):
        label = _name(field).removesuffix(" cents")
        for value in {label, label.replace("ised", "ized"), label.replace("ized", "ised")}:
            for base in _noun(value):
                put(role, base, base + " cents", base + " in cents")
            noun(role, value + " amount")
            put(role, value + " amount in cents")

    paired = isinstance(release, RelatedRelease)
    e = release.detail if paired else release
    for role, field, label in (("@event", e.fields[0], e.item), ("@entity", e.fields[1], e.entity)):
        noun(role, label, _name(label).split()[-1], field.removesuffix("_id"))
    put("day", e.fields[2])
    quantity = _name(e.fields[4])
    noun("@units", quantity, quantity.removesuffix(" count"))
    if quantity.split()[-1] not in {"count", "amount", "number", "total"}:
        noun("@units", quantity.split()[-1])
    currency("@cents", e.fields[5])
    put("@cents", "cent", "cents")
    noun("@note", e.fields[6], _name(e.fields[6]).split()[-1])
    place = _name(e.fields[7]).removesuffix(" name")
    noun("@area", place, place.split()[-1], e.fields[7])
    noun("@flag", e.fields[8])
    if not _name(e.flag).endswith(" " + _name(e.item).split()[-1]):
        noun("@flag", e.flag)
    for i, (name, _) in enumerate(e.states):
        put(f"@s{i}", *_verb(_name(name)))
    for i, value in enumerate(e.permitted_areas):
        put(f"@a{i}", value)
    if paired:
        _, _, budget, area = release.parent_fields
        currency("@budget", budget)
        noun("@region", area, _name(area).split()[-1])
        for i, value in enumerate(release.permitted_zones):
            put(f"@r{i}", value)
    return dict(index)


def terms(question: str, release: Release) -> str:
    """Longest non-overlapping link wins. Refuse collisions and token injection."""
    require(type(question) is str and 0 < len(question) <= 1500)
    index = _lexicon(_checked(release))
    # The verified marker describes a case-sensitive literal, unlike an English field name.
    for literal in re.finditer(r"(?i)\bexactly\s+(hold)\b", question):
        require(literal[1] == "HOLD")
    text = re.sub(r"\b['’]s\b", "", question.casefold())
    text = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text)
    text = re.sub(r"(?<=\w)_(?=\w)", " ", text)
    require(not re.search(r"\d[.,]\d(?!\d\d(?:\D|$))|[.]\d|\d[+-]|[a-z][+-]\d", text))
    words = re.findall(r"[a-z]+|[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)|[^\s]", text)
    require(not any(re.fullmatch(r"[a-z]+|[+-]?\d+(?:,\d{3})*|[?.,;]", word) is None for word in words))
    require(not re.search(r"\d\s*,\d", re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)))
    bound = []
    i = 0
    width = max(len(key.split()) for key in index)
    while i < len(words):
        for j in range(min(len(words), i + width), i, -1):
            values = index.get(" ".join(words[i:j]))
            if values:
                require(len(values) == 1)
                bound.append(next(iter(values)))
                i = j
                break
        else:
            word = words[i]
            bound.append(_NUMBERS.get(word, word if word == "," else word.replace(",", "")))
            i += 1
    return " ".join(bound)


def atom(token: str, release: Release) -> list:
    """Decode a lexical value only within the authorized vocabulary."""
    r = _checked(release)
    e = r.detail if isinstance(r, RelatedRelease) else r
    match = re.fullmatch(r"@([sar])(0|[1-9]\d{0,4})", token)
    if match is None:
        raise ValueError("Invalid reference")
    kind, n = match[1], int(match[2])
    if kind == "s" and n < len(e.states):
        return ["eq", "status", ["state", e.states[n][1]]]
    if kind == "a" and n < len(e.permitted_areas):
        return ["eq", "area", ["place", e.permitted_areas[n]]]
    if kind == "r" and isinstance(r, RelatedRelease) and n < len(r.permitted_zones):
        return ["eq", "region", ["zone", r.permitted_zones[n]]]
    raise ValueError("Value unavailable")
