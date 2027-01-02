"""Compose one-event conditions and an independent scalar target from linked spans.

A threshold carries its field and sign convention. A parent qualification
runs before detail filters. A magnitude threshold and a magnitude total
are separate operations, even when both refer to the same field.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare, widened
from trial.clause_ranges import _LIMITS
from trial.field_predicates import _combine
from trial.intent_path import _readable
from trial.portable_admission import screen
from trial.portable_path import RESULTS
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_rows import _SIGNS
from trial.semantic_terms import atom

_ORDER = {**_LIMITS, "exactly": "eq", "equal to": "eq"}
_OP = "|".join(sorted(_ORDER, key=len, reverse=True))
_MEASURE = r"(?:@units|@cents|@budget)"
_NUMBER = r"[+-]?[0-9]{1,19}"
_RANGE = re.compile(
    rf"(?<!\S)(?P<head>(?:(?:absolute(?: value of)?|magnitude of) )?(?:(?:@cents|@units) (?:of )?)?)"
    rf"(?:(between|from) )?({_NUMBER})( @units| @cents)? (and|to|through) "
    rf"({_NUMBER})( @units| @cents)?(?: (inclusive|exclusive))?(?!\S)"
)
_BOUND = re.compile(
    rf"(?<!\S)(?:(absolute(?: value of)?|magnitude of) )?"
    rf"(?:({_MEASURE}) (?:(of|for|was|were|is|are) )?)?"
    rf"({_OP}) ({_NUMBER})(?: (@units|@cents))?( in either direction)?(?!\S)"
)
_SIGN = re.compile(rf"(?<!\S)({'|'.join(_SIGNS)}) ({_MEASURE})(?!\S)")
_ASK = re.compile(
    r"(?<!\S)(how many|how much|what (?:was|were|is|are)|sum|count|total|add up|calculate)"
    r" (?:the )?(?:total |combined |sum of |number of )?"
)


def _expand(m: re.Match[str]) -> str:
    head, kind, lo, field_lo, connector, hi, field_hi, edges = m.groups()
    if connector == "and" and kind != "between":
        return m[0]
    require((connector == "and") == (kind == "between"))
    require(bool(edges) or connector == "through")
    require(connector != "through" or edges != "exclusive")
    require(not field_lo or not field_hi or field_lo == field_hi)
    units = field_lo or field_hi or ""
    left, right = ("above", "below") if edges == "exclusive" else ("at least", "at most")
    return f"{head}{left} {lo}{units} and {head}{right} {hi}{units}"


@dataclass
class _Frame:
    report: str = ""
    sign: str = ""
    flag: bool | None = None
    keep_blank: bool = False
    explicit_note: bool = False
    predicates: list = field(default_factory=list)
    amounts: list[tuple[str, str, int, bool]] = field(default_factory=list)

    def range(self, m: re.Match[str]) -> str:
        front, back = m[2], m[6]
        owner = front or back
        require(bool(owner))
        require(not back or not front or front == back or (front, back) == ("@budget", "@cents"))
        require(m[3] != "for" or front == "@budget")
        magnitude = bool(m[1] or m[7])
        require(not magnitude or owner != "@budget" and int(m[5]) >= 0)
        self.amounts.append((owner[1:], _ORDER[m[4]], int(m[5]), magnitude))
        return "@parentlimit" if owner == "@budget" else "@limit"

    def note(self, present: bool):
        require(self.flag is None)
        self.flag = present

    def build(self, r: Release) -> dict:
        steps = []
        if self.flag is not None:
            marker = "flag"
            require(not self.keep_blank or not self.flag)
            if self.keep_blank or self.explicit_note:
                marker = ["if", ["null", "note"], False, "flag"]
            self.predicates.append(marker if self.flag else ["not", marker])
        else:
            require(not self.keep_blank)
        absolute = self.sign == "absolute"
        derived = {}

        def magnitude(name: str) -> str:
            if name not in derived:
                derived[name] = "v" + str(len(derived))
            return derived[name]

        seen: dict[str, tuple[str, int, bool]] = {}
        for name, op, n, mag in self.amounts:
            if name == "budget":
                require(isinstance(r, RelatedRelease) and not steps)
                steps.append(["filter", [op, name, n]])
            else:
                if name in seen:
                    prev, value, prior_mag = seen[name]
                    require({prev[:1], op[:1]} == {"l", "g"} and prior_mag == mag)
                    low, high = (value, n) if prev.startswith("g") else (n, value)
                    require(low + (prev == "gt" or op == "gt") <= high - (prev == "lt" or op == "lt"))
                    seen[name] = ("done", 0, False)
                else:
                    seen[name] = (op, n, mag)
                self.predicates.append([op, magnitude(name) if mag else name, n])
        result = ["sum", magnitude(self.report)] if absolute else RESULTS[self.report].copy()
        if derived:
            fields = {v: ["if", ["lt", k, 0], ["sub", 0, k], k] for k, v in derived.items()}
            steps.append(["derive", fields])
        if self.predicates:
            steps.append(["filter", _combine("and", self.predicates)])
        plan: dict = dict(steps=steps, result=result)
        if isinstance(r, RelatedRelease):
            plan["grain"] = "detail"
        return plan


def _pools(text: str, r: Release, f: _Frame) -> str:
    text = re.sub(r"^across (@a\d+) and (@a\d+)(?= , )", r"across \1 or \2", text)
    for kind, tag in (("s", "status"), ("a", "site"), ("r", "zone")):
        ref = rf"@{kind}\d+"
        values = re.findall(ref, text)
        if not values:
            continue
        require(len(set(values)) == len(values))
        text, n = re.subn(ref + rf"(?: (?:, )?or {ref})*", "@" + tag, text)
        require(n == 1)
        f.predicates.append(_combine("or", [atom(t, r) for t in values]))
    return text


def _target(body: str, f: _Frame) -> str:
    match = _ASK.search(body)
    if not match:
        raise ValueError
    start, tail = body[: match.start()].strip(), body[match.end() :]
    if start:
        require(start.endswith(" ,"))
        prefix = start[:-2]
        if re.fullmatch(r"(?:in|at|across|for) (?:the )?(?:@site(?: @area)?|@zone(?: @region)?)", prefix):
            pass
        elif prefix.startswith(("for ", "among ")):
            require(
                bool(
                    re.fullmatch(
                        r"(?:(?:net|signed|absolute) )?@(?:cents|units)"
                        r"(?: (?:were|was) (?:logged|recorded))?",
                        tail,
                    )
                )
            )
            tail += " " + prefix
        else:
            raise ValueError
    tail = re.sub(r"^absolute value of (?:the )?(?=@units|@cents)", "absolute ", tail)
    output = re.match(r"(?:(signed|net|absolute|gross) )?(@units|@cents)\b", tail)
    if output:
        require(match[1] != "count" and "number of " not in match[0])
        f.report = output[2][1:]
        f.sign = output[1] or ""
        tail = tail[output.end() :].strip()
        if tail.startswith("of gross @cents activity "):
            require(not f.sign and f.report == "cents")
            f.sign = "gross"
            tail = tail.removeprefix("of gross @cents activity ")
        return re.sub(
            r"^(?:in total )?(?:(?:were|was) )?(?:(?:recorded|logged|came) )?"
            r"(?:(?:of|for|from|on|across|among) )?(?:all )?",
            "",
            tail,
        )
    require(match[1] in ("count", "how many") or "number of " in match[0])
    count = re.match(
        r"(?:(?:distinct|different|unique) )?(@entity|@area|days|dates) "
        r"(?=(?:(?:that|which) )?(?:with|had|having|saw|recorded) )",
        tail,
    )
    if count:
        f.report = {"@entity": "entities", "@area": "areas", "days": "days", "dates": "days"}[count[1]]
        body = tail[count.end() :]
        return re.sub(
            r"^(?:(?:that|which) )?(?:with|had|having|saw|recorded) (?:at least 1 |a |an )?", "", body
        )
    f.report = "rows"
    return tail.removeprefix("all ")


def _tail(f: _Frame, text: str, definition: str):
    """Auxiliary instructions may clarify signs and null behavior, never change the population."""
    for part in re.split(r" (?:[.;?] |, but )", text):
        if not part:
            continue
        if re.fullmatch(
            r"(?:return|use|report) 0 if (?:there were none|none qualify|none match|no @event qualify)", part
        ):
            continue
        if re.fullmatch(r"(?:include|keep|retain) credits(?: as negative amounts)?", part):
            require(f.report == "cents" and f.sign not in ("absolute", "gross"))
            require(all(k != "cents" or mag or op in {"lt", "le"} or n < 0 for k, op, n, mag in f.amounts))
            f.sign = "signed"
            continue
        if re.fullmatch(r"(?:include|keep|retain) @event with (?:no|a missing) @note", part):
            require(definition in ("line", "marker"))
            f.keep_blank = True
            continue
        if re.fullmatch(r"(?:exclude|omit|skip) @event (?:with|whose|having) (?:a |an )?@flag", part):
            f.note(False)
            continue
        if definition == "blank" and part in (
            "an @event is @flag if its @note is missing , empty or made up entirely of ascii spaces and tabs",
            "an @event is @flag if its @note is missing , empty or contains only ascii spaces and tabs",
        ):
            require(f.flag is True)
            continue
        sign = re.fullmatch(
            r"(?:count|treat) (?:both )?(?:credits and debits|debits and credits) as positive amounts"
            r"(?: , including @cents of exactly [+]?([0-9]+) or -([0-9]+) @cents)?",
            part,
        )
        if sign:
            require(f.report == "cents" and f.sign in ("", "gross", "absolute"))
            require(all(k != "cents" or mag for k, _, _, mag in f.amounts))
            if sign[1]:
                require(sign[1] == sign[2] and ("cents", "ge", int(sign[1]), True) in f.amounts)
            f.sign = "absolute"
            continue
        raise ValueError


def _bounds(body: str, f: _Frame, r: Release) -> str:
    event = r.detail if isinstance(r, RelatedRelease) else r
    head = event.fields[4].split("_")[:-1]
    if head:
        qualifier = re.escape(" ".join(head))
        body = re.sub(rf"\b{qualifier} quantity of (?=(?:between |from )?[0-9])", "@units of ", body)
    currency = event.fields[5].removesuffix("_cents").split("_")[-1]
    body = re.sub(rf"(?<!\S){re.escape(currency)}s?(?= (?:{_OP}) [+-]?[0-9]+ @cents\b)", "@cents", body)
    # Resolve a postposed unit only across adjacent bounds.
    body = re.sub(
        rf"(?<!\S)({_OP}) ({_NUMBER}) (and|but) ({_OP}) ({_NUMBER}) (@units|@cents)\b",
        r"\1 \2 \6 \3 \4 \5 \6",
        body,
    )
    body = re.sub(
        rf"(?<!\S)({_NUMBER}) (@units|@cents) or (more|less|fewer)(?!\S)",
        lambda m: ("at least" if m[3] == "more" else "at most") + " " + m[1] + " " + m[2],
        body,
    )
    body = _RANGE.sub(_expand, body)
    body = _BOUND.sub(f.range, body)

    def sign(m: re.Match[str]) -> str:
        owner = m[2][1:]
        f.amounts.append((owner, _SIGNS[m[1]], 0, False))
        return "@parentlimit" if owner == "budget" else "@limit"

    return _SIGN.sub(sign, body)


def _events(source: str, f: _Frame, r: Release):
    """Consume adjacent event qualifiers. A parent aggregate is not an event predicate."""
    require(source.count("@event") == 1)
    first, rest = source.split("@event")
    modifiers = first.split()
    require(len(set(modifiers)) == len(modifiers) and set(modifiers) <= {"@flag", "@status"})
    if "@flag" in modifiers:
        f.note(True)
    rest = rest.strip()
    while rest:
        previous = rest
        if match := re.match(
            r"(?:(?:performed|recorded|logged) )?(?:in|at|from|across) (?:the )?@site(?: @area)?\b", rest
        ):
            rest = rest[match.end() :]
        elif match := re.match(
            r"(?:for|on|of) (?:the )?((?:@zone )?@entity(?: in (?:the )?@zone(?: @region)?)?)"
            r"((?: with (?:a )?| )@parentlimit)?\b",
            rest,
        ):
            require(isinstance(r, RelatedRelease))
            require("@zone" in match[1] or bool(match[2]))
            # A condition trailing this noun would qualify the parent instead.
            require(match.end() == len(rest))
            return
        else:
            rest = re.sub(r"^(?:(?:, )?(?:and|but) )?(?:(?:that|which) )?", "", rest)
            if match := re.match(
                r"(?:had |with |having |carried |whose )?(?:(no|without) )?(?:a |an )?@flag\b", rest
            ):
                f.note(not match[1])
            elif match := re.match(
                r"(?:(?:had|have|with|of|having|whose|where|covering|covered|recorded|took|each) )?"
                r"(?:a |an |the )?@limit(?: each)?\b",
                rest,
            ):
                pass
            elif match := re.match(r"(?:were|are|diagnosed as|recorded as|marked as) @status\b", rest):
                pass
            else:
                raise ValueError
            rest = rest[match.end() :]
        rest = rest.strip()
        require(previous != rest)


def check_amount_unit(q: str, report: str) -> None:
    """A number of charges or fees does not imply a sum of cents."""
    if report == "cents" and re.search(r"\bhow many\b", q, re.I):
        require(bool(re.search(r"\bhow many (?:net |signed |total |absolute )?cents\b", q, re.I)))


def _option(q: str, r: Release) -> dict:
    q = _normalized(_readable(q, r).replace("−", "-"))
    text = link(q, r)
    event = r.detail if isinstance(r, RelatedRelease) else r
    require(len(text.split()) <= 180)
    mentions_note = "@note" in text and event.definition in ("line", "marker")
    if event.definition == "line":
        text = re.sub(
            r"@note (?:contains|contained|has) (?:a |an )?(?:full )?line (?:reading )?exactly hold\b",
            "@flag",
            text,
        )
    elif event.definition == "marker":
        text = re.sub(r"(?:entire )?@note (?:is|was) exactly hold\b", "@flag", text)
    body, *tails = re.split(r" [?.;](?: |$)", text)
    body = re.sub(
        r"^for (?:the )?(?:(?:small lot|invoice|financial|billing|cost) )?(?:review|audit) , ", "", body
    )
    f = _Frame(explicit_note=mentions_note)
    scope = _target(_pools(body, r, f), f)
    check_amount_unit(q, f.report)
    if f.report in {"areas", "entities", "days"}:
        require(not re.search(r"\b(?:and|but) (?:had|have|recorded|took|logged|were|did)\b", scope))
    _events(_bounds(scope, f, r), f, r)
    if text.startswith(("for the small lot ", "for small lot ")):
        require(any(k == "units" for k, _, _, _ in f.amounts))
    for tail in tails:
        _tail(f, tail, event.definition)
    require(f.sign != "gross")
    plan = f.build(r)
    prepare(plan, r)
    require(_consistent(q, plan, r))
    require(screen(widened(plan, r), r) is None)
    label = (
        ("absolute " if f.sign == "absolute" else "signed ") + f.report
        if f.report in ("cents", "units")
        else f.report
    )
    roles = dict(scope="individual events", measure=label)
    return dict(report=f.report, typed=plan, roles=roles)


def options(question: str, release: Release) -> list[dict]:
    """Every selected operation still needs model review and admission on the original text."""
    try:
        return [_option(question, _checked(release))]
    except _ERRORS:
        return []
