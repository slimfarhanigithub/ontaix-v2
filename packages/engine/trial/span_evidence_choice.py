"""The candidate reader: every plan of the evidence family that fits the hard evidence of a question.

The strict reader (span_evidence) offers a plan only when it reads every word. This reader keeps
what the strict reader settles and, where it refuses, lists the plans a reader of the question
could still mean, for one bounded choice:

    question
      │ span_evidence.read            single or several: the same plans, rendered here
      │                               refused with absent facts: those facts, no plan
      │ clauses of main content       the strict cut into clarifications and main content;
      │                               a worked example ("checks on 3 and 10 March make a gap of
      │                               7") is left out of the scan
      │ two readings                  every clause; and every clause but the unread ones (a word
      │                               the scan does not read and no quantity of their own)
      │ span_evidence_items.scan      the residual words are ignored
      │ span_evidence_plans.readings  every plan of the family, with both ends of an unstated
      │                               day window and every rule for an unstated tie
      │ hard evidence                 every state, place, parent region, weekday, marker, day,
      │                               number and released field of the main content is used,
      │                               in both readings, unread clauses included
      │ clarifications                each one the strict reader reads must agree with the plan;
      │                               those of repeated rows and signed amounts (PREFERRED) only
      │                               choose among plans, and where no plan agrees they choose
      │                               none out
      │ lower, compile, screen, admit the released compiler and the shared admission
      ▼ merge                         plans with the same typed plan or statement are one
                                      candidate

What "used" means: a state, a place or a parent region is used when the plan restricts rows to it,
names it as one side of a difference, or groups by its kind (a plan per place uses every
permitted place, and their number: "the four dye houses"); a weekday when the plan restricts rows
to it; the marker when the plan restricts rows by it; a day when it is the day of a bound on the
row day; a number when it is the number of a bound; a field when the plan sums it, bounds it or
compares it. 0 and 1 are never required: they are the values of the empty-set rule and of "at
least one", which the family folds into the condition of what it counts. The numbers of an aside
are not required either: a clause that, read alone, holds no quantity, bound, condition or cue of
a stage ("499 does not", "so 29 days"), or an unread clause with a word of ASIDES ("if two houses
share the highest total"). Values inside a worked example are neither read nor required.

The outcome:

    none        nothing is read
    missing     the strict reader names absent facts: no plan is listed
    strict      the strict reader's own plans
    candidates  one to MAX_CANDIDATES plans; their order is a stable key of each plan
    over        more plans than MAX_CANDIDATES: none is offered
    empty       no plan fits the hard evidence

No model, no data. What this reader lists is not checked against the words it ignores, so a list
can hold only wrong plans.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import compose_review, span_evidence
from trial.relation_path import _ERRORS
from trial.span_evidence import Option
from trial.span_evidence_forms import inline, tail
from trial.span_evidence_items import Items, scan
from trial.span_evidence_notes import Note, View, agrees
from trial.span_evidence_plans import lower, readings, view
from trial.span_evidence_render import render
from trial.span_evidence_terms import WDAY, WINDOW, P, Unit, clauses, lex, pieces, units
from trial.span_staged_spec import Spec
from trial.span_staged_terms import (
    AREA,
    BUDGET,
    CENTS,
    DATE,
    FLAG,
    FLAGADJ,
    NUM,
    STATE,
    UNITS,
    WORD,
    ZONE,
    Tok,
)
from trial.suggestion_catalog import compact

MAX_CANDIDATES = 8
TIES = (("name", "asc"), ("name", "desc"), ("id", "asc"), ("id", "desc"))
EXAMPLES = frozenset("example examples instance illustration e.g eg i.e ie".split())
RESULTS = frozenset("make makes made give gives gave yield yields equal equals mean means".split())
# The words that mark an unread clause as a clarification.
ASIDES = frozenset(
    """
    if when whenever unless even otherwise whether regardless irrespective including excluding
    ignore ignoring treat treating so
    """.split()
)
# The clarifications of how rows add up (repeated rows, signed amounts): they prefer the plans
# they agree with. Every other clarification must agree with a plan, or the plan goes.
PREFERRED = frozenset({"repeat", "sign"})
_FIELDS = {UNITS: "units", CENTS: "cents", BUDGET: "budget"}
_FREE = frozenset({0, 1})


@dataclass(frozen=True)
class Hard:
    """The values of the main content that a plan must use."""

    states: frozenset[str] = frozenset()
    areas: frozenset[str] = frozenset()
    zones: frozenset[str] = frozenset()
    weekdays: frozenset[int] = frozenset()
    days: frozenset[str] = frozenset()
    numbers: frozenset[int] = frozenset()
    fields: frozenset[str] = frozenset()
    flag: bool = False


@dataclass(frozen=True)
class Choice:
    """The candidates of one question."""

    stage: str  # none, missing, strict, candidates, over or empty
    reason: str = ""
    options: tuple[Option, ...] = ()  # in offer order; empty unless strict or candidates
    found: int = 0  # how many candidates fit, also over the cap
    strict: str = ""  # the strict reader's stage
    facts: tuple[str, ...] = ()
    hard: Hard = Hard()


@dataclass(frozen=True)
class Clause:
    """One clause of main content."""

    tokens: tuple[Tok, ...]
    sentence: int
    mark: str
    example: bool  # a worked example: never read, nothing of it required
    unread: bool  # a word the scan does not read and no quantity: left out of the second reading
    aside: bool  # its numbers are not required: it holds no evidence, or it is unread and marked


_CACHE: dict[tuple[str, str], Choice] = {}
_CACHE_SIZE = 512


def read(question: str, release: Release) -> Choice:
    """The candidates of one question on one release."""
    r = _checked(release)
    if not isinstance(question, str):
        return Choice("none", "lex:not-text")
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        try:
            _CACHE[key] = _read(question, r)
        except _ERRORS as exc:
            _CACHE[key] = Choice("empty", "error:" + str(exc)[:60])
    return _CACHE[key]


def summary(found: Choice) -> dict:
    """For audit: the stage, the reason, the count and each offered rendering."""
    return dict(
        stage=found.stage,
        reason=found.reason,
        strict=found.strict,
        found=found.found,
        facts=list(found.facts),
        options=[o.text for o in found.options],
    )


def parts(question: str, r: Release) -> tuple[list[Clause], list[Note]]:
    """The clauses of main content and the clarifications of a question, cut as the strict reader
    cuts them."""
    stated = span_evidence._stated
    joins = span_evidence._JOINS
    out: list[Clause] = []
    found: list[Note] = []
    for sentence in units(lex(question, r)):
        for piece in pieces(sentence):
            whole = stated(piece, joins)
            if whole:
                found += whole
                continue
            cut = clauses(piece)
            skip = -1
            for k, clause in enumerate(cut):
                if k == skip:
                    continue
                got = stated(clause, joins)
                if (
                    k + 1 < len(cut)
                    and span_evidence._mark(piece, clause) == "("
                    and not stated(cut[k + 1], joins)
                ):
                    both = Unit(clause.tokens + cut[k + 1].tokens, clause.sentence, clause.asks, False)
                    joined = stated(both, joins)
                    if joined:
                        found += joined
                        skip = k + 1
                        continue
                if got:
                    found += got
                    continue
                head, said = tail(clause, stated, joins)
                kept, inside = inline(head.tokens)
                found += said + inside
                mark = span_evidence._mark(piece, clause)
                out.append(_clause(kept, sentence.sentence, mark, r))
    return out, found


def main_content(found: list[Clause]) -> list[tuple[Tok, int]]:
    """The tokens of the clauses that are read, with their sentence numbers and the mark that ends
    each clause, as the strict reader scans them."""
    out: list[tuple[Tok, int]] = []
    for c in found:
        if c.example:
            continue
        out += [(t, c.sentence) for t in c.tokens]
        out.append((Tok(P, c.mark), c.sentence))
    return out


def hard(found: list[Clause]) -> Hard:
    """The values a plan must use."""
    states: set[str] = set()
    areas: set[str] = set()
    zones: set[str] = set()
    weekdays: set[int] = set()
    days: set[str] = set()
    numbers: set[int] = set()
    fields: set[str] = set()
    flag = False
    for c in found:
        if c.example:
            continue
        for t in c.tokens:
            if t.kind == STATE:
                states.add(str(t.value))
            elif t.kind == AREA:
                areas.add(str(t.value))
            elif t.kind == ZONE:
                zones.add(str(t.value))
            elif t.kind == WDAY and isinstance(t.value, frozenset):
                weekdays |= t.value
            elif t.kind == DATE:
                days.add(str(t.value))
            elif t.kind == WINDOW and isinstance(t.value, tuple):
                days |= {str(d) for d in t.value}
            elif t.kind in (FLAG, FLAGADJ):
                flag = True
            elif t.kind in _FIELDS:
                fields.add(_FIELDS[t.kind])
            elif not c.aside and t.kind in (NUM, WORD) and _number(t) is not None:
                numbers.add(_number(t))  # type: ignore[arg-type]
    return Hard(
        frozenset(states),
        frozenset(areas),
        frozenset(zones),
        frozenset(weekdays),
        frozenset(days),
        frozenset(numbers - _FREE),
        frozenset(fields),
        flag,
    )


def uses(seen: View, need: Hard, r: Release) -> bool:
    """Whether a plan uses every value of the hard evidence. A plan grouped by place uses every
    permitted place and their number ("the four dye houses"), and one grouped by parent region
    every permitted region and their number."""
    numbers = {n for _, _, n in seen.bounds}
    areas = set(seen.areas)
    zones = set(seen.zones)
    if seen.group == "area":
        areas |= set((r.detail if isinstance(r, RelatedRelease) else r).permitted_areas)
        numbers.add(len(areas))
    if seen.group == "region" and isinstance(r, RelatedRelease):
        zones |= set(r.permitted_zones)
        numbers.add(len(zones))
    fields = set(seen.summed) | {b.removeprefix("row:") for b, _, _ in seen.bounds}
    if any(budget for _, budget in seen.versus):
        fields.add("budget")
    if seen.unit in ("units", "cents"):
        fields.add(seen.unit)
    return (
        need.states <= seen.states
        and need.areas <= areas
        and need.zones <= zones
        and need.weekdays <= seen.weekdays
        and need.days <= {day for _, day in seen.days}
        and need.numbers <= numbers
        and need.fields <= fields
        and (seen.flagged or not need.flag)
    )


def _read(question: str, r: Release) -> Choice:
    strict = span_evidence.read(question, r)
    if strict.stage == "none":
        return Choice("none", strict.reason, strict=strict.stage)
    if strict.stage in ("single", "several"):
        listed = _ordered(question, r, [replace(o, text=render(o.spec, r)) for o in strict.options])
        return Choice("strict", "", listed, len(listed), strict.stage)
    if strict.facts:
        return Choice("missing", strict.reason, strict=strict.stage, facts=strict.facts)
    try:
        found, notes = parts(question, r)
    except ValueError as exc:
        return Choice("none", "lex:" + str(exc)[:60], strict=strict.stage)
    need = hard(found)
    readings_of = [found]
    if any(c.unread for c in found):
        readings_of.append([c for c in found if not c.unread])
    fits: list[tuple[Option, bool]] = []
    why = ""
    for kept in readings_of:
        main = main_content(kept)
        if not any(t.kind != P for t, _ in main):
            why = why or "no-main-content"
            continue
        items = scan(main, r)
        stated = [*notes, *(Note("unit", (unit,)) for unit in sorted(items.units))]
        specs, reason = _specs(items, r, stated)
        if reason == "too many readings":
            return Choice("over", reason, found=MAX_CANDIDATES + 1, strict=strict.stage, hard=need)
        why = why or reason
        for spec in specs:
            got = _candidate(question, r, spec, stated, need)
            if got is not None:
                fits.append(got)
    # A clarification of how rows add up chooses among the plans; where every plan contradicts
    # one, that reading of it is in doubt and every plan stays.
    agreed = [option for option, ok in fits if ok] or [option for option, _ in fits]
    options: dict[str, Option] = {}
    sqls: set[str] = set()
    for option in agreed:
        key = compact(option.typed)
        if key not in options and option.sql not in sqls:
            options[key] = option
            sqls.add(option.sql)
    count = len(options)
    if not count:
        return Choice("empty", why or "no plan fits the hard evidence", strict=strict.stage, hard=need)
    if count > MAX_CANDIDATES:
        return Choice("over", "", found=count, strict=strict.stage, hard=need)
    ordered = _ordered(question, r, list(options.values()))
    return Choice("candidates", "", ordered, count, strict.stage, hard=need)


def _specs(items: Items, r: Release, notes: list[Note]) -> tuple[list[Spec], str]:
    """Every plan of the family the items allow, over both ends of an unstated day window and
    every rule for an unstated tie."""
    ends = {n.payload[0] for n in notes if n.kind in ("edge_days", "edge_all")}
    rules = {n.payload[1] for n in notes if n.kind == "ties" and n.payload[:1] == ("break",)}
    if len(ends) > 1 or len(rules) > 1:
        return [], "contradicting clarifications"
    edges = list(ends) if ends else ["incl", "excl"]
    rule = next(iter(rules), None)
    ties: list = [rule] if rule is not None else [None, *TIES] if items.top is not None else [None]
    out: list[Spec] = []
    why = ""
    for edge in edges:
        for tie in ties:
            got, reason = readings(items, r, edge, tie)
            if reason == "too many readings":
                return [], reason
            why = why or reason
            out += [s for s in got if s not in out]
    return out, "" if out else why


def _candidate(
    question: str, r: Release, spec: Spec, notes: list[Note], need: Hard
) -> tuple[Option, bool] | None:
    """The verified plan with its rendering and whether every clarification agrees with it, or
    None where it does not use the hard evidence or fails a check."""
    try:
        typed = lower(spec, r)
        seen = view(spec, r)
    except _ERRORS:
        return None
    if not uses(seen, need, r):
        return None
    if not all(agrees(n, seen) for n in notes if n.kind not in PREFERRED):
        return None
    option = span_evidence._verified(question, r, spec, typed)
    if option is None:
        return None
    return replace(option, text=render(spec, r)), all(agrees(n, seen) for n in notes)


def _ordered(question: str, r: Release, options: list[Option]) -> tuple[Option, ...]:
    """The options in the order the request lists them: by the stable identity of each plan."""
    return tuple(sorted(options, key=lambda o: compose_review._identity(question, r, o.typed)))


def _number(t: Tok) -> int | None:
    if isinstance(t.value, bool) or not isinstance(t.value, int):
        return None
    if t.kind == WORD and t.value < 2:
        return None
    return t.value


def _example(toks: tuple[Tok, ...]) -> bool:
    """A worked example: a clause with a word of example, or one that ends with a verb of result
    and a number after at least one more number or day ("3 and 10 March make a gap of 7")."""
    words = [t.text for t in toks if t.kind == WORD]
    if any(w.strip(".") in EXAMPLES for w in words):
        return True
    content = [t for t in toks if t.kind != P]
    last = next((i for i in range(len(content) - 1, -1, -1) if _number(content[i]) is not None), None)
    if last is None or len(content) - last > 2:
        return False
    verb = next(
        (
            i
            for i in range(last - 1, max(-1, last - 5), -1)
            if content[i].kind == WORD and content[i].text in RESULTS
        ),
        None,
    )
    if verb is None:
        return False
    return any(t.kind == DATE or _number(t) is not None for t in content[:verb])


def _clause(toks: tuple[Tok, ...], sentence: int, mark: str, r: Release) -> Clause:
    """One clause of main content with what kind of clause it is."""
    if not any(t.kind != P for t in toks):
        return Clause(toks, sentence, mark, False, False, True)
    alone = scan([(t, 0) for t in toks], r)
    unread = bool(alone.residual) and not alone.heads
    marked = any(t.kind == WORD and t.text in ASIDES for t in toks)
    return Clause(toks, sentence, mark, _example(toks), unread, _soft(alone) or (unread and marked))


def _soft(alone: Items) -> bool:
    """A clause that, read alone, holds no quantity, bound, condition or cue of a stage: what it
    says of a number is a clarification."""
    return not (
        alone.heads
        or alone.bounds
        or alone.conds
        or alone.each
        or alone.extremes
        or alone.diff
        or alone.first
        or alone.last
        or alone.next
        or alone.top is not None
        or alone.versus
    )
