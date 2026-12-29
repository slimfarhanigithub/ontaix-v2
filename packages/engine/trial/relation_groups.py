"""Bind comparisons of aggregate measures at an explicit group grain.

The subject, each operand, guards and supplementary instructions all have
to bind. In particular an ellipsis can repeat a measure or a location's
predicate only where the grammatical link makes its role unambiguous.
"""

from __future__ import annotations

import re
from dataclasses import replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_groups import _AXES, _GROUP, _empty_matches, _Group, _Measure, _measure
from trial.semantic_terms import _noun, atom

_REPORT = {"day": "days", "entity": "entities", "area": "areas"}
_NOUN = {"entity": "@entity", "day": r"(?:calendar )?(?:day|date)", "area": "@area"}
_VALUE = {"@units": "units", "@cents": "cents", "@event": "rows", "@budget": "parent"}
_DISTINCT = r"(?:(?:distinct|different|unique) )?"
_PLACES = r"@a\d+(?: or @a\d+)*"
_COMBINED = r"@a\d+(?: and @a\d+)+ combined"
_REGIONS = r"@r\d+(?: or @r\d+)*"
_SUBJECT = rf"(?:({_REGIONS}) )?({_GROUP})(?: (?:in|from|within) (?:either )?({_REGIONS}))?"
_ASK = (
    r"(?:(?:for|at|on|in) )?(?:how many|count|(?:what is|what was|give me|report|return) "
    r"the (?:number|count) of) (?:the )?"
)
_VERBS = (
    r"had|have|has|having|received|saw|recorded|logged|included|experienced|underwent|"
    r"contained|showed|registered|reported|with|did|were there|were|was|is|are"
)
_RELATIVE = r"(?:(?:that|which|where|for which|on which|at which|whose) )?"
_QUANTITY = r"(?:total|net|combined|summed|sum of|total of)"
_UNIT = r"(?:@units|@cents)"
_PREDICATES = {
    "gt": r"outnumber(?:ed|s)?|exceed(?:ed|s)?|surpass(?:ed|es)?|higher than|greater than|more than",
    "lt": r"outnumbered by|exceeded by|lower than|less than|fewer than",
}


def _one_of(values: str, release: Release) -> list:
    labels = values.split(" or ")
    require(len(labels) == len(set(labels)) <= 8)
    options = [atom(token, release) for token in labels]
    return options[0] if len(options) == 1 else ["or", *options]


class _Combined(_Measure):
    """Keep the union inside this operand, including when it is used for presence."""

    def condition(self, release: Release) -> list:
        places = _one_of(self.area or "", release)
        predicate = _Measure.condition(replace(self, area=None), release)
        return ["and", predicate, places] if predicate else places


def _located(spec: _Measure, locations: str) -> _Measure:
    labels = sorted(locations.removesuffix(" combined").split(" and "))
    kind = _Combined if len(labels) > 1 else _Measure
    return kind(spec.metric, spec.status, " or ".join(labels), spec.flag, spec.sign)


def _subject(body: str, report: str) -> tuple[str, str, str, str, str]:
    """Keep global place filters separate from places belonging to one operand."""
    body = re.sub(r"(@r\d+) , (?:or )?(?=@r\d+)", r"\1 or ", body)
    body = re.sub(r"^across (@a\d+) and (@a\d+) combined , ", r"across \1 or \2 , ", body)
    area = ""
    prefix = re.match(
        rf"(?:(?:considering|counting|using|including) (?:only )?@event )?"
        rf"(?:at|in|across|within|from) (?:either )?({_PLACES}|{_REGIONS}) , ",
        body,
    )
    zone = ""
    if prefix:
        body = body[prefix.end() :]
        if prefix[1].startswith("@a"):
            area = prefix[1]
        else:
            zone = prefix[1]
    population = ""
    if report in _REPORT.values():
        match = re.match(rf"{_ASK}{_DISTINCT}{_SUBJECT} ", body)
        if not match:
            match = re.match(
                rf"(?:among|of|for) (?:the |all )?{_SUBJECT}"
                r"(?: ((?:that|which|with|without|having|where) .+?))? , how many (?:of (?:them|these) )?",
                body,
            )
            if match:
                # This restriction qualifies whole groups, not rows of the two measures.
                population = match[4] or ""
    else:
        amount = re.match(
            rf"(?:(?:what (?:was|is)|give me|report|return) the {_QUANTITY}|how many|sum|total) "
            r"(@\w+)(?: in total)? (?:for|from|across|on) (?:all )?",
            body,
        )
        if not amount or _VALUE.get(amount[1]) != report:
            raise ValueError
        body = body[amount.end() :]
        match = re.match(rf"{_SUBJECT} ", body)
    if not match:
        raise ValueError
    axis = _AXES[match[2].removeprefix("calendar ")]
    require(report == _REPORT[axis] or report in _VALUE.values())
    require(sum(bool(z) for z in (zone, match[1], match[3])) <= 1)
    rest = body[match.end() :].removeprefix("were there ")
    return axis, zone or match[1] or match[3] or "", area, population, rest


