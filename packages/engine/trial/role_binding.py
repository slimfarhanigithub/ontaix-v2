"""Bind only exact released names in a bounded fragment, then check the typed filters."""

from sqlglot import exp

from ontaix_engine.analytics.calculation import _check_size
from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.field_predicates import parse_scalar

_EVENT = ("id", "entity", "day", "status", "units", "cents", "note", "area", "flag")
_PARENT = ("entity", "opened", "budget", "region")


def resolve(text: str, release: Release) -> str:
    """Replace original column spans only. The strict readers still decide which uses are valid."""
    release = _checked(release)
    if text == "":
        return ""
    tree = parse_scalar(text)
    if isinstance(release, RelatedRelease):
        names, roles = release.detail.fields + release.parent_fields, _EVENT + _PARENT
    else:
        names, roles = release.fields, _EVENT
    edits = []
    for column in tree.find_all(exp.Column):
        ident = column.this
        require(set(column.args) == {"this"} and type(ident) is exp.Identifier and not ident.quoted)
        name = ident.name
        require(name.isascii())
        key = name.lower()
        if key in names:
            require(names.count(key) == 1)
            role = roles[names.index(key)]
            require(key == role if key in roles else name == key)
        else:
            require(key in roles)
            role = key
        require("start" in ident.meta and "end" in ident.meta)
        start, end = ident.meta["start"], ident.meta["end"] + 1
        require(text[start:end] == name)
        edits.append((start, end, role))
        ident.set("this", role)

    last = len(text)
    for start, end, role in sorted(edits, reverse=True):
        require(end <= last)
        text = text[:start] + role + text[end:]
        last = start
    require(parse_scalar(text) == tree)
    return text


def _choices(node: list, labels: dict) -> str:
    """Only membership tests may be alternatives. Never place a guard in just one branch."""
    require(type(node) is list)
    if node[:1] == ["or"]:
        require(3 <= len(node) <= 9)
        fields = {_choices(child, labels) for child in node[1:]}
        require(len(fields) == 1)
        return fields.pop()
    require(len(node) == 3 and node[0] == "eq" and type(node[1]) is str)
    _, field, value = node
    if field in ("units", "cents"):
        require(type(value) is int)
    else:
        require(field in labels and type(value) is list and len(value) == 2)
        category, permitted = labels[field]
        require(value[0] == category and value[1] in permitted)
    return field


def _interval_guards(steps):
    """Only the trailing obstruction checks produced by the interval reader are exempt."""
    match steps:
        case [*_, ["window", ["entity"], dict() as outputs], ["filter", ["and", _, *bounds]]]:
            for name, value in outputs.items():
                match value:
                    case ["min", ["if", ["and", _, ["gt", "day", anchor]], "day"]]:
                        op = "le"
                    case ["max", ["if", ["and", _, ["lt", "day", anchor]], "day"]]:
                        op = "ge"
                    case _:
                        continue
                if name in ("v0", "v1", "v2") and anchor in ("v0", "opened") and anchor != name:
                    for test in bounds:
                        if test == ["or", ["null", name], [op, "day", name]]:
                            yield test


def validate_filters(plan: dict, release: Release) -> None:
    """Check user predicates in steps, before, rollups, conditional aggregates and windows."""
    release = _checked(release)
    require(type(plan) is dict and type(plan.get("steps")) is list)
    _check_size(plan)
    event = release.detail if isinstance(release, RelatedRelease) else release
    labels = {
        "status": ("state", tuple(code for _, code in event.states)),
        "area": ("place", event.permitted_areas),
    }
    if isinstance(release, RelatedRelease):
        labels["region"] = ("zone", release.permitted_zones)

    guards = tuple(_interval_guards(plan["steps"]))

    def visit(node, negative=False):
        if type(node) is dict:
            for child in node.values():
                visit(child)
        elif type(node) is list:
            if node[:1] == ["or"]:
                if negative or not any(node is guard for guard in guards):
                    _choices(node, labels)
            elif node[:1] == ["not"]:
                require(len(node) == 2)
                visit(node[1], not negative)
            else:
                # NOT (a AND b) is also a disjunction, even without an explicit OR in the IR.
                require(not negative or node[:1] != ["and"])
                for child in node:
                    visit(child)

    visit(plan)
