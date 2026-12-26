"""Bind flat additive requests locally. Every threshold and negation has one owner."""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.field_predicates import _combine
from trial.portable_path import RESULTS
from trial.relation_groups import _status_names
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import requested
from trial.role_binding import validate_filters
from trial.role_rows import _scope
from trial.semantic_rows import _LINKS, _OPERATORS
from trial.semantic_terms import atom

_FIELD = r"@(units|cents|budget)\b"
_OP = "(" + "|".join(sorted(_OPERATORS, key=len, reverse=True)) + ")"
_INT = r"([+-]?\d+)\b"
_SIGNS = {"negative": "lt", "positive": "gt", "nonnegative": "ge", "nonpositive": "le", "nonzero": "ne"}
_SIGN = "(" + "|".join(_SIGNS) + ")"
_WHEN = {"on": "eq", "on or before": "le", "on or after": "ge", "before": "lt", "after": "gt"}
_LINK = (
    _LINKS - set("all each both every per day days date dates calendar any distinct unique".split())
) | set(
    "did we log dated place include individually apply keep individual @event @entity @area @region".split()
)


def _note(text: str, definition: str):
    """Match the verified marker at the release's exact granularity."""
    test = "flag"
    if definition == "line":
        text = re.sub(
            r"(?:a )?(?:full |entire )?line reading exactly hold\b|hold on a line by itself\b", "@flag", text
        )
    elif definition == "marker":
        text, matched = re.subn(
            r"(?:its |the )?(?:entire )?@note (?:was |is |equal to )?(?:exactly hold|hold in full)\b",
            "@flag",
            text,
        )
        if matched:
            test = ["exact", "note", "HOLD"]
    if "@flag" not in text:
        return text, None
    require(text.count("@flag") == 1)
    negative = (
        r"\b(?:no|without|exclude|excluding|skip) (?:only )?(?:(?:a |any )?@event )?"
        r"(?:only if |with |whose )?(?:an? )?@flag\b(?=$| [.?;]| , (?:but )?(?:keep|include|retain) )"
    )
    reduced, n = re.subn(negative, "", text)
    if n:
        if definition == "marker":
            # A longer note cannot equal the exact whole-note marker.
            reduced = re.sub(
                r"\b((?:include|keep|retain) (?:missing |null )@note) and @note "
                r"containing hold as part of a longer (?:entry|@note)\b",
                r"\1",
                reduced,
            )
        if definition in {"marker", "line"}:
            reduced = re.sub(
                r"\b(?:but )?(?:include|keep|retain) (?:@event |rows )?"
                r"(?:(?:with )?(?:no |missing )|without (?:a )?)@note\b",
                "",
                reduced,
            )
        return reduced, ["not", test]
    return text.replace("@flag", ""), test


def _thresholds(text: str, tests: dict):
    """Consume the longest comparison once, including a repeated unit suffix."""

    def put(field, op, n):
        require(field not in tests)
        tests[field] = [op, field, int(n)]
        return " "

    text = re.sub(
        r"\bexcluding (?:@event )?with 0 or (negative|positive) " + _FIELD + r"(?=$| [.?;])",
        lambda m: put(m[2], "gt" if m[1] == "negative" else "lt", 0),
        text,
    )
    # A predicate before the quantity and one after it have different word orders.
    text = re.sub(
        _FIELD + r" (?:was |is |were |for |of )?" + _OP + " " + _INT + r"(?: @\1\b)?",
        lambda m: put(m[1], _OPERATORS[m[2]], m[3]),
        text,
    )
    text = re.sub(r"\b" + _OP + " " + _INT + " " + _FIELD, lambda m: put(m[3], _OPERATORS[m[1]], m[2]), text)
    text = re.sub(
        r"(?<!\S)" + _INT + " " + _FIELD + r" (minimum|maximum|or more|or fewer)\b",
        lambda m: put(m[2], "ge" if m[3] in ("minimum", "or more") else "le", m[1]),
        text,
    )
    text = re.sub(
        _FIELD + r" (?:is |was |were )?" + _SIGN + r"\b", lambda m: put(m[1], _SIGNS[m[2]], 0), text
    )
    return re.sub(r"\b" + _SIGN + " " + _FIELD, lambda m: put(m[2], _SIGNS[m[1]], 0), text)


def _places(text: str, r: Release, filters: list) -> str:
    for kind in "sar":
        field = rf"@{kind}\d+\b"
        names = re.findall(field, text)
        if not names:
            continue
        require(len(names) == len(set(names)))
        filters.append(_combine("or", [atom(t, r) for t in names]))
        text, count = re.subn(field + rf"(?: (?:, )?(?:and|or|,) (?:at |in )?{field})*", " ", text)
        require(count == 1)
    return text


