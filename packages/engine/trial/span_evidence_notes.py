"""Clarifications of the evidence reader: remarks that state how to count, never what to count.

A precise question carries remarks about a boundary value, empty sets, repeated rows, ties, signed
amounts and the form of the answer. Such a remark adds nothing to the calculation; it must agree
with it. A unit is read as a clarification only when every one of its words belongs to the closed
vocabulary of one family and it carries that family's marker:

    edge     "500 counts", "exactly zero is not kept", "both days included"
    empty    "if no check qualifies, the answer is 0", "a network with no Drift checks counts as 0"
    repeat   "count each check once", "count rows, not days or batches"
    ties     "if two networks tie for most, use the tied count"
    sign     "credits are negative and lower the total", "credits and zero charges are left out"
    format   "give a whole number of work orders", "in cents"

A release value named in a clarification (a state, a place, a weekday, a day) must be a value of
the calculation itself, so a remark can never add or remove a condition unseen. `agrees` checks a
clarification against the view of one plan; a clarification that does not agree refuses the plan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from trial.span_evidence_terms import ROWID, WDAY, WINDOW, P, Unit
from trial.span_staged_terms import (
    AREA,
    AREAN,
    BAD,
    BUDGET,
    CENTS,
    DATE,
    DAY,
    ENT,
    FLAG,
    FLAGADJ,
    ITEM,
    NUM,
    REGIONN,
    ROW,
    STATE,
    STATUS,
    UNITS,
    UNITW,
    WORD,
    ZONE,
    Tok,
)

_GLUE = frozenset(
    """
    the a an is are was were be been of in it its their they them that this these those as so then
    there at to by for with has have had does do did and or if when where which each every any all
    such same also too just simply still we you our please should must will would thus therefore
    hence note ie eg namely meaning means whose on from into but even though whether either both
    i.e e.g
    """.split()
)
MAX = frozenset("largest biggest highest greatest most maximum max longest top".split())
MIN = frozenset("smallest lowest least fewest minimum min shortest bottom".split())
_NOUNS = (ENT, ITEM, ROW, AREAN, REGIONN, DAY, STATUS)
_MEASURES = (UNITS, CENTS, BUDGET, UNITW)
_VALUES = (STATE, AREA, ZONE, FLAG, FLAGADJ, WDAY, DATE, WINDOW)
_MONEY = frozenset(
    """
    credit credits negative negatives sign signs signed minus refund refunds rebate rebates discount
    discounts reversal reversals deduction deductions
    """.split()
)

_EDGE = frozenset(
    """
    exactly precisely itself alone inclusively exclusively counts count counted included include
    includes inclusive
    including qualifies qualify qualifying kept not excluded exclusive excluding days day dates
    date ends end endpoints bounds boundary boundaries limits limit first last start value total
    net sum one case equal equals exact strictly strict bound threshold out left passes pass meets
    satisfies well enough
    """.split()
)
_EDGE_IN = frozenset(
    """
    inclusively counts count counted included include includes inclusive including qualifies
    qualify kept passes pass meets satisfies
    """.split()
)
_EDGE_OUT = frozenset("excluded exclusive exclusively excluding out".split())
_EMPTY = frozenset(
    """
    no none nothing without empty answer answering result report return give gives giving taking
    total totals sum count
    counts value figure matches match matching qualifies qualify qualifying exists exist remain
    remains left kept found applies apply case zero meets meet condition conditions criteria
    passes pass treated treat taken contributes contribute gets get shows show one single net
    credit rows data set itself yields yield makes make equal identical not survives survive
    satisfies satisfy nobody whatsoever day days
    """.split()
)
_ABSENT = frozenset("no none nothing without empty nobody".split())
_REPEAT = frozenset(
    """
    count counts counted counting once only one several multiple many however per not two three as
    separate separately different values value but regardless how matter single time times appears
    appear appearing repeated repeats repeat duplicate duplicates individually own right more than
    itself never merged merge collapsed collapse belong belongs share shares treated
    toward towards contributes contribute number double day days no
    """.split()
)
_SEVERAL = frozenset("several multiple many repeated repeat duplicate duplicated some two three four".split())
_REPEAT_MARK = frozenset(
    """
    once separately separate individually several multiple repeated repeat repeats duplicate
    duplicates however double
    """.split()
)
_TIES = frozenset(
    """
    tie ties tied share shares shared sharing joint jointly use take report value count total
    figure amount two three several more either not matter matters change changes affect affects
    anything result answer counts once single between among place common whichever only since
    because needed asked wanted equal break broken breaking need no
    """.split()
)
_TIES_MARK = frozenset("tie ties tied share shares shared sharing joint jointly".split())
_SIGN = frozenset(
    """
    add adding added sum summed summing total totals amounts amount value values reduce reduces
    reducing lower lowers lowering subtract subtracts subtracted subtracting decrease decreases
    count counts counted keep kept net offset offsets against charges charge
    debits numbers number cancel out included include stay stays remain remains normally like way
    usual come respect respected taken account toward towards apply applies entries entry figure
    figures down pull pulls bring brings zero
    """.split()
)
_SIGN_OUT = frozenset(
    """
    ignore ignored ignoring exclude excluded excluding left drop dropped skip skipped omit omitted
    disregard disregarded removed remove
    """.split()
)
_FORMAT = frozenset(
    """
    give report return answer express expressed state provide whole number integer single figure
    only one result difference total count plain value numeric final days day calendar
    """.split()
)
_FORMAT_MARK = frozenset(
    "count integer whole single give report return answer express expressed state provide".split()
)
_NEGATIVE = frozenset(
    """
    negative number result answer difference more fewer less larger smaller greater higher lower
    give report return may can could be then exceeds exceed come comes out below zero
    """.split()
)
_CURRENCY = frozenset(
    """
    currency dollars euros pounds units major money terms above below over under more less than
    least most exactly
    """.split()
)
_DECIMAL = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)\.(\d\d)")
_HOLDS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
}


@dataclass(frozen=True)
class Note:
    """One clarification: its family, what it states, and the release values it names."""

    kind: str
    payload: tuple
    values: tuple[Tok, ...] = ()


@dataclass(frozen=True)
class View:
    """What one plan computes, as far as a clarification can speak about it."""

    shape: str  # scalar, keep, peak, spread, gap, top or pause
    unit: str  # rows, entities, places, days, span, units, cents or budget
    group: str | None  # entity, area, region or day
    additive: bool  # the quantity per group is a count or a sum
    summed: frozenset[str]
    bounds: tuple[tuple[str, str, int], ...]  # (what is bounded, comparison, number)
    days: tuple[tuple[str, str], ...]
    states: frozenset[str]
    areas: frozenset[str]
    zones: frozenset[str]
    flagged: bool
    weekdays: frozenset[int]
    places: tuple[int, int]  # permitted areas and permitted regions
    minus: str | None = None  # the place whose quantity is subtracted in a difference of two
    fills: bool = True  # a group without any matching row takes part with zero
    tie: tuple[str, str] | None = None  # how the plan picks one of several top groups
    pair: tuple[str, ...] = ()  # the two values of a difference of two
    # Each comparison of two quantities of one entity: its operator, and whether one of the two
    # is the amount of the parent.
    versus: tuple[tuple[str, bool], ...] = ()
    absolute: bool = False  # a difference of two taken without its sign
    # Bounds on the parent's own day and its weekdays, apart from those on the row day.
    opened_days: tuple[tuple[str, str], ...] = ()
    opened_weekdays: frozenset[int] = frozenset()

    @property
    def every_day(self) -> tuple[tuple[str, str], ...]:
        """The bounds on the row day and on the parent's own day."""
        return (*self.days, *self.opened_days)

    @property
    def every_weekday(self) -> frozenset[int]:
        return self.weekdays | self.opened_weekdays


