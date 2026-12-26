"""A bounded phrase parser for the span path: typed readings built once, shared by composition
and by the approval of every inherited plan.

Input: the shared reading (span_reader), whose spans are already source-linked to the released
schema. Every value is a released state, place or region (pN), every number has its comparator
and unit (nN), and each clause, the population and the head carry their token offsets.

The parse is a small chart over those spans:

1. Each span gets its compatible typed fragments. A qualifying clause becomes one closed program
   test of its kind (count, distinct count, total or per-event amount, parent amount, existence,
   absence, comparison, parent region, each with a time-ordered relation where written). The
   head becomes one report (rows, a total of the asked field, entities, the parent amount, or a
   peak of one of them). A span whose wording allows two readings gets both: an amount without
   a total word may bound the entity's total or one event. A span gets no fragment when a
   material word in it has no role. That covers a closed operator cue the fragment does not
   consume, an unplaced value or number, or a gap of the reader. The span is then unsupported
   and the parse says so; nothing is guessed.
2. Fragments are combined by grammatical role (population grain, qualifying tests, report), at
   most MAX_STATES combinations. More is refused as too ambiguous, never truncated.
3. Every complete combination is rendered in the synthesis program language. It passes the
   unchanged pure checks (syntax, meanings, unit, wording, with the opt-in day windows) and the
   unchanged lowering to a typed plan. Plans equal under the scope normal form are one meaning.
   More than MAX_READINGS distinct meanings is ambiguous, and nothing is offered.

What every fragment preserves: the value bindings with their written polarity ("not at Ridge")
and alternatives ("Ridge or Marsh"); each number's unit, comparator and sign; whether a number
bounds each event or a total; the reported measure and its own restrictions; the grain (one row
per entity, or per entity and day where the wording groups by day, with parents kept by the
lowering's parent grain where zero matches can qualify); and a time-ordered clause's direction,
strictness, endpoints, anchor ownership and order.

The readings are used twice, from the question alone:
- composition offers them (after the full verify chain and the guards) when the frame reads
  nothing;
- the guard accepts an inherited plan for the question only when it is equivalent to one of
  them, so the complete normalized predicate of each aggregate (shared terms, signs, units,
  negation) and the retained population are compared exactly. A candidate never proves itself.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.relation_path import _ERRORS
from trial.span_invariants import (
    mixed_day_grain,
    negated_conjunction,
    negated_daily,
    separate_grain,
    universal_days,
)
from trial.span_reader import Clause, Reading, Roles, day_sets_differ, two_grain
from trial.span_scope import equivalent
from trial.synth_check import OUTNUMBER, Rejected, precheck
from trial.synth_ground import (
    CUES,
    DISTINCT,
    EARLIER,
    FEWEST,
    FIRST,
    GREATER,
    GROUPING,
    LAST,
    LATER,
    MOST,
    NEGATION,
    OR,
    SMALLER,
    Grounded,
)
from trial.synth_lower import lower

MAX_ALTERNATIVES = 2  # typed fragments per span
MAX_STATES = 64  # combinations of fragments explored
MAX_READINGS = 6  # distinct checked meanings kept

_DAY = frozenset({"day", "days", "date", "dates"})
# Cue words a clause fragment consumes; any other closed cue in the span has no role here.
# First/last and temporal cues are consumed only by a time-ordered clause.
_CLAUSE_CUES = NEGATION | OR | GREATER | SMALLER | {"than"} | OUTNUMBER
_TIMED_CUES = FIRST | LAST | LATER | EARLIER
_HEAD_CUES = MOST | FEWEST
# Frame stops after which the parser reads the spans itself: a generic unexplained token, or the
# calendar-day grouping the frame does not state. Every other frame refusal names a meaning no
# released form states (an absence over an anchor, a sequence, an unclear time bound, an
# ownership the shared check does not read, a day offset the frame does not place, ranking
# ties, ...) and binds the parser too.
PARSED_AFTER = frozenset({"unexplained-token", "daily-grouping"})


class _Refuse(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Fragment:
    """One typed reading of one span: its offsets, its role and its program text."""

    start: int
    end: int
    role: str  # region, condition or report
    text: str
    evidence: str


@dataclass(frozen=True)
class Parsed:
    texts: tuple[str, ...] = ()  # complete interpretations, rendered and checked
    plans: tuple[dict, ...] = ()  # their lowered plans, one per meaning
    spans: tuple[tuple[Fragment, ...], ...] = ()  # the alternatives of every span
    reason: str = ""  # why nothing is read: empty when at least one meaning is
    states: int = 0  # combinations explored
    grounded: Grounded | None = None  # the grounding the texts are checked against
    rejected: tuple[tuple[str, str], ...] = ()  # (text, stage) of combinations the checks refused


def _p(i: int) -> str:
    return f"p{i}"


def _row(
    g: Grounded,
    values: tuple[int, ...] | frozenset[int],
    negated: tuple[int, ...] | frozenset[int],
    alternatives: tuple[int, ...] | frozenset[int],
    numbers: tuple[int, ...] | frozenset[int] = (),
) -> list[str]:
    """The conjuncts of one row phrase: its values as written and the numbers of each row."""
    parts: list[str] = []
    group = sorted(i for i in values if i in alternatives)
    if len(group) == 1:
        raise _Refuse("alternative-without-partner")
    if group:
        if any(i in negated for i in group):
            raise _Refuse("negated-alternative")
        kinds = {g.values[i - 1].kind for i in group}
        if len(kinds) != 1:
            raise _Refuse("alternatives-of-two-kinds")
        parts.append("(" + " or ".join(_p(i) for i in group) + ")")
    singles = [i for i in sorted(values) if i not in group]
    kinds = [g.values[i - 1].kind for i in singles]
    if "region" in kinds:
        raise _Refuse("region-in-row")  # a parent region restricts parents, never one row
    if len(set(kinds)) != len(kinds):
        # "a Completed and Cancelled operation": pooled or both is not written.
        raise _Refuse("values-of-one-kind")
    for i in singles:
        parts.append(("not " if i in negated else "") + _p(i))
    for m in sorted(numbers):
        b = g.bounds[m - 1]
        if b.unit not in ("cents", "units") or b.window:
            raise _Refuse("row-number-unit")
        parts.append(f"n{m}({b.unit})")
    return parts


def _conj(parts: list[str]) -> str:
    return " and ".join(parts)


def _timed(g: Grounded, c: Clause) -> str:
    """A time-ordered relation of the clause's rows with each entity's anchor event."""
    if c.target_extreme:
        raise _Refuse("target-extreme")  # "their latest X was after ...": not each row's day
    if not c.cue or not c.which:
        raise _Refuse("anchor-without-first-or-last")
    anchor = _conj(_row(g, c.anchor, (), (), c.anchor_rows))
    within = (" within " + " to ".join(f"n{n}" for n in c.windows)) if c.windows else ""
    return f"day{c.cue}{c.which}({anchor}){within}"


def _target(g: Grounded, c: Clause, numbers: tuple[int, ...] = ()) -> str:
    parts = _row(g, c.values, c.negated, c.alternatives, (*c.rows, *numbers))
    if c.timed:
        parts.append(_timed(g, c))
    return _conj(parts)


def _measure(unit: str, row: str) -> str:
    if unit == "rows":
        return f"rows({row})" if row else "rows"
    if unit in ("cents", "units"):
        return f"sum({unit},{row})" if row else f"sum({unit})"
    raise _Refuse("measure-unit")


def clause_fragments(g: Grounded, c: Clause) -> list[str]:
    """The program tests one qualifying clause allows, at most MAX_ALTERNATIVES."""
    if c.kind == "compare":
        if c.timed:
            raise _Refuse("temporal-comparison")
        shared = tuple(i for i in c.values if i not in c.left and i not in c.right)
        left = _conj(_row(g, (*c.left, *shared), c.negated, c.alternatives))
        right = _conj(_row(g, (*c.right, *shared), c.negated, c.alternatives))
        op = ">" if c.direction == "gt" else "<"
        return [f"{_measure(c.unit, left)}{op}{_measure(c.unit, right)}"]
    row = _target(g, c)
    if c.kind == "exists":
        return [f"any({row})"]
    if c.kind == "absent":
        if c.timed:
            raise _Refuse("anchor-under-absence")
        return [f"none({row})"]
    (n,) = c.bounds
    b = g.bounds[n - 1]
    if c.kind == "count":
        return [f"n{n}(rows({row}))" if row else f"n{n}(rows)"]
    if c.kind == "distinct":
        field = {"days": "day", "areas": "area"}[b.unit]
        return [f"n{n}(distinct({field},{row}))" if row else f"n{n}(distinct({field}))"]
    if c.kind == "budget":
        if row:
            raise _Refuse("budget-with-rows")
        return [f"n{n}(budget)"]
    if c.kind == "amount":
        total = f"n{n}({_measure(b.unit, row)})"
        each = f"any({_conj([x for x in (row, f'n{n}({b.unit})') if x])})"
        if c.total:
            return [total]
        if b.each:
            return [each]
        return [total, each]  # the wording allows both: each is checked and kept
    raise _Refuse("clause-kind")


def _report(g: Grounded, roles: Roles, daily: bool) -> str:
    if roles.difference:
        raise _Refuse("difference")  # read by the frame only
    regions = {i for c in roles.clauses if c.kind == "region" for i in c.values}
    values = frozenset(roles.reported - regions)
    if roles.unit == "entities":
        if values or roles.report_bounds or roles.peak:
            raise _Refuse("qualified-entity-head")
        return "distinct(entity)" if daily else "groups"
    if roles.unit == "budget":
        if values or roles.report_bounds or roles.peak or daily:
            raise _Refuse("qualified-budget")
        return "budget"
    row = _conj(_row(g, values, roles.negated, roles.alternatives, roles.report_bounds))
    measure = _measure(roles.unit, row)
    return f"{roles.peak}({measure})" if roles.peak else measure


def _material(g: Grounded, lo: int, hi: int, allowed: frozenset[str], daily: bool) -> None:
    """Every closed operator cue in [lo, hi) must have a role in the span's fragment."""
    t = g.tokens
    at = {k for v in g.values for k in v.at}
    inside = {k for b in g.bounds for k in range(b.start, b.end)}
    for k in range(lo, hi):
        w = t[k]
        if k in at or k in inside or w not in CUES or w in allowed:
            continue
        if daily and (w == "same" or (w in GROUPING and k + 1 < hi and t[k + 1] in _DAY)):
            continue  # the calendar-day grouping the grain states
        raise _Refuse("unread-cue:" + w)


