"""The typed specification a staged question states, and how its sentences assemble into one.

A staged question is a sequence of acts, one or more per sentence:

    scope     restrict the rows everything is computed over
    define    a quantity per entity, per area or per parent region (with its own qualifiers)
    ends      the first and last day of each entity's rows (a span is taken from them next)
    spanref   the days from that first day to that last day
    keep      keep the entities whose quantity meets a bound
    ask       the one number: over all rows, over the kept entities, a peak or a spread of the
              defined quantities
    note      a clarification, which must agree with the assembled specification

`assemble` applies them in order and refuses (ValueError) any sequence that does not form one
complete specification: a second definition, a bound on a quantity nobody defined, an answer
about kept entities when nothing was kept, a clarification that contradicts the calculation.
Nothing is repaired or guessed.

Measures (per group, or the result over rows):

    ("rows", Rows)            matching rows
    ("sum", field, Rows)      signed sum of units or cents over matching rows
    ("entities", Rows)        distinct entities with at least one matching row
    ("days", Rows)            distinct days with a matching row
    ("span", Rows)            days from the first to the last day of matching rows
    ("wait", Rows)            days from the parent's opening day to the first matching row
    ("budget",)               the parent amount, once per parent
    ("parents",)              parents

Results:

    a measure over all scoped rows, or over the rows of the kept entities
    ("groups",)               kept entities
    ("groups_with", Rows)     kept entities with at least one matching row
    ("budget",)               parent amounts of the kept entities, each once
    ("peak", "max" | "min")   the largest or smallest defined quantity over qualifying entities
    ("spread",)               largest minus smallest defined quantity over every permitted area
                              or region, an area without any counting zero
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, NoReturn

_FLIP = {"gt": "le", "ge": "lt", "lt": "ge", "le": "gt", "eq": "ne", "ne": "eq"}


@dataclass(frozen=True)
class Rows:
    """A conjunction of row conditions. Empty: every row."""

    states: frozenset[str] | None = None
    no_states: frozenset[str] = frozenset()
    flag: bool | None = None
    areas: frozenset[str] | None = None
    zones: frozenset[str] | None = None
    days: tuple[tuple[str, str], ...] = ()
    bounds: tuple[tuple[str, str, int], ...] = ()
    weekdays: frozenset[int] | None = None  # ISO weekdays of the row day, Monday is 1
    # Bounds on the parent's own day and its ISO weekdays, on a release with a parent table.
    opened: tuple[tuple[str, str], ...] = ()
    opened_weekdays: frozenset[int] | None = None

    def merge(self, other: Rows) -> Rows | None:
        """Both conditions together, or None when they name two different values of one field."""
        out: dict[str, Any] = {}
        for name in ("states", "flag", "areas", "zones", "weekdays", "opened_weekdays"):
            a, b = getattr(self, name), getattr(other, name)
            if a is not None and b is not None and a != b:
                return None
            out[name] = a if a is not None else b
        no_states = self.no_states | other.no_states
        if out["states"] is not None and out["states"] & no_states:
            return None
        return Rows(
            no_states=no_states,
            days=tuple(sorted(set(self.days) | set(other.days))),
            bounds=tuple(sorted(set(self.bounds) | set(other.bounds))),
            opened=tuple(sorted(set(self.opened) | set(other.opened))),
            **out,
        )

    def atoms(self) -> int:
        return (
            (self.states is not None)
            + bool(self.no_states)
            + (self.flag is not None)
            + (self.areas is not None)
            + (self.zones is not None)
            + (self.weekdays is not None)
            + len(self.days)
            + len(self.bounds)
            + len(self.opened)
            + (self.opened_weekdays is not None)
        )

    def negated(self) -> Rows | None:
        """The rows that do not match, when that is again a conjunction: one condition only."""
        if self.atoms() != 1:
            return None
        if self.states is not None:
            return Rows(no_states=self.states)
        if self.no_states:
            return Rows(states=self.no_states)
        if self.flag is not None:
            return Rows(flag=not self.flag)
        if self.days:
            op, day = self.days[0]
            return Rows(days=((_FLIP[op], day),)) if op != "eq" else None
        if self.bounds:
            field, op, n = self.bounds[0]
            return Rows(bounds=((field, _FLIP[op], n),))
        return None


ALL = Rows()
# A row condition that stands for "the rows named before": the reader replaces it with the rows of
# the quantity defined last before any specification is assembled.
REF = ("@ref", "eq", 0)


@dataclass(frozen=True)
class Spec:
    """One complete calculation: scope, grouping, the defined quantity, the bounds that keep
    groups, and the result."""

    scope: Rows
    group: str | None
    measure: tuple | None
    keeps: tuple[tuple[tuple, str, int], ...]
    result: tuple


def _rows_of(measure: tuple) -> Rows:
    return measure[-1] if measure and isinstance(measure[-1], Rows) else ALL


def _refers(ref: str, measure: tuple) -> bool:
    """Whether a noun that points back ("sum", "count", "days", any) fits the defined quantity."""
    kind = measure[0]
    if ref == "any":
        return True
    if ref == "sum":
        return kind in ("sum", "budget")
    if ref == "count":
        return kind in ("rows", "entities", "days", "parents")
    if ref == "days":
        return kind in ("span", "wait", "days")
    return False


def _unit(measure: tuple) -> str | None:
    if measure[0] == "sum":
        return str(measure[1])
    return "cents" if measure[0] == "budget" else None


def _fail(why: str) -> NoReturn:
    raise ValueError("staged:" + why)


def assemble(acts: tuple[tuple, ...], related: bool) -> Spec:
    """The one specification a sequence of acts states, or ValueError naming why there is none."""
    scope = ALL
    group: str | None = None
    measure: tuple | None = None
    keeps: list[tuple[tuple, str, int]] = []
    result: tuple | None = None
    notes: list[tuple] = []
    ends: Rows | None = None
    kept_by_act = False
    asked_kept = False
    for act in acts:
        kind = act[0]
        if kind == "note":
            notes.append(act)
        elif kind == "scope":
            if result is not None or group is not None or keeps:
                _fail("late-scope")
            merged = scope.merge(act[1])
            if merged is None:
                _fail("conflicting-scope")
            scope = merged
        elif kind == "define":
            _, g, m, quals = act
            if result is not None or group is not None or measure is not None or keeps:
                _fail("second-definition")
            group, measure = g, m
            keeps += list(quals)
        elif kind == "ends":
            if result is not None or group is not None or measure is not None:
                _fail("second-definition")
            group, ends = "entity", act[1]
            keeps += list(act[2])
        elif kind == "spanref":
            if ends is None or measure is not None or result is not None:
                _fail("span-without-ends")
            measure = ("span", ends)
        elif kind == "keep":
            _, m, ref, op, n, unit, late = act
            if result is not None and not late:
                _fail("keep-after-answer")
            if group not in (None, "entity"):
                _fail("keep-on-area")
            if m is None:
                if measure is None or not _refers(ref, measure):
                    _fail("keep-without-quantity")
                m = measure
            elif measure is None:
                if result is not None:
                    _fail("keep-after-answer")
                group, measure = "entity", m
            group = "entity"
            if unit is not None and unit != _unit(m):
                _fail("unit-mismatch")
            keeps.append((m, op, n))
            kept_by_act = kept_by_act or not late
        elif kind == "ask":
            _, res, kept, ref = act
            if result is not None:
                _fail("second-answer")
            asked_kept = kept
            if kept and not kept_by_act:
                _fail("nothing-kept")
            head = res[0]
            if head in ("peak", "spread"):
                if measure is None or not _refers(ref, measure):
                    _fail("no-quantity")
                if head == "peak":
                    # Stages add up: the peak is taken over the entities every earlier stage kept.
                    if group != "entity":
                        _fail("peak-needs-entities")
                    result = res
                else:
                    if group not in ("area", "region") or keeps:
                        _fail("spread-needs-areas")
                    if res[1] is not None and res[1] != group:
                        _fail("spread-of-another-grouping")
                    result = ("spread",)
            elif head in ("groups", "groups_with", "budget"):
                if group != "entity" or not kept_by_act or not kept:
                    _fail("nothing-kept")
                result = res
            elif group is None:
                result = res
            elif group == "entity":
                if not kept_by_act or not kept:
                    _fail("answer-ignores-stage")
                if head == "entities":
                    result = ("groups_with", res[1])
                elif head in ("rows", "sum"):
                    result = res
                else:
                    _fail("unsupported-answer")
            else:
                _fail("answer-ignores-stage")
        else:
            _fail("unknown-act")
    if result is None:
        _fail("no-answer")
    assert result is not None
    if ends is not None and measure is None:
        _fail("span-without-ends")
    if group == "entity" and result[0] != "peak" and not keeps:
        _fail("answer-ignores-stage")
    if group == "region" and not related:
        _fail("no-parent")
    for m in [measure, *(k[0] for k in keeps), result]:
        if m is not None and m[0] in ("wait", "budget", "parents") and not related:
            _fail("no-parent")
    spec = Spec(scope, group, measure, tuple(keeps), result)
    _check_shape(spec, related)
    for note in notes:
        if not agrees(note, spec, kept_by_act, asked_kept):
            _fail("contradicting-note:" + str(note[1]))
    return spec


def _check_shape(spec: Spec, related: bool) -> None:
    """Combinations the plan language states exactly; anything else is refused."""
    every = [spec.scope, *(_rows_of(m) for m in _measures(spec))]
    if spec.result[0] == "groups_with":
        every.append(spec.result[1])
    for rows in every:
        if rows.zones is not None and not related:
            _fail("no-parent")
    for rows in every[1:]:
        if rows.zones is not None:
            _fail("region-inside-quantity")
    if spec.group == "area" and any(rows.areas is not None for rows in every):
        _fail("area-inside-area-grouping")
    if spec.group == "region" and any(rows.zones is not None for rows in every):
        _fail("region-inside-region-grouping")
    m = spec.measure
    if spec.group in ("area", "region"):
        assert m is not None
        allowed = ("rows", "sum", "entities")
        if spec.group == "region":
            allowed += ("budget", "parents")
        if m[0] not in allowed:
            _fail("unsupported-area-quantity")
    if spec.group == "entity":
        for q, _, _ in spec.keeps:
            if q[0] not in ("rows", "sum", "days", "budget"):
                _fail("unsupported-bound")
        if spec.result[0] == "peak":
            assert m is not None
            if m[0] not in ("rows", "sum", "days", "span", "wait", "budget"):
                _fail("unsupported-peak")
    if spec.group is None and spec.result[0] not in ("rows", "sum", "entities", "span"):
        _fail("unsupported-answer")


def _measures(spec: Spec) -> list[tuple]:
    out = [k[0] for k in spec.keeps]
    if spec.measure is not None:
        out.append(spec.measure)
    if spec.result[0] in ("rows", "sum", "entities", "span"):
        out.append(spec.result)
    return out


def _summed(spec: Spec) -> set[str]:
    """Every field the specification sums."""
    out: set[str] = set()
    for m in _measures(spec):
        if m[0] == "sum":
            out.add(str(m[1]))
        elif m[0] == "budget":
            out.add("budget")
    if spec.result[0] == "budget":
        out.add("budget")
    return out


def _counted(spec: Spec) -> str:
    """What the reported number counts: "rows", "entities", or "" for a sum or a day count."""
    head = spec.result[0]
    if head in ("peak", "spread"):
        assert spec.measure is not None
        head = spec.measure[0]
    if head == "rows":
        return "rows"
    if head in ("entities", "groups", "groups_with", "parents", "budget"):
        return "entities"
    return ""


def agrees(note: tuple, spec: Spec, kept_by_act: bool, asked_kept: bool) -> bool:
    """Whether one clarification agrees with what the specification computes."""
    _, kind, payload = note
    if kind in ("single", "ties"):
        return True
    if kind == "rows_once":
        return _counted(spec) == "rows"
    if kind == "rows_included":
        # "every matching row is included": true of a row count and of a sum over rows.
        return _counted(spec) == "rows" or bool(_summed(spec) - {"budget"})
    if kind == "entity_once":
        return _counted(spec) == "entities"
    if kind == "sign":
        summed = _summed(spec)
        if payload is None:
            return bool(summed)
        if payload == "money":
            return bool(summed & {"cents", "budget"})
        return payload in summed
    if kind == "zero_if_none":
        if payload == "kept":
            return kept_by_act
        if payload == "qualifies":
            return bool(spec.keeps)
        return True
    if kind == "zero_fill":
        # "a depot with no Damaged scan counts 0": the rows named are the rows counted.
        named = payload[0] if isinstance(payload, tuple) else None
        return spec.result[0] == "spread" and (
            named is None or (spec.measure is not None and named == _rows_of(spec.measure))
        )
    if kind == "empty_zero":
        # "an entity without any row has a total of 0": true of a count or a sum per entity.
        return (
            payload == ALL
            and spec.group == "entity"
            and spec.measure is not None
            and spec.measure[0] in ("rows", "sum", "days")
        )
    if kind == "edge":
        # "exactly N counts" or "does not count": every bound on N must be of that kind.
        how, n = payload
        every = [spec.scope, *(_rows_of(m) for m in _measures(spec))]
        if spec.result[0] == "groups_with":
            every.append(spec.result[1])
        ops = [op for _, op, m in spec.keeps if m == n]
        ops += [op for rows in every for _, op, m in rows.bounds if m == n]
        allowed = ("ge", "le", "eq") if how == "incl" else ("gt", "lt", "ne")
        return bool(ops) and all(op in allowed for op in ops)
    return False


def with_scope(spec: Spec, rows: Rows) -> Spec:
    """The specification with one more scope condition (used by tests of near readings)."""
    merged = spec.scope.merge(rows)
    if merged is None:
        raise ValueError("staged:conflicting-scope")
    return replace(spec, scope=merged)