def _words(toks: tuple[Tok, ...]) -> list[str]:
    return [t.text for t in toks if t.kind == WORD]


def _fits(toks: tuple[Tok, ...], vocabulary: frozenset[str], kinds: tuple[str, ...]) -> bool:
    for t in toks:
        if t.kind == P:
            if t.text not in ",:-(":
                return False
        elif t.kind == WORD:
            if t.text not in vocabulary and t.text not in _GLUE and t.value is None:
                return False
        elif t.kind not in kinds:
            return False
    return True


def _numbers(toks: tuple[Tok, ...]) -> list[int]:
    out: list[int] = []
    for t in toks:
        if t.kind == NUM and isinstance(t.value, int):
            out.append(t.value)
        elif t.kind == WORD and isinstance(t.value, int) and t.text != "one":
            out.append(t.value)
    return out


def _values(toks: tuple[Tok, ...]) -> tuple[Tok, ...]:
    return tuple(t for t in toks if t.kind in _VALUES)


def _first_noun(toks: tuple[Tok, ...]) -> str | None:
    for t in toks:
        if t.kind in (ITEM, ROW, ROWID):
            return "rows"
        if t.kind == ENT:
            return "entities"
        if t.kind in (AREAN, REGIONN):
            return "places"
        if t.kind == DAY or (t.kind == WORD and t.text in ("day", "days")):
            return "days"
    return None