def _spans(g: Grounded, roles: Roles, daily: bool) -> tuple[list[str], list[list[Fragment]]]:
    """(keep stages, fragment alternatives per span) of one reading."""
    keeps: list[str] = []
    spans: list[list[Fragment]] = []
    for c in roles.clauses:
        if c.kind == "region":
            names = [_p(i) for i in c.values]
            negate = bool(c.negated)
            if len(names) == 1:
                text = ("not " if negate else "") + names[0]
                spans.append([Fragment(c.start, c.end, "region", text, "parent region")])
            else:
                joined = " or ".join(names)
                keeps.append(f"not ({joined})" if negate else joined)
            continue
        allowed = _CLAUSE_CUES | (DISTINCT if c.kind == "distinct" else frozenset())
        allowed |= _TIMED_CUES if c.timed else frozenset()
        _material(g, c.start, c.end, frozenset(allowed), daily)
        texts = clause_fragments(g, c)
        if len(texts) > MAX_ALTERNATIVES:
            raise _Refuse("too-many-alternatives")
        # Every operator keeps its one source: the quantifier, each negation's owner, the
        # per-event subject and every number, by token position.
        sources = "; ".join(f"{op}@{k}:{word}" for op, k, word in c.evidence)
        evidence = c.kind + (f" [{sources}]" if sources else "")
        spans.append([Fragment(c.start, c.end, "condition", x, evidence) for x in texts])
    lo, hi = roles.head
    _material(g, lo, hi, frozenset(_HEAD_CUES), daily)
    spans.append([Fragment(lo, hi, "report", _report(g, roles, daily), "asks " + roles.unit)])
    # Every other token (lead words, the entity, clause marks) carries no operator: a closed cue
    # there ("For each fabric batch …") has no role in any fragment, so the parse stops.
    covered = {k for c in roles.clauses for k in range(c.start, c.end)} | set(range(lo, hi))
    for k in range(len(g.tokens)):
        if k not in covered and g.tokens[k] in CUES and not (daily and g.tokens[k] == "same"):
            raise _Refuse("unread-cue:" + g.tokens[k])
    return keeps, spans


