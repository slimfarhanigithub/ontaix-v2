"""The shared semantic reader of the span path, and the role proof every admitted plan needs.

One reading of a question is built once and used everywhere: composition, the scope verdict,
the frame's reference plans, `check` and the audit. It holds:

- the canonical text and the opt-in grounding (with anchored day windows);
- the clause frame, or the reason it stopped;
- the effective roles, read structurally from the grounded spans whether or not the frame
  succeeded. Every role keeps its token offsets and its original bindings (value numbers pN and
  number meanings nN); no unknown word or filter is removed:

      population  the qualified entity, and the region it is scoped to
      clause      one qualifying condition: count, distinct count, total or row amount, parent
                  amount, existence, absence, comparison (by "than" or by a verb such as
                  "outnumbered") or parent region, with its own values, the numbers that bound
                  each of its events, and, for a time-ordered clause, the anchor's values
      report      the head: the asked unit, its peak or difference, and the values and numbers
                  that restrict the reported rows

Role proof (`obligations`). Where the frame offers no reference reading to prove a plan
against, a plan for a qualified question must show every obligation of the roles on its own
normal form (span_scope.structure):

- grain: one row per entity or parent, or per entity and calendar day exactly where the wording
  groups by day; any other grouping has no normal form;
- report: the asked unit, a peak or difference where the head asks one; every report-only
  value and number inside the reported aggregate with its polarity, and none of them inside any
  qualifying aggregate (a report-only threshold never limits which entities qualify);
- clauses: each clause is one condition of the plan with its own operator, signed number and
  aggregate unit, over a predicate holding exactly its own values (positive, negated or as
  alternatives, as written) and every number that bounds its events (the SAME event meets the
  count's description and the amount); no value or number of another clause or of the report,
  and no condition without a clause;
- time-ordered clauses: the target's values and quantifier as above, the anchor's values inside
  the condition, and the relation itself (direction, endpoints, offsets, anchor kind) proven by
  the guard's exact `order` obligation, which every plan also meets;
- regions: a parent region is a parent condition, or restricts every aggregate, with polarity.

Nothing here re-runs a builder whose answer is being judged: the roles come from the question.
A role that cannot be read proves nothing, and the plan is refused.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_normal, stage_path
from trial.relation_path import _ERRORS
from trial.span_canon import Canon, canonical
from trial.span_frame import (
    _ABSENT,
    _ASKS,
    _LEADS,
    _NOUNS,
    _OPENERS,
    _SPLIT_VERBS,
    _TOTALS,
    Frame,
    Unsupported,
    _Reader,
    head_at,
    read,
)
from trial.span_scope import _INT_OPS, _MIRROR, _NoForm, _Normal, structure
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.synth_check import OUTNUMBER
from trial.synth_ground import (
    EARLIER,
    FEWEST,
    FIRST,
    GREATER,
    LAST,
    LATER,
    MOST,
    ONLY,
    SMALLER,
    SUBTRACT,
    UNCLEAR_TIME,
    Grounded,
    ground,
    head,
)

_TIME = LATER | EARLIER | UNCLEAR_TIME
# A negation written directly before a value negates that value (not the clause's quantifier).
_VALUE_NOT = frozenset({"not", "non", "excluding", "except", "outside"})
# Closed words that may stand between such a negation and its value.
_BEFORE_VALUE = frozenset({"at", "in", "on", "from", "within", "of", "the", "a", "an", "any"})
# Articles whose subject is one event: "a/an/any/some Leak check".
_EXISTENTIAL = frozenset({"a", "an", "any", "some"})
# Words that refer a reported day back to the qualifying days, and words that name another set.
_BACK_REFERENCE = frozenset({"same", "those", "these", "such"})
_OTHER_SET = frozenset({"other", "different", "remaining", "any", "every", "all", "another"})
# Inside a qualifying clause, only these name a day set other than the grouping's own ("on any
# one day" is the grouping itself).
_OTHER_DAYS = frozenset({"other", "different", "remaining", "another"})


@dataclass(frozen=True)
class Clause:
    """One qualifying condition with its source span and bindings."""

    start: int
    end: int
    kind: str  # count, distinct, amount, budget, exists, absent, compare, region
    values: tuple[int, ...] = ()  # the clause's own values (the target's, for a timed clause)
    bounds: tuple[int, ...] = ()  # the clause's quantity number
    left: tuple[int, ...] = ()  # compare: values of the first side
    right: tuple[int, ...] = ()
    direction: str = ""  # compare: gt or lt
    unit: str = ""  # compare: the unit both sides name
    total: bool = False  # amount: a total word is written
    rows: tuple[int, ...] = ()  # numbers that bound each counted event ("costing more than N")
    anchor: tuple[int, ...] = ()  # values of the anchor of a time-ordered clause
    timed: bool = False  # ordered relative to an anchor (proven by the order obligation)
    used: tuple[int, ...] = ()  # every number written in the clause (windows and anchors too)
    negated: tuple[int, ...] = ()  # values written negated
    alternatives: tuple[int, ...] = ()  # values written as alternatives ("A or B")
    # A time-ordered clause: the comparator of the row's day with its anchor (">", ">=", "<",
    # "<="), the anchor's first or last event, its window numbers, and numbers of its own rows.
    cue: str = ""
    which: str = ""
    windows: tuple[int, ...] = ()
    anchor_rows: tuple[int, ...] = ()
    # Source evidence per operator: (operator, token position, word). Quantifier ("exists" by its
    # article, "absence" by its quantifier), "negation" of one value, per-event "subject", and
    # every "number" with its comparator words. Each operator has exactly one source.
    evidence: tuple[tuple[str, int, str], ...] = ()
    # The target's own extreme named before a time cue ("their latest X was within ..."): max or
    # min; empty when the target is each of its rows.
    target_extreme: str = ""


@dataclass(frozen=True)
class Roles:
    population: int  # token position of the qualified entity, -1 when none
    head: tuple[int, int]
    unit: str
    clauses: tuple[Clause, ...]
    reported: frozenset[int]  # value numbers written in the head
    report_bounds: frozenset[int]
    peak: str = ""
    difference: bool = False
    gaps: tuple[str, ...] = ()  # why a role is unread; empty when every span has its role
    negated: frozenset[int] = frozenset()  # head values written negated
    alternatives: frozenset[int] = frozenset()  # head values written as alternatives


@dataclass(frozen=True)
class Reading:
    question: str
    canon: Canon | None
    grounded: Grounded | None  # the grounding of composition and the frame
    frame: Frame | None
    reason: str  # where it stopped: canonical, ground, or the frame's refusal reason
    roles: Roles | None
    qualified: bool  # the question qualifies a population of entities (a multi-stage question)
    basis: Grounded | None = None  # the grounding the roles were read from


def _linked_qualified(tokens: list[str]) -> bool:
    """An entity with a clause opener in its own clause: "stations with …", "batches at Amber
    with …", "orders in Basin that had …". The owner of an anchor ("after each station's first
    X") is not a qualified population. Read on linked tokens, so it holds where the frame (or
    even grounding) does not read the question."""
    for k, w in enumerate(tokens):
        if w != "@entity":
            continue
        if any(tokens[j] in _TIME for j in range(max(0, k - 4), k)):
            continue
        j = k + 1
        while j < len(tokens) and j <= k + 5 and tokens[j] not in PUNCT:
            if tokens[j] in _OPENERS:
                return True
            j += 1
    return False


def reading(question: str, r: Release) -> Reading:
    """The one reading of a question. Deterministic; no model, no data.

    The span path's lexical front end (span_normal) runs first: every proven normal form is
    read here, and the question itself keeps identity, request and admission.
    """
    return reading_of(question, span_normal.wording(question, r), r)


def reading_of(question: str, text: str, r: Release) -> Reading:
    """The reading of one given text of the question (its lexical form, or the chart's
    restatement). It never consults the front end itself, so the chart can ask whether the
    earlier readers read a text without reading through itself."""
    try:
        tokens = stage_path._tokens(text, r)
    except _ERRORS:
        tokens = []
    try:
        canon = canonical(text)
    except _ERRORS:
        return Reading(question, None, None, None, "canonical", None, _linked_qualified(tokens))
    g: Grounded | None = None
    try:
        # Opt-in grounding: anchored day windows, and the parent's own opening day as a field.
        g = ground(canon.question, r, windows=True, opened=True)
    except _ERRORS:
        g = None
    basis = g
    if basis is None:
        # The parent's own day is not a field composition reads; the roles around it still are,
        # and the day relation is proven by the order obligation.
        try:
            basis = ground(canon.question, r, windows=True, opened=True)
        except _ERRORS:
            basis = None
    frame: Frame | None = None
    reason = "" if g is not None else "ground"
    if g is not None:
        try:
            frame = read(g, canon)
        except Unsupported as exc:
            reason = exc.reason
        except _ERRORS:
            reason = "unexplained-token"
    if basis is None:
        return Reading(question, canon, None, None, reason, None, _linked_qualified(tokens))
    try:
        found = _Reader(basis).anchor()
    except _ERRORS:
        found = None
    qualified = found is not None or _linked_qualified(list(basis.tokens))
    try:
        roles = _roles(basis, found)
    except _ERRORS:
        roles = None
    if roles is not None and basis.ties:
        # Kept ties belong to a ranking, which no role here reads: a gap, never a waiver.
        roles = replace(roles, gaps=(*roles.gaps, "ties"))
    return Reading(question, canon, g, frame, reason, roles, qualified, basis)


def two_grain(found: Reading, daily: bool) -> bool:
    """Whether the population qualifies per entity and day but the report counts every event.

    "For stations with at least 2 Leak checks on the same day, how many Drift checks were
    recorded?": the day is local to the qualification; the reported rows are all the events of
    the qualifying entities, on any day. The program language states one grain per program
    (a qualifying group and a report over the same rows), so no reading of it is this question.
    It is an explicit unsupported decision on every wire, never an approximation.
    """
    roles, g = found.roles, found.basis
    if not daily or roles is None or g is None or roles.unit not in ("rows", "cents", "units"):
        return False
    # Two grains need a qualification: a population qualified by its own clauses. A question with
    # no qualified population ("the highest number of X on the same day") has one day grain.
    if not found.qualified or roles.population < 0:
        return False
    qualifying = [c for c in roles.clauses if c.kind != "region"]
    if not qualifying:
        return False
    # The daily wording must belong to a qualifying clause, and the head must report on exactly
    # those days to share their grain. A day in the head shares it only when it refers back to
    # the qualifying days ("on those same days", "on the same days", "on these days"); any other
    # day set ("on other days", "on any day", "on days") is another grain, which no released
    # form states together with the qualification.
    t = g.tokens
    lo, hi = roles.head
    in_clause = any(t[k] in DAY_WORDS for c in qualifying for k in range(c.start, c.end))
    same = any(
        t[k] in DAY_WORDS
        and set(t[max(lo, k - 2) : k]) & _BACK_REFERENCE
        and not set(t[max(lo, k - 2) : k]) & _OTHER_SET
        for k in range(lo, hi)
    )
    return (in_clause or g.daily) and not same


def day_sets_differ(found: Reading, daily: bool) -> bool:
    """Whether a daily qualification has a clause on another day set.

    "recorded at least 3 Drift checks on the same day and a Leak check on other days": the second
    clause is owned by days other than the qualifying ones, and "a Leak check after that day" is
    ordered against them. One calendar-day grouping states neither: every clause of the group
    holds on the same days. So the question is an explicit unsupported decision on every wire. A
    clause on "those same days", or with no day of its own, shares the grouping.
    """
    roles, g = found.roles, found.basis
    if not daily or roles is None or g is None:
        return False
    t = g.tokens
    qualifying = [c for c in roles.clauses if c.kind != "region"]
    for c in qualifying:
        if c.timed:
            return True
        for k in range(c.start, c.end):
            if t[k] in DAY_WORDS and set(t[max(c.start, k - 2) : k]) & _OTHER_DAYS:
                return True
    return False


# Roles from the grounded spans.


def _split(x: _Reader, lo: int, hi: int) -> list[tuple[int, int]]:
    """The clause boundaries of a qualifying region, exactly where the frame splits conditions."""
    t = x.t
    starts = [lo]
    noun = False
    for k in range(lo, hi):
        w = t[k]
        free = k not in x.vpos and k not in x.binside
        if free and noun and k > starts[-1]:
            if (w in (",", "and", "but") or w in _SPLIT_VERBS) and x.opens(k + 1, hi):
                starts.append(k)
                noun = False
                continue
        if w in _NOUNS:
            noun = True
    return list(zip(starts, [*starts[1:], hi], strict=True))


def _owners(x: _Reader, lo: int, hi: int) -> dict[int, int]:
    """Each negation word in [lo, hi) that negates one value, with that value's position.

    "not at Ridge", "outside the Basin region": the negation stands before the closed
    preposition or article of its value, never across a noun, a verb or another value. A
    negation owned here negates that value only; it is never also the clause's quantifier.
    """
    t = x.t
    out: dict[int, int] = {}
    for k in range(lo, hi):
        if k not in x.vpos:
            continue
        j = k - 1
        while j >= lo and j not in x.vpos and t[j] in _BEFORE_VALUE:
            j -= 1
        if j >= lo and j not in x.vpos and t[j] in _VALUE_NOT and j not in out:
            out[j] = k
    return out


MAX_SPLITS = 8  # alternative clause splits tried when the committed one leaves a clause unread


def _classify(x: _Reader, g: Grounded, split: list[tuple[int, int]]) -> tuple[list[Clause], list[str]]:
    """The clauses of one split, and the reason of every clause that has none."""
    read: list[Clause] = []
    failed: list[str] = []
    for lo, hi in split:
        try:
            c = _clause(x, g, lo, hi)
        except Unsupported as exc:
            failed.append(exc.reason)
            continue
        if c.kind != "compare":
            plain = [i for i in c.values if i not in c.alternatives and i not in c.negated]
            kinds = [g.values[i - 1].kind for i in plain]
            if len(set(kinds)) != len(kinds):
                # Two plain values of one kind in one row phrase ("a Drift check ... a Leak
                # check" read as one clause): one event cannot have both, so the split is wrong.
                failed.append("values-of-one-kind")
                continue
        read.append(c)
    return read, failed


def _alternative_splits(x: _Reader, lo: int, hi: int) -> list[list[tuple[int, int]]]:
    """At most MAX_SPLITS other splits of a qualifying region, in a fixed order: one more cut at a
    joiner or finite verb after a noun phrase, or two adjacent clauses merged into one."""
    t = x.t
    base = [a for a, _ in _split(x, lo, hi)]
    candidates: list[int] = []
    noun = False
    for k in range(lo, hi):
        w = t[k]
        free = k not in x.vpos and k not in x.binside
        joiner = w in (",", "and", "but") or w in _SPLIT_VERBS
        # A closed neutral word that opens a condition ("… also recorded a Leak check"), too.
        if free and noun and k not in base and (joiner or x.connective(k)):
            candidates.append(k)
            noun = False
            continue
        if w in _NOUNS:
            noun = True
    starts: list[list[int]] = [sorted([*base, k]) for k in candidates]
    starts += [[s for s in base if s != m] for m in base[1:]]
    out: list[list[tuple[int, int]]] = []
    for s in starts[:MAX_SPLITS]:
        out.append(list(zip(s, [*s[1:], hi], strict=True)))
    return out


def _marks(x: _Reader, lo: int, hi: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """(negated, alternative) value numbers written in [lo, hi)."""
    t = x.t
    negated = {x.vpos[k] for k in _owners(x, lo, hi).values()}
    alternatives: set[int] = set()
    for k in range(lo, hi):
        if k not in x.vpos:
            continue
        if (k - 1 >= lo and t[k - 1] == "or") or (k + 1 < hi and t[k + 1] == "or"):
            alternatives.add(x.vpos[k])
    return tuple(sorted(negated)), tuple(sorted(alternatives))


def _per_event(x: _Reader, number_start: int, free: list[int], quantifiers: tuple[int, ...] = ()) -> bool:
    """Whether a quantifier of one event quantifies the event a number in the clause bounds.

    "a Leak check costing more than 100 cents", "any Leak check over 100 cents", "no Leak check
    costing more than 100 cents": the quantifier's subject is one event (some, or none), so the
    number bounds that event, never a total. A total word between the quantifier and the
    number, or no event noun, leaves the reading open.
    """
    t = x.t
    heads = sorted(
        [k for k in free if k < number_start and t[k] in _EXISTENTIAL]
        + [k for k in quantifiers if k < number_start]
    )
    if not heads:
        return False
    k = heads[0]
    between = range(k + 1, number_start)
    return any(t[j] == "@event" for j in between) and not any(t[j] in _TOTALS for j in between)


def _clause(x: _Reader, g: Grounded, lo: int, hi: int) -> Clause:
    t = x.t
    free = [k for k in range(lo, hi) if k not in x.vpos and k not in x.binside]
    if any(t[k] in ONLY for k in free):
        raise Unsupported("universal-clause")  # "only X" is proven only by the frame's reading
    cues = [k for k in free if t[k] in _TIME]
    if len(cues) > 1:
        raise Unsupported("temporal-clauses")
    if cues and t[cues[0]] in UNCLEAR_TIME:
        raise Unsupported("temporal-unclear-strictness")
    cut = cues[0] if cues else hi
    own = tuple(sorted({x.vpos[k] for k in range(lo, cut) if k in x.vpos}))
    anchor = tuple(sorted({x.vpos[k] for k in range(cut, hi) if k in x.vpos}))
    numbers = sorted({n for k, n in x.bstart.items() if lo <= k < hi})
    before = [n for n in numbers if g.bounds[n - 1].start < cut and not g.bounds[n - 1].window]
    negated, alternatives = _marks(x, lo, cut)
    # One owner per negation: a negation of one value is never the clause's absence quantifier.
    owned = set(_owners(x, lo, hi))
    quantifiers = [k for k in free if t[k] in _ABSENT and k not in owned]
    cue, which, target_extreme = "", "", ""
    windows: tuple[int, ...] = ()
    anchor_rows: tuple[int, ...] = ()
    if cues:
        c = cues[0]
        inclusive = c - 2 >= lo and t[c - 2 : c] == ["on", "or"]
        cue = (">" if t[c] in LATER else "<") + ("=" if inclusive else "")
        picks = [k for k in range(c + 1, hi) if k not in x.vpos and t[k] in FIRST | LAST]
        which = ("first" if t[picks[0]] in FIRST else "last") if picks else ""
        windows = tuple(n for n in numbers if g.bounds[n - 1].window)
        named = [k for k in free if k < c and t[k] in FIRST | LAST]
        target_extreme = ("min" if t[named[0]] in FIRST else "max") if named else ""
        anchor_rows = tuple(
            n for n in numbers if g.bounds[n - 1].start > c and g.bounds[n - 1].unit in ("cents", "units")
        )

    def done(c: Clause) -> Clause:
        sources: list[tuple[str, int, str]] = []
        sources += [("negation", j, t[j]) for j in sorted(owned)]
        if c.kind == "absent":
            sources += [("absence", k, t[k]) for k in quantifiers]
        articles = [k for k in free if t[k] in _EXISTENTIAL]
        if c.kind == "exists" and articles:
            sources.append(("exists", articles[0], t[articles[0]]))
        if c.rows and articles:
            sources.append(("subject", articles[0], t[articles[0]]))
        sources += [("number", g.bounds[n - 1].start, g.bounds[n - 1].label) for n in numbers]
        return replace(
            c,
            evidence=tuple(sources),
            anchor=anchor,
            timed=bool(cues),
            used=tuple(numbers),
            negated=negated,
            alternatives=alternatives,
            cue=cue,
            which=which,
            windows=windows,
            anchor_rows=anchor_rows,
            target_extreme=target_extreme,
        )

    if cues and any(k < cut for k in quantifiers):
        raise Unsupported("anchor-under-absence")
    verbs = [k for k in free if t[k] in OUTNUMBER]
    thans = [k for k in free if t[k] == "than"]
    comparative = [k for k in free if t[k] in GREATER | SMALLER]
    if verbs or (thans and comparative and not before):
        if cues:
            raise Unsupported("temporal-comparison")
        if verbs:
            # "A outnumbered B": A is the clause before the verb, B the phrase after it.
            c = m = verbs[0]
            start, direction = lo, "gt"
        else:
            c, m = comparative[0], thans[0]
            start, direction = c, "gt" if t[c] in GREATER else "lt"
        left = tuple(sorted({x.vpos[k] for k in range(start, m) if k in x.vpos}))
        right = tuple(sorted({x.vpos[k] for k in range(m, hi) if k in x.vpos}))
        words = t[c + 1 : hi]
        unit = "cents" if "@cents" in words else "units" if "@units" in words else "rows"
        return done(Clause(lo, hi, "compare", own, (), left, right, direction, unit))
    # One clause quantifies one event phrase. Two event nouns before any time cue ("at least 3
    # Drift checks also recorded a check at Ridge") are two subjects: the clause is unread here,
    # and the bounded alternative splits give the new verb its own subject.
    if len([k for k in free if k < cut and t[k] == "@event"]) > 1:
        raise Unsupported("two-events")
    counts = [n for n in before if g.bounds[n - 1].unit in ("rows", "days", "areas", "budget")]
    amounts = [n for n in before if g.bounds[n - 1].unit in ("cents", "units")]
    if len(counts) > 1:
        raise Unsupported("clause-numbers")
    total = any(t[k] in _TOTALS for k in free)
    if counts:
        unit = g.bounds[counts[0] - 1].unit
        kind = {"rows": "count", "days": "distinct", "areas": "distinct", "budget": "budget"}[unit]
        # Amounts written with the counted events bound each of those events.
        if amounts and (kind != "count" or total):
            raise Unsupported("clause-numbers")
        return done(Clause(lo, hi, kind, own, (counts[0],), total=total, rows=tuple(amounts)))
    if amounts:
        if len(amounts) != 1:
            raise Unsupported("clause-numbers")
        if not total and _per_event(x, g.bounds[amounts[0] - 1].start, free, tuple(quantifiers)):
            # The quantified subject is one event: the amount bounds that event, and an absence
            # quantifier asks for no such event (none of them meets the amount).
            if quantifiers:
                return done(Clause(lo, hi, "absent", own, rows=(amounts[0],)))
            return done(Clause(lo, hi, "exists", own, rows=(amounts[0],)))
        if quantifiers:
            # "no total above N": a negated total is no closed test; the absence is never dropped.
            raise Unsupported("negated-amount")
        return done(Clause(lo, hi, "amount", own, (amounts[0],), total=total))
    if quantifiers:
        return done(Clause(lo, hi, "absent", own))
    if not own:
        raise Unsupported("clause-without-value")
    return done(Clause(lo, hi, "exists", own))


def _roles(g: Grounded, found: tuple[int, int, list[int], bool] | None) -> Roles:
    x = _Reader(g)
    t, n = x.t, x.n
    last = n - 1 if t and t[-1] in PUNCT else n
    gaps: list[str] = []
    c0, c1, noun = head_at(g)
    unit = head(g)
    if found is None:
        return Roles(-1, (0, last), unit, (), frozenset(), frozenset(), gaps=("population",))
    a, opener, regions, outside = found
    clauses: list[Clause] = []
    if regions:
        values = tuple(sorted({x.vpos[k] for k in regions}))
        clauses.append(Clause(a + 1, opener, "region", values, negated=values if outside else ()))
    if noun == a:
        hlo, hhi, qlo, qhi = 0, a + 1, opener, last
    elif c0 > a:
        try:
            hs, sep, _ = x.boundary(opener, c0)
        except Unsupported as exc:
            return Roles(a, (0, last), unit, (), frozenset(), frozenset(), gaps=(exc.reason,))
        hlo, hhi, qlo, qhi = hs, last, opener, hs if sep < 0 else sep
        if any(t[k] in _ASKS for k in range(c1, last)):
            gaps.append("clause-boundary")  # a second asking word: which clause it closes is unwritten
    else:
        ls = a
        while ls - 1 > noun and t[ls - 1] in _LEADS and (ls - 1) not in x.vpos:
            ls -= 1
        hlo, hhi, qlo, qhi = 0, ls, opener, last
    read, failed = _classify(x, g, _split(x, qlo, qhi))
    if failed:
        # The committed split leaves a clause unread: try the bounded alternatives. Exactly one
        # complete alternative is used; two are an ambiguity, and none keeps the first failure.
        complete = []
        for split in _alternative_splits(x, qlo, qhi):
            other, missing = _classify(x, g, split)
            if not missing:
                complete.append(other)
        if len(complete) == 1:
            read, failed = complete[0], []
        elif len(complete) > 1:
            failed = ["split-ambiguous"]
    clauses += read
    gaps += failed
    reported = frozenset(x.vpos[k] for k in range(hlo, hhi) if k in x.vpos)
    rbounds = frozenset(m for k, m in x.bstart.items() if hlo <= k < hhi)
    if any(t[k] in _TIME for k in range(hlo, hhi) if k not in x.vpos):
        gaps.append("temporal-report")
    words = {t[k] for k in range(hlo, hhi) if k not in x.vpos}
    peak = "max" if words & MOST else "min" if words & FEWEST else ""
    assigned = {i for c in clauses for i in (*c.values, *c.anchor, *c.left, *c.right)} | set(reported)
    if assigned != set(range(1, len(g.values) + 1)):
        gaps.append("unplaced-value")
    used = {m for c in clauses for m in (*c.bounds, *c.used)} | set(rbounds)
    if used != set(range(1, len(g.bounds) + 1)):
        gaps.append("unplaced-number")
    head_negated, head_alternatives = _marks(x, hlo, hhi)
    return Roles(
        a,
        (hlo, hhi),
        unit,
        tuple(clauses),
        reported,
        rbounds,
        peak,
        bool(words & SUBTRACT),
        tuple(gaps),
        frozenset(head_negated),
        frozenset(head_alternatives),
    )


# The role proof on a plan's normal form.


def _walk(node: object):
    yield node
    if isinstance(node, tuple):
        for x in node:
            yield from _walk(x)


def _is_aggregate(node: object) -> bool:
    return (
        isinstance(node, tuple)
        and len(node) == 3
        and node[0] in ("count", "sum", "distinct", "min", "max")
        and isinstance(node[2], tuple)
    )


def _aggregates(term: object) -> list[tuple]:
    """The (kind, field, predicate) aggregates a per-entity term computes: through differences,
    day differences and peaks, never into an aggregate's own predicate (an anchor there is not
    reported)."""
    if not isinstance(term, tuple):
        return []
    if _is_aggregate(term):
        return [term]
    return [agg for x in term for agg in _aggregates(x)]


def _mentions(pred: object, atoms: tuple) -> bool:
    """Whether every atom occurs anywhere in pred, at any polarity (for forbidding)."""
    nodes = list(_walk(pred))
    return all(any(node == a for node in nodes) for a in atoms)


def _present(pred: object, atoms: tuple, negated: bool = False, alternative: bool = False) -> bool:
    """Whether a value restricts the rows of pred exactly as written: a conjunct of its own, its
    negation as a conjunct, or a member of a written alternative."""
    if not isinstance(pred, tuple):
        return False
    if negated:
        return ("not", atoms) in pred
    if alternative:
        return any(
            isinstance(m, tuple) and m[:1] == ("or",) and isinstance(m[1], tuple) and atoms in m[1]
            for m in pred
        )
    return all(a in pred for a in atoms)


def _closed(op: str, value: int) -> tuple[str, int]:
    if op in _INT_OPS:
        closed, step = _INT_OPS[op]
        return closed, value + step
    return op, value


def _kind_of(agg: tuple, unit: str) -> bool:
    kind, field = agg[0], agg[1]
    if unit == "rows":
        return kind == "count"
    if unit in ("cents", "units"):
        return kind == "sum" and field == unit
    if unit in ("days", "areas"):
        return kind == "distinct" and field == {"days": "day", "areas": "area"}[unit]
    return False


class _Proof:
    def __init__(self, g: Grounded, roles: Roles) -> None:
        self.g = g
        self.roles = roles
        n = _Normal()
        self.atoms = {i: n.pred(v.test) for i, v in enumerate(g.values, 1)}
        self.numbers = {
            m: n.pred([b.op, b.unit, b.value])
            for m, b in enumerate(g.bounds, 1)
            if b.unit in ("cents", "units") and not b.window
        }
        qualifying = [c for c in roles.clauses if c.kind != "region"]
        everywhere = [set(c.values) for c in qualifying]
        self.universal = set.intersection(*everywhere) if everywhere else set()
        rows = [set(c.rows) for c in qualifying]
        # A per-event number written in every clause may be a row filter before aggregation.
        self.universal_rows = set.intersection(*rows) if rows else set()

    def regions(self) -> set[int]:
        return {i for c in self.roles.clauses if c.kind == "region" for i in c.values}

    def own(self, clause: Clause, aggs: list[tuple], within: Clause | None = None) -> bool:
        """The aggregates hold the clause's own values and per-event numbers as written, and no
        value or number written only elsewhere. `within` is the comparison a side belongs to."""
        roles = self.roles
        preds = [agg[2] for agg in aggs]
        if not preds:
            return False
        for i in clause.values:
            negated, alternative = i in clause.negated, i in clause.alternatives
            if not any(_present(p, self.atoms[i], negated, alternative) for p in preds):
                return False
        for m in clause.rows:
            if not all(_present(p, self.numbers[m]) for p in preds):
                return False  # the SAME events meet the description and the amount
        for i in clause.anchor:
            if not any(_mentions(p, self.atoms[i]) for p in preds):
                return False  # the anchor's own values, inside the anchor term
        mine = set(clause.values) | set(clause.anchor) | self.universal | self.regions()
        if within is not None:
            # A value written on neither side of the comparison (after both) may be on both.
            mine |= set(within.values) - set(within.left) - set(within.right)
        others = {
            j
            for c in roles.clauses
            if c is not clause and c is not within
            for j in (*c.values, *c.anchor, *c.left, *c.right)
        }
        if within is not None:
            others |= set(within.left) | set(within.right)
            others -= set(clause.values)
        for i in self.atoms:
            if i in mine:
                continue
            if (i in roles.reported or i in others) and any(_mentions(p, self.atoms[i]) for p in preds):
                return False
        # Numbers of other clauses and of the report never bound this clause's events.
        foreign = {m for c in roles.clauses if c is not clause for m in c.rows} | set(roles.report_bounds)
        for m in foreign - set(clause.rows) - self.universal_rows:
            if m in self.numbers and any(_mentions(p, self.numbers[m]) for p in preds):
                return False
        return True

    def fits(self, clause: Clause, cond: tuple) -> bool:
        g = self.g
        if clause.kind == "compare":
            if cond[0] != "compare" or cond[1] not in ("gt", "lt"):
                return False
            a, b = _aggregates(cond[2]), _aggregates(cond[3])
            if len(a) != 1 or len(b) != 1:
                return False
            if not (_kind_of(a[0], clause.unit) and _kind_of(b[0], clause.unit)):
                return False
            # Each side holds its own values and never a value written only on the other side.
            left = Clause(clause.start, clause.end, "side", tuple(sorted(set(clause.left))))
            right = Clause(clause.start, clause.end, "side", tuple(sorted(set(clause.right))))
            for op, x, y in ((cond[1], a, b), (_MIRROR[cond[1]], b, a)):
                if op == clause.direction and self.own(left, x, clause) and self.own(right, y, clause):
                    return True
            return False
        aggs = _aggregates(cond[2:])
        if clause.timed and clause.kind == "exists":
            # An existence ordered relative to an anchor: a count of at least one such row, or an
            # extreme day of the target rows compared with the anchor. The relation itself
            # (direction, endpoints, offsets, anchor kind) is the order obligation's.
            if cond[0] == "bound" and cond[1:2] == ("ge",) and cond[3] == 1 and _is_aggregate(cond[2]):
                # Some row meets the relation; a named extreme ("their latest X") is not some row.
                return cond[2][0] == "count" and not clause.target_extreme and self.own(clause, [cond[2]])
            extremes = [x for x in aggs if x[0] in ("min", "max") and x[1] == "day"]
            if not extremes or len(extremes) != len(aggs):
                return False
            # An extreme of the target's rows proves existence only without an upper end in the
            # cue's direction: the latest day after, the earliest day before. A bounded window is
            # exact for neither. An extreme the wording names for the target is that one only.
            if clause.target_extreme:
                want = clause.target_extreme
            elif clause.windows:
                return False
            else:
                want = "max" if clause.cue.startswith(">") else "min"
            if any(x[0] != want for x in extremes):
                return False
            return self.own(clause, extremes)
        if cond[0] != "bound":
            return False
        _, op, term, value = cond
        if clause.kind == "budget":
            b = g.bounds[clause.bounds[0] - 1]
            return term == ("parent", "budget") and (op, value) == _closed(b.op, b.value)
        if not _is_aggregate(term):
            return False
        agg = term
        if clause.kind == "exists":
            return agg[0] == "count" and (op, value) == ("ge", 1) and self.own(clause, [agg])
        if clause.kind == "absent":
            return agg[0] == "count" and op in ("eq", "le") and value == 0 and self.own(clause, [agg])
        b = g.bounds[clause.bounds[0] - 1]
        closed = _closed(b.op, b.value)
        if clause.kind in ("count", "distinct"):
            return _kind_of(agg, b.unit) and (op, value) == closed and self.own(clause, [agg])
        if clause.kind == "amount":
            total = _kind_of(agg, b.unit) and (op, value) == closed and self.own(clause, [agg])
            if total and not b.each:
                return True
            if clause.total:
                return False
            # A row amount: an existence over rows meeting the number.
            row = Clause(clause.start, clause.end, "exists", clause.values, rows=clause.bounds)
            return agg[0] == "count" and (op, value) == ("ge", 1) and self.own(row, [agg])
        return False


def _dated(cond: tuple) -> bool:
    """A condition on a day relation: a day difference, or a day compared with the parent's."""
    return any(
        isinstance(x, tuple) and (x[:1] == ("days",) or x == ("parent", "opened")) for x in _walk(cond)
    )