def _wording(text: str) -> str:
    """Normalize local event descriptions without removing arbitrary modifiers."""
    text = re.sub(r"(@s\d+) ones\b", r"\1 @event", text)
    text = re.sub(r"\ban? (@s\d+) 1\b", r"a \1 @event", text)
    text = re.sub(r"((?:on|at|in) which) 1 was ", r"\1 @event was ", text)
    text = re.sub(
        r"@event (?:(?:that|which) )?(?:(?:was|were|is|are) )?"
        r"(?:(?:marked|recorded|classified|logged) (?:as )?)?(@s\d+)",
        r"\1 @event",
        text,
    )
    text = re.sub(r"(?<!they )(?<!it )\b(?:marked|recorded|classified|logged) (?:as )?(@s\d+)", r"\1", text)
    text = re.sub(r"\b(?:on|at|in) which ", "with ", text)
    text = re.sub(r"\b(?:distinct |different |unique )?(?:calendar )?(days|dates)\b", r"\1", text)
    text = re.sub(r"\b(?:distinct|different|unique) (?=@area|@entity)", "", text)
    return text


def _operand(text: str, default: str = "rows") -> _Measure:
    text = re.sub(r"^(?:the|their|its) ", "", text)
    if text == "@budget":
        return _Measure("budget")
    count = re.match(r"(?:number|count) of ", text)
    if count:
        text = text[count.end() :]
        default = "rows"
    text = re.sub(rf"^{_QUANTITY} (?={_UNIT})", "", text)
    text = re.sub(r"^(@s\d+)(?: @event)? (@units|@cents)$", r"\2 on \1", text)
    text = re.sub(r"^(@s\d+) @event (days|dates)$", r"\2 with \1", text)
    text = re.sub(r"^(days|dates|@entity|@area) (?:where|when|that (?:had|recorded)|of) ", r"\1 with ", text)
    if default == "day" and text.startswith("when "):
        text = "with " + text[5:]
    if text.startswith(("days with ", "dates with ", "@entity with ", "@area with ", "with ")):
        text = text.replace("with at least 1 ", "with ").replace("with any ", "with ")
        text = re.sub(r"(@event) (?:was|were) (?:recorded|logged)$", r"\1", text)
    places = re.search(rf" (?:at|in) ({_COMBINED})$", text)
    spec = _measure(text[: places.start()] if places else text, default)
    if spec is None or (count and spec.metric in ("units", "cents")):
        raise ValueError
    if places:
        require(not spec.area)
        return _located(spec, places[1])
    return spec


def _other(left: _Measure, text: str) -> _Measure:
    """A repeated location phrase carries the event predicate, not just its metric."""
    text = text.removeprefix("that ")
    if left.metric == "rows":
        text = text.removeprefix("of ")
        text = re.sub(r"^(?:were|was) (@s\d+)$", r"\1 @event", text)
    places = re.fullmatch(rf"(?:at|in) (@a\d+|{_COMBINED})", text)
    if left.area and places:
        return _located(left, places[1])
    return _operand(text, left.metric)


def _aligned(left: _Measure, right: _Measure) -> bool:
    return (
        left != right
        and left.metric != "budget"
        and left.metric == right.metric
        and bool(left.area) == bool(right.area)
        and (left.flag is None) == (right.flag is None)
        and bool(left.sign) == bool(right.sign)
    )


