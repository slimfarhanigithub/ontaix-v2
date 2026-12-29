"""Bind one scalar target and local predicates over an authorized event relation.

The caller supplies linked terms and an independently determined result role.
Consume whole local relations, including their operators. A second subject, an
unbound modifier or an ambiguous quantifier invalidates the entire proposal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_terms import atom

_RESULT = {
    "rows": ("@event", ["count"]),
    "entities": ("@entity", ["distinct", "entity"]),
    "areas": ("@area", ["distinct", "area"]),
    "days": ("days", ["distinct", "day"]),
    "units": ("@units", ["sum", "units"]),
    "cents": ("@cents", ["sum", "cents"]),
    "parent": ("@budget", ["sum", "budget"]),
}
_AMOUNTS = {"units", "cents", "parent"}
_DISTINCT = {"days", "entities", "areas"}
_EXISTENTIAL = _DISTINCT | {"parent"}
_ORDER = {
    phrase: op
    for op, phrases in {
        "ge": "at least|no fewer than|no less than|not less than|greater than or equal to",
        "le": "at most|no more than|not more than|less than or equal to|up to",
        "gt": "above|over|more than|greater than|exceeding|exceeded|higher than",
        "lt": "below|under|less than|fewer than|lower than",
        "eq": "exactly|equal to|equals|equalled",
    }.items()
    for phrase in phrases.split("|")
}
_SIGN = {"positive": "gt", "negative": "lt", "nonnegative": "ge", "nonpositive": "le", "nonzero": "ne"}
_FIELD = r"@units|@cents|@budget"
_POSTFIX = r"or (more|greater|higher|above|fewer|less|lower|below)"
_ITEM = r"(?:(?:@s\d+|@flag|@a\d+|@r\d+) )*@event"
_VERB = r"(?:(?:is|are|was|were|has been|have been) )?"


@dataclass
class _Cursor:
    text: str

    def take(self, phrase: str) -> re.Match | None:
        match = re.match(rf"(?:{phrase})(?= |$)", self.text)
        if match:
            self.text = self.text[match.end() :].lstrip()
        return match


@dataclass
class _Conventions:
    keep_sign: bool = False
    keep_null: bool = False
    each_event: bool = False


def _supplements(text: str, report: str, amount: str) -> tuple[str, _Conventions]:
    """Keep instructions about inclusion until they can be checked against the predicates."""
    zero = r"(?:return|give|report|show|use) 0"
    empty = (
        r"(?:if|when) "
        r"(?:none (?:qualify|match|do)|there (?:are|were) (?:none|no qualifying (?:@event|@entity|rows))"
        r"|no (?:@event|@entity|rows) (?:qualify|match))"
    )
    nulls = r"@event (?:with (?:no|missing|null)|without (?:a|any)) @note"
    rules = [
        rf"{zero} {empty}|{empty}(?: ,)? {zero}",
        rf"(?P<keep_null>(?:include|keep|retain|including) {nulls})",
    ]
    if report in {"entities", "areas", "rows"}:
        rules.append(rf"count each {_RESULT[report][0]} (?:only |at most )?once")
    conventions = _Conventions()
    if report in _AMOUNTS:
        name = re.escape(amount.removesuffix("_cents").split("_")[-1].removesuffix("s"))
        unit = rf"(?:{_RESULT[report][0]}|{name}s?|values|amounts)"
        sign = rf"(?:both )?(?:positive and )?negative {unit}"
        if report == "cents":
            sign = rf"(?:{sign}|credits|negative {unit} (?:and|as) credits)"
        rules.append(rf"(?P<keep_sign>(?:include|including|keep|retain) {sign})(?: and (?P<also>{nulls}))?")
    if report in {"units", "cents"}:
        rules.append(
            rf"(?P<each_event>(?:count|sum|include|add) (?:the )?{_RESULT[report][0]} "
            r"(?:on|for|from) (?:each|every) (?:matching|qualifying|eligible) @event)"
        )
    tail = re.compile(r" (?:[.,?;] )?(?:(?:and|but) )?(?:" + "|".join(rules) + r")$")
    while True:
        text = text.rstrip(" ?.").strip()
        match = tail.search(text)
        if not match:
            return text, conventions
        parts = match.groupdict()
        conventions.keep_sign |= bool(parts.get("keep_sign"))
        conventions.keep_null |= bool(parts.get("keep_null") or parts.get("also"))
        conventions.each_event |= bool(parts.get("each_event"))
        text = text[: match.start()]


def _target(text: str, report: str) -> tuple[str, str]:
    """Check that the requested noun agrees with the role. Keep its filtering adjectives."""
    noun, _ = _RESULT[report]
    ask = re.search(
        r"\b(?:how many|how much|what (?:is|was|are|were)|give me|tell me|report|return|calculate|compute) ",
        text,
    ) or re.search(r"\b(?:sum|add up|count|total|give) ", text)
    if not ask:
        raise ValueError
    before = text[: ask.start()]
    after = _Cursor(text[ask.end() :])
    command = ask[0].strip()
    if report in _AMOUNTS:
        require(command != "count" and (command != "how many" or report != "parent"))
        modifier = r"net|combined|signed|sum of|total of"
    else:
        require(command not in {"sum", "add up", "how much"})
        modifier = r"unique|distinct|different|number of|count of|calendar"
    if command in {"sum", "total"}:
        after.take("of")
    if command in {"sum", "count", "add up"}:
        after.take("only")
    while after.take(rf"the|all|overall|{modifier}|total|qualifying|individual|recorded(?= @)"):
        pass
    # A topical antecedent can supply the missing noun in 'among X, how many had ...'.
    if command == "how many" and after.take(r"of (?:these|them)"):
        require(bool(before))
    topical = r"(?:also )?(?:had|have|recorded|were|are|saw|did not have) "
    if command == "how many" and re.match(topical, after.text):
        require(report in _DISTINCT | {"rows"} and before.count(noun) == 1)
        after.take("also")
        return before.replace(noun, "#result") + after.text, noun
    adjectives = after.take(r"(?:(?:@flag|@[sar]\d+|either|or|and|,) )*(?:@flag|@[sar]\d+)")
    sign = after.take("positive|negative")
    if sign:
        require(report in _AMOUNTS and command != "how many")
    if report == "days":
        date = after.take(r"days?|dates?|@opened")
        if not date:
            raise ValueError
        noun = date[0]
    elif not after.take(noun):
        require(report == "rows" and bool(adjectives and re.fullmatch(r"@s\d+", adjectives[0])))
    if report in _AMOUNTS:
        after.take("in total|in all|overall|combined")
    target = "#result" if not sign else f"#result with {sign[0]} {noun}"
    marked = " ".join(x for x in (before.strip(), adjectives and adjectives[0], target, after.text) if x)
    return marked, noun


def _number(cursor: _Cursor, *, per_event: bool = False) -> tuple[str, list] | None:
    """The unit can precede the comparison, follow the number, or appear in both places."""
    field = cursor.take(_FIELD)
    if field:
        cursor.take("of|is|was|were|are")
    strict = cursor.take("strictly")
    sign = cursor.take(r"positive|negative|non ?(?:positive|negative|zero|0)")
    postfix = comparison = None
    if sign:
        op, value = _SIGN[sign[0].replace(" ", "").replace("0", "zero")], 0
    else:
        comparison = cursor.take("|".join(_ORDER))
        number = cursor.take(r"[+-]?\d+")
        if not number:
            require(not (field or comparison or strict))
            return None
        value = int(number[0])
        require(abs(value) < 2**63)
        postfix = cursor.take(_POSTFIX)
        op = _ORDER[comparison[0]] if comparison else "eq"
    unit = cursor.take(_FIELD)
    if postfix := postfix or cursor.take(_POSTFIX):
        require(not (comparison or sign))
        op = "ge" if postfix[1] in {"more", "greater", "higher", "above"} else "le"
    require(not strict or op in {"gt", "lt"})
    if not field:
        field = unit
    elif unit:
        require(unit[0] == field[0] or (field[0] == "@budget" and unit[0] == "@cents"))
    if not field:
        raise ValueError
    scope = cursor.take("each|apiece|per @event|on (?:a|an) single @event")
    if field[0] == "@budget":
        require(not scope)
    if per_event:
        require(bool(scope and scope[0] == "per @event"))
    cursor.take(_VERB + "(?:taken|recorded|logged|used)")
    key = field[0][1:]
    return key, [op, key, value]


def _note(cursor: _Cursor, definition: str) -> str | list | None:
    """Distinguish the verified predicate from a literal null test on the source note."""
    if cursor.take(r"(?:without|no|not|lacking|did not have|does not have) (?:an? )?@flag"):
        require(not re.match(rf"{_ITEM}\b", cursor.text))
        return ["not", "flag"]
    if cursor.take("@flag"):
        value = cursor.take(_VERB + r"(?:set to )?(false|true)")
        return ["not", "flag"] if value and value[1] == "false" else "flag"
    if definition == "marker":
        if match := cursor.take(r"(?:entire |whole )?@note (?:equals |is |was )?(not )?exactly hold"):
            return ["not", "flag"] if match[1] else "flag"
        if cursor.take(r"exactly hold as (?:the |its )?(?:entire )?@note"):
            return "flag"
    if definition == "line":
        line = r"(?:full|whole) (?:lf delimited )?line exactly hold"
        if cursor.take(rf"{line} in (?:the |its )?@note|@note (?:had|contains|contained) a {line}"):
            return "flag"
    if definition == "blank":
        missing = r"(?:no |without an? )documented @note|@note " + _VERB + r"(?:null or blank|blank or null)"
        if cursor.take(missing):
            return "flag"
        if cursor.take(r"documented @note"):
            return ["not", "flag"]
    if definition == "absent":
        missing = r"(?:missing|no|without an?) @note|@note " + _VERB + "(not )?(?:missing|absent)"
        if match := cursor.take(missing):
            return ["not", "flag"] if match[1] else "flag"
    if match := cursor.take(r"@note " + _VERB + r"(not )?null|null @note"):
        test = "flag" if definition == "absent" else ["null", "note"]
        return ["not", test] if match[1] else test
    return None


def _choice(cursor: _Cursor, release: Release, report: str) -> tuple[str, list] | None:
    """Disjunction is local to one released column. 'And' may require separate witnesses."""
    e = release.detail if isinstance(release, RelatedRelease) else release
    status = e.fields[3].replace("_", " ")
    names = {
        "area": "@area",
        "region": "@region",
        "status": f"{status}|{status.removesuffix(' code')}|status|state",
    }
    prefix = cursor.take("|".join(names.values()))
    if prefix:
        cursor.take("of|is|was|in|named")
    negate = cursor.take(r"not(?! (?:less|more) than)|excluding|outside")
    either = cursor.take("either")
    first = cursor.take(r"@([sar])\d+")
    if not first:
        require(not (prefix or either or negate))
        return None
    predicate = atom(first[0], release)
    key = predicate[1]
    if prefix:
        require(prefix[0] in names[key].split("|"))
    choices = [predicate]
    token = rf"@{first[1]}\d+"
    repeat = r"(?:(?:at|in|from|on) )?" if key != "status" else ""
    while rest := cursor.take(rf"((?:, )?(?:or|and)|,) {repeat}({token})"):
        if "and" in rest[1]:
            require(not either and not prefix and (report not in _EXISTENTIAL or key == "region"))
        other = atom(rest[2], release)
        require(len(choices) < 8 and other not in choices)
        choices.append(other)
    require(not either or len(choices) > 1)
    cursor.take(names[key])
    if negate:
        require(report not in _EXISTENTIAL and len(choices) == 1)
        require(negate[0] != "outside" or key in {"area", "region"})
        return key, ["not", predicate]
    return key, predicate if len(choices) == 1 else ["or", *choices]


_DATE = {
    "on or after": "ge",
    "on or before": "le",
    "after": "gt",
    "before": "lt",
    "on": "eq",
}
_LINK = (
    r"for|of|from|across|among|within|at(?! (?:least|most))|in|on|with|having|had|has|have|"
    r"recording|recorded|carrying|carried|covering|covered|using|used|involving|involved|saw|took"
)


def _date(cursor: _Cursor) -> list | None:
    match = cursor.take(
        r"(?:(?:day (?:is |was )?)?(on or after|on or before|after|before|on)|day (?:is|was|equals)) "
        r"(?:(?:the|its|their|an?) )?(?:@entity )?@opened"
    )
    if not match:
        return None
    op = _DATE[match[1] or "on"]
    # Direct cross-table equalities are reserved for the approved join key.
    return ["eq", ["days", "opened", "day"], 0] if op == "eq" else [op, "day", "opened"]


def _after_parent(cursor: _Cursor, subjects: set, conditions: dict) -> str:
    """Only an explicit per-event measure can resume an interrupted event restriction."""
    if cursor.take(r"(?:that|which) (?:took|used|recorded|covered|had)"):
        require("@event" in subjects)
        threshold = _number(cursor, per_event=True)
        if not threshold or threshold[0] in conditions:
            raise ValueError
        conditions[threshold[0]] = threshold[1]
        return "@event"
    if not re.match(r"with (?:an? )?(?:(?:positive|negative) )?@budget\b", cursor.text):
        require(not re.match(r"(?:that|who|which|with|without|had|having|whose|where)\b", cursor.text))
    return "@entity"


def _predicates(text: str, release: Release, report: str, noun: str) -> tuple[dict, bool]:
    e = release.detail if isinstance(release, RelatedRelease) else release
    cursor = _Cursor(text)
    subjects = set()
    conditions = {}
    active = None
    row_test = False
    while cursor.text:
        if cursor.text == "only" and active == "@event" and report not in _EXISTENTIAL and conditions:
            break
        conjunction = cursor.take(r"(?:, )?and|,|but")
        if conjunction:
            require(bool(subjects or conditions))
            if conjunction[0] != ",":
                require(not re.match(r"(?:an? )?(?:@[sar]\d+ )*(?:@event|@entity|#result)\b", cursor.text))
        relative = cursor.take("where|which|that|whose|who")
        if cursor.take(r"each(?= (?:used|covered|carried|took|had|recorded) )"):
            require(active == "@event" and bool(relative))
        verb = cursor.take(
            _VERB + r"(?:recorded|logged|observed|made|taken|used|carried out|reported|diagnosed|there|"
            r"took place|treated(?= (?:in|on) )|came(?= from ))"
        )
        if verb and not cursor.text:
            require(bool(subjects) and not conjunction)
            break
        if verb and cursor.text.startswith(", "):
            continue
        if date := _date(cursor):
            key, expr = "day", date
        elif active in {"@units", "@cents"} and cursor.take(r"did(?= @a\d+ )"):
            place = _choice(cursor, release, report)
            if not place or not cursor.take("log|record|report"):
                raise ValueError
            key, expr = place
        else:
            copula = cursor.take("is|was|were|are")
            if copula and active == "@event" and report in _EXISTENTIAL:
                require(bool(relative) and not conjunction)
            link = cursor.take(_LINK)
            # A second finite verb can predicate a fact about the enclosing
            # entity rather than about the individual event.
            if active == "@event" and report in _EXISTENTIAL and link and not relative:
                require(link[0] not in {"had", "have", "has"})
            if cursor.take(rf"all(?= (?:the )?{_ITEM}\b)"):
                require(report in {"rows", "units", "cents"} and bool(link))
            cursor.take("an?|the")
            if cursor.take(rf"(?:at least 1|1 or more|any)(?= {_ITEM}\b)"):
                require(report in _EXISTENTIAL)
            if subject := cursor.take("#result|@event|@entity"):
                name = noun if subject[0] == "#result" else subject[0]
                require(name not in subjects)
                if active == "@entity" and name == "@event":
                    require(report in _EXISTENTIAL)
                active, row_test = name, False
                subjects.add(name)
                if name == "@event" and report in _AMOUNTS:
                    cursor.take("combined")
                if name == "@entity" and report in {"units", "cents", "rows"}:
                    active = _after_parent(cursor, subjects, conditions)
                continue
            if note := _note(cursor, e.definition):
                key, expr = "note", note
            elif choice := _choice(cursor, release, report):
                key, expr = choice
            elif numeric := _number(cursor):
                key, expr = numeric
                if key != "budget" and report in _EXISTENTIAL:
                    require(active == "@event")
            else:
                raise ValueError
        # A detail predicate needs an event to modify. A later event reference
        # cannot transfer a property asserted directly of a parent or a group.
        if key not in {"budget", "region"}:
            if "@event" in subjects and active == "@entity":
                require(key in {"area", "day"} and not relative)
                active = "@event"
            require(not re.match(r"@entity\b", cursor.text))
            if "@event" not in subjects and (active == "@entity" or report in _EXISTENTIAL):
                require(bool(re.match(rf"{_ITEM}\b", cursor.text)))
        if report in _EXISTENTIAL and active == "@event" and key in {"units", "cents", "note"}:
            require(not conjunction or row_test)
            row_test = True
        if key == "budget" and report not in _EXISTENTIAL:
            require(active == "@entity")
        require(key not in conditions)
        conditions[key] = expr
    if report == "parent" and "@event" in subjects:
        require("@entity" in subjects)
    return conditions, "@event" in subjects


def _refine(clause: str, release: Release, conditions: dict) -> None:
    """Intersect the selected events with a separately stated row restriction."""
    cursor = _Cursor(clause)
    action = cursor.take("exclude|omit|include only|only include|keep only")
    if not action:
        raise ValueError
    extra, event = _predicates(cursor.text, release, "rows", "@event")
    require(event and bool(extra) and not conditions.keys() & extra.keys())
    if action[0] in {"exclude", "omit"}:
        require(len(extra) == 1)
        key, test = next(iter(extra.items()))
        extra[key] = test[1] if isinstance(test, list) and test[0] == "not" else ["not", test]
    conditions.update(extra)


def _filter(tests: list) -> list:
    require(len(tests) <= 8)
    if not tests:
        return []
    return [["filter", tests[0] if len(tests) == 1 else ["and", *tests]]]


def _plan(conditions: dict, event: bool, paired: bool, report: str, noun: str) -> dict:
    result = ["distinct", "opened"] if noun == "@opened" else list(_RESULT[report][1])
    parent = [v for k, v in conditions.items() if k in {"region", "budget"}]
    detail = [v for k, v in conditions.items() if k not in {"region", "budget"}]
    require(paired or not (parent or "day" in conditions or report == "parent" or noun == "@opened"))
    if report in _EXISTENTIAL and detail:
        require(event)
    by_parent = report == "entities" and (not event or "budget" in conditions)
    if paired and (report == "parent" or ("day" not in conditions and (noun == "@opened" or by_parent))):
        plan: dict = dict(grain="parent", result=result)
        if event or detail:
            require("day" not in conditions)
            plan.update(before=_filter(detail), rollup={"v0": ["count"]})
            parent.append(["gt", "v0", 0])
        return dict(plan, steps=_filter(parent))
    # A parent amount cannot be replicated as a column of the detail. The
    # experimental compiler consumes its standalone restriction before joining.
    steps = []
    if "budget" in conditions:
        require(event)
        steps.append(["filter", conditions["budget"]])
    steps.extend(_filter([v for k, v in conditions.items() if k != "budget"]))
    plan = dict(steps=steps, result=result)
    return dict(plan, grain="detail") if paired else plan


def build(text: str, release: Release, report: str) -> dict | None:
    """Only call after linking, including the original-text check for a literal count of cents."""
    try:
        paired = isinstance(release, RelatedRelease)
        e = release.detail if paired else release
        amount = release.parent_fields[2] if paired and report == "parent" else e.fields[5]
        if report == "units":
            amount = e.fields[4]
        qualifier, _, unit = e.fields[4].rpartition("_")
        if qualifier and unit not in {"count", "amount", "number", "total"}:
            text = re.sub(r"@units of " + re.escape(qualifier.replace("_", " ")) + r"\b", "@units", text)
        body, conventions = _supplements(text, report, amount)
        body, *extra = re.split(r" [?.;] | , (?=(?:exclude|omit|include only|only include|keep only) )", body)
        if conventions.each_event:
            # The explicit contribution establishes the event unit for a named process run.
            body = re.sub(r"(@s\d+) (?:runs?|records?|events?)\b", r"\1 @event", body)
        body, noun = _target(body, report)
        predicates, event = _predicates(body, release, report, noun)
        require(event or not (extra or conventions.each_event))
        for clause in extra:
            _refine(clause, release, predicates)
        require(not conventions.keep_sign or noun[1:] not in predicates)
        if conventions.keep_null:
            # Verified marker/line flags are false on NULL. Missingness flags are true.
            null_flag = "flag" if e.definition in {"blank", "absent"} else ["not", "flag"]
            require(predicates.get("note") in (null_flag, ["null", "note"]))
        return _plan(predicates, event, paired, report, noun)
    except (ValueError, KeyError, TypeError):
        return None
