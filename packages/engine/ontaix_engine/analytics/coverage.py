"""Conservative English coverage checks over compiled, trusted-shape calculations.

A missing dependency can reveal a discarded condition. Its presence does not
prove the translation. No source rows, reference answers or SQL are inspected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease


@dataclass
class _Uses:
    fields: set[str] = field(default_factory=set)
    labels: set[tuple[str, str]] = field(default_factory=set)
    ranks: list[set[str]] = field(default_factory=list)
    orders: list[list[tuple[str, str]]] = field(default_factory=list)
    has_id: bool = True
    joint: bool = False
    separate: set[str] = field(default_factory=set)

    def expression(self, item: object) -> None:
        if isinstance(item, str):
            self.fields.add(item)
            self.separate.add(item)
        elif isinstance(item, list):
            op, *args = item
            if (
                op in ("eq", "ne", "lt", "le", "gt", "ge")
                and args[0] == args[1]
                and isinstance(args[0], list)
                and args[0][0] in ("place", "state", "zone")
            ):
                return
            if op == "if" and type(args[0]) is bool:
                if args[0]:
                    self.expression(args[1])
                elif len(args) == 3:
                    self.expression(args[2])
                return
            if op == "shared_days":
                self.fields.update(("day", "entity", "area"))
                return
            if op == "at_event":
                direction = "asc" if args[0] == "first" else "desc"
                self.orders.append([("day", direction), ("id", direction)])
                self.fields.update(("day", "id"))
                self.expression(args[1])
                self.expression(args[2])
                return
            if op in ("state", "place", "zone"):
                if not isinstance(args[0], str):
                    raise ValueError("Uncompiled label")
                self.labels.add((op, args[0]))
            elif op in ("exact", "contains"):
                # The last argument is literal text, even when it spells a role.
                self.fields.add("note")
            elif op == "row_by":
                self.fields.update(pair[0] for pair in args)
                self.separate.update(pair[0] for pair in args)
            elif op == "row":
                self.separate.add("day")
                self.fields.update(("day", "id"))
            else:
                if op in ("lag", "lead", "running", "range", "day_run"):
                    self.separate.add("day")
                if op in ("lag", "lead", "running"):
                    self.fields.add("day")
                    if self.has_id:
                        self.fields.add("id")
                if op in ("range", "day_run"):
                    self.fields.add("day")
                for arg in args:
                    self.expression(arg)

    def outputs(self, values: dict) -> bool:
        used = self.fields.intersection(values)
        self.fields.difference_update(used)
        for key in used:
            source = values[key]
            if isinstance(source, str):
                self.fields.add(source)
                if key in self.separate:
                    self.separate.add(source)
            else:
                self.expression(source)
        return bool(used)

    def steps(self, steps: list) -> None:
        aliases = {}
        order_keys = []
        has_id = True
        for step in steps:
            order_keys.append(has_id)
            if step[0] == "group":
                has_id = "id" in step[1]
            if step[0] == "derive":
                for name, expr in step[1].items():
                    if isinstance(expr, str):
                        aliases[name] = aliases.get(expr, expr)
        for step, has_id in zip(reversed(steps), reversed(order_keys), strict=True):
            self.has_id = has_id
            action = step[0]
            if action == "filter":
                self.expression(step[1])
                continue
            if action == "window":
                for name, expr in step[-1].items():
                    if name not in self.fields or expr[0] not in ("row", "row_by"):
                        continue
                    self.ranks.append({aliases.get(k, k) for k in step[1]})
                    if expr[0] == "row":
                        self.orders.append([("day", expr[1]), ("id", expr[1])])
                    else:
                        self.orders.append([(aliases.get(k, k), direction) for k, direction in expr[1:]])
            used = self.outputs(step[-1])
            # Grouping changes the row count even if no aggregate value is read.
            if action == "group" or (action == "window" and used):
                self.fields.update(step[1])
                axes = {"day", "area"}.intersection(aliases.get(k, k) for k in step[1])
                self.joint |= len(axes) == 2
                if len(axes) == 1:
                    self.separate.update(axes)


def _lineage(plan: dict) -> _Uses:
    use = _Uses()
    use.expression(plan["result"])
    if "parent_top" in plan:
        use.fields.update(("entity", "opened"))
        if plan["parent_top"][0] == "region":
            use.fields.add("region")
    use.steps(plan.get("steps", []))
    if plan.get("grain") == "parent":
        if use.outputs(plan.get("rollup", {})):
            use.steps(plan.get("before", []))
    return use


def _mentions(text: str, name: str) -> bool:
    label = name.replace("_", " ").casefold()
    return bool(label and re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", text))


def _field(text: str, name: str) -> bool:
    singular = name.removesuffix("_cents").removesuffix("s")
    return _mentions(text, name) or _mentions(text, singular) or _mentions(text, singular + "s")


def _location_requested(text: str, name: str) -> bool:
    # An overall total across all locations may not use this column at all.
    # Require an explicit selection, grouping or comparison phrase.
    singular = re.escape(name.replace("_", " ").casefold().removesuffix("s"))
    return bool(
        re.search(
            r"\b(?:each|every|per|same|different|another|distinct|unique|by|how many) " + singular + r"s?\b",
            text,
        )
    )


def _unquoted(question: str, *locations: str) -> str:
    loc = "|".join(re.escape(name.replace("_", " ")) for name in locations)
    prefix = r"\b(?:at|in|from|within|outside)\s+(?:the\s+)?(?:(?:" + loc + r")s?\s+)?$"
    last = None

    def quoted(match: re.Match) -> str:
        nonlocal last
        previous = last
        last = None
        if re.search(prefix, question[: match.start()], re.I) or (
            previous is not None
            and re.fullmatch(r"\s*(?:,|,?\s*(?:or|and))\s*", question[previous : match.start()], re.I)
        ):
            last = match.end()
            return " " + match.group()[1:-1] + " "
        return " "

    cleaned = re.sub(r""""[^"]*"|“[^”]*”|‘[^’]*’|(?<!\w)'[^']*'(?!\w)|`[^`]*`""", quoted, question)
    return cleaned.casefold().replace("_", " ")


