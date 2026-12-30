"""Compile fully recognized, release-linked group conditions to event programs.

Counts are at the specified grain. Amount comparisons use separate conditional
sums and any required presence checks count events independently of their value.
The caller still compiles, checks dependencies and authorizes the whole plan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_terms import atom

_AXES = {"@entity": "entity", "@area": "area", "days": "day", "dates": "day"}
_GROUP = r"@entity|@area|(?:calendar )?(?:days|dates)"
_ZONE = r"@r\d+(?: or @r\d+)*"
_ORDER = {
    "above": "gt",
    "over": "gt",
    "more than": "gt",
    "greater than": "gt",
    "below": "lt",
    "under": "lt",
    "less than": "lt",
    "fewer than": "lt",
    "at least": "ge",
    "at most": "le",
    "exactly": "eq",
}
_REL = "(?:" + "|".join(_ORDER) + ")"


@dataclass(frozen=True)
class _Measure:
    metric: str
    status: str | None = None
    area: str | None = None
    flag: bool | None = None
    sign: str | None = None

    def condition(self, release: Release) -> list | str | None:
        clauses: list = [atom(token, release) for token in [self.status, self.area] if token]
        if self.flag is not None:
            clauses.append("flag" if self.flag else ["not", "flag"])
        if self.sign:
            clauses.append(["gt" if self.sign == "positive" else "lt", "cents", 0])
        if not clauses:
            return None
        return clauses[0] if len(clauses) == 1 else ["and", *clauses]


def _measure(text: str, default: str = "rows") -> _Measure | None:
    """Parse one complete side, allowing an omitted repeated unit on the right."""
    metric = default
    prefix = re.match(
        r"(?:(?:total|net|combined|distinct|different) )?(@units|@cents|@area|@entity|days|dates)\b", text
    )
    if prefix:
        role = prefix[1]
        axis = role in _AXES
        if prefix[0] != role and axis != text.startswith(("distinct ", "different ")):
            return None
        metric = _AXES[role] if axis else role[1:]
        text = text[prefix.end() :].strip().removeprefix("in total ")
        if text in ("", "in total"):
            return _Measure(metric)
    elif metric in ("units", "cents") and not text.startswith(
        ("on ", "across ", "from ", "for ", "at ", "in ")
    ):
        # A bare event count on the right is not necessarily a repeated amount.
        return None
    if metric in {"units", "cents"}:
        text = re.sub(r"^(?:on|across|from|for|of) ", "", text)
        text = re.sub(r"^(@s\d+) in total(?= |$)", r"\1", text)
    elif metric != "rows":
        if not prefix and not text.startswith(("with ", "record ", "recorded ", "recording ", "had ")):
            return None
        text = re.sub(r"^(?:with|record|recorded|recording|had|having) ", "", text)
    text = re.sub(r"^(?:a|an) ", "", text)
    match = re.fullmatch(
        r"(?:(@s\d+)(?: @event)?|@event)?"
        r"(?:(?:^| )(?:at|in) (@a\d+))?"
        r"(?: (?:with (?:a )?(@flag)|without (?:a )?(@flag)|with (?:a )?(positive|negative) @cents))?",
        text,
    )
    if not match or not text:
        return None
    flag = True if match[3] else False if match[4] else None
    return _Measure(metric, match[1], match[2], flag, match[5])


@dataclass
class _Group:
    release: Release
    keys: list[str]
    derived: dict[str, list] = field(default_factory=dict)
    aggregates: dict[str, list] = field(default_factory=dict)
    names: dict[_Measure, str] = field(default_factory=dict)
    tests: list[list] = field(default_factory=list)

    def column(self, spec: _Measure) -> str:
        if spec in self.names:
            return self.names[spec]
        predicate = spec.condition(self.release)
        metric = spec.metric
        if metric == "rows":
            operation = ["count_if", predicate] if predicate else ["count"]
        elif metric in ("cents", "units"):
            source = metric
            if predicate:
                # Materialize the contribution so sum widening sees a column.
                source = f"v{len(self.derived) + len(self.aggregates)}"
                self.derived[source] = ["if", predicate, metric, 0]
            operation = ["sum", source]
        else:
            # Missing matches must not contribute a distinct sentinel value.
            operation = ["distinct", ["if", predicate, metric] if predicate else metric]
        key = f"v{len(self.derived) + len(self.aggregates)}"
        self.aggregates[key] = operation
        self.names[spec] = key
        return key

    def presence(self, text: str) -> bool:
        places = re.fullmatch(r"(.+) (?:at|in) both (@a\d+) and (@a\d+)", text)
        if places:
            side = _measure(places[1])
            if not side or side.metric != "rows" or side.area or places[2] == places[3]:
                return False
            for location in (places[2], places[3]):
                self.tests.append(["gt", self.column(replace(side, area=location)), 0])
            return True
        if text.startswith("both "):
            first, _, second = text[5:].partition(" and ")
            left, right = _measure(first), _measure(second)
            if not left or not right or left.metric != "rows" or right.metric != "rows":
                return False
            if (right.flag is not None and left.flag is None) or (right.sign and not left.sign):
                return False
            if right.area and not left.area:
                # A trailing shared location scopes the two coordinated statuses.
                if left.status and right.status:
                    left = replace(left, area=right.area)
            if left == right or not left.condition(self.release) or not right.condition(self.release):
                return False
            self.tests.extend([["gt", self.column(side), 0] for side in (left, right)])
            return True
        different = re.fullmatch(
            rf"(.+) (?:at|in|on) (?:({_REL}) (\d+)|(\d+) or (more|fewer)) "
            r"(?:(?:distinct|different) )?(?:calendar )?(@area|days|dates)",
            text,
        )
        if different:
            side = _measure(different[1])
            axis = _AXES[different[6]]
            if not side or side.metric != "rows" or axis in self.keys or (axis == "area" and side.area):
                return False
            op = _ORDER[different[2]] if different[2] else ("ge" if different[5] == "more" else "le")
            dimension = self.column(replace(side, metric=axis))
            test = [op, dimension, int(different[3] or different[4])]
            # "Had an event at fewer than N locations" requires an event, even when zero is < N.
            if _empty_matches(test):
                self.tests.append(["gt", dimension, 0])
            self.tests.append(test)
            return True
        match = re.fullmatch(rf"({_REL}) (\d+) (.+)", text)
        if match:
            op, n, description = _ORDER[match[1]], int(match[2]), match[3]
        elif text.startswith("no "):
            op, n, description = "eq", 0, text[3:]
        elif text.startswith(("a ", "an ")):
            op, n, description = "gt", 0, text
        else:
            return False
        spec = _measure(description)
        if not spec:
            return False
        if spec.metric in ("units", "cents") and "in total" not in description:
            return False
        if spec.metric in self.keys:
            return False
        if spec.metric == "rows" and op == "ge" and n == 1:
            op, n = "gt", 0
        self.tests.append([op, self.column(spec), n])
        return True

    def condition(self, text: str) -> bool:
        total = re.fullmatch(
            rf"(?:a )?(?:net|total|combined) (@cents|@units)(.*?) (?:strictly )?({_REL}) ([+-]?\d+)"
            r"(?: \1)?( after adding up all (?:their )?@event)?",
            text,
        )
        if total:
            side = _measure(total[1] + total[2])
            if not side or (total[2] and total[5]):
                return False
            self.tests.append([_ORDER[total[3]], self.column(side), int(total[4])])
            return True
        # A guard on either side contributes independent aggregates at the same grain.
        compare = re.fullmatch(
            r"(?:(.+)(?: and (?:had )?| , with ))?(more|fewer|less) (?!than )(.+?) than (.+)", text
        )
        if compare:
            if compare[1] and not self.presence(compare[1]):
                return False
            other, join, guard = compare[4].partition(" and ")
            if join:
                # "than X and a Y" can compare against the combined count.
                if guard.startswith(("a ", "an ")) or not self.presence(guard.removeprefix("had ")):
                    return False
            left = _measure(compare[3])
            if not left or left.metric in self.keys:
                return False
            right = _measure(other, left.metric)
            if not right or right.metric != left.metric:
                return False
            if re.fullmatch(r"(?:at|in) @a\d+", other) and left.area:
                right = replace(left, area=right.area)
            # A single trailing location might modify one side or both.
            if left == right or bool(left.area) != bool(right.area):
                return False
            op = "gt" if compare[2] == "more" else "lt"
            self.tests.append([op, self.column(left), self.column(right)])
            return True
        if text.startswith("both "):
            return self.presence(text)
        parts = re.split(r" (?:but|and) (?:had )?", text)
        return len(parts) <= 3 and all(self.presence(part) for part in parts)

    def tail(self, text: str, report: str) -> bool:
        """Only accept supplemental instructions that the bound plan satisfies."""
        if not text:
            return True
        final = self.tests[-1]
        comparison = final[0] in ("gt", "lt") and isinstance(final[2], str)
        if comparison:
            text = re.sub(
                r"^(?:count|treat) a missing (?:total|process|status|stage|count) as 0(?: , )?", "", text
            )
            text = re.sub(r"^exclude ties(?: and )?", "", text)
            zero = re.fullmatch(r"count a @entity (@s\d+) at either @area as 0 if it had none there", text)
            if zero:
                sides = [spec for spec, key in self.names.items() if key in final[1:]]
                return self.keys == ["entity"] and all(s.status == zero[1] and s.area for s in sides)
            if re.fullmatch(
                r"count each @area once per (?:outcome|status) on each @entity"
                r"(?: , with 0 @area for an? (?:outcome|status) that never occurred)?",
                text,
            ):
                return self.keys == ["entity"] and all(
                    spec.metric == "area" and spec.status is not None
                    for spec, key in self.names.items()
                    if key in final[1:]
                )
        if report == "entities" and re.fullmatch(
            r"count each @entity (?:only )?once(?: across all (?:days|dates|@area))?", text
        ):
            return True
        return text in ("", "return 0 if none qualify") or (
            self.keys[0] == "entity" and text == "return 0 if no @entity qualify"
        )


def _empty_matches(test: list) -> bool:
    """Evaluate the test with no detail rows. Every named operand has value zero."""
    op, _, bound = test
    n = bound if isinstance(bound, int) else 0
    return {"lt": 0 < n, "gt": 0 > n, "le": 0 <= n, "ge": 0 >= n, "eq": n == 0}[op]


def build(text: str, release: Release, report: str) -> dict | None:
    """Accept only a complete grouped question. No fragments become executable."""
    body, _, tail = text.removesuffix(" .").partition(" ?")
    head = re.fullmatch(
        rf"(?:(?:on|at|for) )?how many (?:distinct |different )?(?:({_ZONE}) )?({_GROUP})"
        rf"(?: in ({_ZONE}))? (?:had|have|recorded|saw|were|with|experienced|included|logged|received|"
        r"went through) (.+)",
        body,
    )
    if head:
        key = _AXES[head[2].removeprefix("calendar ")]
        if report != {"entity": "entities", "day": "days", "area": "areas"}[key]:
            return None
        if head[1] and head[3]:
            return None
        zone, rest = head[1] or head[3], head[4]
    else:
        value = re.fullmatch(
            rf"(?:what (?:was|is) the (?:total|combined|net)|how many) (@units|@cents|@event)"
            rf"(?: in total)? (?:for|from|across) (?:all )?({_GROUP}) (?:that had|with|having) (.+)",
            body,
        )
        if not value or report != {"@event": "rows", "@units": "units", "@cents": "cents"}[value[1]]:
            return None
        key = _AXES[value[2].removeprefix("calendar ")]
        zone, rest = None, value[3]
    if zone and (key != "entity" or not isinstance(release, RelatedRelease)):
        return None
    group = _Group(release, [key])
    across = re.search(r" (?:anywhere )?across all @area$", rest)
    if across:
        if key == "area":
            return None
        rest = rest[: across.start()]
    joint = re.search(r" (?:on|at|in) the same ((?:calendar )?(?:day|date)|@area)(?: at least once)?$", rest)
    if joint:
        extra = "area" if joint[1] == "@area" else "day"
        if extra == key or report not in ("entities", "days", "areas"):
            return None
        group.keys.append(extra)
        rest = rest[: joint.start()]
    if not group.condition(rest) or not group.tail(tail.strip(), report):
        return None
    if report in ("rows", "units", "cents"):
        result = ["sum", group.column(_Measure(report))]
    else:
        result = ["distinct", key]
    steps = []
    if zone:
        places = [atom(token, release) for token in zone.split(" or ")]
        if len(places) > 8:
            return None
        steps.append(["filter", places[0] if len(places) == 1 else ["or", *places]])
    plan: dict = {}
    before = [["derive", group.derived]] if group.derived else []
    if isinstance(release, RelatedRelease):
        plan["grain"] = "detail"
        if group.keys == ["entity"] and all(_empty_matches(test) for test in group.tests):
            # Keep parents with no visible events. The related compiler fills
            # missing counts and sums with zero before evaluating the tests.
            plan.update(grain="parent", before=before, rollup=group.aggregates)
    if "rollup" not in plan:
        steps.extend(before)
        steps.append(["group", group.keys, group.aggregates])
    steps.append(["filter", group.tests[0] if len(group.tests) == 1 else ["and", *group.tests]])
    return dict(plan, steps=steps, result=result)