def _build(q, text, r):
    role = requested(q, text)
    if role not in ("rows", "units", "cents"):
        raise ValueError("Unsupported result")
    related = isinstance(r, RelatedRelease)
    event = r.detail if related else r
    require(
        not re.search(
            r"\b(?:per|every|all but|for each|total of at|both @s|each @\w+ (?:with|had)"
            r"|in @r\d+\b(?! (?:or|and|@region)))",
            text.replace("@entity in ", "@entity within "),
        )
    )
    require(not re.search(r"\b(?:was|were|is|are) @s\d+ and @s\d+\b", text))
    require(not re.search(r"@entity (?:that |which )?(?:had|with|having|whose) (?:an? |any )?@s", text))
    require(not re.search(r"@entity (?:that |which )?(?:were|was|are|is) @s", text))
    # A parent described by its children cannot be reduced to a detail filter.
    require(not re.search(r"\bby (?:the |each )?@(?:entity|region|area|event)\b", text))
    for clause in re.split(r"@entity (?:that |which )?(?:with|had|having|where|whose|for) ", text)[1:]:
        require(
            re.match(
                r"(?:(?:a|an|the|positive|negative|nonnegative|nonpositive|nonzero) )*"
                r"(?:@budget|@region|@r\d+)\b",
                clause,
            )
            is not None
        )
    require(
        not re.search(
            r"\b(?:total|sum of|combined) @(?:units|cents|budget) "
            r"(?:of |was |is )?" + _OP + r" ",
            text,
        )
    )
    if "hold" in text.split():
        require(all(m[0] == "HOLD" for m in re.finditer(r"\bhold\b", q, re.I)))
    require(
        not re.search(
            r"@s\d+ @entity\b|@a\d+ @region\b|@entity (?:that |which )?(?:only|each|without)\b", text
        )
    )
    require(not re.search(r"@s\d+ and @s\d+\b(?! @event\b)", text))
    # A directly named area can introduce a row predicate on a measure.
    areas = re.sub(r"(@a\d+) @area where (?=(?:the )?@(?:units|cents)\b)", r"\1 where ", text)
    require(not re.search(r"@(?:area|region) (?:with|where|that|which|having|whose|without)\b", areas))
    require(not re.search(r"@entity (?:" + _OP + r"|[+-]?\d+)\b", text))
    subject = re.sub(
        r"@entity (?:from|in|within|of) @r\d+(?: (?:or|and) @r\d+)*(?: @region)?", "@entity", text
    )
    for segment in re.split(r"@entity (?:with|having|that|which|had|where|whose)\b", subject)[1:]:
        scope = re.split(r"[.?;,]", segment)[0]
        require(not re.search(r"@(?:event|s\d+|a\d+|units|cents|flag|note)\b", scope))
    require(not re.search(r"\b(?:that|which|who) (?:keep|include|retain)\b", text))
    noun = re.escape(event.fields[5].removesuffix("_cents").split("_")[-1])
    # Explicitly retaining credits does not impose a negative-cost filter.
    retained = r"(?:credits|negative (?:@cents|" + noun + r"s?))"
    if re.search(r"\b(?:keep|include|retain) " + retained + r"\b", text):
        require(
            role == "cents"
            and len(re.findall(r"\b(?:positive|negative|nonzero|nonpositive|nonnegative|credits)\b", text))
            == 1
        )
        text = re.sub(
            r"\b(keep|include|retain) "
            + retained
            + r" and (?=(?:rows|@event) (?:with (?:no|missing)|without (?:a )?) ?@note\b)",
            r"\1 ",
            text,
        )
        text = re.sub(r"\b(?:keep|include|retain) " + retained + r"(?=$| [.?;])", "", text)
    text, flag = _note(text, event.definition)
    text = " ".join(text.split())
    tests = {}
    text = _thresholds(text, tests)
    when = r"\b(on or after|on or before|after|before|on) (?:the |their |its |@entity )*@opened\b"
    dates = re.findall(when, text)
    require(len(dates) <= 1)
    if dates:
        require(related)
        text = re.sub(when, "", text)
        tests["day"] = [_WHEN[dates[0]], "day", "opened"]
    text = " ".join(text.split())
    _scope(text)
    filters = []
    text = _places(text, r, filters)
    # Exactly one measure remains outside predicates for a sum, none for a count.
    mentions = re.findall(_FIELD, text)
    require(mentions == ([] if role == "rows" else [role]))
    text = re.sub(_FIELD, "", text)
    text = re.sub(r"\b(?:that each|to each @event individually|all @event|all @entity)\b", "", text)
    require(not {"by", "individually"} & set(text.split()))
    require(set(text.split()) <= _LINK | _status_names(r))
    steps = []
    if "budget" in tests:
        require(related)
        steps.append(["filter", tests.pop("budget")])
    filters.extend(tests.values())
    if flag is not None:
        filters.append(flag)
    if filters:
        steps.append(["filter", _combine("and", filters)])
    plan: dict = dict(steps=steps, result=RESULTS[role].copy())
    if related:
        plan["grain"] = "detail"
    validate_filters(plan, r)
    require(_consistent(q, plan, r))
    return plan


def propose(question: str, text: str, r: Release) -> dict | None:
    try:
        return _build(question, text, _checked(r))
    except _ERRORS:
        return None