def _comparison(clause: str, group: _Group) -> tuple[str, _Measure, _Measure] | None:
    """Resolve the comparison first, then bind both complete arguments."""
    if re.search(r" than [+-]?\d+\b", clause):
        return None
    for adjective, word in [("higher|larger|greater", "more"), ("lower|smaller", "less")]:
        clause = re.sub(rf"^(?:a )?(?:{adjective}) (?=count of |number of |{_QUANTITY} )", word + " ", clause)
    a, _, b = clause.partition(" than ")
    prefix = re.fullmatch(r"(?:strictly )?(more|fewer|less) (.+)", a)
    spread = re.fullmatch(r"(.+) (on|in|at|by|across) (more|fewer|less) (days|dates|@area)", a)
    if prefix and b:
        op = "gt" if prefix[1] == "more" else "lt"
        left = _operand(prefix[2])
        right = _other(left, b)
        if re.fullmatch(r"(?:at|in) @a\d+", prefix[2]):
            # "More at A than at B" repeats a previously required event at both places.
            required = {
                spec
                for spec, name in group.names.items()
                if spec.metric == "rows" and ["gt", name, 0] in group.tests
            }
            require(bool(re.fullmatch(r"(?:at|in) @a\d+", b)))
            matches = [s for s in required if s.area == left.area and replace(s, area=right.area) in required]
            require(len(matches) == 1)
            left, right = matches[0], replace(matches[0], area=right.area)
    elif spread and b:
        op = "gt" if spread[3] == "more" else "lt"
        metric = _AXES[spread[4]]
        # A stranded preposition on the right must refer to the same dimension.
        prep = r"(?:at|in|by|across)" if metric == "area" else r"(?:on|across)"
        require(bool(re.fullmatch(prep, spread[2])))
        other = re.sub(r"^(?:(?:they|it) )?(?:were|was|did|had|have|saw|recorded|logged|received) ", "", b)
        other = re.sub(rf" (?:did|(?:(?:occurred|were recorded) )?{prep})$", "", other)
        first = _operand(re.sub(r" (?:occur(?:red)?|(?:were )?(?:recorded|logged))$", "", spread[1]))
        second = _operand(other)
        require(first.metric == second.metric == "rows")
        left, right = replace(first, metric=metric), replace(second, metric=metric)
    else:
        for op, pattern in _PREDICATES.items():
            # The passive pattern owns 'by', so a bare active verb cannot swallow it.
            m = re.fullmatch(rf"(.+?) (?:(?:was|is|were|are) )?(?:strictly )?({pattern}) (?!by )(.+)", clause)
            if m:
                left = _operand(m[1])
                right = _other(left, m[3])
                if "outnumber" in m[2]:
                    require(left.metric in ("day", "area", "entity", "rows"))
                if m[2].endswith(" by"):
                    op, left, right = "gt", right, left
                if "budget" in (left.metric, right.metric):
                    require({left.metric, right.metric} == {"budget", "cents"})
                    require(bool(re.search(rf"{_QUANTITY} @cents\b", clause)))
                    return op, left, right
                break
        else:
            return None
    require(_aligned(left, right))
    require(left.metric != "area" or not left.area)
    return op, left, right


def _guard(group: _Group, clause: str) -> bool:
    clause = re.sub(r"^(?:did not have|never had|without) (?:any |an? )?", "no ", clause)
    clause = re.sub(r" (at|in) each of ", r" \1 both ", clause)
    clause = re.sub(r" (?:across|over) (?=(?:at least|more than|exactly) )", " at ", clause)
    if re.search(r" (?:on|at|in) (?:both |at least |more than |exactly |\d+ or more )", clause):
        clause = clause.removeprefix("at least 1 ")
    if re.search(r" (?:on|at|in) (?:(?:exactly|at most) 0|(?:less|fewer) than 1) ", clause):
        return False
    if re.match(rf"(?:a )?(?:net|total|combined) {_UNIT} ", clause):
        return group.condition(clause)
    negative = re.fullmatch(r"neither (.+) nor (.+)", clause)
    if negative:
        first, second = (_operand(side) for side in negative.groups())
        require(first.metric == "rows" and _aligned(first, second))
        for side in (first, second):
            group.tests.append(["eq", group.column(side), 0])
        return True
    if re.fullmatch(r"@s\d+(?: @event)?", clause):
        clause = "a " + clause
    return group.presence(clause)