def _named(text: str, names: list[str]) -> set[str]:
    # Longest first so a multi-word place does not imply its prefix.
    values = {name.casefold().replace("_", " ") for name in names if name}
    if not values:
        return set()
    pattern = (
        r"(?<!\w)(?:" + "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True)) + r")(?!\w)"
    )
    return {match.group() for match in re.finditer(pattern, text)}


def excluded(question: str, r: EventRelease) -> bool:
    """Only trusted, explicitly known exclusions. Unknown names still need authorization."""
    named = _named(_unquoted(question, r.fields[7]), list(r.areas))
    allowed = {v.casefold().replace("_", " ") for v in r.permitted_areas}
    return bool(named - allowed)


def missing_dependency(question: str, plan: dict, release: EventRelease | RelatedRelease) -> str | None:
    """Call only after compilation. Return a fixed hint key, never untrusted text."""
    use = _lineage(plan)
    r = release.detail if isinstance(release, RelatedRelease) else release
    places = [r.fields[7]]
    if isinstance(release, RelatedRelease):
        places.append(release.parent_fields[3])
    text = _unquoted(question, *places)
    labels = [("place", a, a, "area") for a in r.permitted_areas]
    if isinstance(release, RelatedRelease):
        labels.extend(("zone", z, z, "region") for z in release.permitted_zones)
    labels.extend(("state", name, code, "status") for name, code in r.states)
    source = re.sub(r"\breturn\s+(?=[0-9]|zero\b|the\b|only\b|a\b|an\b)", "", text)
    named = _named(source, [item[1] for item in labels])
    for kind, name, value, role in labels:
        if name.casefold().replace("_", " ") in named and (
            role not in use.fields or (kind, value) not in use.labels
        ):
            return "condition"

    if _mentions(text, r.flag) and "flag" not in use.fields:
        if "note" not in use.fields or r.definition == "line":
            return "condition"
    if (
        re.search(r"\b(?:contains?|containing|substring)\b", text)
        and _field(text, r.fields[6])
        and "note" not in use.fields
    ):
        return "field"
    for index, key in ((4, "units"), (5, "cents"), (6, "note")):
        if _field(text, r.fields[index]) and key not in use.fields:
            if key == "note" and "flag" in use.fields:
                continue
            return "field"
    if "area" not in use.fields and _location_requested(text, r.fields[7]):
        return "field"
    if isinstance(release, RelatedRelease):
        if "budget" not in use.fields and _field(text, release.parent_fields[2]):
            return "field"
        if "region" not in use.fields and _location_requested(text, release.parent_fields[3]):
            return "field"
    # A joint (date, location) key distinguishes tuples but cannot tell
    # whether two groups differ on both axes. Require independent use.
    location = re.escape(r.fields[7].replace("_", " ").removesuffix("s"))
    if (
        use.joint
        and not {"area", "day"} <= use.separate
        and re.search(r"\bdifferent (?:calendar )?(?:day|date)s?\b", text)
        and re.search(r"\bdifferent " + location + r"s?\b", text)
    ):
        return "comparison"
    if len(use.orders) == 1:
        order = use.orders[0]
        for index in (4, 5):
            measure = r.fields[index].replace("_", " ")
            if _mentions(text, "by " + measure) and order[0][0] in ("day", "id"):
                return "order"
        identifier = re.escape(r.fields[0].replace("_", " "))
        if (
            re.search(r"\b(?:smaller|lowest|smallest) " + identifier + r"s?\b", text)
            and ("id", "desc") in order
        ):
            return "order"
        if (
            re.search(r"\b(?:larger|highest|largest) " + identifier + r"s?\b", text)
            and ("id", "asc") in order
        ):
            return "order"
    if _mentions(text, r.fields[0]) and "id" not in use.fields:
        return "order"
    if use.ranks and re.search(r"\b(each|every|per) (calendar )?(day|date)\b", text):
        days = {"day", "opened"} if isinstance(release, RelatedRelease) else {"day"}
        paired = re.search(r"\b(?:day|date) and (?:each )?" + location + r"\b", text)
        if not any(keys & days and (not paired or "area" in keys) for keys in use.ranks):
            return "partition"
    return None
