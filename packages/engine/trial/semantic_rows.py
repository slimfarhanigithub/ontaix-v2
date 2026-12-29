"""Resolve the result role independently from row predicates and group operations."""

from __future__ import annotations

import re

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.portable_path import _rows
from trial.semantic_terms import atom

_ROLES = {
    "@entity": "entities",
    "@event": "rows",
    "@area": "areas",
    "@units": "units",
    "@cents": "cents",
    "@budget": "parent",
    "day": "days",
    "days": "days",
    "date": "days",
    "dates": "days",
}
_ASK = (
    r"\b(?:how many|how much|what (?:is|was|were|are)|give me|tell me|report the|return the|calculate the) "
)
_COMMAND = r"\b(?:count|sum|total|add up|calculate|compute|give) "
_PREFIX = (
    r"(?:(?:the|in|a|an|total|net|combined|overall|signed|all|sum|of|number|count|"
    r"unique|distinct|qualifying|individual|recorded|calendar|different|selected|eligible|"
    r"first|last|earliest|latest|positive|negative|@flag|@[asr]\d+) )*"
)


def measure(text: str) -> str | None:
    """Bind the head of the requested quantity. A bare unit later on is insufficient."""
    anchors = list(re.finditer(_ASK, text)) or list(re.finditer(_COMMAND, text))
    if not anchors:
        return None
    outputs = set()
    for anchor in anchors:
        tail = text[anchor.end() :]
        # An ancillary 'report the sum of those ...' may refer back to the original question.
        if outputs and tail.startswith(("sum of those ", "number of those ")):
            continue
        match = re.match(_PREFIX + r"(\S+)(?: |$)", tail)
        if not match or match[1] not in _ROLES:
            return None
        role = _ROLES[match[1]]
        if role in {"rows", "entities", "areas"} and anchor[0].startswith(("sum ", "how much ")):
            return None
        if role in {"units", "cents", "parent"} and (
            anchor[0].startswith("count ")
            or re.search(r"\b(?:number|count) of |\b(?:distinct|unique) ", match[0])
        ):
            return None
        outputs.add(role)
    return outputs.pop() if len(outputs) == 1 else None


# Content outside this vocabulary has to be understood by a different planner.
_LINKS = set(
    """
the of from at by on in with across for among during a an this these that all both each every
either and had has have was were is are be on whose their which where there what how many
much net sum add up combined signed total overall count number distinct unique give report
return calculate compute me tell per each any qualifying matching those release record
recorded logged came treated covered took carried carrying diagnosed taken included included
only runs day days date dates calendar named as made
. , ? ;
""".split()
)
_OPERATORS = {
    "at least": "ge",
    "no less than": "ge",
    "at most": "le",
    "no more than": "le",
    "above": "gt",
    "over": "gt",
    "more than": "gt",
    "greater than": "gt",
    "below": "lt",
    "under": "lt",
    "less than": "lt",
    "fewer than": "lt",
    "exactly": "eq",
    "equal to": "eq",
}
_THRESHOLD = r"(" + "|".join(_OPERATORS) + r") ([+-]?\d+) (@units|@cents)\b"
_SIGN = r"\b(positive|negative|zero|0|nonnegative|nonpositive|nonzero) (@units|@cents)\b"
_SIGNS = {
    "positive": "gt",
    "negative": "lt",
    "zero": "eq",
    "0": "eq",
    "nonnegative": "ge",
    "nonpositive": "le",
    "nonzero": "ne",
}


def _flags(text: str, definition: str) -> str:
    if definition == "marker":
        text = re.sub(r"(?:the )?(?:entire )?@note (?:was |is |equal to )?exactly hold\b", "@flag", text)
        text = re.sub(r"exactly hold as (?:its |the )?(?:entire )?@note\b", "@flag", text)
    if definition == "blank":
        text = re.sub(r"\b(?:no documented @note|without a documented @note)\b", "@flag", text)
        text = re.sub(r"@note (?:is |was )?(?:null or blank|blank or null)\b", "@flag", text)
    if definition == "absent":
        text = re.sub(r"@note (?:is |was )?null\b", "@flag", text)
    return text


def _tail(text: str, r: Release) -> str:
    """Remove only explicit empty-result conventions and sign-preservation instructions."""
    e = r.detail if isinstance(r, RelatedRelease) else r
    noun = e.fields[5].removesuffix("_cents").split("_")[-1]
    text = re.sub(
        r"\b(?:and )?(?:return|use|report|give|show) 0 (?:if|when) "
        r"(?:none qualify|there (?:were|are) none|no (?:@event|@entity) qualify|none match|none do)"
        r"(?= [.?]|$)",
        "",
        text,
    )
    return re.sub(
        r"\b(?:include|including) (?:both )?(?:positive and )?negative (?:@cents|"
        + re.escape(noun)
        + r"s?)\b",
        "",
        text,
    )


