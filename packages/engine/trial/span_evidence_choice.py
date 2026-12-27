"""The candidate reader: every plan of the evidence family that fits the hard evidence of a question.

The strict reader (span_evidence) offers a plan only when it reads every word. This reader keeps
what the strict reader settles and, where it refuses, lists the plans a reader of the question
could still mean, for one bounded choice:

    question
      │ span_evidence.read            single or several: the same plans, rendered here
      │                               refused with absent facts: those facts, no plan
      │ clauses of main content       the strict cut into clarifications and main content;
      │                               a worked example ("checks on 3 and 10 March make a gap of
      │                               7") is left out of the scan; a clause that only restates
      │                               days ("from 1 March to 31 March inclusive") or only says
      │                               of one number whether it counts ("9 does not") is read here
      │                               as a statement about the plan and left out of the scan
      │ span_evidence_claims          a clarification sentence read in full into typed claims is
      │                               left out of the scan and of the ignored words; every claim
      │                               must be true of a plan, or the plan goes; an opener
      │                               ("compare A with B") is taken off its clause
      │ two readings                  every clause; and every clause but the unread ones (a word
      │                               the scan does not read and no quantity of their own)
      │ span_evidence_guard.unread    a reading whose ignored words (residual words of its scan,
      │                               words of the clauses it leaves out) hold a word that can
      │                               change what is asked lists nothing
      │ span_evidence_items.scan      the other residual words are ignored
      │ span_evidence_plans.readings  every plan of the family, with both ends of an unstated
      │                               day window, every rule for an unstated tie, and a
      │                               difference of two with and without its sign
      │ safe                          no impossible plan; no plan on the row day where the
      │                               question speaks of the parent's own day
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
row day or on the parent's own day; a number when it is the number of a bound, or 2 beside a
difference of two ("the two totals"); a field when the plan sums it, bounds it or compares it. 0
and 1 are never required: they are the values of the empty-set rule and of "at least one", which
the family folds into the condition of what it counts. A number of an aside is required as every
other number, except a day of the month written beside its month name, which must be a day of a
bound of the plan. Values inside a worked example are neither read nor required.

The outcome:

    none        nothing is read
    missing     the strict reader names absent facts: no plan is listed
    strict      the strict reader's own plans
    candidates  one to MAX_CANDIDATES plans; their order is a stable key of each plan
    over        more plans than MAX_CANDIDATES: none is offered
    empty       no plan fits the hard evidence, or every reading ignores a word of meaning

No model, no data. What this reader lists is never built by ignoring a word of the classes of
span_evidence_guard; it is not checked against the other words it ignores.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import compose_review, span_evidence, span_evidence_claims, span_evidence_guard
from trial.relation_path import _ERRORS
from trial.span_evidence import Option
from trial.span_evidence_claims import Claim, Reading, holds
from trial.span_evidence_forms import inline, tail
from trial.span_evidence_items import Items, scan
from trial.span_evidence_notes import _HOLDS, Note, View, agrees
from trial.span_evidence_plans import lower, readings, unsigned, view
from trial.span_evidence_render import render
from trial.span_evidence_terms import WDAY, WINDOW, P, Unit, clauses, lex, pieces, units
from trial.span_staged_spec import Spec
from trial.span_staged_terms import (
    _MONTHS,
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
# The words of a clause that restates days of the question.
_RANGE = frozenset(
    """
    from to through until till and between both day days date dates the of included inclusive
    inclusively
    """.split()
)
_CLOSED = frozenset("included inclusive inclusively".split())
# The words of a clause that says of one number whether it counts.
_EXACT = frozenset("exactly precisely".split())
_DENIED = frozenset("not doesn't don't isn't aren't excluded".split())
_VERDICT = frozenset(
    "count counts counted qualify qualifies qualified included excluded not doesn't don't".split()
)
_COUNTS = _EXACT | _DENIED | _VERDICT | frozenset("does do is are also still one".split())
_FREE = frozenset({0, 1})
# What a reading is checked by before it lists a plan: its main tokens, its scan and the clauses it
# leaves out give the reason it may not ("" when it may).
Guard = Callable[[list[Tok], Items, list[tuple[Tok, ...]]], str]
# What a reading that would list a plan is checked by, with the release: the reason it may not.
Qualify = Callable[[list[Tok], Items, list[tuple[Tok, ...]], Release], str]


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
    closed: bool = False  # a restatement says the window includes its ends
    # Days of a month restated inside an aside ("1 January to 31 December"): (month, day) pairs
    # that must be days of a bound of the plan.
    restated: frozenset[tuple[int, int]] = frozenset()
    # Numbers said to count or not beside a bound ("9 does not"): (number, counts).
    illustrated: frozenset[tuple[int, bool]] = frozenset()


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
    aside: bool  # it holds no evidence, or it is unread and marked: only its restated days count
    # It only restates days of the question ("from 1 March to 31 March inclusive"): left out of
    # both readings, its days are required, and "inclusive" closes the window on them.
    restates: bool = False
    # It only says of one number whether it counts ("9 does not"): (number, counts). Left out of
    # both readings; every bound of the plan beside that number must agree with it.
    illustrates: tuple[tuple[int, bool], ...] = ()
    # Every word of it was read into claims (span_evidence_claims): left out of both readings and
    # of the words a reading ignores; the claims are checked against every plan.
    claimed: bool = False

    @property
    def consumed(self) -> bool:
        """Whether the clause is read here as a statement about the plan, not scanned."""
        return self.restates or bool(self.illustrates) or self.claimed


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
    return _inclusions(out), found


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
    restated: set[tuple[int, int]] = set()
    illustrated: set[tuple[int, bool]] = set()
    flag = False
    for c in found:
        if c.example:
            continue
        if c.illustrates:
            illustrated.update(c.illustrates)
            continue
        if c.claimed:
            # Its numbers and days are checked by its claims; a release value it names must
            # still be a value of the plan.
            for t in c.tokens:
                if t.kind == STATE:
                    states.add(str(t.value))
                elif t.kind == AREA:
                    areas.add(str(t.value))
                elif t.kind == ZONE:
                    zones.add(str(t.value))
                elif t.kind == WDAY and isinstance(t.value, frozenset):
                    weekdays |= t.value
                elif t.kind in (FLAG, FLAGADJ):
                    flag = True
            continue
        for i, t in enumerate(c.tokens):
            month = _month(c.tokens, i) if c.aside or c.restates else None
            if month is not None and isinstance(t.value, int) and not isinstance(t.value, bool):
                restated.add((month, t.value))
                continue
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
            elif t.kind in (NUM, WORD) and _number(t) is not None:
                numbers.add(_number(t))  # type: ignore[arg-type]
    need = Hard(
        frozenset(states),
        frozenset(areas),
        frozenset(zones),
        frozenset(weekdays),
        frozenset(days),
        frozenset(numbers - _FREE),
        frozenset(fields),
        flag,
        restated=frozenset(restated),
        illustrated=frozenset(illustrated),
    )
    if any(c.restates and any(t.kind == WORD and t.text in _CLOSED for t in c.tokens) for c in found):
        need = replace(need, closed=True)
    return need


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
    if seen.pair:
        numbers.add(len(seen.pair))  # "the two totals" of a difference of two
    fields = set(seen.summed) | {b.removeprefix("row:") for b, _, _ in seen.bounds}
    if any(budget for _, budget in seen.versus):
        fields.add("budget")
    if seen.unit in ("units", "cents"):
        fields.add(seen.unit)
    return (
        need.states <= seen.states
        and need.areas <= areas
        and need.zones <= zones
        and need.weekdays <= seen.every_weekday
        and need.days <= {day for _, day in seen.every_day}
        and need.restated <= {(int(day[5:7]), int(day[8:10])) for _, day in seen.every_day}
        and not (need.closed and any(op in ("gt", "lt") for op, _ in seen.every_day))
        and all(_illustrated(n, counts, seen) for n, counts in need.illustrated)
        and need.numbers <= numbers
        and need.fields <= fields
        and (seen.flagged or not need.flag)
    )


def with_named(need: Hard, named: span_evidence_guard.Named) -> Hard:
    """The hard evidence with the values that unread words of a reading name: a plan must use
    them as it uses the values the lexer linked."""
    if not named:
        return need
    return replace(
        need,
        states=need.states | named.states,
        areas=need.areas | named.areas,
        zones=need.zones | named.zones,
        flag=need.flag or named.flag,
    )


def claimed(found: list[Clause], said: Reading, r: Release) -> list[Clause]:
    """The clauses with what the claims reader took: a clause it read in full is claimed, and a
    clause that loses an opener ("compare A with B") keeps its rest as main content."""
    out: list[Clause] = []
    for c in found:
        keys = {(t.start, t.end) for t in c.tokens if t.kind != P}
        if keys and keys <= said.taken:
            out.append(replace(c, claimed=True))
            continue
        if keys & said.stripped:
            rest = tuple(t for t in c.tokens if (t.start, t.end) not in said.stripped)
            if not any(t.kind != P for t in rest):
                out.append(replace(c, claimed=True))
            else:
                out.append(_clause(rest, c.sentence, c.mark, r))
            continue
        out.append(c)
    return out


def safe(spec: Spec, parent: bool) -> bool:
    """Whether a plan may be listed: it is not impossible, and where the question speaks of the
    parent's own day it bounds no row day of the detail rows."""
    if span_evidence_guard.impossible(spec):
        return False
    return not (parent and span_evidence_guard.child_day(spec))


