"""Bind only affirmative list choices and simple quantitative event restrictions."""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import COMPARISONS, require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.field_predicates import predicate
from trial.semantic_rows import _OPERATORS
from trial.semantic_terms import atom

_METRIC = r"@(units|cents|budget)"
_ORDER = "|".join(_OPERATORS)
_COMPARISON = rf"({_ORDER}) ([+-]?\d+)"
_SIGN = {"positive": "gt", "negative": "lt", "0": "eq", "nonnegative": "ge", "nonpositive": "le"}


def values(text: str, kind: str, r: Release) -> list[str]:
    return list(dict.fromkeys(atom(t, r)[2][1] for t in text.split() if re.fullmatch(rf"@{kind}\d+", t)))


def clause(field: str, items: list[str]) -> str:
    require(0 < len(items) <= 8)
    quoted = ["'" + v.replace("'", "''") + "'" for v in items]
    return field + " = " + quoted[0] if len(quoted) == 1 else field + " IN (" + ", ".join(quoted) + ")"


def _quantities(text: str) -> dict[str, tuple[str, int]]:
    tests = {}

    def add(key, op, n):
        require(tests.setdefault(key, (op, n)) == (op, n))

    text = re.sub(
        r"\b(?:keep|include|including|retain) (?:all )?negative (?:@cents|costs|charges)\b", "", text
    )
    text = re.sub(r"\bexcluding (?:@event )?with 0 or negative (@\w+)", r"positive \1", text)
    text = re.sub(r"\bexcluding (?:@event )?with 0 or positive (@\w+)", r"negative \1", text)
    for op, n, key in re.findall(rf"\b{_COMPARISON} {_METRIC}\b", text):
        add(key, _OPERATORS[op], int(n))
    for key, op, n in re.findall(rf"{_METRIC} (?:(?:of |for |is |was |were |each )*){_COMPARISON}\b", text):
        add(key, _OPERATORS[op], int(n))
    for n, key, end in re.findall(rf"([+-]?\d+) {_METRIC} (minimum|maximum|or more|or fewer)\b", text):
        add(key, "ge" if end in ("minimum", "or more") else "le", int(n))
    for sign, key in re.findall(rf"\b({'|'.join(_SIGN)}) {_METRIC}\b", text):
        add(key, _SIGN[sign], 0)
    for key, sign in re.findall(rf"{_METRIC} (?:was |is |were )({'|'.join(_SIGN)})\b", text):
        add(key, _SIGN[sign], 0)
    return tests


def signed(text: str) -> str:
    return re.sub(r"\bexcluding (?:@event )?with 0 or negative (@(?:units|cents))\b", r"positive \1", text)