def _per_row(text: str, report: str, release: Release) -> str:
    """Guard against treating a condition on an aggregate as a filter on individual events."""
    e = release.detail if isinstance(release, RelatedRelease) else release
    label = e.fields[4].split("_")
    if len(label) > 1:
        qualifier = re.escape(" ".join(label[:-1]))
        text = re.sub(r"@units of " + qualifier + r"\b", "@units", text)
    # 'at least 40 minutes per operation' modifies the threshold, but an
    # unqualified 'minutes per operation' describes a rate or a grouped result.
    text = re.sub("(" + _THRESHOLD + r") per @event\b", r"\1", text)
    if re.search(
        r"\bonly\b|\bper\b|(?:every|each|all) (?:of (?:the )?)?(?:calendar )?(?:days?|dates?|@area|@entity)\b"
        r"| (?:and|then) (?:count|sum|calculate|compute|give) "
        r"|(?:days|dates|@area) (?:with|having|that|where)\b| [?.;] (?:count|sum|calculate|compute|give) ",
        text,
    ):
        raise ValueError
    if report in {"entities", "areas", "days"} and re.search(
        r"\b(?:all|every|each|no|without) (?:an? )?(?:@flag |@s\d+ )*@event\b", text
    ):
        raise ValueError
    if re.search(r"\bfor (?:each|every) (?:\S+ )?@event\b", text):
        raise ValueError
    if report in {"entities", "areas", "days"} and (
        text.count("@event") > 1
        or re.search(r"\b(?:all|every|each) (?:of )?(?:the |their )?(?:@flag |@s\d+ )*@event\b", text)
    ):
        raise ValueError
    if len(re.findall(_ASK, text)) > 1 or re.search(
        r"(?:@entity|@area|@event|days?|dates?) and (?:distinct |unique )?"
        r"(?:@area|@entity|@event|days?|dates?)\b",
        text,
    ):
        raise ValueError
    if report in {"entities", "areas", "days"} and re.search(
        r"(?:in total|combined|across (?:all|the) @event|total @|per @entity|in all|net @)", text
    ):
        raise ValueError
    if report in {"units", "rows", "cents", "parent"} and re.search(
        r"@entity (?:that |who )?(?:with|had|having|where|whose|that)\b", text
    ):
        raise ValueError
    return text


def _build(text: str, r: Release, report: str) -> dict:
    e = r.detail if isinstance(r, RelatedRelease) else r
    spec: dict = {"report": report}
    text = _per_row(_flags(_tail(text, r), e.definition), report, r)
    text = re.sub(r"\b(?:without|no|not having) (?:a |an )?@flag\b", "!flag", text)
    text = re.sub(r"\b(?:at least 1|1 or more) (?=(?:@s\d+ )?@event\b)", "", text)
    if "@flag" in text or "!flag" in text:
        if text.count("@flag") + text.count("!flag") != 1:
            raise ValueError
        spec["flag"] = "@flag" in text
        text = text.replace("@flag", "").replace("!flag", "")

    for pattern in (_THRESHOLD, _SIGN):
        for m in re.finditer(pattern, text):
            field = m.groups()[-1][1:]
            if field in spec:
                raise ValueError
            spec[field] = [_OPERATORS[m[1]], int(m[2])] if len(m.groups()) == 3 else [_SIGNS[m[1]], 0]
        text = re.sub(pattern, "", text)

    for code, field in (("s", "status"), ("a", "area"), ("r", "region")):
        token = rf"@{code}\d+\b"
        values = re.findall(token, text)
        if not values:
            continue
        # A disjunction is safe only within a single contiguous column value list.
        joiner = r" (?:or|and|,|, or|, and) "
        block = token + "(?:" + joiner + token + ")*"
        match = re.search(block, text)
        if not match or re.findall(token, match[0]) != values or len(set(values)) != len(values):
            raise ValueError
        if code in {"s", "a"} and " and " in match[0] and report in {"entities", "days", "areas"}:
            raise ValueError
        spec[field] = [atom(value, r)[2][1] for value in values]
        text = text[: match.start()] + " " + text[match.end() :]

    # Requiring both locations, existential subqueries and descriptions of unrelated
    # business facts cannot be represented as a simple per-row restriction.
    if "both" in text or any(word not in _LINKS and word not in _ROLES for word in text.split()):
        raise ValueError
    for role, field in (("units", "@units"), ("cents", "@cents"), ("parent", "@budget")):
        if field in text and role != report:
            raise ValueError
    if (
        report == "entities"
        and isinstance(r, RelatedRelease)
        and spec.keys() <= {"report", "region"}
        and "@event" not in text
    ):
        parent = _rows(dict(spec, report="parent"), True)
        parent["result"] = ["distinct", "entity"]
        return parent
    return _rows(spec, isinstance(r, RelatedRelease))


def build(text: str, release: Release, report: str) -> dict | None:
    try:
        return _build(text, release, report)
    except (ValueError, TypeError, KeyError):
        return None