def parse(found: Reading, release: Release, daily: bool = False) -> Parsed:
    """The checked typed readings of a qualified question, or the named reason there are none.

    `daily`: the wording groups by calendar day, so the grain is one entity on one day and an
    entity count reports the entities with a qualifying day.
    """
    g, roles = found.grounded, found.roles
    if g is None:
        return Parsed(reason="ground")
    if found.frame is not None:
        return Parsed(reason="frame-read")  # the frame's own readings decide
    if found.reason not in PARSED_AFTER:
        return Parsed(reason="frame:" + found.reason)
    if roles is None:
        return Parsed(reason="unread")
    if not found.qualified:
        return Parsed(reason="not-qualified")
    if roles.gaps:
        return Parsed(reason="gap:" + roles.gaps[0])
    if two_grain(found, daily):
        # Qualified per entity and day, reported over every event: two grains, not one program.
        return Parsed(reason="two-grain-report")
    if day_sets_differ(found, daily):
        return Parsed(reason="day-sets")  # a qualifying clause on another day set
    if universal_days(g.tokens):
        return Parsed(reason="universal-days")  # a condition on every day of a day domain
    if separate_grain(g.tokens):
        return Parsed(reason="separate-grain")  # a peak regrouped away from the population
    if mixed_day_grain(g.tokens):
        return Parsed(reason="day-grain")  # one clause per day, another over all days
    if negated_daily(g.tokens) or negated_conjunction(g.tokens):
        return Parsed(reason="negated-scope")  # a negative over a day domain or a conjunction
    if roles.unit == "budget" and g.dedup == "entities":
        # "Count each work order once" restates that a parent amount is summed once per parent.
        g = replace(g, dedup="")
    try:
        keeps, spans = _spans(g, roles, daily)
    except _Refuse as exc:
        return Parsed(reason=exc.reason, grounded=g)
    states = 1
    for alternatives in spans:
        states *= len(alternatives)
    frozen = tuple(tuple(x) for x in spans)
    if states > MAX_STATES:
        return Parsed(spans=frozen, reason="too-many-states", states=states, grounded=g)
    group = "group entity+day" if daily else "group entity"
    texts: list[str] = []
    plans: list[dict] = []
    rejected: list[tuple[str, str]] = []
    related = isinstance(release, RelatedRelease)
    for combo in product(*frozen):
        tests = [f.text for f in combo if f.role in ("region", "condition")]
        report = next(f.text for f in combo if f.role == "report")
        stages = [f"keep {k}" for k in keeps] + [group]
        if tests:
            stages.append("qualify " + " and ".join(tests))
        stages.append("report " + report)
        text = "; ".join(stages)
        try:
            program, _ = precheck(g, text, windows=True)
            plan = lower(g, program, related, windows=True)
        except Rejected as exc:
            rejected.append((text, exc.stage))
            continue
        except _ERRORS:
            rejected.append((text, "lower"))
            continue
        if any(equivalent(plan, p) for p in plans):
            continue  # the same meaning written another way
        texts.append(text)
        plans.append(plan)
    if not plans:
        stage = rejected[0][1] if rejected else "none"
        return Parsed(
            spans=frozen,
            reason="no-checked-reading:" + stage,
            states=states,
            grounded=g,
            rejected=tuple(rejected),
        )
    if len(plans) > MAX_READINGS:
        return Parsed(spans=frozen, reason="too-many-readings", states=states, grounded=g)
    return Parsed(tuple(texts), tuple(plans), frozen, "", states, g, tuple(rejected))


def summary(parsed: Parsed) -> dict:
    """The audit form: every span's typed alternatives, the readings, and why when none."""
    return dict(
        reason=parsed.reason,
        states=parsed.states,
        readings=list(parsed.texts),
        spans=[
            [dict(start=f.start, end=f.end, role=f.role, text=f.text, evidence=f.evidence) for f in s]
            for s in parsed.spans
        ],
        rejected=[dict(program=t, stage=s) for t, s in parsed.rejected],
    )