def guarded(main: list[Tok], items: Items, left_out: list[tuple[Tok, ...]]) -> str:
    """Why a reading may not list a plan (span_evidence_guard), or "" when it may."""
    return span_evidence_guard.unread(items.residual, left_out) or span_evidence_guard.restricting(
        main, items.residual_at, left_out
    )


def qualified(main: list[Tok], items: Items, left_out: list[tuple[Tok, ...]], r: Release) -> str:
    """Why a reading may not list a plan for an unread content word that may qualify what is
    counted (span_evidence_guard.unbound), or "" when it may."""
    return span_evidence_guard.unbound(main, items.residual_at, left_out, r)


def _read(
    question: str, r: Release, guard: Guard = guarded, qualify: Qualify = qualified, gated: bool = True
) -> Choice:
    """The candidates of one question; `guard` says of each reading, from its main tokens, its scan
    and the clauses it leaves out, why it may not list a plan ("" when it may); `qualify` says,
    with the release, why a reading that would list a plan may not, from a word no plan element
    accounts for. With `gated` false the phrases the strict reader names as absent facts do not
    end the reading: their words are unread words like every other, under the same guard."""
    strict = span_evidence.read(question, r)
    if strict.stage == "none":
        return Choice("none", strict.reason, strict=strict.stage)
    if strict.stage in ("single", "several"):
        listed = _ordered(question, r, [replace(o, text=render(o.spec, r)) for o in strict.options])
        return Choice("strict", "", listed, len(listed), strict.stage)
    try:
        found, notes = parts(question, r)
        said = span_evidence_claims.read(question, r)
        toks = lex(question, r)
    except ValueError as exc:
        if strict.facts:
            return Choice("missing", strict.reason, strict=strict.stage, facts=strict.facts)
        return Choice("none", "lex:" + str(exc)[:60], strict=strict.stage)
    if gated and strict.facts and not _read_away(strict.facts, toks, said):
        return Choice("missing", strict.reason, strict=strict.stage, facts=strict.facts)
    found = claimed(found, said, r)
    need = hard(found)
    parent = span_evidence_guard.parent_day(lex(question, r), r)
    read_all = [c for c in found if not c.consumed]
    readings_of = [read_all]
    if any(c.unread for c in read_all):
        readings_of.append([c for c in read_all if not c.unread])
    fits: list[tuple[Option, bool]] = []
    why = ""
    for kept in readings_of:
        main = main_content(kept)
        if not any(t.kind != P for t, _ in main):
            why = why or "no-main-content"
            continue
        items = scan(main, r)
        left_out = [
            c.tokens for c in found if (c.example and not c.claimed) or (c not in kept and not c.consumed)
        ]
        tokens = [t for t, _ in main]
        spoiled = guard(tokens, items, left_out)
        if spoiled:
            why = why or "unread " + spoiled
            continue
        loose = qualify(tokens, items, left_out, r)
        stated = [*notes, *(Note("unit", (unit,)) for unit in sorted(items.units))]
        specs, reason = _specs(items, r, stated)
        if reason == "too many readings":
            if loose:
                why = why or "unread " + loose
                continue
            return Choice("over", reason, found=MAX_CANDIDATES + 1, strict=strict.stage, hard=need)
        why = why or reason
        valued = with_named(need, span_evidence_guard.named(tokens, items.residual_at, left_out, r))
        for spec in specs:
            if not safe(spec, parent):
                why = why or "unsafe plan"
                continue
            got = _candidate(question, r, spec, stated, valued, said.claims)
            if got is not None and loose:
                why = why or "unread " + loose
            elif got is not None:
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
            for s in got:
                # A difference of two may be asked with or without its sign; a clarification
                # chooses.
                for twin in (s, unsigned(s)) if s.result[0] == "gap" else (s,):
                    if twin not in out:
                        out.append(twin)
    return out, "" if out else why


