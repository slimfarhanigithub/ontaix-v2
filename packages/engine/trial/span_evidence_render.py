"""One canonical English sentence for a plan of the evidence family, built from the plan alone.

The sentence never quotes the question. It states, in the release's own names, everything that
changes the figure: what is counted or added, over which rows, each bound with its edge in words
("at least", "more than", "on or before"), each stage in order, that sums are signed, whether
values are counted once each, that a number of days between two days is their difference, what a
group or a side without matching rows contributes, the answer when nothing qualifies, and the
rule that breaks a tie.

Row conditions are stated where they act. The plan language applies the scope of a plan inside
every aggregate, so the sentence merges the scope into the rows of each quantity it names. A
group is formed from every row of the release, so a group whose rows all fail a condition still
takes part with a count or sum of 0; the sentence says so wherever it matters.
"""

from __future__ import annotations

from dataclasses import replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_staged_spec import Rows, Spec

_BOUND = {
    "ge": "at least {n}",
    "gt": "more than {n}",
    "le": "at most {n}",
    "lt": "less than {n}",
    "eq": "exactly {n}",
    "ne": "other than {n}",
}
_DAY = {
    "ge": "on or after {d}",
    "gt": "after {d}",
    "le": "on or before {d}",
    "lt": "before {d}",
    "eq": "on {d}",
    "ne": "not on {d}",
}
_VERSUS = {
    "gt": "is more than",
    "ge": "is at least",
    "lt": "is less than",
    "le": "is at most",
    "eq": "equals",
    "ne": "differs from",
}
# How a number of days between two days is counted.
_DIFFERENCE = "a difference of days, 0 when both are one day"
_WEEKDAY = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def render(spec: Spec, r: Release) -> str:
    """The canonical sentence of one plan."""
    return _Render(r).plan(spec)


