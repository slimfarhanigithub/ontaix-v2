"""The plan family of the evidence reader: every plan the items of a question give evidence for.

A plan is a staged specification (span_staged_spec.Spec) of one of five shapes. Each shape needs
its own evidence and uses every cue of the question; a cue that the shape does not use leaves no
plan:

    scalar   one head and conditions: rows, a signed sum, distinct entities or distinct days
    keep     entities kept by one or more bounds on their own quantities, then their number, their
             rows or a sum over their rows; needs the entity noun
    peak     the largest or smallest quantity of one entity; needs one extreme and the entity noun
    spread   the largest minus the smallest quantity across every permitted area or parent
             region; needs a difference, both extremes and the place noun
    span     days from the first to the last matching day, over all rows or as a peak per entity;
             needs a first and a last

Where the items leave a choice, every choice is a plan of its own:

- A bound on a field is a bound on each row, or on the entity's total. A word of totalling in
  its clause makes it the total; without the entity noun it is the row; otherwise both are plans.
- A condition belongs to the quantity whose head stands in its sentence. In a sentence with
  several heads it is tried with each. A condition in a sentence without any head or bound is
  the scope of everything. A condition written inside a bound belongs to that bound only.

`view` states what a plan computes for the clarifications, and `describe` renders it as one line
of plain English from the release's own names.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as default
from itertools import product

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial import span_staged_plan
from trial.span_evidence_items import Bound, Cond, Head, Items
from trial.span_evidence_notes import View
from trial.span_staged_spec import ALL, Rows, Spec, _check_shape
from trial.span_staged_terms import AREAN, ENT, ITEM, OPENED, REGIONN

MAX_READINGS = 16
_SYMBOL = {"eq": "=", "ne": "<>", "gt": ">", "ge": ">=", "lt": "<", "le": "<="}
_OPEN = {"ge": "gt", "le": "lt"}
_CMP = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
}
_WEEKDAY = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass
class _Measure:
    kind: str
    field: str | None
    sentences: set[int] = default(default_factory=set)
    asked: bool = False
    kept: bool = False
    refers: bool = False
    stated: bool = False
    unit: bool = True  # named by its unit alone


@dataclass
class _Keep:
    bound: Bound
    index: int
    mode: str  # own (its own count or total) or ref (the quantity defined before)


def _fail(why: str) -> ValueError:
    return ValueError(why)


def _piece(cond: Cond, edge: str | None) -> Rows:
    kind, value = cond.kind, cond.value
    if kind == "states":
        return Rows(states=value)  # type: ignore[arg-type]
    if kind == "no_states":
        return Rows(no_states=value)  # type: ignore[arg-type]
    if kind == "areas":
        return Rows(areas=value)  # type: ignore[arg-type]
    if kind == "zones":
        return Rows(zones=value)  # type: ignore[arg-type]
    if kind == "flag":
        return Rows(flag=bool(value))
    if kind == "weekdays":
        return Rows(weekdays=value)  # type: ignore[arg-type]
    if kind == "pweekdays":
        return Rows(opened_weekdays=value)  # type: ignore[arg-type]
    if kind == "bound":
        return Rows(bounds=(value,))  # type: ignore[arg-type]
    assert kind in ("days", "pdays") and isinstance(value, tuple)
    days = tuple((str(op), str(day)) for op, day in value)
    if cond.open:
        if edge is None:
            raise _fail("a day bound whose end is not stated to count or not")
        if edge == "excl":
            days = tuple((_OPEN.get(op, op), day) for op, day in days)
    return Rows(opened=days) if kind == "pdays" else Rows(days=days)


def _rows(conds: list[Cond], edge: str | None) -> Rows:
    rows = ALL
    for c in conds:
        merged = rows.merge(_piece(c, edge))
        if merged is None:
            raise _fail("two different values of one field")
        rows = merged
    return rows


def _measures(heads: list[Head]) -> list[_Measure]:
    out: dict[tuple[str, str | None], _Measure] = {}
    for h in heads:
        m = out.setdefault((h.kind, h.field), _Measure(h.kind, h.field))
        m.sentences.add(h.sentence)
        m.asked = m.asked or h.asked
        m.kept = m.kept or h.kept
        m.refers = m.refers or h.refers
        m.stated = m.stated or h.stated
        m.unit = m.unit and h.unit
    budget, cents = out.get(("sum", "budget")), out.get(("sum", "cents"))
    if budget is not None and cents is not None and cents.unit:
        # "how many cents" beside the parent amount asks for that amount in its unit.
        budget.sentences |= cents.sentences
        budget.asked = budget.asked or cents.asked
        del out[("sum", "cents")]
    return list(out.values())


def _quantity(m: _Measure, rows: Rows) -> tuple:
    if m.kind == "sum":
        return ("budget",) if m.field == "budget" else ("sum", m.field, rows)
    return (m.kind, rows)


def readings(
    items: Items, r: Release, edge: str | None, tie: tuple[str, str] | None = None
) -> tuple[list[Spec], str]:
    """Every specification the items give evidence for, and why there is none. `edge` is what a
    clarification says about the ends of a day window, `tie` the rule one states for ties."""
    related = isinstance(r, RelatedRelease)
    entity_named = ENT in items.nouns or "entity" in items.each
    levels: list[list[str]] = []
    for b in items.bounds:
        if b.target in ("rows", "days"):
            levels.append(["own"])
        elif b.target == "ref":
            levels.append(["ref"])
        elif b.target == "budget":
            if not related:
                return [], "a parent amount on a release without a parent"
            levels.append(["own"])
        elif b.target in ("units", "cents"):
            levels.append(["own"] if b.summed else ["row", "own"] if entity_named else ["row"])
        else:
            return [], "a bound on a number of entities"
    out: list[Spec] = []
    why = ""
    seen: set[Spec] = set()
    for combo in product(*levels):
        try:
            found = _Assembly(items, r, edge, combo, tie).specs()
        except ValueError as exc:
            why = why or str(exc)
            continue
        for spec in found:
            if spec not in seen:
                seen.add(spec)
                out.append(spec)
        if len(out) > MAX_READINGS:
            return [], "too many readings"
    return out, "" if out else why or "no plan"


class _Assembly:
    def __init__(
        self,
        items: Items,
        r: Release,
        edge: str | None,
        combo: tuple[str, ...],
        tie: tuple[str, str] | None = None,
    ):
        self.items = items
        self.r = r
        self.edge = edge
        self.tie = tie
        self.related = isinstance(r, RelatedRelease)
        self.keeps: list[_Keep] = []
        self.free: list[Cond] = []
        self.zones: list[Cond] = []
        for i, (b, level) in enumerate(zip(items.bounds, combo, strict=True)):
            if level == "row":
                self.free.append(Cond("bound", (b.target, b.op, b.n), b.sentence))
            else:
                self.keeps.append(_Keep(b, i, level))
        for c in items.conds:
            if c.kind in ("zones", "pdays", "pweekdays"):
                # A condition on the parent record: of the scope, never of one quantity.
                self.zones.append(c)
            elif c.owner is None:
                self.free.append(c)
        self.measures = _measures(items.heads)
        self.folded = False
        self.entity_named = ENT in items.nouns or "entity" in items.each
        self.row_evidence = bool(
            ITEM in items.nouns or self.free or any(c.owner is not None for c in items.conds)
        ) or any(m.kind in ("rows", "days") or m.field in ("units", "cents") for m in self.measures)

    def owned(self, index: int) -> list[Cond]:
        return [c for c in self.items.conds if c.owner == index]

    def scope(self, extra: list[Cond] | None = None) -> Rows:
        if self.zones and not self.related:
            raise _fail("a parent region on a release without a parent")
        return _rows([*self.zones, *(extra or [])], self.edge)

    def one(self) -> _Measure:
        if len(self.measures) != 1:
            raise _fail(
                "no quantity is asked for"
                if not self.measures
                else "two quantities and no bound that uses one"
            )
        return self.measures[0]

    def fold(self) -> None:
        """A bound of at least one row is no stage of its own where entities or days are
        counted: its conditions are conditions of what is counted."""
        if not self.keeps or len(self.measures) != 1 or self.measures[0].kind not in ("entities", "days"):
            return
        if not all(
            k.bound.target == "rows" and (k.bound.op, k.bound.n) in (("ge", 1), ("gt", 0)) for k in self.keeps
        ):
            return
        if any(k.bound.refers for k in self.keeps):
            return
        for k in self.keeps:
            self.free += self.owned(k.index)
        self.keeps = []
        self.folded = True

    def specs(self) -> list[Spec]:
        items = self.items
        self.fold()
        joined = any(c.joined for c in items.conds)
        if items.first != items.last:
            raise _fail("a first or a last without the other")
        places = [m for m in self.measures if m.kind in ("areas", "regions")]
        by_day = "day" in items.each
        by_place = bool(items.each & {"area", "region"}) or (
            bool(items.nouns & {AREAN, REGIONN}) and not self.entity_named
        )
        pair = self.pair()
        plain = False
        compared = False
        if (
            items.extremes
            and items.top is None
            and any(m.kind == "sum" and m.field != "budget" and not m.stated for m in self.measures)
        ):
            # "the largest reading count of any station": of one row, or of the station's total?
            raise _fail("an extreme of a field without a word of totalling")
        if by_day and not (items.extremes and not items.diff and not items.first):
            raise _fail("a quantity per day without a largest")
        if items.its and items.top is None:
            raise _fail("rows of a group that no extreme has chosen")
        if items.next:
            found = [self.pause()]
        elif items.lead:
            found = [self.lead()]
        elif items.top is not None:
            found = [self.top()]
        elif items.diff and pair is not None and not items.extremes:
            found = [self.gap(*pair)]
        elif items.diff:
            found = self.spread()
        elif items.first:
            found = [self.span()]
            plain = OPENED not in items.nouns
        elif items.extremes and by_day:
            found = [self.day_peak()]
        elif items.extremes and by_place:
            found = self.place_peak()
        elif items.extremes:
            found = self.peak()
            plain = True
        elif places:
            found = [self.place_count()]
        elif self.keeps and "area" in items.each and not self.entity_named:
            found = self.place_keep()
        elif self.keeps or items.versus:
            found = self.keep()
            plain = compared = True
        else:
            found = [self.scalar()]
            plain = True
        if places and not (found and found[0].result == ("groups",) and found[0].group in ("area", "region")):
            raise _fail("a number of places beside another calculation")
        if items.versus and not compared:
            raise _fail("two quantities compared beside another stage")
        for spec in found:
            if joined and not (spec.group is None and spec.result[0] in ("rows", "sum")):
                raise _fail("states joined by and beside an entity")
            if plain and not (spec.group is None and spec.result[0] == "days"):
                _check_shape(_plain(spec), self.related)
        return found

    def pause(self) -> Spec:
        """The longest run of days between two matching days that follow one another, within one
        entity when the entity is named, otherwise over all rows."""
        items = self.items
        if items.extremes != {"max"} or self.keeps or items.first or items.last or items.top is not None:
            raise _fail("days that follow one another without one longest gap")
        if items.each - {"entity"} or any(m.kind != "days" for m in self.measures):
            raise _fail("a gap between days beside another quantity")
        rows = _rows(self.free, self.edge)
        return Spec(
            self.scope(), "entity" if self.entity_named else None, ("pause", rows), (), ("peak", "max")
        )

    def top(self) -> Spec:
        """The quantity of the one group that holds the largest count, a tie settled by the
        stated rule. The quantity counts or sums rows that the ranking counts too, so a ranking
        without any row gives 0 however a tie among empty groups is read."""
        items = self.items
        group = items.top
        assert group is not None
        if len(items.extremes) != 1 or self.keeps or items.diff or items.first or items.last:
            raise _fail("a top group beside another stage")
        extreme = next(iter(items.extremes))
        if items.each - {group}:
            raise _fail("a top group beside another grouping")
        a, b = items.top_at
        ranked = [h for h in items.heads if not h.asked and a <= h.at < b]
        asked = [h for h in items.heads if h not in ranked]
        if len(ranked) != 1 or len(asked) != 1 or len(items.heads) != 2:
            raise _fail("a top group without one ranking and one quantity")
        rank, result = ranked[0], asked[0]
        counts = ("rows", "entities") if group == "area" else ("rows",)
        by_sum = rank.kind == "sum" and rank.field != "budget" and rank.stated
        if rank.kind not in counts and not by_sum:
            raise _fail("a top group ranked by a quantity that is no count and no sum")
        if extreme == "min" and not by_sum:
            raise _fail("a top group ranked by the smallest count")
        if result.kind not in (*counts, "sum") or result.field == "budget":
            raise _fail("a top group with an unsupported quantity")
        edge_at = max(h.at for h in ranked)
        placed: dict[str, list[Cond]] = dict(rank=[], result=[], scope=[])
        for c in self.free:
            if a <= c.at < b:
                inside = a <= result.at < b
                if c.at > edge_at:
                    placed["rank"].append(c)
                elif inside:
                    placed["result"].append(c)
                else:
                    raise _fail("a condition before a top group it may not belong to")
            elif c.sentence == result.sentence:
                placed["result"].append(c)
            elif c.sentence not in items.cued:
                placed["scope"].append(c)
            else:
                raise _fail("a condition beside a top group it does not belong to")
        rank_rows = _rows(placed["rank"], self.edge)
        rows = _rows(placed["result"], self.edge)
        if rank_rows.merge(rows) != rows:
            raise _fail("a top group whose quantity counts rows its ranking does not count")
        key = "name" if group == "area" else "id"
        if self.tie is None or self.tie[0] != key:
            raise _fail("a top group without a rule for ties")
        if group == "area":
            names = _event(self.r).permitted_areas
            if sorted(names) != sorted(names, key=str.casefold) or not all(n.isascii() for n in names):
                raise _fail("place names whose alphabetical order the plan language does not state")
        quantity = ("sum", result.field, rows) if result.kind == "sum" else (result.kind, rows)
        ranking = ("sum", rank.field, rank_rows) if by_sum else (rank.kind, rank_rows)
        head = ("top", self.tie[1], quantity, extreme) if by_sum else ("top", self.tie[1], quantity)
        return Spec(self.scope(placed["scope"]), group, ranking, (), head)

    def lead(self) -> Spec:
        """The largest count of one place minus the second largest, 0 when two share the
        largest; every permitted place takes part, one without rows with 0."""
        items = self.items
        if items.extremes != {"max"} or self.keeps or items.first or items.last or items.versus:
            raise _fail("a lead over the second beside another stage")
        if "area" not in items.each and AREAN not in items.nouns or items.each - {"area"}:
            raise _fail("a lead over the second without one place noun")
        m = self.one()
        if m.kind not in ("rows", "entities"):
            raise _fail("a lead over the second of a quantity that is no count")
        rows = _rows(self.free, self.edge)
        if rows.areas is not None:
            raise _fail("a place inside a lead over the second")
        return Spec(self.scope(), "area", _quantity(m, rows), (), ("lead",))

    def pair(self) -> tuple[str, Cond, Cond] | None:
        """Two single places of one kind, named apart: the two sides of a difference."""
        for kind, pool in (("areas", self.free), ("zones", self.zones), ("states", self.free)):
            found = [c for c in pool if c.kind == kind]
            if len(found) == 2 and all(isinstance(c.value, frozenset) and len(c.value) == 1 for c in found):
                if found[0].value != found[1].value:
                    return kind, found[0], found[1]
        return None

    def gap(self, kind: str, first: Cond, second: Cond) -> Spec:
        """The quantity of the place named first minus that of the place named second."""
        items = self.items
        if self.keeps or items.each - {"area", "region"} or items.first:
            raise _fail("a difference of two places beside another stage")
        m = self.one()
        if m.kind not in ("rows", "sum", "entities") or m.field == "budget":
            raise _fail("a difference of two places of an unsupported quantity")
        if ENT in items.nouns and m.kind != "entities":
            raise _fail("a difference of two places beside the entity")
        rest = [c for c in self.free if c is not first and c is not second]
        zones = [c for c in self.zones if c is not first and c is not second]
        if zones and not self.related:
            raise _fail("a parent region on a release without a parent")
        rows = _rows(rest, self.edge)
        if (kind == "areas" and rows.areas is not None) or (kind == "zones" and zones):
            raise _fail("a third place beside a difference of two")
        if kind == "states" and (rows.states is not None or rows.no_states):
            raise _fail("a third state beside a difference of two")
        a, b = (next(iter(c.value)) for c in (first, second))  # type: ignore[call-overload]
        return Spec(_rows(zones, self.edge), None, None, (), ("gap", m.kind, m.field, rows, kind, a, b))

    def day_peak(self) -> Spec:
        items = self.items
        if items.extremes != {"max"} or self.keeps or items.each != {"day"}:
            raise _fail("a quantity per day that is no largest count")
        m = self.one()
        if m.kind not in ("rows", "entities"):
            raise _fail("a largest per day of a quantity that is no count")
        return Spec(self.scope(), "day", _quantity(m, _rows(self.free, self.edge)), (), ("peak", "max"))

    def place_peak(self) -> list[Spec]:
        items = self.items
        area = "area" in items.each or AREAN in items.nouns
        region = "region" in items.each or REGIONN in items.nouns
        if len(items.extremes) != 1 or self.keeps or area == region or self.entity_named:
            raise _fail("an extreme over places without one extreme and one place noun")
        m = self.one()
        if m.kind not in ("rows", "sum", "entities") or (m.field == "budget" and not region):
            raise _fail("an extreme over places of an unsupported quantity")
        rows = _rows(self.free, self.edge)
        if m.field == "budget" and rows != ALL:
            raise _fail("a parent amount with row conditions")
        spec = Spec(self.scope(), "area" if area else "region", _quantity(m, rows), (), ("spread",))
        _check_shape(spec, self.related)
        extreme = next(iter(items.extremes))
        peak = Spec(spec.scope, spec.group, spec.measure, (), ("peak", extreme))
        if extreme == "max" and m.kind != "sum":
            return [peak]  # no count is below zero, so an empty place never changes the largest
        return [peak, _present(peak)] if area else [peak]

    def place_count(self) -> Spec:
        """The permitted areas whose quantity meets one bound. A place without any row has a
        quantity of zero, so the bound must be one that zero fails."""
        items = self.items
        others = [m for m in self.measures if m.kind not in ("areas", "regions")]
        if any(m.kind == "regions" for m in self.measures) or self.entity_named:
            raise _fail("a number of places beside another quantity")
        if len(self.keeps) != 1 or items.each - {"area"}:
            raise _fail("a number of places without one bound")
        k = self.keeps[0]
        b = k.bound
        if _CMP[b.op](0, b.n):
            raise _fail("a number of places with a bound that an empty place meets")
        rows = _rows([*self.owned(k.index), *self.free], self.edge)
        if rows.areas is not None:
            raise _fail("a place inside a number of places")
        if k.mode == "ref":
            if len(others) != 1 or others[0].kind not in ("rows", "sum") or others[0].field == "budget":
                raise _fail("a bound on a total that is not defined")
            if b.unit is not None and b.unit != others[0].field:
                raise _fail("a bound in another unit than its total")
            quantity = _quantity(others[0], rows)
        elif others or b.target not in ("rows", "units", "cents") or b.refers:
            raise _fail("a number of places with an unsupported bound")
        else:
            quantity = ("rows", rows) if b.target == "rows" else ("sum", b.target, rows)
        return Spec(self.scope(), "area", None, ((quantity, b.op, b.n),), ("groups",))

    def place_keep(self) -> list[Spec]:
        """The permitted areas kept by bounds on their own counts or totals, then a count or a
        sum over the rows of the kept areas. An area without any row adds nothing to it, whether
        its bound holds or not."""
        if self.items.each != {"area"} or self.items.versus:
            raise _fail("places kept by a bound beside another grouping")
        out = []
        for scope, keeps, rows, m in self.placed(peak=False):
            if m.kind not in ("rows", "sum") or m.field == "budget":
                raise _fail("places kept by a bound with an unsupported quantity")
            if any(q[0] not in ("rows", "sum") for q, _, _ in keeps):
                raise _fail("places kept by an unsupported bound")
            if scope.areas is not None or any(q[-1].areas is not None for q, _, _ in keeps):
                raise _fail("a place inside the bound that keeps places")
            if rows.areas is not None:
                raise _fail("a place inside the rows of kept places")
            out.append(Spec(scope, "area", None, keeps, _quantity(m, rows)))
        return out

    def spread(self) -> list[Spec]:
        items = self.items
        if items.extremes != {"max", "min"} or items.first or self.keeps:
            raise _fail("a difference that is no spread of a largest and a smallest")
        area = "area" in items.each or AREAN in items.nouns
        region = "region" in items.each or REGIONN in items.nouns
        m = self.one()
        rows = _rows(self.free, self.edge)
        if not area and not region and self.entity_named:
            # The largest minus the smallest quantity of one entity.
            if self.related or m.kind not in ("rows", "sum") or m.field == "budget":
                raise _fail("a spread across entities that the plan language does not state")
            spec = Spec(self.scope(), "entity", _quantity(m, rows), (), ("spread",))
            return [spec] if rows == ALL else [spec, _present(spec)]
        if area == region or "entity" in items.each:
            raise _fail("a spread without one place noun")
        if m.kind == "days":
            raise _fail("a spread of days")
        quantity = _quantity(m, rows)
        if ENT in items.nouns and m.kind != "entities" and quantity != ("budget",):
            raise _fail("a spread across places beside the entity")
        if quantity == ("budget",) and rows != ALL:
            raise _fail("a parent amount with row conditions")
        if m.kind == "entities" and region and not self.row_evidence:
            quantity = ("parents",)
        spec = Spec(self.scope(), "area" if area else "region", quantity, (), ("spread",))
        _check_shape(spec, self.related)
        # A place without any row: it counts zero, or it takes no part. Both are plans; a
        # clarification that names the zero keeps the first only.
        return [spec, _present(spec)] if area else [spec]

    def span(self) -> Spec:
        items = self.items
        if any(m.kind != "days" for m in self.measures) or self.keeps:
            raise _fail("a first and a last day beside another quantity")
        if OPENED in items.nouns:
            if not self.related or self.free or items.extremes or items.each or ITEM in items.nouns:
                raise _fail("a span of parent days beside rows")
            return Spec(self.scope(), None, None, (), ("pspan",))
        rows = _rows(self.free, self.edge)
        if items.extremes:
            if len(items.extremes) != 1 or not self.entity_named or items.each & {"area", "region"}:
                raise _fail("a span peak without one extreme and the entity")
            return Spec(self.scope(), "entity", ("span", rows), (), ("peak", next(iter(items.extremes))))
        if items.each:
            raise _fail("a span per group without an extreme")
        return Spec(self.scope(), None, None, (), ("span", rows))

    def peak(self) -> list[Spec]:
        items = self.items
        if len(items.extremes) != 1 or not self.entity_named or items.each & {"area", "region"}:
            raise _fail("an extreme without the entity it is taken over")
        extreme = next(iter(items.extremes))
        out = []
        for scope, keeps, rows, m in self.placed(peak=True):
            if m.kind == "entities":
                raise _fail("a peak of entities")
            quantity = _quantity(m, rows)
            out.append(Spec(scope, "entity", quantity, keeps, ("peak", extreme)))
            both = scope.merge(rows)
            empty = self.related or both != ALL
            if empty and quantity != ("budget",) and (extreme == "min" or m.kind == "sum"):
                # An entity without any matching row: its zero takes part, or it does not.
                some = (("rows", rows), "ge", 1)
                out.append(Spec(scope, "entity", quantity, (*keeps, some), ("peak", extreme)))
        return out

    def keep(self) -> list[Spec]:
        items = self.items
        if not self.entity_named or items.each & {"area", "region"}:
            raise _fail("a bound on a total without the entity it is taken over")
        out = []
        for scope, keeps, rows, m in self.placed(peak=False):
            if m.kind == "entities":
                result: tuple = ("groups",)
            elif m.kind == "days":
                raise _fail("days of kept entities")
            else:
                result = _quantity(m, rows)
                if result == ("budget",) and rows != ALL:
                    raise _fail("a parent amount with row conditions")
            out.append(Spec(scope, "entity", None, keeps, result))
        return out

    def placed(self, peak: bool) -> list[tuple[Rows, tuple, Rows, _Measure]]:
        """Every placement of the free conditions: (scope, keeps, rows of the result, result)."""
        refs = [k for k in self.keeps if k.mode == "ref"]
        measures = list(self.measures)
        defined: _Measure | None = None
        if refs or any(v.left == ("ref",) for v in self.items.versus):
            # A number of entities is never the total a bound points back to.
            named = [m for m in measures if not m.asked and m.kind != "entities"] or [
                m for m in measures if m.kind != "entities"
            ]
            if len(named) != 1 or named[0].kind == "entities":
                raise _fail("a bound on a total that is not defined")
            defined = named[0]
            for k in refs:
                unit = k.bound.unit
                if unit is not None and unit != ("cents" if defined.field == "budget" else defined.field):
                    raise _fail("a bound in another unit than its total")
        if peak and defined is not None and len(measures) == 1:
            result = defined  # the peak of the quantity that is also bounded
        else:
            rest = [m for m in measures if m is not defined]
            if len(rest) != 1:
                raise _fail("no quantity is asked for" if not rest else "two quantities are asked for")
            result = rest[0]
        # Slots a free condition can belong to, by the sentences of their heads.
        slots: list[tuple[str, set[int]]] = []
        if defined is not None and defined is not result:
            slots.append(("defined", defined.sentences))
        if result.kind != "entities":
            slots.append(("result", result.sentences))
        own = [k for k in self.keeps if k.mode == "own"]
        for k in own:
            slots.append((f"keep{k.index}", {k.bound.sentence}))
        for j, v in enumerate(self.items.versus):
            if v.left != ("ref",):
                slots.append((f"versus{j}", {v.sentence}))
        options: list[list[str]] = []
        for c in self.free:
            here = [name for name, where in slots if c.sentence in where]
            if not here:
                if c.sentence in self.items.cued:
                    raise _fail("a condition beside a bound or a count it does not belong to")
                here = ["scope"]
            options.append(here)
        out = []
        why: ValueError | None = None
        for choice in product(*options):
            try:
                out.append(self.placement(choice, defined, result))
            except ValueError as exc:
                why = why or exc
        if not out:
            raise why or _fail("no placement")
        return out

    def placement(
        self, choice: tuple[str, ...], defined: _Measure | None, result: _Measure
    ) -> tuple[Rows, tuple, Rows, _Measure]:
        at: dict[str, list[Cond]] = {}
        for c, name in zip(self.free, choice, strict=True):
            at.setdefault(name, []).append(c)
        scope = self.scope(at.get("scope"))
        base = _rows(at.get("defined", []), self.edge) if defined is not None else ALL
        if defined is result:
            base = _rows(at.get("result", []), self.edge)
        keeps = []
        for k in self.keeps:
            b = k.bound
            if k.mode == "ref":
                assert defined is not None
                quantity = _quantity(defined, base)
            else:
                rows = _rows([*self.owned(k.index), *at.get(f"keep{k.index}", [])], self.edge)
                if b.refers:
                    if defined is None:
                        raise _fail("rows named before without a quantity before")
                    merged = rows.merge(base)
                    if merged is None:
                        raise _fail("two different values of one field")
                    rows = merged
                if b.target == "budget":
                    quantity = ("budget",)
                elif b.target in ("rows", "days"):
                    quantity = (b.target, rows)
                else:
                    quantity = ("sum", b.target, rows)
            keeps.append((quantity, b.op, b.n))
        for j, v in enumerate(self.items.versus):
            extra = [*at.get(f"versus{j}", []), *(self.items.conds[k] for k in v.conds)]
            sides = tuple(self.side(x, extra, defined, base) for x in (v.left, v.right))
            keeps.append((("versus", *sides), v.op, 0))
        rows = base if defined is result else _rows(at.get("result", []), self.edge)
        if result.refers and defined is not None and defined is not result:
            merged = rows.merge(base)
            if merged is None:
                raise _fail("two different values of one field")
            rows = merged
        return scope, tuple(keeps), rows, result

    def side(self, what: tuple, extra: list[Cond], defined: _Measure | None, base: Rows) -> tuple:
        """One side of two compared quantities, as a measure."""
        if what[0] == "rows":
            return ("rows", _rows([self.items.conds[what[1]], *extra], self.edge))
        if what[0] == "sum":
            return ("sum", what[1], _rows(extra, self.edge))
        if what[0] == "budget":
            if not self.related:
                raise _fail("a parent amount on a release without a parent")
            return ("budget",)
        if defined is None or defined.kind not in ("rows", "sum") or defined.field == "budget":
            raise _fail("a comparison with a total that is not defined")
        return _quantity(defined, base)

    def scalar(self) -> Spec:
        if self.items.each:
            raise _fail("a quantity per group without a bound, an extreme or a spread")
        m = self.one()
        if m.kept or m.refers:
            raise _fail("kept entities or rows named before, and nothing before")
        rows = _rows(self.free, self.edge)
        if m.kind == "sum" and m.field == "budget":
            if rows != ALL:
                raise _fail("a parent amount with row conditions")
            return Spec(self.scope(), "entity", None, (), ("budget",))
        if m.kind == "entities" and self.related and not self.row_evidence:
            return Spec(self.scope(), "entity", None, (), ("groups",))
        if m.kind == "entities" and not self.folded and (rows.no_states or rows.flag is False):
            # "batches whose treatments are not Fixed": some row, or every row?
            raise _fail("a negated condition beside a count of entities")
        if m.kind == "sum" and m.field == "budget" and not self.related:
            raise _fail("a parent amount on a release without a parent")
        return Spec(self.scope(), None, None, (), _quantity(m, rows))


def _event(r: Release):
    return r.detail if isinstance(r, RelatedRelease) else r


def _plain(spec: Spec) -> Spec:
    """The specification without its bounds that compare two quantities."""
    return Spec(
        spec.scope, spec.group, spec.measure, tuple(k for k in spec.keeps if k[0][0] != "versus"), spec.result
    )


def _present(spec: Spec) -> Spec:
    """The same spread or peak over the groups that have at least one matching row only."""
    return Spec(spec.scope, spec.group, spec.measure, spec.keeps, (*spec.result, "present"))


def absolute(spec: Spec) -> bool:
    """Whether a difference of two is taken without its sign."""
    return spec.result[0] == "gap" and spec.result[7:8] == ("abs",)


def unsigned(spec: Spec) -> Spec:
    """The same difference of two, without its sign."""
    return Spec(spec.scope, spec.group, spec.measure, spec.keeps, (*spec.result[:7], "abs"))


def fills(spec: Spec) -> bool:
    """Whether a group without any matching row takes part with zero."""
    head = spec.result
    if head[-1] == "present":
        return False
    if head[0] == "peak" and spec.group == "entity" and spec.measure is not None:
        rows = spec.measure[-1] if isinstance(spec.measure[-1], Rows) else None
        return (("rows", rows), "ge", 1) not in spec.keeps
    return True


def unstated(spec: Spec) -> bool:
    """Whether the plan gives an empty parent region a zero that only a clarification can state:
    across regions there is no plan that leaves an empty region out."""
    head = spec.result
    if spec.group != "region" or head[0] not in ("spread", "peak"):
        return False
    signed = spec.measure is not None and spec.measure[0] in ("sum", "budget")
    return signed or head != ("peak", "max")


def lower(spec: Spec, r: Release) -> dict:
    """The typed plan of one specification. Distinct days over all rows are stated here; every
    other shape is lowered as the staged reader lowers it."""
    for m in [spec.measure, spec.result, *(k[0] for k in spec.keeps)]:
        if m is not None and m[0] in ("budget", "parents", "wait") and not isinstance(r, RelatedRelease):
            raise ValueError("a parent quantity on a release without a parent")
    every = _all_rows(spec)
    if any(rows.opened or rows.opened_weekdays is not None for rows in every[1:]):
        raise ValueError("a day of the parent inside a quantity")
    low = span_staged_plan._Lower(spec, r)
    head = spec.result
    if head[0] in ("top", "pspan") and (spec.scope.opened or spec.scope.opened_weekdays is not None):
        raise ValueError("a day of the parent beside a shape that does not state it")
    if head[0] == "top":
        return _lower_top(spec, r, low)
    if head[0] == "lead":
        require(spec.group == "area" and spec.measure is not None and spec.measure[0] in ("rows", "entities"))
        assert spec.measure is not None
        second = ["if", ["null", "v2"], 0, "v2"]
        steps = [
            ["group", ["area"], {"v0": low._area_aggregate(spec.measure)}],
            ["window", [], {"v1": ["max", "v0"]}],
            [
                "group",
                [],
                {
                    "v2": ["max", ["if", ["lt", "v0", "v1"], "v0"]],
                    "v3": ["count_if", ["eq", "v0", "v1"]],
                    "v4": ["max", "v1"],
                },
            ],
            ["derive", {"v5": ["if", ["ge", "v3", 2], 0, ["sub", "v4", second]]}],
        ]
        return low.envelope(steps, ["sum", "v5"], None, False)
    if spec.measure is not None and spec.measure[0] == "pause":
        test = low.test(spec.measure[1], True)
        steps = [] if test is None else [["filter", test]]
        steps += [
            ["window", ["entity"] if spec.group == "entity" else [], {"v0": ["lag", "day", 1]}],
            ["derive", {"v1": ["days", "v0", "day"]}],
            ["group", [], {"v2": ["max", "v1"]}],
        ]
        return low.envelope(steps, ["sum", "v2"], None, False)
    if spec.group is None and head[0] == "days":
        test = low.test(head[1], True)
        steps: list = [] if test is None else [["filter", test]]
        return low.envelope(steps, ["distinct", "day"], None, False)
    if spec.group is None and head[0] == "gap":
        kind, name, rows, place, a, b = head[1:7]
        sides = []
        for value in (a, b):
            side = rows.merge(_only(place, value))
            require(side is not None)
            assert side is not None
            sides.append(low._area_aggregate((kind, side) if kind != "sum" else (kind, name, side)))
        steps: list = [
            ["group", [], {"v0": sides[0], "v1": sides[1]}],
            ["derive", {"v2": ["sub", "v0", "v1"]}],
        ]
        if absolute(spec):
            steps.append(["derive", {"v3": ["if", ["lt", "v2", 0], ["sub", 0, "v2"], "v2"]}])
        return low.envelope(steps, ["sum", "v3" if absolute(spec) else "v2"], None, False)
    if spec.group is None and head[0] == "pspan":
        require(isinstance(r, RelatedRelease))
        steps = []
        if spec.scope.zones is not None:
            steps.append(["filter", span_staged_plan._member("region", "zone", spec.scope.zones)])
        steps += [
            ["group", [], {"v0": ["min", "opened"], "v1": ["max", "opened"]}],
            ["derive", {"v2": ["days", "v0", "v1"]}],
        ]
        return dict(steps=steps, result=["sum", "v2"], grain="parent")
    if spec.group == "day":
        assert spec.measure is not None
        steps = [
            ["group", ["day"], {"v0": low._area_aggregate(spec.measure)}],
            ["group", [], {"v1": ["max", "v0"]}],
        ]
        return low.envelope(steps, ["sum", "v1"], None, False)
    if head[-1] == "present" or (spec.group == "entity" and head[0] == "spread"):
        assert spec.measure is not None
        require(
            spec.group in ("area", "entity")
            and not (spec.group == "entity" and isinstance(r, RelatedRelease))
        )
        outputs = {"v0": low._area_aggregate(spec.measure)}
        steps = [["group", [spec.group], outputs]]
        if head[-1] == "present":
            outputs["v1"] = span_staged_plan._aggregate("rows", "", low.test(spec.measure[-1], True))
            steps.append(["filter", ["ge", "v1", 1]])
        steps.append(["group", [], {"v2": ["max", "v0"], "v3": ["min", "v0"]}])
        if head[0] == "spread":
            steps.append(["derive", {"v4": ["sub", "v2", "v3"]}])
            return low.envelope(steps, ["sum", "v4"], None, False)
        return low.envelope(steps, ["sum", "v2" if head[1] == "max" else "v3"], None, False)
    if spec.group in ("area", "region") and head[0] == "peak":
        plan = span_staged_plan.lower(Spec(spec.scope, spec.group, spec.measure, (), ("spread",)), r)
        name, gap = next(iter(plan["steps"][-1][1].items()))
        side = gap[1] if head[1] == "max" else gap[2]
        if isinstance(side, str):
            return dict(plan, steps=plan["steps"][:-1], result=["sum", side])
        return dict(plan, steps=[*plan["steps"][:-1], ["derive", {name: side}]])
    if spec.group == "area" and head == ("groups",):
        ((quantity, op, n),) = spec.keeps
        steps = [["group", ["area"], {"v0": low._area_aggregate(quantity)}], ["filter", [op, "v0", n]]]
        return low.envelope(steps, ["count"], None, False)
    if spec.group == "area" and head[0] in ("rows", "sum"):
        outputs: dict[str, list] = {}
        tests: list = []
        for quantity, op, n in spec.keeps:
            name = low.name()
            outputs[name] = low._area_aggregate(quantity)
            tests.append([op, name, n])
        value = low.name()
        outputs[value] = low._area_aggregate(head)
        steps = [["group", ["area"], outputs], ["filter", span_staged_plan._conj(tests)]]
        return low.envelope(steps, ["sum", value], None, False)
    if spec.group == "entity" and any(k[0][0] == "versus" for k in spec.keeps):
        return _lower_versus(spec, r)
    return span_staged_plan.lower(spec, r)


def _only(place: str, value: str) -> Rows:
    """The rows of one side of a difference of two."""
    if place == "areas":
        return Rows(areas=frozenset({value}))
    if place == "zones":
        return Rows(zones=frozenset({value}))
    return Rows(states=frozenset({value}))


def _lower_versus(spec: Spec, r: Release) -> dict:
    """One row per entity with both compared quantities, and a filter that compares them. The
    other bounds, the grouping and the result are lowered as for every kept entity."""
    low = span_staged_plan._Lower(_plain(spec), r)
    tests: list = []
    for measure, op, _ in spec.keeps:
        if measure[0] != "versus":
            continue
        sides = ["budget" if side == ("budget",) else low.plain(side, False) for side in measure[1:]]
        require(sides[0] != sides[1])
        tests.append([op, *sides])
    plan = low.entity()
    steps = list(plan["steps"])
    at = 0 if isinstance(r, RelatedRelease) else 1
    if at < len(steps) and steps[at][0] == "filter":
        guard = steps[at][1]
        steps[at] = [
            "filter",
            span_staged_plan._conj([*(guard[1:] if guard[0] == "and" else [guard]), *tests]),
        ]
    else:
        steps.insert(at, ["filter", span_staged_plan._conj(tests)])
    return dict(plan, steps=steps)


def _lower_top(spec: Spec, r: Release, low: span_staged_plan._Lower) -> dict:
    """One row per group with its ranking count and its quantity; the largest count over all
    groups; among the groups that hold it, the first or last key; the quantity of that group. A
    largest count of zero selects no group."""
    way, quantity = spec.result[1], spec.result[2]
    extreme = spec.result[3] if len(spec.result) > 3 else "max"
    group = spec.group
    assert group is not None and spec.measure is not None
    by_sum = spec.measure[0] == "sum"
    pick = "min" if way == "asc" else "max"
    steps: list = []
    present = ""
    if isinstance(r, RelatedRelease) and group == "entity":
        if spec.scope.zones is not None:
            steps.append(["filter", span_staged_plan._member("region", "zone", spec.scope.zones)])
        rank = low.plain(spec.measure, False)
        value = low.plain(quantity, False)
        require(rank != value)
        if by_sum:
            present = low.plain(("rows", spec.measure[-1]), False)
    else:
        rank, value = low.name(), low.name()
        outputs = {rank: low._area_aggregate(spec.measure), value: low._area_aggregate(quantity)}
        if by_sum:
            present = low.name()
            outputs[present] = low._area_aggregate(("rows", spec.measure[-1]))
        steps.append(["group", [group], outputs])
    high, chosen = low.name(), low.name()
    # A group takes part when it has a row the ranking reads: a count of 1 or more.
    part = ["ge", present if by_sum else rank, 1]
    steps += [
        ["window", [], {high: [extreme, ["if", part, rank]] if by_sum else ["max", rank]}],
        ["window", [], {chosen: [pick, ["if", ["and", ["eq", rank, high], part], group]]}],
        ["filter", ["eq", group, chosen]],
    ]
    parent = isinstance(r, RelatedRelease) and group == "entity"
    return low.envelope(steps, ["sum", value], "parent" if parent else None, parent)


def _all_rows(spec: Spec) -> list[Rows]:
    out = [spec.scope]
    measures = [spec.measure, spec.result, *(k[0] for k in spec.keeps)]
    if spec.result[0] == "top":
        measures.append(spec.result[2])
    for m in measures:
        out += [x for part in _flat(m) for x in part if isinstance(x, Rows)]
    return out


def _flat(m: tuple | None) -> list[tuple]:
    """A measure as the measures it holds: both sides of two compared quantities, or itself."""
    if m is None:
        return []
    return [m[1], m[2]] if m[0] == "versus" else [m]


def _unit(m: tuple) -> str:
    kind = m[0]
    if kind == "gap":
        return str(m[2]) if m[1] == "sum" else str(m[1])
    if kind == "pspan":
        return "span"
    if kind == "sum":
        return str(m[1])
    if kind in ("groups", "groups_with", "parents", "entities"):
        return "entities"
    if kind in ("span", "wait", "pause"):
        return "span"
    return str(kind)


def view(spec: Spec, r: Release) -> View:
    """What the specification computes, for the clarifications."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    head = spec.result
    if head[0] == "peak":
        shape = "peak"
    elif head[0] == "top":
        shape = "top"
    elif head[0] == "spread":
        shape = "spread"
    elif head[0] == "lead":
        shape = "lead"
    elif head[0] == "gap":
        shape = "gap"
    else:
        shape = "scalar" if spec.group is None else "keep"
    quantity = spec.measure if head[0] in ("peak", "spread", "lead") and spec.measure is not None else head
    if head[0] == "top":
        quantity = head[2]
    unit = "places" if spec.group in ("area", "region") and head == ("groups",) else _unit(quantity)
    pair: tuple[str, ...] = tuple(str(x) for x in head[5:7]) if head[0] == "gap" else ()
    if head[0] == "gap" and head[1] == "sum":
        summed_gap = {str(head[2])}
    else:
        summed_gap = set()
    every = _all_rows(spec)
    bounds: list[tuple[str, str, int]] = []
    summed: set[str] = set()
    additive = True
    held = [spec.measure, spec.result, quantity, *(k[0] for k in spec.keeps)]
    for m in [part for whole in held for part in _flat(whole)]:
        if m[0] == "sum":
            summed.add(str(m[1]))
        elif m[0] == "budget":
            summed.add("budget")
        if m[0] in ("span", "wait", "entities", "pause"):
            additive = False
    versus: list[tuple[str, bool]] = []
    for m, op, n in spec.keeps:
        if m[0] == "versus":
            versus.append((op, ("budget",) in m[1:]))
        else:
            bounds.append((str(m[1]) if m[0] == "sum" else str(m[0]), op, n))
    for rows in every:
        bounds += [("row:" + f, op, n) for f, op, n in rows.bounds]
    return View(
        shape=shape,
        unit=unit,
        group=spec.group,
        additive=additive,
        summed=frozenset(summed | summed_gap),
        bounds=tuple(bounds),
        days=tuple(sorted({d for rows in every for d in rows.days})),
        states=frozenset(pair if head[0] == "gap" and head[4] == "states" else ()).union(
            *((rows.states or frozenset()) | rows.no_states for rows in every)
        ),
        areas=frozenset(pair if head[0] == "gap" and head[4] == "areas" else ()).union(
            *(rows.areas or frozenset() for rows in every)
        ),
        zones=frozenset(pair if head[0] == "gap" and head[4] == "zones" else ()).union(
            *(rows.zones or frozenset() for rows in every)
        ),
        flagged=any(rows.flag is not None for rows in every),
        weekdays=frozenset().union(*(rows.weekdays or frozenset() for rows in every)),
        places=(
            len(event.permitted_areas),
            len(r.permitted_zones) if isinstance(r, RelatedRelease) else 0,
        ),
        minus=pair[1] if pair and not absolute(spec) else None,
        absolute=absolute(spec),
        fills=fills(spec),
        tie=("name" if spec.group == "area" else "id", str(head[1])) if head[0] == "top" else None,
        pair=pair,
        versus=tuple(versus),
        opened_days=tuple(sorted({d for rows in every for d in rows.opened})),
        opened_weekdays=frozenset().union(*(rows.opened_weekdays or frozenset() for rows in every)),
    )