def _status_names(release: Release) -> set[str]:
    event = release.detail if isinstance(release, RelatedRelease) else release
    role = event.fields[3].removesuffix("_code").replace("_", " ")
    names = {role, role[:-2] + "es"} if role.endswith("is") else _noun(role)
    return names | {"status", "statuses", "state", "states", "outcome", "outcomes"}


def _overlap(part: str, group: _Group, pair: tuple[_Measure, ...]) -> bool:
    """A shared date/site contributes once to each independent distinct count."""
    dimension = _NOUN.get(pair[0].metric)
    if not dimension or not all(s.status for s in pair):
        return False
    if replace(pair[0], status=None) != replace(pair[1], status=None):
        return False
    noun = _NOUN[group.keys[0]]
    once = re.fullmatch(
        rf"count each {dimension} (?:only |at most )?once per (\w+) (?:per|on each|for each) {noun}", part
    )
    if once:
        return once[1] in _status_names(group.release)
    subject = rf"(?:an?|each|any) {dimension}"
    part = re.sub(rf"^({subject} .+) (?:counts|contributes) ", r"count \1 ", part)
    head = re.match(rf"(?:count|include) {subject} ", part)
    if not head:
        return False
    destination = (
        r"(?:once )?(?:in|towards?|for) (?:both (?:totals|tallies|counts)|each (?:total|count|tally))"
    )
    condition = r"(?:with|having|if it (?:had|recorded|logged)) both (.+)"
    tail = part[head.end() :]
    both = re.fullmatch(f"{destination} {condition}", tail) or re.fullmatch(
        f"{condition} {destination}", tail
    )
    return bool(both and both[1] in _status_names(group.release))


def _absent(part: str, noun: str, pair: tuple[_Measure, ...]) -> bool:
    """The absent event and the zero-valued operand must name the same predicate."""
    part = re.sub(rf"^((?:an?|each|any) {noun} .+) (?:has|had) 0 ", r"count \1 as having 0 ", part)
    clause = re.fullmatch(
        rf"(?:count|treat|consider) (?:an?|each|any) {noun} "
        r"(?:(?:that |which )?(?:(?:was|were) never|never (?:had|recorded))|with no|without) "
        r"(.+) as (?:having )?0 (.+)",
        part,
    )
    if not clause:
        return False
    event = _operand(_wording(clause[1]))
    target = re.sub(r"^(@s\d+) (@area|@entity|dates|days)$", r"\2 with \1", _wording(clause[2]))
    measure = _operand(target)
    return measure in pair and event == replace(measure, metric="rows")


def _tail(group: _Group, parts: list[str], report: str, pair: tuple[_Measure, ...], area: str) -> None:
    """Check each convention against the requested output and operands."""
    key = group.keys[0]
    noun = _NOUN[key]
    separator = r" (?:, and |, (?!with 0 )|and (?!@|an? ))"
    for part in (p for sentence in parts for p in re.split(separator, sentence)):
        if report == _REPORT[key] and re.fullmatch(
            rf"count each {noun} (?:only |just |at most )?once(?: across all (?:days|dates|@area))?", part
        ):
            continue
        if re.fullmatch(rf"(?:return|give|report|use) 0 (?:if|when) (?:none|no {noun}s?) qualify", part):
            continue
        guard = re.fullmatch(rf"(?:only include|include only|require) {noun}s? (?:with|that had) (.+)", part)
        if guard:
            require(len(group.keys) == 1 and not area)
            require(_guard(group, _wording(guard[1])))
            continue
        if pair and re.fullmatch(r"(?:ignore|exclude|omit|skip) ties|ties do not count", part):
            continue
        if pair and "budget" not in {s.metric for s in pair}:
            if part.startswith("count a @entity @s") or " , with 0 " in part:
                require(group.tail(part, report))
                continue
            if group.keys == ["entity"] and re.fullmatch(
                r"(?:use|consider) (?:each @entity (?:full|entire) history|"
                r"the (?:full|entire) history of each @entity)",
                part,
            ):
                require(not area)
                continue
            if len(group.keys) == 1 and (_overlap(part, group, pair) or _absent(part, noun, pair)):
                continue
            if re.fullmatch(
                r"(?:treat|count|take) (?:an? |any )?(?:missing|absent) "
                r"(?:counts?|totals?|sides?|statuses|status) as 0",
                part,
            ):
                continue
            part = re.sub(r"^both (\S+) must be present$", r"require both \1 to be present", part)
            both = re.fullmatch(
                r"require both (statuses|outcomes|sides|@area) (?:to be present|to occur)", part
            )
            if both or part == "require at least 1 of each":
                require(len(group.keys) == 1)
                if both and both[1] != "sides":
                    label = "area" if both[1] == "@area" else "status"
                    require(all(getattr(s, label) for s in pair))
                    require(replace(pair[0], **{label: None}) == replace(pair[1], **{label: None}))
                for spec in pair:
                    check = ["gt", group.column(replace(spec, metric="rows")), 0]
                    if check not in group.tests:
                        group.tests.append(check)
                continue
        raise ValueError