def obligations(found: Reading, plan: object, daily: bool = False) -> tuple[str, ...]:
    """Every role obligation the plan breaks; empty only when all are shown on its normal form.

    `daily`: the wording groups by calendar day ("on the same day", "a day with ..."), so the
    conditions hold per entity and day and the report is read after that grouping.
    """
    roles, g = found.roles, found.basis
    if roles is None or g is None:
        return ("scope", "role:unread")
    if roles.gaps:
        return ("scope", *(f"role:{x}" for x in roles.gaps))
    try:
        s = structure(plan)
    except (_NoForm, *_ERRORS):
        return ("scope", "role:grain")
    proof = _Proof(g, roles)
    out: list[str] = []
    if daily and s.grain != "entity-day":
        out.append("role:daily-grain")
    if not daily and s.grain == "entity-day":
        out.append("role:grain")
    # The report: the asked unit, its peak or difference, and its own values and numbers.
    report_aggs = _aggregates(s.report[1]) if s.report[0] == "total" else []
    if roles.unit == "entities":
        if s.report != ("entities",):
            out.append("role:report")
    elif roles.unit == "budget":
        if s.report != ("parent-amount",):
            out.append("role:report")
    elif not report_aggs or not all(_kind_of(agg, roles.unit) for agg in report_aggs):
        out.append("role:report")
    if s.report[0] == "total":
        term = s.report[1]
        peaked = isinstance(term, tuple) and term[:1] == ("peak",)
        if bool(roles.peak) != peaked or (peaked and term[1] != roles.peak):
            out.append("role:peak")
        subtracted = any(isinstance(x, tuple) and x[:1] == ("sub",) for x in _walk(term))
        if roles.difference != subtracted:
            out.append("role:difference")
    qualifying = {
        i for c in roles.clauses if c.kind != "region" for i in (*c.values, *c.anchor, *c.left, *c.right)
    }
    regions = proof.regions()
    condition_preds = [agg[2] for c in s.conditions for agg in _aggregates(c)]
    # A difference reports two operands, each with its own values; any other report is one
    # aggregate (or a peak of one), which holds every report value.
    some = any if roles.difference else all
    # Every value written in the head restricts the reported rows as written, also one the
    # clauses share: a missing or negated shared predicate is another report.
    for i in sorted(roles.reported - regions):
        negated = i in roles.negated
        if not report_aggs or not some(_present(agg[2], proof.atoms[i], negated) for agg in report_aggs):
            out.append("role:report-value")
    for i in sorted(qualifying - roles.reported):
        if any(_mentions(agg[2], proof.atoms[i]) for agg in report_aggs):
            out.append("role:qualify-leak")
    # The reverse direction of a report threshold: a number that bounds a qualifier's events
    # never restricts the reported rows (a row filter before aggregation would).
    clause_numbers = {m for c in roles.clauses for m in (*c.rows, *c.anchor_rows)}
    clause_numbers |= {m for c in roles.clauses if c.kind == "amount" for m in c.bounds}
    for m in sorted(clause_numbers - set(roles.report_bounds)):
        atoms = proof.numbers.get(m)
        if atoms is not None and any(_mentions(agg[2], atoms) for agg in report_aggs):
            out.append("role:qualify-number-leak")
    for m in sorted(roles.report_bounds):
        atoms = proof.numbers.get(m)
        if atoms is None or not report_aggs or not some(_present(agg[2], atoms) for agg in report_aggs):
            out.append("role:report-number")
        elif any(_mentions(p, atoms) for p in condition_preds):
            # A report-only threshold never limits which entities qualify (a row filter before
            # aggregation puts it into every qualifying aggregate as well).
            out.append("role:report-number-leak")
    # Clauses: each one condition of its own; no condition without a clause.
    left = list(s.conditions)
    for clause in roles.clauses:
        if clause.kind == "region":
            outside = bool(clause.negated)
            every = condition_preds + [a[2] for a in report_aggs]
            for i in clause.values:
                atoms = proof.atoms[i]
                if not (
                    _present(s.parents, atoms, outside)
                    or (every and all(_present(p, atoms, outside) for p in every))
                ):
                    out.append("role:region")
            continue
        match = next((c for c in left if proof.fits(clause, c)), None)
        if match is None:
            out.append("role:clause")
            continue
        left.remove(match)
        if clause.timed:
            # Further bounds of the same day relation ("days(opened, v0) >= 2" and "<= 4" on one
            # extreme day) belong to this clause; the order obligation proves them exactly.
            extremes = [x for x in _aggregates(match) if x[0] in ("min", "max")]
            for c in list(left):
                if extremes and _dated(c) and _aggregates(c) == extremes:
                    left.remove(c)
    if left:
        out.append("role:extra-condition")
    return ("scope", *dict.fromkeys(out)) if out else ()


def summary(found: Reading) -> dict:
    """The audit form of the roles: each clause with its span, kind and bindings."""
    roles = found.roles
    if roles is None:
        return dict(reason=found.reason or "unread", qualified=found.qualified, clauses=[], gaps=[])
    return dict(
        reason=found.reason,
        qualified=found.qualified,
        unit=roles.unit,
        head=list(roles.head),
        reported=sorted(roles.reported),
        clauses=[
            dict(
                start=c.start,
                end=c.end,
                kind=c.kind,
                values=list(c.values),
                bounds=list(c.bounds),
                rows=list(c.rows),
                anchor=list(c.anchor),
                timed=c.timed,
            )
            for c in roles.clauses
        ],
        gaps=list(roles.gaps),
    )