class _Words:
    """The release's own names for one line of plain English."""

    def __init__(self, r: Release):
        e = r.detail if isinstance(r, RelatedRelease) else r
        self.e = e
        self.states = {code: name for name, code in e.states}
        self.field = {"units": e.fields[4], "cents": e.fields[5]}
        self.region = self.opened = ""
        if isinstance(r, RelatedRelease):
            self.field["budget"] = r.parent_fields[2]
            self.region = r.parent_fields[3]
            self.opened = r.parent_fields[1]

    def rows(self, rows: Rows, scope: Rows) -> str:
        both = scope.merge(rows) or rows
        e = self.e
        parts: list[str] = []
        if both.states is not None:
            parts.append(f"{e.fields[3]} is " + " or ".join(self.states[s] for s in sorted(both.states)))
        if both.no_states:
            parts.append(
                f"{e.fields[3]} is not " + " or ".join(self.states[s] for s in sorted(both.no_states))
            )
        if both.flag is not None:
            parts.append(f"{e.fields[8]} is " + ("true" if both.flag else "false"))
        if both.areas is not None:
            parts.append(f"{e.fields[7]} is " + " or ".join(sorted(both.areas)))
        if both.zones is not None:
            parts.append(f"{self.region} is " + " or ".join(sorted(both.zones)))
        if both.weekdays is not None:
            parts.append(
                f"{e.fields[2]} falls on " + " or ".join(_WEEKDAY[d - 1] for d in sorted(both.weekdays))
            )
        parts += [f"{e.fields[2]} {_SYMBOL[op]} {day}" for op, day in both.days]
        parts += [f"{self.field[f]} {_SYMBOL[op]} {n}" for f, op, n in both.bounds]
        if both.opened_weekdays is not None:
            parts.append(
                f"{self.opened} falls on "
                + " or ".join(_WEEKDAY[d - 1] for d in sorted(both.opened_weekdays))
            )
        parts += [f"{self.opened} {_SYMBOL[op]} {day}" for op, day in both.opened]
        name = f"{e.item} rows"
        return name if not parts else f"{name} where " + " and ".join(parts)

    def quantity(self, m: tuple, scope: Rows) -> str:
        e = self.e
        kind = m[0]
        if kind == "rows":
            return "the number of " + self.rows(m[1], scope)
        if kind == "sum":
            return f"the signed sum of {self.field[m[1]]} over " + self.rows(m[2], scope)
        if kind == "entities":
            return f"the number of {e.entity} values with at least one of the " + self.rows(m[1], scope)
        if kind == "days":
            return f"the number of different {e.fields[2]} values of the " + self.rows(m[1], scope)
        if kind == "span":
            return f"the days from the first to the last {e.fields[2]} of the " + self.rows(m[1], scope)
        if kind == "pause":
            return (
                f"the days between two {e.fields[2]} values that follow one another among the "
                + self.rows(m[1], scope)
            )
        if kind == "budget":
            return f"the {self.field['budget']} of the {e.entity}"
        if kind == "versus":
            return f"{self.quantity(m[1], scope)} compared with {self.quantity(m[2], scope)}"
        if kind == "parents":
            return f"the number of {e.entity} rows"
        raise ValueError("Unsupported quantity")