class _Render:
    def __init__(self, r: Release):
        self.related = isinstance(r, RelatedRelease)
        e = r.detail if isinstance(r, RelatedRelease) else r
        self.e = e
        self.states = {code: name for name, code in e.states}
        self.field = {"units": e.fields[4], "cents": e.fields[5]}
        self.opened = self.budget = self.region = ""
        self.zones = ""
        if isinstance(r, RelatedRelease):
            self.opened, self.budget, self.region = r.parent_fields[1], r.parent_fields[2], r.parent_fields[3]
            self.zones = ", ".join(r.permitted_zones)
        self.areas = ", ".join(e.permitted_areas)

    # --- rows and quantities ----------------------------------------------------------------------
    def conditions(self, rows: Rows) -> list[str]:
        e = self.e
        out: list[str] = []
        if rows.states is not None:
            out.append(f"{e.fields[3]} is " + " or ".join(sorted(self.states[s] for s in rows.states)))
        if rows.no_states:
            out += [f"{e.fields[3]} is not {name}" for name in sorted(self.states[s] for s in rows.no_states)]
        if rows.flag is not None:
            out.append(f"{e.fields[8]} is {'true' if rows.flag else 'false'}")
        if rows.areas is not None:
            out.append(f"{e.fields[7]} is " + " or ".join(sorted(rows.areas)))
        if rows.zones is not None:
            out.append(f"the {e.entity} {self.region} is " + " or ".join(sorted(rows.zones)))
        if rows.weekdays is not None:
            days = " or ".join(_WEEKDAY[d - 1] for d in sorted(rows.weekdays))
            out.append(f"{e.fields[2]} falls on a {days}")
        out += [f"{e.fields[2]} is " + _DAY[op].format(d=day) for op, day in sorted(rows.days)]
        out += [f"{self.field[f]} is " + _BOUND[op].format(n=n) for f, op, n in sorted(rows.bounds)]
        out += self.parent_day(rows)
        return out

    def parent_day(self, rows: Rows) -> list[str]:
        """The conditions on the parent's own day."""
        out: list[str] = []
        if rows.opened_weekdays is not None:
            days = " or ".join(_WEEKDAY[d - 1] for d in sorted(rows.opened_weekdays))
            out.append(f"the {self.e.entity} {self.opened} falls on a {days}")
        out += [
            f"the {self.e.entity} {self.opened} is " + _DAY[op].format(d=day)
            for op, day in sorted(rows.opened)
        ]
        return out

    def parents(self, scope: Rows) -> str:
        """The conditions of the parent records: their region and their own day."""
        parts: list[str] = []
        if scope.zones is not None:
            parts.append(f"{self.region} is " + " or ".join(sorted(scope.zones)))
        parts += [p.removeprefix(f"the {self.e.entity} ") for p in self.parent_day(scope)]
        return f" whose {' and '.join(parts)}" if parts else ""

    def rows(self, rows: Rows) -> str:
        parts = self.conditions(rows)
        name = f"{self.e.item} rows"
        return name if not parts else f"{name} where " + " and ".join(parts)

    def quantity(self, m: tuple, scope: Rows) -> str:
        e = self.e
        kind = m[0]
        if kind == "budget":
            return f"the {self.budget} of the {e.entity}"
        if kind == "parents":
            return f"the number of {e.entity} records"
        rows = _merge(scope, m[-1])
        if kind == "rows":
            return f"the number (each row counted) of {self.rows(rows)}"
        if kind == "sum":
            return f"the signed sum (negative values lower it) of {self.field[m[1]]} over {self.rows(rows)}"
        if kind == "entities":
            return f"the number of distinct {e.entity} values among {self.rows(rows)}"
        if kind == "days":
            return f"the number of distinct {e.fields[2]} values among {self.rows(rows)}"
        if kind == "span":
            return (
                f"the days from the earliest to the latest {e.fields[2]} among {self.rows(rows)} "
                f"({_DIFFERENCE})"
            )
        if kind == "wait":
            opened = f"the {e.entity} {self.opened}"
            among = self.rows(rows)
            return f"the days from {opened} to the earliest {e.fields[2]} among {among} ({_DIFFERENCE})"
        raise ValueError("Unsupported quantity")

    def bound(self, m: tuple, op: str, n: int, scope: Rows) -> str:
        if m[0] == "versus":
            return f"{self.quantity(m[1], scope)} {_VERSUS[op]} {self.quantity(m[2], scope)}"
        return f"{self.quantity(m, scope)} is " + _BOUND[op].format(n=n)

    # --- whole plans ------------------------------------------------------------------------------
    def plan(self, spec: Spec) -> str:
        if spec.result[0] == "top":
            return self.top(spec)
        if spec.measure is not None and spec.measure[0] == "pause":
            return self.pause(spec)
        if spec.group is None:
            return self.scalar(spec)
        if spec.group == "day":
            assert spec.measure is not None
            day = self.e.fields[2]
            q = self.quantity(spec.measure, spec.scope)
            return (
                f"For each {day} value that has any {self.e.item} row, take {q} on that {day}; the answer "
                "is the largest of these, or 0 when there is no row"
            )
        if spec.group in ("area", "region"):
            return self.places(spec)
        return self.entities(spec)

    def scalar(self, spec: Spec) -> str:
        head = spec.result
        if head[0] == "gap":
            kind, name, rows, place, a, b = head[1:7]
            sides = []
            for value in (a, b):
                side = _merge(rows, _only(place, value))
                sides.append(self.quantity((kind, side) if kind != "sum" else (kind, name, side), spec.scope))
            empty = "a side without such rows counts 0"
            if head[7:8] == ("abs",):
                return (
                    f"The answer is the difference between {sides[0]} and {sides[1]}, the larger minus the "
                    f"smaller, so never below 0; {empty}"
                )
            below = "it is below 0 when the second is larger"
            return f"The answer is {sides[0]}, minus {sides[1]}; {below}; {empty}"
        if head[0] == "pspan":
            where = ""
            if spec.scope.zones is not None:
                where = f" whose {self.region} is " + " or ".join(sorted(spec.scope.zones))
            return (
                f"The answer is the days from the earliest to the latest {self.opened} among the "
                f"{self.e.entity} records{where}, or 0 when there is none"
            )
        return f"The answer is {self.quantity(head, spec.scope)}, or 0 when there is none"

    def pause(self, spec: Spec) -> str:
        e = self.e
        assert spec.measure is not None
        rows = self.rows(_merge(spec.scope, spec.measure[1]))
        within = f" of the same {e.entity}" if spec.group == "entity" else ""
        return (
            f"Take the {rows} in {e.fields[2]} order; for each row, the days since the {e.fields[2]} of the "
            f"previous such row{within} (0 when both fall on one day); the answer is the largest of these, "
            "or 0 when there are fewer than two such rows"
        )

    def places(self, spec: Spec) -> str:
        e = self.e
        head = spec.result
        area = spec.group == "area"
        place = e.fields[7] if area else f"{e.entity} {self.region}"
        every = f"each permitted {place} ({self.areas if area else self.zones})"
        zero = f"a {place} without such rows counts 0"
        if head == ("groups",):
            ((m, op, n),) = spec.keeps
            return (
                f"The answer is how many permitted {place} values ({self.areas if area else self.zones}) "
                f"have, in that {place}, {self.bound(m, op, n, spec.scope)}, or 0 when none does; {zero}"
            )
        if head[0] in ("rows", "sum") and spec.keeps:
            kept = " and ".join(self.bound(m, op, n, spec.scope) for m, op, n in spec.keeps)
            return (
                f"Keep {every} for which, in that {place}, {kept} ({zero}); the answer is "
                f"{self.quantity(head, spec.scope)}, in the kept {place} values only, or 0 when none is kept"
            )
        assert spec.measure is not None
        m = spec.measure
        if m[0] == "budget":
            whose = self.parents(spec.scope)
            q = f"the sum of the {self.budget} of its {e.entity} records{whose}, each record once"
        elif m[0] == "parents":
            q = f"the number of its {e.entity} records{self.parents(spec.scope)}"
        else:
            q = f"{self.quantity(m, spec.scope)}, in that {place}"
        part = (
            f"only a {place} with at least one such row takes part, and the answer is 0 when none does"
            if head[-1] == "present"
            else zero
        )
        if head[0] == "spread":
            return f"For {every}, take {q}; the answer is the largest minus the smallest; {part}"
        if head[0] == "lead":
            return (
                f"For {every}, take {q}; the answer is the largest minus the second largest, 0 when two "
                f"{place} values share the largest; {part}"
            )
        size = "largest" if head[1] == "max" else "smallest"
        return f"For {every}, take {q}; the answer is the {size} of these; {part}"

    def domain(self, spec: Spec) -> str:
        e = self.e
        if self.related:
            return f"every {e.entity} record{self.parents(spec.scope)}, also one without {e.item} rows"
        return f"every {e.entity} that has at least one {e.item} row of any kind"

    def entities(self, spec: Spec) -> str:
        e = self.e
        head = spec.result
        # A parent region and the parent's own day are conditions of the domain.
        inner = replace(spec.scope, zones=None, opened=(), opened_weekdays=None)
        kept = " and ".join(self.bound(m, op, n, inner) for m, op, n in spec.keeps)
        stage = f"For {self.domain(spec)}" + (f", keep it when {kept}" if kept else "")
        of = "the kept" if kept else "these"
        zero = f"a {e.entity} without such rows has 0"
        if head[0] == "groups":
            return f"{stage}; the answer is the number of kept {e.entity} values, or 0 when none is kept"
        if head[0] == "groups_with":
            rows = self.rows(_merge(inner, head[1]))
            return (
                f"{stage}; the answer is the number of kept {e.entity} values with at least one of the {rows}"
                ", or 0 when there is none"
            )
        if head[0] == "budget":
            return (
                f"{stage}; the answer is the sum of the {self.budget} of {of} {e.entity} records, each once, "
                "or 0 when there is none"
            )
        if head[0] in ("rows", "sum"):
            q = self.quantity(head, inner)
            only = f"over the rows of {of} {e.entity} values only"
            return f"{stage}; the answer is {q}, {only}, or 0 when there is none"
        assert spec.measure is not None
        q = self.quantity(spec.measure, inner)
        if head[0] == "spread":
            part = (
                f"only a {e.entity} with at least one such row takes part" if head[-1] == "present" else zero
            )
            spread = "the largest minus the smallest, or 0 when there is none"
            return f"{stage}, take {q}; the answer is {spread}; {part}"
        size = "largest" if head[1] == "max" else "smallest"
        if spec.measure[0] in ("span", "wait"):
            tail = f"; a {e.entity} without such rows takes no part"
        elif spec.measure[0] == "budget":
            tail = ""
        else:
            tail = f"; {zero}"
        return f"{stage}, take {q}; the answer is the {size} of these, or 0 when there is none{tail}"

    def top(self, spec: Spec) -> str:
        e = self.e
        assert spec.measure is not None and spec.group is not None
        way, quantity = spec.result[1], spec.result[2]
        extreme = spec.result[3] if len(spec.result) > 3 else "max"
        if spec.group == "area":
            who = f"each of the permitted {e.fields[7]} values ({self.areas})"
            rule = f"the {'first' if way == 'asc' else 'last'} {e.fields[7]} in alphabetical order"
            name = e.fields[7]
        else:
            who = self.domain(spec)
            rule = f"the {'smallest' if way == 'asc' else 'largest'} {e.entity} identifier"
            name = e.entity
        rank = self.quantity(spec.measure, spec.scope)
        size = "smallest" if extreme == "min" else "largest"
        among = " among those with at least one such row" if spec.measure[0] == "sum" else ""
        return (
            f"For {who}, take {rank}; choose the one {name} with the {size} value{among}, a tie going to "
            f"{rule}; the answer is {self.quantity(quantity, spec.scope)} for the chosen {name}, or 0 when "
            "no such row exists"
        )


def _merge(scope: Rows, rows: Rows) -> Rows:
    both = scope.merge(rows)
    if both is None:
        raise ValueError("Conflicting row conditions")
    return both


def _only(place: str, value: str) -> Rows:
    if place == "areas":
        return Rows(areas=frozenset({value}))
    if place == "zones":
        return Rows(zones=frozenset({value}))
    return Rows(states=frozenset({value}))