def _candidate(
    question: str, r: Release, spec: Spec, notes: list[Note], need: Hard, claims: tuple[Claim, ...] = ()
) -> tuple[Option, bool] | None:
    """The verified plan with its rendering and whether every clarification agrees with it, or
    None where it does not use the hard evidence, a claim is false of it, or it fails a check."""
    try:
        typed = lower(spec, r)
        seen = view(spec, r)
    except _ERRORS:
        return None
    if not uses(seen, need, r):
        return None
    if not all(holds(c, seen) for c in claims):
        return None
    if not all(agrees(n, seen) for n in notes if n.kind not in PREFERRED):
        return None
    option = span_evidence._verified(question, r, spec, typed)
    if option is None:
        return None
    return replace(option, text=render(spec, r)), all(agrees(n, seen) for n in notes)


def _read_away(facts: tuple[str, ...], toks: list[Tok], said: Reading) -> bool:
    """Whether every word of the absent facts the strict reader names stands only in clauses the
    claims reader read in full ("without adding one for the start day"): then it names no fact."""
    for fact in facts:
        for word in fact.casefold().split():
            spots = [t for t in toks if t.text == word or word in t.text.split()]
            if not spots or any((t.start, t.end) not in said.taken for t in spots):
                return False
    return True


def _ordered(question: str, r: Release, options: list[Option]) -> tuple[Option, ...]:
    """The options in the order the request lists them: by the stable identity of each plan."""
    return tuple(sorted(options, key=lambda o: compose_review._identity(question, r, o.typed)))