def notes(unit: Unit) -> list[Note]:
    """Every clarification the unit can be read as; empty when it is none."""
    toks = unit.tokens
    if unit.asks and unit.whole:
        return []
    words = _words(toks)
    if not words and not any(t.kind == NUM for t in toks):
        return []
    if any(w in ("how", "what", "which", "who") for w in words):
        return []
    found = (
        _edge(toks),
        _empty(toks),
        _repeat(toks),
        _ties(toks),
        _sign(toks),
        _format(toks),
        _negative(toks),
        _currency(toks),
    )
    return [n for n in found if n]


def _edge(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (*_NOUNS, *_MEASURES, NUM, DATE)
    if not _fits(toks, _EDGE, kinds):
        return None
    words = _words(toks)
    marked = [w for w in words if w in _EDGE_IN or w in _EDGE_OUT or w == "kept"]
    if not marked:
        return None
    turns = sum(w == "not" for w in words) + sum(w in _EDGE_OUT for w in words)
    how = "excl" if turns % 2 else "incl"
    numbers = sorted(set(_numbers(toks)))
    span = "both" in words or any(t.kind == DATE for t in toks)
    daily = any(w in ("days", "day", "dates", "date", "ends", "end", "endpoints") for w in words)
    if span and (daily or any(t.kind == DATE for t in toks)) and "both" in words and not numbers:
        return Note("edge_days", (how,), _values(toks))
    if len(numbers) == 1 and not span:
        return Note("edge", (how, numbers[0]), _values(toks))
    if not numbers and set(words) <= {"inclusive", "exclusive", "inclusively", "exclusively"}:
        return Note("edge_days", ("excl" if words[0].startswith("excl") else "incl",))
    return None


def _empty(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (*_NOUNS, *_MEASURES, STATE, AREA, ZONE, FLAG, FLAGADJ, NUM, DATE, WINDOW)
    if not _fits(toks, _EMPTY, kinds):
        return None
    words = _words(toks)
    numbers = _numbers(toks)
    zeros = [n for n in numbers if n == 0]
    if not zeros:
        return None
    rest = tuple(n for n in numbers if n != 0)
    if "not" in words and "any" not in words and "equal" not in words:
        return None
    absent = next((i for i, t in enumerate(toks) if t.kind == WORD and t.text in _ABSENT), None)
    if absent is None and "not" in words and "any" in words:
        absent = next(i for i, t in enumerate(toks) if t.kind == WORD and t.text == "not")
    credit = "credit" in words
    if absent is not None:
        if len(zeros) != 1 or rest:
            return None
        subject = None
        for t in toks[:absent]:
            if t.kind in (AREAN, REGIONN, ENT):
                subject = {AREAN: "area", REGIONN: "region", ENT: "entity"}[t.kind]
                break
        return Note("empty", (subject, credit), _values(toks))
    if ("equal" in words or "identical" in words) and "all" in words and len(zeros) == 1 and len(rest) <= 1:
        return Note("empty", ("equal", rest[0] if rest else None), _values(toks))
    if "same" in words and _first_noun(toks) == "days" and len(zeros) == 1 and not rest:
        return Note("empty", ("same_day", False), _values(toks))
    return None


def _repeat(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (*_NOUNS, ROWID, STATE, FLAGADJ, WDAY)
    if not _fits(toks, _REPEAT, kinds):
        return None
    words = _words(toks)
    marked = any(w in _REPEAT_MARK for w in words)
    contrast = "not" in words and words[:1] in (["count"], ["counting"])
    if not marked and not contrast:
        return None
    if any(t.kind == NUM for t in toks):
        return None
    unit = _first_noun(toks)
    if unit is None:
        return None
    if "once" in words and unit == "rows" and any(t.kind == ENT for t in toks):
        lead = next(i for i, t in enumerate(toks) if t.kind in (ITEM, ROW, ROWID))
        if lead and toks[lead - 1].kind == WORD and toks[lead - 1].text in _SEVERAL:
            return None  # "several checks of one station count once" counts the station
    return Note("repeat", (unit,), _values(toks))


def _ties(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (*_NOUNS, *_MEASURES)
    if not _fits(toks, _TIES | MAX | MIN, kinds):
        return None
    words = _words(toks)
    if not any(w in _TIES_MARK for w in words):
        return None
    return Note("ties", ())


def _sign(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (*_MEASURES, ITEM, ROW, ENT)
    if not _fits(toks, _SIGN | _SIGN_OUT | _MONEY, kinds):
        return None
    words = _words(toks)
    if not any(w in _MONEY for w in words):
        return None
    if any(t.kind == NUM for t in toks):
        return None
    fields = {
        "units" if t.kind == UNITS or (t.kind == UNITW and t.value == "units") else "money"
        for t in toks
        if t.kind in _MEASURES
    }
    if any(w in _SIGN_OUT for w in words):
        return Note("sign_out", ("zero" in words,))
    if "zero" in words:
        return None
    return Note("sign", (tuple(sorted(fields)),))


def _format(toks: tuple[Tok, ...]) -> Note | None:
    kinds = (ENT, ITEM, ROW, UNITW, UNITS, CENTS, BUDGET)
    if not _fits(toks, _FORMAT, kinds):
        return None
    words = _words(toks)
    named: set[str] = set()
    for t in toks:
        if t.kind == ENT:
            named.add("entities")
        elif t.kind in (ITEM, ROW):
            named.add("rows")
        elif t.kind == UNITW:
            named.add(str(t.value))
        elif t.kind == UNITS:
            named.add("units")
        elif t.kind in (CENTS, BUDGET):
            named.add("cents")
        elif t.kind == WORD and t.text in ("days", "day"):
            named.add("days")
    bare = len(words) <= 2 and words[:1] == ["in"] and len(named) == 1
    if not bare and not any(w in _FORMAT_MARK for w in words):
        return None
    if len(named) > 1 or _numbers(toks):
        return None
    return Note("format", (next(iter(named), None),))


def _negative(toks: tuple[Tok, ...]) -> Note | None:
    if not _fits(toks, _NEGATIVE, (AREA, ZONE, AREAN, REGIONN)):
        return None
    words = _words(toks)
    if "negative" not in words or _numbers(toks):
        return None
    named = [str(t.value) for t in toks if t.kind in (AREA, ZONE)]
    if len(named) > 1 or (named and not ({"more", "larger", "greater", "higher"} & set(words))):
        return None
    return Note("negative", (named[0] if named else None,), _values(toks))


def _currency(toks: tuple[Tok, ...]) -> Note | None:
    amounts = [t for t in toks if t.kind == BAD]
    rest = tuple(t for t in toks if t.kind != BAD)
    if len(amounts) != 1 or not _fits(rest, _CURRENCY, ()) or _numbers(rest):
        return None
    m = _DECIMAL.fullmatch(amounts[0].text)
    if m is None:
        return None
    return Note("currency", (int(m[1].replace(",", "")) * 100 + int(m[2]),))


def agrees(note: Note, view: View) -> bool:
    """Whether one clarification is true of the plan."""
    if not _restated(note.values, view):
        return False
    kind, payload = note.kind, note.payload
    if kind == "edge":
        how, n = payload
        ops = [op for _, op, m in view.bounds if m == n]
        allowed = ("ge", "le", "eq") if how == "incl" else ("gt", "lt", "ne")
        return bool(ops) and all(op in allowed for op in ops)
    if kind == "edge_days":
        allowed = ("ge", "le", "eq") if payload[0] == "incl" else ("gt", "lt")
        return bool(view.every_day) and all(op in allowed for op, _ in view.every_day)
    if kind == "edge_all":
        # "the comparison is strict", "the bounds are inclusive": every bound of the plan.
        allowed = ("ge", "le", "eq") if payload[0] == "incl" else ("gt", "lt", "ne")
        ops = [op for _, op, _ in view.bounds] + [op for op, _ in view.every_day]
        ops += [op for op, _ in view.versus]
        return bool(ops) and all(op in allowed for op in ops)
    if kind == "empty_out":
        subject = payload[0]
        if subject == "rows_without_place":
            return True  # every plan reads the rows of the permitted places only
        if subject == "entity":
            dropped = any(
                not what.startswith("row:") and what != "budget" and not _HOLDS[op](0, n)
                for what, op, n in view.bounds
            )
            # Two counts or sums over no rows are level: a strict comparison of them drops the
            # entity. Against the amount of its parent, zero may hold.
            dropped = dropped or any(not owned and op in ("gt", "lt", "ne") for op, owned in view.versus)
            if view.group is None and view.shape == "scalar" and view.unit == "entities":
                return True  # the entities of the matching rows: one without rows is not among them
            return view.group == "entity" and (dropped or not view.fills)
        return view.group == subject and not view.fills
    if kind == "aside":
        return True  # a remark that states nothing
    if kind == "state_in":
        # "include cancelled tests": true where the plan names no state, or names these too.
        return not view.states or set(payload) <= set(view.states)
    if kind == "restates":
        # "if no station has a total below 0": the bound is one of the plan's own.
        return any((op, n) == payload for _, op, n in view.bounds)
    if kind == "format_floor":
        # A count, a number of days and a largest minus a smallest are never below zero.
        counted = view.unit in ("rows", "entities", "places", "days", "span")
        return view.shape == "spread" or view.absolute or (view.shape != "gap" and counted)
    if kind == "void":
        return _void(note, view)
    if kind == "level":
        # "equal numbers do not count": the comparison of two quantities is strict, or is not.
        allowed = ("gt", "lt") if payload[0] == "excl" else ("ge", "le")
        ops = [op for op, _ in view.versus]
        return bool(ops) and all(op in allowed for op in ops)
    if kind == "fill":
        subject, numbers = payload
        years = {int(day[:4]) for _, day in view.every_day}
        if not set(numbers) <= {n for _, _, n in view.bounds} | years:
            return False
        if subject == "entity":
            return view.group == "entity" and view.additive and view.fills
        return view.group == subject and view.fills or _two_places(subject, view)
    if kind == "unit":
        # "in cents" beside a quantity: the unit of the answer, or of a total the plan sums.
        named = {"cents", "budget"} if payload[0] == "cents" else {payload[0]}
        return bool(named & ({view.unit} | view.summed))
    if kind == "scope":
        return all(_open(dim, view) for dim in payload)
    if kind == "free":
        numbers, fields, sums, counted = payload
        own = {n for _, _, n in view.bounds}
        used = view.summed | {what.removeprefix("row:") for what, _, _ in view.bounds} | {view.unit}
        if "budget" in used:
            used = used | {"cents"}
        if not set(numbers) <= own or not set(fields) <= used or (sums and not view.summed):
            return False
        return all(agrees(Note("repeat", (unit,)), view) for unit in counted)
    if kind == "empty":
        subject, extra = payload
        if subject == "equal":
            count = view.places[1] if view.group == "region" else view.places[0]
            return view.shape == "spread" and extra in (None, count)
        if subject == "same_day":
            return view.unit == "span"
        if extra and not any(
            what in ("cents", "budget") and op in ("lt", "le") and n <= 0 for what, op, n in view.bounds
        ):
            return False  # "no net credit" restates a bound below zero
        if subject in ("area", "region"):
            return view.group == subject and view.fills or _two_places(subject, view)
        if subject == "entity":
            return view.group == "entity" and view.additive and view.fills
        return _nothing(note, view)
    if kind == "repeat":
        unit = payload[0]
        if unit == "rows":
            # True of a count of rows, of a sum over rows, and of an entity kept by either.
            over_rows = view.unit in ("rows", "units", "cents") or any(
                what in ("rows", "units", "cents") for what, _, _ in view.bounds
            )
            return over_rows and view.summed <= {"units", "cents"}
        if unit == "entities" and view.unit == "budget":
            return True  # a parent amount is added once per entity
        return unit == view.unit
    if kind == "ties":
        mode = payload[0] if payload else "use"
        if mode == "use":
            return view.shape in ("peak", "spread")
        if mode == "free":
            return view.shape != "top"
        if mode == "zero":
            return view.shape in ("spread", "gap", "lead")
        return view.shape == "top" and payload[1] is not None and payload[1] == view.tie
    if kind == "sign":
        fields = payload[0]
        if len(payload) > 1:
            return _signed(fields, payload[1], view)
        if "units" in fields and "units" not in view.summed:
            return False
        if "money" in fields or not fields:
            return bool(view.summed & {"cents", "budget"}) or ("units" in fields and bool(view.summed))
        return True
    if kind == "sign_out":
        # True of a plan whose bound on each row lets no amount below zero through (and no
        # amount of zero, when the clause leaves zero out too).
        least = 1 if payload[0] else 0
        return any(
            what == "row:cents" and ((op == "gt" and n >= least - 1) or (op in ("ge", "eq") and n >= least))
            for what, op, n in view.bounds
        )
    if kind == "negative":
        if payload[0] is None and view.shape in ("scalar", "keep", "top"):
            return view.unit in ("cents", "units", "budget")
        return view.shape == "gap" and not view.absolute and payload[0] in (None, view.minus)
    if kind == "currency":
        money = ("cents", "budget", "row:cents")
        return any(what in money and n == payload[0] for what, _, n in view.bounds)
    if kind == "format":
        unit = payload[0]
        if unit is None:
            return True
        if unit == "cents":
            return view.unit in ("cents", "budget")
        if unit == "days":
            return view.unit in ("days", "span")
        return unit == view.unit
    return False


def _two_places(subject: str, view: View) -> bool:
    """Whether the plan is a difference of the quantities of two places of that kind: a place
    without any row adds 0 to its side."""
    places = view.areas if subject == "area" else view.zones
    return view.shape == "gap" and bool(view.pair) and set(view.pair) <= places


def _void(note: Note, view: View) -> bool:
    """Whether the plan gives 0 where the condition of an empty-set rule holds. `none`: nothing
    is there; every number of the condition is a bound of the plan, a difference of two names
    both of its values or neither, and a plan with a bound that zero meets is spoken of without
    any value. `single`: fewer than two are there, which only a plan over the groups that have
    rows, or a span of days, turns into 0."""
    mode, numbers = note.payload
    if mode == "single":
        return (view.shape == "spread" and not view.fills) or view.unit == "span"
    if not set(numbers) <= {n for _, _, n in view.bounds}:
        return False
    return _nothing(note, view)


def _nothing(note: Note, view: View) -> bool:
    """Whether the plan gives 0 when nothing of what a clause names is there. A difference of two
    gives 0 only when both are missing, so the clause names both of its values or neither. A plan
    with a bound that zero meets keeps what has none of a value, so the clause names no value."""
    named = {str(t.value) for t in note.values}
    if view.pair and named & set(view.pair) and not set(view.pair) <= named:
        return False
    met = any(not what.startswith("row:") and _HOLDS[op](0, n) for what, op, n in view.bounds)
    met = met or any(owned or op in ("ge", "le", "eq") for op, owned in view.versus)
    return not (named and met)


def _open(dim: str, view: View) -> bool:
    """Whether the plan puts no condition on one dimension."""
    if dim == "state":
        return not view.states
    if dim == "kind":
        return not view.states and not view.flagged
    if dim == "days":
        return not view.days and not view.weekdays
    if dim == "area":
        return not view.areas and view.group != "area"
    if dim == "zone":
        return not view.zones and view.group != "region"
    if dim == "sign":
        return _signed((), "in", view)
    return not any(what.removeprefix("row:") == dim for what, _, _ in view.bounds)


def _signed(fields: tuple[str, ...], mode: str, view: View) -> bool:
    """Whether amounts below zero take part as they are. `effect`: they lower a total the plan
    sums. `in`: they are not left out, whether the plan sums them or counts their rows."""
    wanted = {"units"} if fields == ("units",) else {"cents", "budget"} if fields == ("money",) else set()
    summed = view.summed & wanted if wanted else view.summed
    meant = wanted or summed or {"cents", "units"}  # the amounts the clause speaks of
    shut = any(
        what in ("row:cents", "row:units") and op in ("gt", "ge", "eq") and n >= 0
        for what, op, n in view.bounds
        if what.removeprefix("row:") in meant
    )
    if shut:
        return False  # a bound on each row leaves amounts below zero out
    return bool(summed) or mode == "in"


def _restated(values: tuple[Tok, ...], view: View) -> bool:
    """Every release value a clarification names is a value of the plan."""
    areas = {str(t.value) for t in values if t.kind == AREA}
    zones = {str(t.value) for t in values if t.kind == ZONE}
    for t in values:
        if t.kind == STATE and t.value not in view.states:
            return False
        if t.kind in (FLAG, FLAGADJ) and not view.flagged:
            return False
        if t.kind == WDAY and not (isinstance(t.value, frozenset) and t.value <= view.every_weekday):
            return False
        if t.kind == DATE and not any(day == t.value for _, day in view.every_day):
            return False
        if t.kind == WINDOW and not (
            isinstance(t.value, tuple) and {("ge", t.value[0]), ("le", t.value[1])} <= set(view.every_day)
        ):
            return False
    if areas and not (areas <= view.areas or len(areas) == view.places[0]):
        return False
    return not zones or zones <= view.zones or len(zones) == view.places[1]