def _program(group: _Group, zone: str, area: str, report: str) -> dict:
    """Roll up before the parent join if empty groups can qualify or a budget is used."""
    key = group.keys[0]
    result = ["distinct", key]
    if report in ("rows", "units", "cents"):
        result = ["sum", group.column(_Measure(report))]
    if report == "parent":
        result = ["sum", "budget"]
    linked = isinstance(group.release, RelatedRelease)
    budget = report == "parent" or any("budget" in test for test in group.tests)
    require(not budget or (linked and group.keys == ["entity"]))
    steps = [["filter", _one_of(zone, group.release)]] if zone else []
    before = [["filter", _one_of(area, group.release)]] if area else []
    if group.derived:
        before.append(["derive", group.derived])
    plan: dict = {"steps": steps, "result": result}
    empty = all(_empty_matches(test) for test in group.tests)
    if budget or (linked and group.keys == ["entity"] and empty):
        plan.update(grain="parent", before=before, rollup=group.aggregates)
    else:
        if linked:
            plan["grain"] = "detail"
        steps.extend(before)
        steps.append(["group", group.keys, group.aggregates])
    steps.append(["filter", group.tests[0] if len(group.tests) == 1 else ["and", *group.tests]])
    return plan


def build(text: str, release: Release, report: str) -> dict | None:
    try:
        body, *extra = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        key, zone, area, population, rest = _subject(body, report)
        require(not (area and population))
        group = _Group(release, [key])
        joint = re.search(
            r" (?:on|in|at) (?:the same|a single) ((?:calendar )?(?:day|date)|@area)(?: at least once)?$",
            rest,
        )
        if joint:
            other = "area" if joint[1] == "@area" else "day"
            require(key != other and report in _REPORT.values() and not population)
            group.keys.append(other)
            rest = rest[: joint.start()]
        if key != "area" and rest.endswith(" across all @area"):
            require(not area and not re.search(r"@a\d+\b", rest))
            rest = re.sub(r" (?:anywhere )?across all @area$", "", rest)
        split = re.compile(
            r"(?: ,)? (?:but |and (?=at least |at most |more |fewer |less |no |neither |"
            r"without |had |did |never |exactly |@s\d+(?: @event)? (?:outnumber|exceed)))| , with ",
        )
        clauses = split.split(population) if population else []
        clauses.extend(split.split(rest))
        require(len(clauses) <= 5)
        pair = ()
        for clause in clauses:
            # A status of a parent or site cannot be inferred from its event rows.
            copula = re.match(rf"{_RELATIVE}(?:is|are|was|were) ", clause)
            clause = re.sub(rf"^{_RELATIVE}(?:(?:{_VERBS}) (?!not ))?", "", clause)
            if copula and (key != "entity" or isinstance(release, RelatedRelease)):
                require(not re.match(r"@s\d+ (?!@event\b)", clause))
            clause = _wording(clause)
            if clause == "at least 1 of each" and pair:
                extra.append("require " + clause)
                continue
            comp = _comparison(clause, group)
            if comp:
                op, left, right = comp
                require(not pair and left.metric not in group.keys)
                pair = left, right
                values = ["budget" if s.metric == "budget" else group.column(s) for s in pair]
                group.tests.append([op, *values])
            else:
                require(not copula and _guard(group, clause))
        _tail(group, extra, report, pair, area)
        require("area" not in group.keys or not any(s.area for s in group.names))
        if area:
            allowed = set(area.split(" or "))
            require(all(set(s.area.split(" or ")) <= allowed for s in group.names if s.area))
        return _program(group, zone, area, report)
    except (ValueError, KeyError, TypeError):
        return None