def _number(t: Tok) -> int | None:
    if isinstance(t.value, bool) or not isinstance(t.value, int):
        return None
    if t.kind == WORD and t.value < 2:
        return None
    return t.value


def _month(toks: tuple[Tok, ...], i: int) -> int | None:
    """The month of a day of the month written beside its month name: "1 January", "March 31"."""
    t = toks[i]
    if t.kind != NUM or not isinstance(t.value, int) or not 1 <= t.value <= 31:
        return None
    for k in (i + 1, i - 1):
        if 0 <= k < len(toks) and toks[k].kind == WORD and toks[k].text in _MONTHS:
            return _MONTHS[toks[k].text]
    return None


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
    alone = scan([*((t, 0) for t in toks), (Tok(P, mark), 0)], r)
    unread = bool(alone.residual) and not alone.heads
    marked = any(t.kind == WORD and t.text in ASIDES for t in toks)
    soft = _soft(alone) or (unread and marked)
    restates = unread and _restates(toks)
    shown = _illustrates(toks) if unread and not restates else ()
    return Clause(toks, sentence, mark, _example(toks), unread, soft, restates, shown)


def _illustrates(toks: tuple[Tok, ...]) -> tuple[tuple[int, bool], ...]:
    """One number said to count or not, and nothing else: "9 does not", "500 counts", "exactly
    499 is not counted"."""
    words = [t for t in toks if t.kind != P]
    numbers = [
        t for t in words if t.kind == NUM and isinstance(t.value, int) and not isinstance(t.value, bool)
    ]
    if (
        len(numbers) != 1
        or words[0] is not numbers[0]
        and not (words[0].kind == WORD and words[0].text in _EXACT)
    ):
        return ()
    rest = [t for t in words if t is not numbers[0]]
    if not rest or any(t.kind != WORD or t.text not in _COUNTS for t in rest):
        return ()
    if not any(t.text in _VERDICT for t in rest):
        return ()
    counts = not any(t.text in _DENIED for t in rest)
    return ((int(str(numbers[0].value)), counts),)


def _illustrated(n: int, counts: bool, seen: View) -> bool:
    """Whether a number said to count or not agrees with every bound of the plan beside it, and
    the plan has one."""
    beside = [(op, m) for _, op, m in seen.bounds if abs(m - n) <= 1]
    return bool(beside) and all(_HOLDS[op](n, m) == counts for op, m in beside)


def _inclusions(found: list[Clause]) -> list[Clause]:
    """A clause of range words alone ("both included") directly behind a restatement of days in
    its sentence says how that restatement's ends count: it is part of the restatement."""
    out = list(found)
    for k in range(1, len(out)):
        before, c = out[k - 1], out[k]
        words = [t for t in c.tokens if t.kind != P]
        if (
            before.restates
            and before.sentence == c.sentence
            and c.unread
            and words
            and all(t.kind == WORD and t.text in _RANGE for t in words)
        ):
            out[k] = replace(c, restates=True)
    return out


def _restates(toks: tuple[Tok, ...]) -> bool:
    """A clause that only names days of the month, with words of a range and of their inclusion:
    "from 1 March to 31 March inclusive", "1 January to 31 December, both included"."""
    days = 0
    for i, t in enumerate(toks):
        if t.kind == P:
            continue
        if t.kind == DATE:
            days += 1
        elif t.kind == NUM and _month(toks, i) is not None:
            days += 1
        elif t.kind == NUM and isinstance(t.value, int) and 1900 <= t.value <= 2100:
            continue
        elif t.kind != WORD or (t.text not in _RANGE and t.text not in _MONTHS):
            return False
    return days > 0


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