def _scope(text: str) -> None:
    """Keep row lists, exclusions, dates and explicit thresholds local to their fields."""
    require(
        not re.search(r"\b(?:per|for each|by each|for every|within each) (?:@entity|@area|day|date)\b", text)
    )
    require(not re.search(r"\b\d+ (?:@s\d+\s+)?(?:@entity|@event|@area)\b", text))
    # A threshold may qualify each row. A per-row report itself is not a scalar.
    residual = re.sub(r"\b\d+ @(?:units|cents) per @event\b", "", text)
    require(not re.search(r"\b(?:per|for each|by each|within each)\b", residual))
    for kind in "sar":
        pattern = rf"@{kind}\d+"
        spans = list(re.finditer(pattern, text))
        for a, b in zip(spans, spans[1:], strict=False):
            require(bool(re.fullmatch(r" (?:, )?(?:and|or|,) (?:at |in )?", text[a.end() : b.start()])))
        text = re.sub(rf"{pattern}(?: (?:, )?(?:and|or|,) (?:at |in )?{pattern})+", f"@{kind}0", text)
    require(
        not re.search(
            r"@entity (?:(?:from|within|in) (?:either )?@r\d+ )?(?:that |which )?"
            r"(?:had|with|having|without|where|whose|logged|recorded|saw|received) "
            r"(?:an? |any |at least 1 )?(?:@s\d+|@event)",
            text,
        )
    )
    require(not re.search(r"\b(?:were|are|was|is) @s\d+ (?:in|at) @a\d+ (?:and|or) @s", text))
    text = re.sub(
        r"\b(?:on or after|on or before|after|before|on) (?:the |their |its |@entity )*@opened\b", "", text
    )
    require(
        not re.search(
            r"\b(?:before|after|or|every|never|neither|except|until|days?|dates?|"
            r"first|last|next|earlier|later|preceding|than any|total of at least)\b",
            text,
        )
    )
    text = re.sub(r"\b(?:no more than|no less than) ", "", text)
    text = re.sub(r"\b(?:keep|include) (?:@event |rows )?(?:with no|without) (?:a )?@note\b", "", text)
    text = re.sub(
        r"\b(?:keep|include) negative (?:@cents|costs|charges) and (?:rows|@event) without (?:a )?@note\b",
        "",
        text,
    )
    text = re.sub(
        r"\b(?:no|not|without|exclude|excluding|skip) (?:an? |any )?(?:@event )?"
        r"(?:only if |with |whose )?(?:its |the )?(?:entire )?(?:@note )?(?:is |was |equal to )?"
        r"(?:full )?(?:line )?(?:reading )?(?:exactly )?(?:hold|@flag)\b",
        "",
        text,
    )
    require(not re.search(r"\b(?:exclude|excluding|skip|no|without|not|neither|nor)\b", text))


def expected(text: str, r: Release) -> str:
    """Independent check of literals, scope, polarity and filter completeness."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    text = signed(text)
    _scope(text)
    filters = []
    require(
        not re.search(r"\b(?:no|not|never|except|excluding|without|neither) (?:any |an? )?@[sar]\d+\b", text)
    )
    for field, abbr in (("status", "s"), ("area", "a"), ("region", "r")):
        labels = values(text, abbr, r)
        if labels:
            filters.append(clause(field, labels))
    tests = _quantities(text)
    require({int(n) for n in re.findall(r"(?<!\S)[+-]?\d+(?!\S)", text)} <= {n for _, n in tests.values()})
    for key, (op, n) in tests.items():
        filters.append(f"{key} {COMPARISONS[op]} {n}")
    if "@opened" in text:
        when = re.findall(
            r"\b(on or after|on or before|after|before|on) (?:the |their |its |@entity )*@opened\b", text
        )
        require(len(when) == 1)
        sign = {"on": "=", "before": "<", "after": ">", "on or after": ">=", "on or before": "<="}[when[0]]
        filters.append("day " + sign + " opened")
    if "hold" in text.split() or "@flag" in text:
        if "hold" in text.split():
            require(event.definition in {"line", "marker"})
            if event.definition == "line":
                require("line" in text.split())
            else:
                require("exactly hold" in text or "hold in full" in text or "entire @note" in text)
        text = re.sub(r"\bno (?:more|less) than\b", "", text)
        negative = re.search(
            r"\b(?:no|without|not|exclude|excluding|skip) (?:(?!and |or )[^?.; ]+ )*(?:@flag|hold)\b", text
        )
        filters.append("NOT flag" if negative else "flag")
    elif "@note" in text:
        require("null @note" in text or "@note is null" in text)
        filters.append("note IS NULL")
    return " AND ".join(filters)


def _atoms(value):
    if type(value) is str:
        return (value,)
    if value[:1] in (["and"], ["or"]):
        return (value[0], *sorted((_atoms(n) for n in value[1:]), key=str))
    if value[:2] == ["eq", "flag"] and type(value[2]) is bool:
        return ("flag",) if value[2] else ("not", ("flag",))
    return tuple(_atoms(n) if isinstance(n, (list, str)) else n for n in value)


def validate(text: str, plan: dict, r: Release) -> None:
    actual = plan["steps"]
    reference = predicate(expected(text, r), r)
    require(_atoms(actual) == _atoms(reference))