def describe(spec: Spec, r: Release) -> str:
    """One line of plain English that states the whole calculation."""
    w = _Words(r)
    e = w.e
    scope = spec.scope
    head = spec.result
    if head[0] == "gap":
        kind, name, rows, place, a, b = head[1:7]
        column = e.fields[7] if place == "areas" else w.region if place == "zones" else e.fields[3]
        if place == "states":
            a, b = w.states[a], w.states[b]
        quantity = w.quantity((kind, rows) if kind != "sum" else (kind, name, rows), scope)
        text = quantity.removeprefix("the ")
        line = f"{text[:1].upper()}{text[1:]}: the value for {column} {a} minus the value for {column} {b}"
        return line + (", without its sign" if absolute(spec) else "")
    if head[0] == "lead":
        assert spec.measure is not None
        quantity = w.quantity(spec.measure, scope)
        return (
            f"For each {e.fields[7]}: {quantity}; the largest minus the second largest, 0 when two share "
            "the largest"
        )
    if head[0] == "top":
        assert spec.measure is not None
        column = e.fields[7] if spec.group == "area" else e.entity
        order = (
            f"the {'first' if head[1] == 'asc' else 'last'} {column} in alphabetical order"
            if spec.group == "area"
            else f"the {'smallest' if head[1] == 'asc' else 'largest'} {column} identifier"
        )
        size = "smallest" if head[-1] == "min" else "largest"
        among = ", among those with at least one such row" if spec.measure[0] == "sum" else ""
        return (
            f"For the one {column} with the {size} value of {w.quantity(spec.measure, scope)}{among} "
            f"(a tie goes to {order}; 0 when no such row exists): {w.quantity(head[2], scope)}"
        )
    if spec.measure is not None and spec.measure[0] == "pause":
        who = f" of one {e.entity}" if spec.group == "entity" else ""
        return f"Largest value of {w.quantity(spec.measure, scope)}{who}"
    if head[0] == "pspan":
        opened = r.parent_fields[1] if isinstance(r, RelatedRelease) else ""
        where = f" where {w.region} is " + " or ".join(sorted(scope.zones)) if scope.zones is not None else ""
        return f"Days from the first to the last {opened} of the {e.entity} rows{where}"
    if spec.group is None:
        text = w.quantity(head, scope).removeprefix("the ")
        return text[:1].upper() + text[1:]
    if spec.group == "day":
        assert spec.measure is not None
        return f"Largest value on one {e.fields[2]} of {w.quantity(spec.measure, scope)}"
    if spec.group in ("area", "region") and head[0] == "peak":
        assert spec.measure is not None
        place = e.fields[7] if spec.group == "area" else w.region
        size = "Largest" if head[1] == "max" else "Smallest"
        tail = (
            f"only {place} values with at least one such row take part"
            if head[-1] == "present"
            else f"a {place} without any counts 0"
        )
        return f"{size} value, across every permitted {place}, of {w.quantity(spec.measure, scope)}; {tail}"
    if spec.group == "area" and head == ("groups",):
        ((quantity, op, n),) = spec.keeps
        bound = f"{w.quantity(quantity, scope)} {_SYMBOL[op]} {n}"
        return f"How many {e.fields[7]} values there are for which {bound}"
    if head[0] == "spread":
        assert spec.measure is not None
        if spec.group == "entity":
            tail = "; only those with at least one such row take part" if head[-1] == "present" else ""
            return (
                f"Largest minus smallest, across each {e.entity}, of {w.quantity(spec.measure, scope)}{tail}"
            )
        place = e.fields[7] if spec.group == "area" else w.region
        tail = (
            f"only {place} values with at least one such row take part"
            if head[-1] == "present"
            else f"a {place} without any counts 0"
        )
        return (
            f"Largest minus smallest, across every permitted {place}, of "
            f"{w.quantity(spec.measure, scope)}; {tail}"
        )
    kept = " and ".join(
        f"{w.quantity(m[1], scope)} {_SYMBOL[op]} {w.quantity(m[2], scope)}"
        if m[0] == "versus"
        else f"{w.quantity(m, scope)} {_SYMBOL[op]} {n}"
        for m, op, n in spec.keeps
    )
    region = ""
    if scope.zones is not None:
        region = f"{w.region} is " + " or ".join(sorted(scope.zones))
    who = f"each {e.fields[7] if spec.group == 'area' else e.entity}" + (f" where {region}" if region else "")
    among = f"Among {who}" + (f" for which {kept}" if kept else "") + ": "
    if head[0] == "peak":
        assert spec.measure is not None
        size = "largest" if head[1] == "max" else "smallest"
        return among + f"the {size} value of {w.quantity(spec.measure, scope)}"
    if head[0] == "groups":
        return among + f"how many {e.entity} values there are"
    if head[0] == "budget":
        return among + f"the sum of {w.field['budget']}, each {e.entity} once"
    return among + w.quantity(head, scope) + " of those"
