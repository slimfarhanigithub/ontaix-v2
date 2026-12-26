"""Bind two-sided row conditions, with explicit field ownership on both bounds.

English number ranges inherit their units only from the same interval.
Compile rates by cross multiplication after requiring a positive denominator.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.field_predicates import _combine
from trial.portable_path import RESULTS
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link, requested
from trial.role_binding import validate_filters
from trial.role_path import _normalized
from trial.semantic_rows import _OPERATORS
from trial.semantic_terms import atom

_FIELD = r"@(?:units|cents)(?: per @units)?"
_LIMITS = {
    **{op: value for op, value in _OPERATORS.items() if value != "eq"},
    "no fewer than": "ge",
    "at or above": "ge",
    "at or below": "le",
    "greater than or equal to": "ge",
    "less than or equal to": "le",
    "strictly below": "lt",
    "strictly above": "gt",
}
_OP = "|".join(sorted(_LIMITS, key=len, reverse=True))
_BETWEEN = re.compile(
    rf"\bbetween ([+-]?[0-9]+(?: {_FIELD})?) and ([+-]?[0-9]+(?: {_FIELD})?) (inclusive|exclusive)\b"
)


def _between(m: re.Match[str]) -> str:
    lo, hi = ("at least", "at most") if m[3] == "inclusive" else ("above", "below")
    return f"{lo} {m[1]} and {hi} {m[2]}"


def _edge(key: str) -> str:
    return (
        rf"(?:(?P<head{key}>{_FIELD}) (?:of |was |is |were |are )?)?"
        rf"(?P<op{key}>{_OP}) (?P<amount{key}>[+-]?[0-9]+)"
        rf"(?: (?P<tail{key}>{_FIELD}))?"
    )


_PAIR = re.compile(
    r"(?<!\S)(?:(?P<sign>upward|positive) )?" + _edge("a") + r" (?:, )?(?:and|but) " + _edge("b") + r"(?!\S)"
)

# Consume the report request separately so its unit cannot bind a bare limit.
_COUNT = r"(?:(?:how many|count)(?: the| individual)?|what (?:was|is) the number of)"
_SUM = (
    r"(?:how many|how much|what (?:was|is|were|are)|sum|total|add up|calculate)"
    r"(?: the| total| net| overall| signed| combined| sum of)*"
)


@dataclass(frozen=True)
class _Interval:
    field: str
    rate: bool
    lower: tuple[str, int]
    upper: tuple[str, int]

    def predicates(self) -> list:
        if self.rate:
            return [
                ["gt", "units", 0],
                *[[op, "cents", ["mul", amount, "units"]] for op, amount in (self.lower, self.upper)],
            ]
        return [[op, self.field, amount] for op, amount in (self.lower, self.upper)]


def _interval(match: re.Match[str], exact: bool) -> _Interval:
    terms = [v for k, v in match.groupdict().items() if k.startswith(("head", "tail")) and v]
    fields = {term.split()[0][1:] for term in terms}
    require(len(fields) == 1)
    field = fields.pop()
    rate = any(" per " in term for term in terms)
    if rate:
        require(field == "cents")
        # A repeated measure starts a new unit scope. A trailing precision
        # instruction cannot convert one explicitly named total to a rate.
        if match["headb"] and (match["heada"] or match["taila"]):
            first_rate = any(" per " in (match[k] or "") for k in ("heada", "taila"))
            second_rate = any(" per " in (match[k] or "") for k in ("headb", "tailb"))
            require(first_rate and second_rate)
        # A second operand alone cannot turn a fully specified total-cost
        # comparison into a rate unless the question explicitly identifies it.
        if (not exact or match["heada"]) and not any(" per " in (match[k] or "") for k in ("heada", "taila")):
            require(not (match["heada"] or match["taila"]))
        if " per " in (match["taila"] or "") and " per " not in (match["heada"] or ""):
            require(not (match["headb"] or match["tailb"]) or " per " in (match["headb"] or match["tailb"]))
    bounds = [(_LIMITS[match["op" + k]], int(match["amount" + k])) for k in "ab"]
    (low,), (high,) = ([b for b in bounds if b[0].startswith(side)] for side in "gl")
    if rate:
        require(low[1] < high[1] or (low[1] == high[1] and low[0] == "ge" and high[0] == "le"))
    else:
        require(low[1] + (low[0] == "gt") <= high[1] - (high[0] == "lt"))
    if match["sign"]:
        require(match["sign"] == "positive" or field == "cents")
        require(low[1] > 0 or (low[1] == 0 and low[0] == "gt"))
    return _Interval(field, rate, low, high)


def _instructions(suffix: list[str], text: str, role: str) -> set[str]:
    """Accept only explicit row-count, denominator, or sign conventions."""
    accepted = set()
    for part in suffix:
        clauses = re.split(r" (?:, and |, |and )", part)
        for clause in clauses:
            if re.fullmatch(
                r"(?:use (?:the )?exact rate(?: before rounding)?|do not round(?: the rate)?)", clause
            ):
                key = "exact" if "rate" in clause else "precision"
            elif re.fullmatch(
                r"(?:(?:exclude|skip) (?:@event )?with (?:0 or negative|nonpositive) @units"
                r"|(?:use|include|keep) only (?:@event with )?positive @units)",
                clause,
            ):
                key = "positive"
            elif re.fullmatch(
                r"(?:keep|include|retain) credits(?: as negative amounts| at their signed value)?", clause
            ):
                require(role == "cents")
                key = "credits"
            elif re.fullmatch(r"count (?:each @event|repeat passes|repeat @event) separately", clause):
                require(role == "rows" or "repeat " in clause)
                key = "separate"
            else:
                duplicate = re.fullmatch(
                    r"even if the same @entity (@s\d+) more than once (?:that day|on the same day)", clause
                )
                if duplicate is None or "separate" not in accepted:
                    raise ValueError
                require(role == "rows" and duplicate[1] in text.split())
                key = "duplicate"
            require(key not in accepted)
            accepted.add(key)
    return accepted


def _labels(text: str, r: Release, filters: list) -> str:
    for kind, slot in (("s", "status"), ("a", "site")):
        noun = rf"@{kind}\d+"
        labels = re.findall(noun, text)
        if labels:
            require(len(labels) == len(set(labels)))
            preposition = r"(?:at |in )?" if kind == "a" else ""
            text, count = re.subn(noun + rf"(?: (?:, )?or {preposition}{noun})*", "@" + slot, text)
            require(count == 1)
            filters.append(_combine("or", [atom(t, r) for t in labels]))
    return text


def _request(body: str, role: str) -> str:
    """Retain the complete population and its conditions in either question order."""
    head = _COUNT if role == "rows" else _SUM + " @" + role
    matches = list(re.finditer(r"(?<!\S)" + head + r"(?!\S)", body))
    (ask,) = matches
    before = body[: ask.start()].strip()
    after = body[ask.end() :].strip()
    if not before:
        return after
    require(before.endswith(" ,"))
    prefix = before[:-2]
    if not after and role != "rows":
        return prefix
    # A site given in the introduction constrains every event.
    require(
        bool(
            re.fullmatch(
                r"(?:for|in|at|across) (?:the )?@site(?: @area)?(?: (?:billing |financial )?audit)?", prefix
            )
        )
    )
    return after


def _population(body: str, role: str, filters: list, intervals: list[_Interval]) -> None:
    """All remaining words must belong to this single event, never a parent or aggregate."""
    source = _request(body, role)
    if role != "rows":
        source = re.sub(
            r"^(?:(?:were|was) )?(?:(?:recorded|logged) )?(?:(?:for|on|across|from|among) )?", "", source
        )
        source = re.sub(r"^(@status) ((?:at|in) @site )?on @event ", r"\1 @event \2", source)
    if "@flag" in source:
        require(source.count("@flag") == 1)
        source, n = re.subn(r"^@flag (?=(?:@status )?@event )", "", source)
        require(n == 1)
        filters.append("flag")
    if "@site" in source:
        source, n = re.subn(r" (?:at|in|from|across) (?:the )?@site(?: @area)?(?= |$)", "", source)
        require(n == 1)
    source = re.sub(
        r"^@event (?:that |which )?(?:were|recorded as|diagnosed as) @status ", "@status @event ", source
    )
    source, subjects = re.subn(r"^(?:@status )?@event (?:that |which )?", "", source)
    require(subjects == 1)
    if source.startswith("costing "):
        require(intervals[0].field == "cents")
        source = source.removeprefix("costing ")
    if source.startswith("covering "):
        require(intervals[0].field == "units")
    require(
        bool(
            re.fullmatch(
                r"(?:(?:had|have|with|having|covering|where|whose|each|recorded) )?"
                r"(?:an? )?@range(?: and @range)?",
                source,
            )
        )
    )


def _build(q: str, r: Release) -> dict:
    text = link(q, r)
    body, *rest = re.split(r" [?.;](?: |$)", text)
    if rest and not rest[-1]:
        rest.pop()
    role = requested(q, body)
    if role not in ("rows", "units", "cents"):
        raise ValueError
    directives = _instructions(rest, body, role)
    filters = []
    body = _labels(body, r, filters)
    intervals: list[_Interval] = []

    def consume(match: re.Match[str]) -> str:
        interval = _interval(match, "exact" in directives)
        require(all(other.field != interval.field for other in intervals))
        intervals.append(interval)
        return "@range"

    body = _PAIR.sub(consume, _BETWEEN.sub(_between, body))
    require(1 <= len(intervals) <= 2)
    rate = any(i.rate for i in intervals)
    require(rate == ("positive" in directives))
    require(not {"exact", "precision"} & directives or rate)
    require("credits" not in directives or all(i.field != "cents" for i in intervals))
    require(not rate or len(intervals) == 1)
    _population(body, role, filters, intervals)
    for interval in intervals:
        filters.extend(interval.predicates())
    plan: dict = dict(steps=[["filter", _combine("and", filters)]], result=RESULTS[role].copy())
    if isinstance(r, RelatedRelease):
        plan["grain"] = "detail"
    validate_filters(plan, r)
    require(_consistent(q, plan, r))
    return dict(report=role, typed=plan)


def propose(question: str, release: Release) -> dict | None:
    """Only complete interval questions produce a candidate for further approval."""
    try:
        require(type(question) is str and 0 < len(question) <= 1500)
        return _build(_normalized(question), _checked(release))
    except _ERRORS:
        return None
