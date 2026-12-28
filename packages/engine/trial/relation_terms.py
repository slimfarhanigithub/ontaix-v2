"""Resolve inflected event names and the requested result independently of predicates."""

from __future__ import annotations

import re
from collections import defaultdict

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_rows import measure
from trial.semantic_terms import _name, _noun, terms


def _nouns(label: str) -> set[str]:
    """Productive nominal endings only. No fallback to approximate spelling."""
    if not label.isalpha() or len(label) < 5 or not label.endswith("ed"):
        return set()
    stem = label[:-2]
    choices = set()
    if stem.endswith(("t", "ss")):
        choices.add(stem + "ion")
    if stem.endswith("ll"):
        choices.add(stem + "ation")
    if stem.endswith("v"):
        choices.add(stem + "al")
    if stem.endswith("iz"):
        choices.add(stem + "ation")
    if stem.endswith("is"):
        choices.add(stem + "ation")
    return {name for base in choices for name in _noun(base)}


def link(question: str, r: Release) -> str:
    text = terms(question, r)
    event = r.detail if isinstance(r, RelatedRelease) else r
    additional = defaultdict(set)
    if isinstance(r, RelatedRelease):
        opened = _name(r.parent_fields[1])
        prefix = opened.removesuffix(" day").removesuffix(" date")
        for ending in ("day", "date"):
            for name in _noun(prefix + " " + ending):
                additional[name].add("@opened")
        additional[opened].add("@opened")
    for n, (label, _) in enumerate(event.states):
        for word in _nouns(_name(label)):
            additional[word].add(f"@s{n}")
    # Once linked, a release value cannot become another field or status.
    for phrase in sorted(additional, key=len, reverse=True):
        pattern = r"(?<!\S)" + re.escape(phrase) + r"(?!\S)"
        if re.search(pattern, text):
            roles = additional[phrase]
            require(len(roles) == 1)
            text = re.sub(pattern, next(iter(roles)), text)
    return text


def requested(question: str, text: str) -> str | None:
    """Give precedence to the requested head rather than the calculation's inputs."""
    if re.search(
        r"\b(?:and|or) (?:who|when|where|why|which|how|what) |"
        r"(?:@entity|@event|@area|@opened|days?|dates?) and (?:@entity|@event|@area|@opened|days?|dates?)\b",
        re.sub(r"(?:within|for|in) each (?:@area|@region) and (?:calendar )?(?:day|date) , ", "", text),
    ):
        return None
    source = text.replace("@opened", "days")
    # Leave names and conjunctions intact for individual predicate parsers.
    source = re.sub(r"(@[ar]\d+)(?: (?:and|or|,) @[ar]\d+)+ ", r"\1 ", source)
    source = re.sub(r"\bcount each (?:@event|@entity|@area|day|date) (?:only |at most )?once\b", "", source)
    if len(re.findall(r"\bcount (?!of )", source)) > 1:
        return None
    active = measure(re.sub(r"^count only ", "count ", source))
    if active in ("cents", "parent") and re.search(r"\bhow many\b", text):
        if not re.search(r"\bhow many (?:net |signed |total )?cents\b", question, re.I):
            return None
    if active:
        return active
    # Carry an explicit antecedent into a bare quantifier, never into another noun.
    subject = re.match(
        r"(?:among|of|for) (?:the |all |those )?(@entity|@area|@event) "
        r"(?:[^?;.]+? )?, how many (?:of (?:these|them) )?(?:had|have|were|recorded|saw|did|also) ",
        text,
    )
    if subject:
        return {"@entity": "entities", "@area": "areas", "@event": "rows"}[subject[1]]
    if re.search(
        r"\b(?:count|how many) (?:the )?@s\d+(?= (?:were|did|had|after|before|in|on|at|with|\?)|$)", text
    ):
        return "rows"
    return None
