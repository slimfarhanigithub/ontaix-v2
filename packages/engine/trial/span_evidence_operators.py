"""Word-level operators of the candidate path: a small closed class of English words read as a
transformation of a plan, or as a statement a plan must make true.

The candidate reader lists nothing where its scan leaves a word unread that can change what a
question asks. An operator reads such a word with its operands, takes both out of the scan, and
gives the plan one or more readings; each reading is a function from a plan to a plan (or to
nothing, where the plan cannot carry it):

    operator     words                                   readings
    negation     not, n't, non, never, no, without,      the rows that match are left out; with never,
                 neither                                 no and without also: the entities with such a
                                                         row are left out
    exclusion    unless, except, excluding, ignoring,    the rows that match the rest of the clause are
                 leaving out, apart from, other than,    left out; where the clause names the entity,
                 not counting                            the entities with such a row are left out
    condition    if, when, provided (also after only)    only the rows that match the rest of the clause
    universal    every, each, all before the row noun    the entities with no row that fails, and with
                 and a condition; only before a          a row that meets it; on a release with parent
                 condition                               records also those without any row
    occurrence   once, twice, N times, again,            the entities with exactly, at least or more
                 repeatedly, after more than, at least,  than that many matching rows; a bare number
                 exactly, only                           is read both as exactly and as at least
    quantifier   each, every, all, per before a noun     a statement: rows are counted or added one by
                                                         one, or the plan forms one group per entity
                                                         or per place
    distinct     distinct, different, unique, separate   a statement: entities or days are counted once
    difference   subtract A from B; A less B; A net of   the second quantity is taken from the first,
                 B                                       with its sign
    comparison   comparing A with B                      a statement: the plan compares those places
    threshold    a clause that restates a bound          a statement: the plan holds that bound, in
                 ("strictly above 500", "41 and above")  whole numbers
    boundary     included, inclusive, both ends,         a statement: the day bounds count their ends
                 itself counts; excluded, exclusive      (or do not)
    sign         credits never pass the limit; they      a statement: a bound on each row lets no
                 drop out on their own                   amount below zero through
    empty        if none qualifies the answer is 0       a statement, true of every plan of the family
    absent       an entity with no row is left out       a statement: no group without rows is counted
    concession   even if the same one appears twice      a statement about repeated rows that changes
                                                         no plan
    edge         exactly N counts, or does not           a statement: every bound beside N agrees
    open         whatever the status; ignore the place   a statement: the plan puts no condition on
                                                         that field
    ties         ties do not matter because only the     a statement: the plan picks no single group
                 two totals are compared
    value        a state written as a verb or a noun     the word is read as that state, where it
                 ("Northgate repainted", "one polish",   stands; a statement: the plan restricts
                 "the sanding jobs")                     rows to it
    likeness     (same record, day and amount) beside    a statement: rows are counted one by one
                 a remark on rows that look alike
    other        with no row of any other status         a statement: the plan keeps entities with no
                                                         row outside the condition

An operator is tried only on a word the scan leaves unread, and only with operands it reads in
full: a word of meaning between the operator word and its operand is no match, and the word then
refuses the list as before. A statement is a reading that returns the plan unchanged when it is
true of it. Nothing here names a release: operands are the release terms the lexer found.

No model, no data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.relation_path import _ERRORS
from trial.span_evidence_claims import Claim, holds
from trial.span_evidence_guard import FRAMING, meaning, state_named
from trial.span_evidence_items import GENERAL, scan, stem
from trial.span_evidence_notes import _HOLDS, View
from trial.span_evidence_plans import _rows, absolute, view
from trial.span_evidence_terms import WDAY, WINDOW, P
from trial.span_staged_spec import ALL, Rows, Spec
from trial.span_staged_terms import (
    _MONTHS,
    AREA,
    AREAN,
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

Key = tuple[int, int]
Apply = Callable[[Spec, Release], Spec | None]


def _set(text: str) -> frozenset[str]:
    return frozenset(text.split())


_GLUE = _set(
    """
    the a an is are was were be been being it its they them their those these that this which who
    whose with in at on of by from as any such ones one to for had has have having do does did
    done made performed carried recorded logged dated booked took taken place happened occurred
    marked tagged labelled labeled coded classed classified registered noted listed reported found
    showed shown showing
    """
)
_NOUNS = (ITEM, ROW, STATUS, AREAN, REGIONN)
_VALUES = (STATE, AREA, ZONE, FLAG, FLAGADJ)
_TIGHT = _set("not non never no without neither lacking lacks")
_ENTITY_TIGHT = _set("never no without lacking lacks")
_WIDE = _set(
    """
    unless except excepting excluding exclude ignoring ignore omitting omit skipping skip
    disregarding disregard besides
    """
)
_WIDE2 = {
    "leaving": _set("out aside"),
    "leave": _set("out aside"),
    "left": _set("out aside"),
    "apart": _set("from"),
    "aside": _set("from"),
    "other": _set("than"),
    "not": _set("counting including"),
    "without": _set("counting including"),
}
_ANY = _set("every each all some whole entire least")
_COUNTED = _set("count counts counted include includes included qualify qualifies")
_BE = _set("is are was were be been have has had")
# Verbs that turn what follows round: never skipped on the way to an operand.
_TURNS = _set("missed avoided escaped lacked stopped ceased refused declined denied prevented omitted")
_IF = _set("if when whenever provided")
# Verbs that say when something happened, not which kind of thing it was.
_ASPECT = _set(
    """
    start starts started begin begins began begun finish finishes finished complete completes
    completed end ends ended stop stops stopped pause pauses paused resume resumes resumed open
    opens opened close closes closed pass passes passed run runs ran last lasts lasted
    """
)
_DETERMINERS = _set("a an the one any each every several some another this that these those")
_RELATIVE = _set("that which who")
_OF = _set("of")
_AUXILIARY = _set("is are was were been being be got get gets has have had did does do")
_EVERY = _set("every each all")
_OF = _set("single one of the its their his her these those such and")
_PER = _set("every each per")
_DISTINCT = _set("distinct different unique separate")
_SUBTRACT = _set("subtract subtracting deduct deducting")
_COMPARE = _set("comparing compare compared")
_VERSUS = _set("with and to against versus vs")
_CREDIT = _set("credit credits refund refunds rebate rebates reversal reversals")
_AMOUNTS = _set("amount amounts value values charge charges cost costs figure figures entry entries")
_DAYS = _set("day days date dates")
_ONCE = {"once": 1, "twice": 2, "thrice": 3}
_AGAIN = _set("again repeatedly repeated")
_SAME_DAY = _set("same per each every a one single different given any")
_CMP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("no", "less", "than"), "ge"),
    (("not", "less", "than"), "ge"),
    (("no", "fewer", "than"), "ge"),
    (("not", "fewer", "than"), "ge"),
    (("no", "more", "than"), "le"),
    (("not", "more", "than"), "le"),
    (("more", "than"), "gt"),
    (("greater", "than"), "gt"),
    (("higher", "than"), "gt"),
    (("fewer", "than"), "lt"),
    (("less", "than"), "lt"),
    (("lower", "than"), "lt"),
    (("at", "least"), "ge"),
    (("at", "most"), "le"),
    (("up", "to"), "le"),
    (("over",), "gt"),
    (("above",), "gt"),
    (("exceeding",), "gt"),
    (("beyond",), "gt"),
    (("below",), "lt"),
    (("under",), "lt"),
    (("exactly",), "eq"),
    (("precisely",), "eq"),
)
_UP = _set("more above over higher greater up upwards")
_DOWN = _set("less fewer below under lower")
_BOUND_TEXT = {
    "ge": "at least {n}",
    "gt": "more than {n}",
    "le": "at most {n}",
    "lt": "fewer than {n}",
    "eq": "exactly {n}",
}

# The words of a clause that says how the ends of a window count.
_ENDS = _set(
    """
    both ends end endpoints days day dates date bounds limits the of that those these two first
    last start and too also itself themselves in as well are is count counts counted counting
    including on a an each
    """
)
_CLOSED = _set("included inclusive inclusively")
_OPENED = _set("excluded exclusive exclusively")
_COUNTING = _set("count counts counted counting")
_LEAD = _set("so only i.e ie meaning just")
_VERDICT = _set("counts count qualifies qualify passes pass")
_ZERO_WORDS = _set("zero nil")
_RESULT = _set(
    """
    the answer result total figure number sum is are be should will would then give return report
    say of and
    """
)
_ANSWERS = _set("the answer give return report then say result")
_NONE = _set("no none nothing nobody zero")
_QUALIFY = _set(
    """
    qualify qualifies qualified qualifying match matches matched matching exist exists remain
    remains meet meets fit fits pass passes apply applies counts count left found kept survive
    survives there all at such or more than least fewer less over above under below and
    """
)
_SIGN_FAIL = _set(
    """
    negative are is being be they them it so and which that the a any can could will would never
    not cannot pass passes reach reaches exceed exceeds meet meets clear clears qualify count counts
    above over below under limit threshold bound bar test cut cutoff line mark drop drops out left
    excluded fail fails on their own always automatically anyway already of cent cents such thus
    therefore do does stay stays fall falls short get gets past naturally
    """
)
_LIMIT = _set("limit threshold bound bar test cut cutoff line mark")
_FAILS = _set("never not cannot below under drop drops left excluded fail fails short")
_OUT = _set("excluded dropped ignored skipped removed")
_KEPT = _set("kept counted count qualify qualifies included")
_ABSENT = _set(
    """
    every each all with having without no zero not none during for is are left out does do count
    counted kept qualify qualifies included excluded dropped ignored skipped removed drops drop at
    first step stage start outset already so and
    """
)
_DUPLICATES = _set(
    """
    including include includes counting count counted counts keep keeping each every all that look
    looks like looking duplicate duplicates duplicated duplicate-looking repeated identical twice
    too also well separately even and so use using
    """
)
_DOUBLED = _set("duplicate duplicates duplicated duplicate-looking repeated identical")
_LEVEL = _set(
    """
    total totals sum sums amount amounts figure exactly precisely equal equals equalling own does
    do not doesn't don't count counts qualify qualifies counted greater more higher larger than
    still also and so
    """
)
_ONE_BY_ONE = "rows are counted or added one by one"
_DENIED = _set("not doesn't don't isn't aren't excluded")
_TIES = _set(
    """
    tie ties tied do does not matter matters change changes nothing no difference because since
    only two totals total counts count figures sums are is subtracted compared asked for largest
    smallest highest lowest most fewest and so here either way same still just plain between
    """
)
_CONCEDE = _set(
    """
    even if when though no matter how however many much several multiple more than once twice times
    time repeated repeatedly again same appears appear occurs occur shows show up or and rows row
    identical look looks duplicate duplicates duplicated whether
    """
)
_REPEATS = _set(
    "many several multiple once twice times repeated repeatedly again same identical duplicate duplicates"
)
_EXACT = _set("exactly precisely equal equals")
_EACH_WORDS = _set(
    """
    count counts counted counting each every all single one row rows once separately individually
    own on only just exactly time itself by as and
    """
)
_SINGLY = _set("once separately individually counts counted count")
_OPEN = _set("ignore ignoring disregard disregarding whatever whichever regardless irrespective")
_OPEN_GLUE = _set("what which may might matter no all every other and or")
_ELSEWHERE = _set("anywhere elsewhere")


@dataclass(frozen=True)
class Reading:
    """One reading of an operator: what it says in plain words, and the plan it makes of a plan
    (None where the plan cannot carry it)."""

    text: str
    apply: Apply
    statement: bool = False  # it changes no plan: it is checked after every transformation
    # The kinds of claim of the claims reader the plan it makes is true of by its construction.
    settles: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Use:
    """One operator read in a question: the words it consumed, the tokens it takes out of the
    scan, and its readings. A plan is listed only when one reading of every use applies to it."""

    operator: str
    words: tuple[str, ...]
    taken: frozenset[Key]
    readings: tuple[Reading, ...]
    whole: bool = False  # it read whole clauses as one statement about the plan
    swaps: tuple[tuple[Key, str], ...] = ()  # words rewritten for the scan
    links: tuple[tuple[Key, tuple[Tok, ...]], ...] = ()  # words the scan reads as these terms


def find(clauses: list[tuple[tuple[Tok, ...], int, bool]], unread: frozenset[Key], r: Release) -> list[Use]:
    """The operators of the clauses of main content, each clause given with its sentence number and
    whether the scan reads nothing of it. `unread` holds the tokens the scan leaves unread."""
    out: list[Use] = []
    done: set[int] = set()
    for size in (1, 2, 3):
        for i in range(len(clauses) - size + 1):
            run = range(i, i + size)
            if any(k in done for k in run) or len({clauses[k][1] for k in run}) != 1:
                continue
            cut = [[t for t in clauses[k][0] if t.kind != P] for k in run]
            toks = [t for part in cut for t in part]
            blocked = any(clauses[k][2] for k in run) or any(_key(t) in unread for t in toks)
            if not all(cut) or not blocked:
                continue
            got = _remark(toks, len(cut[0]), r)
            if got is not None:
                out.append(got)
                done.update(run)
    for k, (tokens, _, _) in enumerate(clauses):
        if k not in done:
            out += _phrases([t for t in tokens if t.kind != P], unread, r)
    one_by_one = any(reading.text == _ONE_BY_ONE for use in out for reading in use.readings)
    return [use for use in out if use.operator != "likeness" or one_by_one]


def consumed(uses: list[Use]) -> tuple[str, ...]:
    """Every word the operators of a question consumed, in reading order."""
    return tuple(word for use in uses for word in use.words)


def _key(t: Tok) -> Key:
    return (t.start, t.end)


def _w(toks: list[Tok], i: int, words: frozenset[str] | set[str]) -> bool:
    return 0 <= i < len(toks) and toks[i].kind == WORD and toks[i].text in words


def _num(t: Tok) -> int | None:
    if isinstance(t.value, bool) or not isinstance(t.value, int):
        return None
    return t.value if t.kind in (NUM, WORD) else None


def _day(t: Tok) -> bool:
    """A word of a day: the day field of the release, a weekday, or the plain word."""
    return t.kind in (DAY, WDAY) or (t.kind == WORD and t.text in _DAYS)


def _plain(t: Tok) -> bool:
    """A word without a value that cannot change what is asked."""
    return t.kind == WORD and t.value is None and meaning(t.text) is None


def _participle(t: Tok) -> bool:
    """A plain word shaped like a participle ("diagnosed", "taken"): the verb of a condition."""
    return _plain(t) and t.text.endswith(("ed", "en")) and t.text not in _TURNS


def _event(r: Release):
    return r.detail if isinstance(r, RelatedRelease) else r


def _seen(spec: Spec, r: Release) -> View | None:
    try:
        return view(spec, r)
    except _ERRORS:
        return None


def _check(text: str, test: Callable[[Spec, View], bool]) -> Reading:
    """A statement: the plan unchanged where the statement is true of it."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        seen = _seen(spec, r)
        return spec if seen is not None and test(spec, seen) else None

    return Reading(text, apply, statement=True)


def _use(operator: str, toks: list[Tok], at: list[int], readings: list[Reading], whole: bool = False) -> Use:
    picked = [toks[i] for i in sorted(set(at))]
    return Use(
        operator,
        tuple(t.text for t in picked),
        frozenset(_key(t) for t in picked),
        tuple(readings),
        whole,
    )


# --- operands ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class _Operand:
    rows: Rows
    values: tuple[int, ...]  # the positions of the tokens of its conditions
    end: int
    entity: bool  # it names the entity whose rows the conditions are about
    text: str


def _operand(toks: list[Tok], start: int, r: Release, wide: bool) -> _Operand | None:
    """The conditions written from `start`: the next one (tight), or every one to the end of the
    clause (wide). Between them stand only plain words and nouns of the release; a word of meaning
    is no match."""
    rows = ALL
    values: list[int] = []
    texts: list[str] = []
    entity = False
    spare = 1
    i = start
    n = len(toks)
    while i < n:
        t = toks[i]
        if t.kind == WORD and t.text in _GLUE or t.kind in _NOUNS:
            i += 1
            continue
        if wide and (t.kind == ENT or _w(toks, i, _ANY)):
            entity = entity or t.kind == ENT
            i += 1
            continue
        if wide and values and _w(toks, i, {"and"}):
            i += 1
            continue
        got = _atom(toks, i, r)
        if got is None:
            if _participle(t) and spare:
                spare -= 1
                i += 1
                continue
            return None
        piece, j, text = got
        merged = rows.merge(piece)
        if merged is None:
            return None
        rows = merged
        values += range(i, j)
        texts.append(text)
        i = j
        if not wide:
            break
    if not values:
        return None
    return _Operand(rows, tuple(values), i, entity, " and ".join(texts))


def _atom(toks: list[Tok], i: int, r: Release) -> tuple[Rows, int, str] | None:
    """One condition at `i`: a list of values of one field, the marker, a word of an amount below
    zero, or a bound on a field or a day as the scan reads it."""
    t = toks[i]
    if t.kind in (STATE, AREA, ZONE):
        found = {str(t.value)}
        names = [t.text]
        j = i + 1
        while j < len(toks):
            if toks[j].kind == t.kind:
                found.add(str(toks[j].value))
                names.append(toks[j].text)
                j += 1
            elif _w(toks, j, {"or", "nor"}) and j + 1 < len(toks) and toks[j + 1].kind == t.kind:
                j += 1
            else:
                break
        name = {STATE: "states", AREA: "areas", ZONE: "zones"}[t.kind]
        return Rows(**{name: frozenset(found)}), j, " or ".join(names)  # type: ignore[arg-type]
    if t.kind == WINDOW and isinstance(t.value, tuple) and len(t.value) == 2:
        first, last = (str(day) for day in t.value)
        return Rows(days=(("ge", first), ("le", last))), i + 1, f"a day from {first} to {last}"
    if t.kind == WORD and t.text in _CREDIT:
        return Rows(bounds=(("cents", "lt", 0),)), i + 1, t.text
    if _w(toks, i, {"negative"}):
        j = i + 1
        if j < len(toks) and (toks[j].kind == CENTS or _w(toks, j, _AMOUNTS)):
            j += 1
        return Rows(bounds=(("cents", "lt", 0),)), j, "negative amounts"
    best: tuple[Rows, int, str] | None = None
    for j in range(i + 1, min(len(toks), i + 8) + 1):
        piece = _scanned(toks[i:j], r)
        if piece is None:
            if best is not None:
                break
            continue
        best = (piece, j, " ".join(x.text.strip() for x in toks[i:j]))
    return best


def _scanned(part: list[Tok], r: Release) -> Rows | None:
    """The one row condition a fragment states as the scan reads it alone, or None."""
    if not any(t.kind in (NUM, DATE, WINDOW, FLAG, FLAGADJ, WDAY) for t in part):
        return None
    try:
        alone = scan([*((t, 0) for t in part), (Tok(P, "."), 0)], r)
        if alone.heads or alone.each or alone.extremes or alone.diff or alone.first or alone.last:
            return None
        if alone.next or alone.top is not None or alone.versus:
            return None
        if alone.residual:
            return None
        if len(alone.conds) + len(alone.bounds) != 1:
            return None
        if alone.bounds:
            b = alone.bounds[0]
            if b.target not in ("units", "cents") or b.summed:
                return None
            return Rows(bounds=((b.target, b.op, b.n),))
        if alone.conds[0].kind in ("pdays", "pweekdays"):
            return None
        return _rows(alone.conds, None)
    except _ERRORS:
        return None


def _negate(rows: Rows, r: Release) -> Rows | None:
    """The rows that do not match, when that is again a conjunction."""
    if rows.atoms() != 1:
        return None
    if rows.areas is not None:
        rest = frozenset(_event(r).permitted_areas) - rows.areas
        return Rows(areas=rest) if rest else None
    if rows.zones is not None:
        if not isinstance(r, RelatedRelease):
            return None
        rest = frozenset(r.permitted_zones) - rows.zones
        return Rows(zones=rest) if rest else None
    if rows.weekdays is not None:
        rest = frozenset(range(1, 8)) - rows.weekdays
        return Rows(weekdays=rest) if rest else None
    return rows.negated()


# --- plan transformations ---------------------------------------------------------------------------
def _split(spec: Spec) -> tuple[Rows, Rows] | None:
    """A plan of one figure over rows: the conditions of the parent record, and those of the rows."""
    if spec.group is not None or spec.keeps or spec.result[0] not in ("rows", "sum", "entities"):
        return None
    full = spec.scope.merge(spec.result[-1])
    if full is None:
        return None
    top = Rows(zones=full.zones, opened=full.opened, opened_weekdays=full.opened_weekdays)
    return top, replace(full, zones=None, opened=(), opened_weekdays=None)


def _filtered(rows: Rows, entities: bool = True) -> Apply:
    """One more condition on every row; not of a count of entities unless `entities`."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        if not entities and _counts_entities(spec):
            return None
        merged = spec.scope.merge(rows)
        return None if merged is None else replace(spec, scope=merged)

    return apply


def _counts_entities(spec: Spec) -> bool:
    return spec.group == "entity" or (spec.group is None and spec.result[0] == "entities")


def _without(rows: Rows, scoped: bool, empty: bool = False, figures: bool = True) -> Apply:
    """The entities with no matching row: of a count of entities, of a figure over rows (where
    `figures`), or one more stage of a plan per entity. `scoped` takes the matching rows among
    the other conditions; `empty` also keeps a parent record without any row."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        if spec.group == "entity" and spec.result[0] in ("groups", "groups_with", "rows", "sum"):
            if scoped or empty:
                return None
            return replace(spec, keeps=(*spec.keeps, (("rows", rows), "eq", 0)))
        parts = _split(spec)
        if parts is None or (spec.result[0] != "entities" and not figures):
            return None
        top, inner = parts
        none = rows.merge(inner) if scoped else rows
        if none is None or (scoped and none == rows):
            return None
        keeps: tuple = ((("rows", none), "eq", 0),)
        if spec.result[0] != "entities":
            return None if empty else Spec(top, "entity", ("rows", none), keeps, (*spec.result[:-1], inner))
        if inner != ALL or isinstance(r, RelatedRelease):
            if empty and inner != ALL:
                return None
            if not empty:
                keeps = (*keeps, (("rows", inner), "ge", 1))
        elif empty:
            return None
        return Spec(top, "entity", ("rows", none), keeps, ("groups",))

    return apply


def _all_meet(rows: Rows, fails: Rows, rest: Rows, empty: bool) -> Apply:
    """The entities with no row that fails the condition among the rows of the other conditions;
    with a row that meets it unless `empty`."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        parts = _split(spec)
        if parts is None or spec.result[0] != "entities":
            return None
        if empty and not isinstance(r, RelatedRelease):
            return None
        top, inner = parts
        among = inner.merge(rest)
        if among is None:
            return None
        bad, good = fails.merge(among), rows.merge(among)
        if bad is None or good is None:
            return None
        keeps: tuple = ((("rows", bad), "eq", 0),)
        if not empty:
            keeps = (*keeps, (("rows", good), "ge", 1))
        return Spec(top, "entity", ("rows", bad), keeps, ("groups",))

    return apply


def _times(op: str, n: int) -> Apply:
    """The entities with that many matching rows."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        parts = _split(spec)
        if parts is None or spec.result[0] != "entities":
            return None
        if op == "ge" and n == 1:
            return spec
        top, inner = parts
        return Spec(top, "entity", ("rows", inner), ((("rows", inner), op, n),), ("groups",))

    return apply


def _from(value: str) -> Apply:
    """A signed difference of two with `value` as the side taken away."""

    def apply(spec: Spec, r: Release) -> Spec | None:
        head = spec.result
        if head[0] != "gap" or absolute(spec) or value not in (str(head[5]), str(head[6])):
            return None
        if str(head[6]) == value:
            return spec
        return replace(spec, result=(*head[:5], head[6], head[5], *head[7:]))

    return apply


def _signed(spec: Spec, r: Release) -> Spec | None:
    return spec if spec.result[0] == "gap" and not absolute(spec) else None


# --- phrases inside a clause ------------------------------------------------------------------------
def _phrases(toks: list[Tok], unread: frozenset[Key], r: Release) -> list[Use]:
    out: list[Use] = []
    taken: set[Key] = set()
    for i in range(len(toks)):
        if _key(toks[i]) in taken or toks[i].kind != WORD:
            continue
        for matcher in (
            _value,
            _occurrence,
            _exclusion,
            _negation,
            _condition,
            _only,
            _every,
            _per,
            _distinct,
            _difference,
            _comparison,
            _closing,
        ):
            got = matcher(toks, i, unread, r)
            if got is not None and not (got.taken & taken):
                out.append(got)
                taken |= got.taken
                break
    return out


def _value(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    """A state written in another form than its name, where the form can only name the rows of
    that state: as a noun behind a determiner, a number or "of" ("the repainting done at
    Northgate", "at least one repainting", "the cost of repainting"), as the verb of a place
    ("Northgate repainted", "the yard that polished the most"), as what was done to a quantity
    ("panels polished"), as the predicate of the row noun ("jobs that were sanded") or directly
    before the row noun ("sanding jobs"). The
    scan then reads the state where the word stands. A state named like a verb that says when
    something happened ("started", "completed", "passed") is not read from such a form."""
    t = toks[i]
    if _key(t) not in unread or t.value is not None:
        return None
    found = state_named(t.text, r)
    if found is None or stem(t.text) in _ASPECT or t.text in _ASPECT:
        return None
    name, code = found
    before = toks[i - 1] if i else None
    after = toks[i + 1] if i + 1 < len(toks) else None
    k = i - 1
    while k >= 0 and _w(toks, k, _AUXILIARY):
        k -= 1
    subject = toks[k] if k >= 0 else None
    related = k >= 1 and _w(toks, k, _RELATIVE) and toks[k - 1].kind in (ITEM, ROW, AREA, AREAN)
    attributive = after is not None and after.kind in (ITEM, ROW)
    noun = before is not None and (_w(toks, i - 1, _DETERMINERS | _OF) or _num(before) is not None)
    verb = subject is not None and subject.kind in (AREA, ITEM, ROW)
    measured = before is not None and before.kind in (UNITW, UNITS)
    if not (attributive or noun or verb or related or measured):
        return None
    loose = after is not None and after.kind == WORD and after.value is None
    if noun and not attributive and loose and after is not None:
        if after.text not in GENERAL | FRAMING | _GLUE and meaning(after.text) is None:
            return None  # "the fixed fee": the word qualifies a noun the release does not hold
    state = Tok(STATE, name.casefold(), code, t.start, t.end)
    terms: tuple[Tok, ...] = (state,)
    if noun and not attributive:
        terms = (state, Tok(ITEM, _event(r).item.casefold(), None, t.start, t.end))
    reading = _check(f"rows of the state {name}", lambda spec, seen: code in seen.states)
    return replace(_use("value", toks, [i], [reading]), links=((_key(t), terms),))


def _compare(toks: list[Tok], i: int) -> tuple[str, int] | None:
    """A comparison written at `i`: its operator and where it ends."""
    for words, op in _CMP:
        if all(_w(toks, i + k, {word}) for k, word in enumerate(words)):
            return op, i + len(words)
    return None


def _occurrence(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    j = i
    op: str | None = None
    found = _compare(toks, j)
    if found is not None:
        op, j = found
    elif _w(toks, j, {"only", "just"}):
        op, j = "eq", j + 1
    if j >= len(toks):
        return None
    if _w(toks, j, set(_ONCE)):
        n, last, end = _ONCE[toks[j].text], j, j + 1
    elif _num(toks[j]) is not None and _w(toks, j + 1, {"times", "time"}):
        n, last, end = int(_num(toks[j]) or 0), j + 1, j + 2
    elif op is None and _w(toks, j, _AGAIN):
        op, n, last, end = "ge", 2, j, j + 1
    else:
        return None
    if _key(toks[last]) not in unread or n < 1:
        return None
    if op is None and _w(toks, end, {"only"}):
        op, end = "eq", end + 1
    # What is counted stands before: a row noun, a value or a day of the release.
    before = next((t for t in reversed(toks[:i]) if not (t.kind == WORD and t.text in _GLUE)), None)
    counted = (ITEM, ROW, STATE, STATUS, AREA, ZONE, AREAN, FLAG, FLAGADJ, DATE, WINDOW)
    if before is None or before.kind not in counted:
        return None
    after = (WINDOW, DATE, AREA, AREAN, ZONE, REGIONN)
    if not all(
        t.kind in after or (t.kind == WORD and t.text in _GLUE | {"during", "and"}) for t in toks[end:]
    ):
        return None
    if any(_day(t) and _w(toks, k - 1, _SAME_DAY) for k, t in enumerate(toks)):
        return None
    ops = [op] if op is not None else ["eq", "ge"]
    readings = [
        Reading(
            f"entities with {_BOUND_TEXT[o].format(n=n)} matching rows",
            _times(o, n),
        )
        for o in ops
        if o in _BOUND_TEXT
    ]
    return _use("occurrence", toks, list(range(i, end)), readings) if readings else None


def _left_out(found: _Operand, r: Release, word: str) -> list[Reading]:
    """The readings of a negated condition. Its rows are left out: never after "never", and after
    "no" and "without" not of a count of entities. The entities with such a row are left out: of
    a count of entities after a word of negation, and of any figure where the clause names the
    entity."""
    out: list[Reading] = []
    turned = _negate(found.rows, r)
    if turned is not None and not found.entity and word != "never":
        rows = _filtered(turned, entities=word not in _ENTITY_TIGHT)
        out.append(Reading(f"rows with {found.text} are left out", rows))
    whole = f"entities with any row with {found.text} are left out"
    settled = frozenset({"zero_fails"})
    if found.entity:
        out.append(Reading(whole, _without(found.rows, False), settles=settled))
    elif word:
        out.append(Reading(whole, _without(found.rows, False, figures=False), settles=settled))
        among = whole + ", such rows taken among the other conditions"
        out.append(Reading(among, _without(found.rows, True, figures=False), settles=settled))
        alone = whole + ", an entity without any row included"
        out.append(Reading(alone, _without(found.rows, False, empty=True, figures=False)))
    return out


def _negation(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    t = toks[i]
    if _key(t) not in unread or not (t.text in _TIGHT or t.text.endswith("n't")):
        return None
    if (t.text in _WIDE2 and _w(toks, i + 1, _WIDE2[t.text])) or _w(toks, i + 1, _COUNTED):
        return None
    found = _operand(toks, i + 1, r, wide=False)
    if found is None:
        return None
    readings = _left_out(found, r, t.text)
    return _use("negation", toks, [i, *found.values], readings) if readings else None


def _exclusion(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    t = toks[i]
    if _key(t) not in unread:
        return None
    if t.text in _WIDE2 and _w(toks, i + 1, _WIDE2[t.text]):
        start = i + 2
    elif t.text in _WIDE:
        start = i + 1
    else:
        return None
    found = _operand(toks, start, r, wide=True)
    if found is None or found.end != len(toks):
        return None
    readings = _left_out(found, r, "")
    return _use("exclusion", toks, list(range(i, len(toks))), readings) if readings else None


def _condition(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    k = i + 1 if _w(toks, i, {"only"}) and _key(toks[i]) in unread and _w(toks, i + 1, _IF) else i
    if not _w(toks, k, _IF) or _key(toks[k]) not in unread:
        return None
    at = list(range(i, k + 1))
    found = _operand(toks, k + 1, r, wide=True)
    if found is None or found.end != len(toks) or found.entity or found.rows.bounds:
        return None
    reading = Reading(f"only rows with {found.text}", _filtered(found.rows))
    return _use("condition", toks, [*at, *found.values], [reading])


def _only(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if not _w(toks, i, {"only"}) or _key(toks[i]) not in unread:
        return None
    found = _operand(toks, i + 1, r, wide=False)
    if found is None or not (
        found.values[0] == i + 1 or (found.values[0] == i + 2 and _w(toks, i + 1, {"the"}))
    ):
        return None
    if not any(t.kind in (ITEM, ROW) for t in toks[found.end : found.end + 2]):
        return None
    readings = _universal(found, r)
    readings.append(Reading(f"only rows with {found.text}", _rows_only(found.rows)))
    return _use("universal", toks, [i, *found.values], readings)


def _rows_only(rows: Rows) -> Apply:
    def apply(spec: Spec, r: Release) -> Spec | None:
        if spec.group is None and spec.result[0] == "entities":
            return None
        return _filtered(rows)(spec, r)

    return apply


def _universal(found: _Operand, r: Release) -> list[Reading]:
    """Every row meets the one value condition of the operand; its conditions on days and numbers
    say among which rows."""
    rows = found.rows
    value = Rows(states=rows.states, no_states=rows.no_states, flag=rows.flag, areas=rows.areas)
    rest = replace(rows, states=None, no_states=frozenset(), flag=None, areas=None)
    fails = _negate(value, r)
    if fails is None or rest.zones is not None:
        return []
    text = f"entities whose rows all have {found.text}"
    return [
        Reading(
            text + ", with at least one such row",
            _all_meet(value, fails, rest, False),
            settles=frozenset({"zero_fails"}),
        ),
        Reading(text + ", also those without any row", _all_meet(value, fails, rest, True)),
    ]


def _every(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if not _w(toks, i, _EVERY) or _key(toks[i]) not in unread:
        return None
    k = i - 1
    while _w(toks, k, _BE):
        k -= 1
    if (
        toks[i].text == "all"
        and k >= 0
        and toks[k].kind in (ITEM, ROW)
        and any(t.kind == ENT for t in toks[:k])
    ):
        # "whose operations were all done in Pulley": the quantifier floats behind its noun.
        found = _operand(toks, i + 1, r, wide=True)
        readings = _universal(found, r) if found is not None and found.end == len(toks) else []
        if readings and found is not None and not found.entity:
            return _use("universal", toks, [i, *found.values], readings)
        return None
    j = i + 1
    owned = False
    while _w(toks, j, _OF):
        owned = owned or toks[j].text in ("its", "their")
        j += 1
    if j >= len(toks) or toks[j].kind not in (ITEM, ROW):
        return None
    named = owned or any(t.kind == ENT for t in toks[:i])
    found = _operand(toks, j + 1, r, wide=True) if named else None
    if found is not None and found.end == len(toks) and not found.entity:
        readings = _universal(found, r)
        if readings:
            return _use("universal", toks, [i, *found.values], readings)
    if toks[i].text == "all":
        return None
    rows = _check(_ONE_BY_ONE, lambda spec, seen: _over_rows(seen))
    return _use("quantifier", toks, [i], [rows])


def _over_rows(seen: View) -> bool:
    return holds(Claim("rows", ()), seen)


def _per(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if not _w(toks, i, _PER) or _key(toks[i]) not in unread:
        return None
    j = i + 1
    while _w(toks, j, {"of", "the", "single", "one"}):
        j += 1
    after = toks[j] if j < len(toks) else None
    back = _w(toks, i - 1, {"for"}) and (
        _w(toks, i + 1, {"one"}) or (_w(toks, i + 1, {"of"}) and _w(toks, i + 2, {"them", "these", "those"}))
    )
    if after is not None and after.kind == ENT:
        k = j + 1
        while _w(toks, k, _set("is are counted counting counts only just exactly")):
            k += 1
        if _w(toks, k, {"once"}):
            once = _check("each entity is counted once", lambda spec, seen: seen.unit == "entities")
            return _use("quantifier", toks, [i, *range(j + 1, k + 1)], [once])
        reading = _check("one group per entity", lambda spec, seen: spec.group == "entity")
    elif back and (after is None or after.kind == WORD):
        reading = _check("one group per entity", lambda spec, seen: spec.group == "entity")
    elif _w(toks, i, {"each"}) and _w(toks, i + 1, {"has", "have", "had"}):
        reading = _check(
            "one figure per group or per side",
            lambda spec, seen: spec.group is not None or spec.result[0] == "gap",
        )
    elif after is not None and after.kind == AREAN:
        reading = _check("one group per place", lambda spec, seen: spec.group == "area")
    elif after is not None and after.kind == REGIONN:
        reading = _check("one group per region", lambda spec, seen: spec.group == "region")
    else:
        return None
    return _use("quantifier", toks, [i], [reading])


def _distinct(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if not _w(toks, i, _DISTINCT) or _key(toks[i]) not in unread or i + 1 >= len(toks):
        return None
    after = toks[i + 1]
    if after.kind == ENT:
        reading = _check("each entity is counted once", lambda spec, seen: seen.unit == "entities")
    elif _day(after):
        reading = _check(
            "each day is counted once",
            lambda spec, seen: seen.unit == "days" or any(what == "days" for what, _, _ in seen.bounds),
        )
    else:
        return None
    return _use("distinct", toks, [i], [reading])


def _difference(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if _key(toks[i]) not in unread:
        return None
    if _w(toks, i, _SUBTRACT):
        cut = next((k for k in range(i + 1, len(toks)) if _w(toks, k, {"from"})), None)
        if cut is None:
            return None
        first = [t for t in toks[i + 1 : cut] if t.kind in (STATE, AREA, ZONE)]
        second = [t for t in toks[cut + 1 :] if t.kind in (STATE, AREA, ZONE)]
        if len(first) != 1 or len(second) != 1 or first[0].kind != second[0].kind:
            return None
        text = f"the quantity of {first[0].text} is taken from that of {second[0].text}"
        made = _use("difference", toks, [], [Reading(text, _from(str(first[0].value)))])
        swaps = ((_key(toks[i]), "difference"), (_key(toks[cut]), "and"))
        return replace(made, words=(toks[i].text, "from"), swaps=swaps)
    amounts = (ITEM, ROW, UNITS, CENTS, UNITW, BUDGET)
    if (
        i
        and _w(toks, i, {"less"})
        and toks[i - 1].kind in amounts
        and (
            _w(toks, i + 1, {"the", "total", "sum", "number"})
            or (i + 1 < len(toks) and toks[i + 1].kind in _VALUES)
        )
    ):
        swaps: tuple[tuple[Key, str], ...] = ((_key(toks[i]), "minus"),)
        words: tuple[str, ...] = ("less",)
        gone: list[int] = []
    elif i and _w(toks, i, {"net"}) and _w(toks, i + 1, {"of"}):
        swaps, words, gone = ((_key(toks[i]), "minus"),), ("net", "of"), [i + 1]
    else:
        return None
    made = _use("difference", toks, gone, [Reading("the second quantity is taken from the first", _signed)])
    return replace(made, words=words, swaps=swaps)


def _comparison(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    if not _w(toks, i, _COMPARE) or _key(toks[i]) not in unread:
        return None
    places: list[str] = []
    kinds: set[str] = set()
    count: int | None = None
    for t in toks[i + 1 :]:
        if t.kind in (AREA, ZONE):
            places.append(str(t.value))
            kinds.add(t.kind)
        elif t.kind in (AREAN, REGIONN):
            kinds.add(AREA if t.kind == AREAN else ZONE)
        elif t.kind == WORD and _num(t) is not None and count is None and not places:
            count = _num(t)
        elif not (t.kind == WORD and t.text in _VERSUS | {"the", "all"}):
            break
    if len(kinds) != 1 or (len(places) < 2 and count is None) or (places and count is not None):
        return None
    claim = Claim("compare", ("area" if AREA in kinds else "zone", tuple(sorted(places)), count))
    reading = _check("the plan compares those places", lambda spec, seen: holds(claim, seen))
    return _use("comparison", toks, [i], [reading])


def _closing(toks: list[Tok], i: int, unread: frozenset[Key], r: Release) -> Use | None:
    """Words at the end of a clause that say the ends of its days count."""
    tail = toks[i:]
    if _key(toks[i]) not in unread and not any(_key(t) in unread for t in tail):
        return None
    if not all(t.kind == WORD and t.text in _ENDS | _CLOSED for t in tail):
        return None
    if not any(t.text in _CLOSED for t in tail) or not any(t.kind in (DATE, WINDOW) for t in toks[:i]):
        return None
    if i and _w(toks, i - 1, _ENDS | _CLOSED):
        return None
    return _use("boundary", toks, list(range(i, len(toks))), [_ends(True, frozenset(), frozenset())])


# --- whole clauses read as statements ---------------------------------------------------------------
def _remark(toks: list[Tok], first: int, r: Release) -> Use | None:
    """The statement a run of clauses makes; `first` is the length of its first clause."""
    got = _empty(toks, first)
    if got is not None:
        return _use(got[0], toks, list(range(len(toks))), got[1], whole=True)
    for reader in (
        _boundary,
        _threshold,
        _sign,
        _absent,
        _concession,
        _duplicates,
        _edge,
        _level,
        _each,
        _sameness,
        _ties,
        _open,
        _other,
    ):
        got = reader(toks)
        if got is not None:
            name, readings = got
            return _use(name, toks, list(range(len(toks))), readings, whole=True)
    return None


def _fits(toks: list[Tok], words: frozenset[str], kinds: tuple[str, ...], spare: int = 0) -> bool:
    """Whether every token is a word of the vocabulary, a token of the kinds, or one of at most
    `spare` plain words."""
    for t in toks:
        if t.kind == WORD and t.text in words and (t.value is None or t.text in _ZERO_WORDS | {"one"}):
            continue
        if t.kind in kinds:
            continue
        if _plain(t) and spare:
            spare -= 1
            continue
        return False
    return True


def _days_of(toks: list[Tok]) -> tuple[frozenset[str], frozenset[tuple[int, int]]]:
    """The days a clause names: written in full, and as a day of the month beside its month."""
    full: set[str] = set()
    partial: set[tuple[int, int]] = set()
    for i, t in enumerate(toks):
        if t.kind == DATE:
            full.add(str(t.value))
        elif t.kind == WINDOW and isinstance(t.value, tuple):
            full |= {str(d) for d in t.value}
        elif t.kind == NUM and isinstance(t.value, int) and 1 <= t.value <= 31:
            for k in (i + 1, i - 1):
                if _w(toks, k, set(_MONTHS)):
                    partial.add((_MONTHS[toks[k].text], t.value))
    return frozenset(full), frozenset(partial)


def _ends(closed: bool, full: frozenset[str], partial: frozenset[tuple[int, int]]) -> Reading:
    """The ends of the day bounds count (or do not): of the days named, or of every day bound."""
    allowed = ("ge", "le", "eq") if closed else ("gt", "lt")

    def test(spec: Spec, seen: View) -> bool:
        bounds = seen.every_day
        named = [(op, day) for op, day in bounds if day in full or (int(day[5:7]), int(day[8:10])) in partial]
        if full or partial:
            days = {day for _, day in named}
            found = {(int(day[5:7]), int(day[8:10])) for day in days}
            if not full <= days or not partial <= found:
                return False
            return all(op in allowed for op, _ in named)
        return bool(bounds) and all(op in allowed for op, _ in bounds)

    return _check(
        "the ends of the day bounds count" if closed else "the ends of the day bounds do not count", test
    )


def _boundary(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    kinds = (DATE, WINDOW, NUM, ITEM, ROW, DAY)
    words = _ENDS | _CLOSED | _OPENED | frozenset(_MONTHS)
    if not _fits(toks, words, kinds):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    full, partial = _days_of(toks)
    if any(t.kind == NUM for t in toks) and not partial:
        return None
    closed = bool(texts & _CLOSED) or (
        bool(texts & _COUNTING) and bool(texts & {"both", "itself", "themselves", "too", "ends"})
    )
    opened = bool(texts & _OPENED)
    if closed == opened:
        return None
    return "boundary", [_ends(closed, full, partial)]


def _whole(op: str, n: int) -> tuple[str, int]:
    """A bound in whole numbers as the least or the greatest value it lets through."""
    if op == "gt":
        return "low", n + 1
    if op == "ge":
        return "low", n
    if op == "lt":
        return "high", n - 1
    if op == "le":
        return "high", n
    return op, n


def _threshold(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    i = 0
    if _w(toks, 0, {"that"}) and _w(toks, 1, {"is"}):
        i = 2
    while _w(toks, i, _LEAD):
        i += 1
    if _w(toks, i, {"no", "not"}):
        return None
    strict = False
    if _w(toks, i, {"strictly"}):
        strict, i = True, i + 1
    found = _compare(toks, i)
    op: str | None = None
    if found is not None:
        op, i = found
        if i >= len(toks) or toks[i].kind != NUM or _num(toks[i]) is None:
            return None
        n = int(_num(toks[i]) or 0)
        i += 1
        while i < len(toks) and (toks[i].kind in (UNITS, CENTS, UNITW, BUDGET) or _w(toks, i, {"cents"})):
            i += 1
    elif i < len(toks) and toks[i].kind == NUM and _num(toks[i]) is not None:
        n = int(_num(toks[i]) or 0)
        i += 1
        while i < len(toks) and (toks[i].kind in (UNITS, CENTS, UNITW, BUDGET) or _w(toks, i, {"cents"})):
            i += 1
        if not (_w(toks, i, {"or", "and"}) and _w(toks, i + 1, _UP | _DOWN)):
            return None
        op = "ge" if toks[i + 1].text in _UP else "le"
        i += 2
    else:
        return None
    if strict and op in ("ge", "le"):
        return None
    while _w(toks, i, _VERDICT | {"only"}):
        i += 1
    if i != len(toks) or op == "eq":
        return None
    want = _whole(op, n)

    def test(spec: Spec, seen: View) -> bool:
        return any(_whole(o, m) == want for _, o, m in seen.bounds)

    return "threshold", [_check("the plan holds " + _BOUND_TEXT[op].format(n=n), test)]


def _zero(t: Tok) -> bool:
    return _num(t) == 0 or (t.kind == WORD and t.text in _ZERO_WORDS)


def _empty(toks: list[Tok], first: int) -> tuple[str, list[Reading]] | None:
    """ "if no row qualifies, the answer is 0", "answer 0 if none qualifies": the condition and
    the result are whole clauses, or the result opens with a word of answering."""
    lead = 1 if _w(toks, 0, {"and", "or", "so", "but"}) else 0
    cut = next((k for k in range(lead, len(toks)) if _w(toks, k, _IF)), None)
    if cut is None:
        return None
    if cut == lead:
        split = next(
            (
                k
                for k in range(cut + 1, len(toks))
                if (k == first or _w(toks, k, _ANSWERS)) and _result(toks[k:])
            ),
            None,
        )
        if split is None:
            return None
        before = toks[cut + 1 : split]
    else:
        before = toks[cut + 1 :]
        if not _result(toks[lead:cut]):
            return None
    kinds = (
        ENT,
        ITEM,
        ROW,
        STATE,
        AREA,
        ZONE,
        FLAG,
        FLAGADJ,
        WINDOW,
        DATE,
        NUM,
        UNITS,
        CENTS,
        UNITW,
        AREAN,
        REGIONN,
        STATUS,
        DAY,
        WDAY,
    )
    if not before or not _fits(before, _GLUE | _NONE | _QUALIFY | {"not"}, kinds, spare=2):
        return None
    texts = [t.text for t in before if t.kind == WORD]
    if not (set(texts) & _NONE or ("not" in texts and "any" in texts)):
        return None
    numbers = frozenset(n for n in (_num(t) for t in before) if n is not None and n > 1)
    full, partial = _days_of(before)
    numbers -= {day for _, day in partial}

    def test(spec: Spec, seen: View) -> bool:
        days = {day for _, day in seen.every_day}
        return (
            numbers <= {m for _, _, m in seen.bounds} | {len(seen.pair)}
            and full <= days
            and partial <= {(int(day[5:7]), int(day[8:10])) for day in days}
        )

    return "empty", [_check("the answer is 0 when nothing qualifies", test)]


def _result(toks: list[Tok]) -> bool:
    """ "the answer is 0", "answer 0 batches": words of a result around a zero."""
    return (
        bool(toks)
        and any(_zero(t) for t in toks)
        and all(
            _zero(t) or (t.kind == WORD and t.text in _RESULT) or t.kind in (ENT, ITEM, ROW, UNITW)
            for t in toks
        )
    )


def _sign(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    if not _fits(toks, _SIGN_FAIL | _CREDIT | _AMOUNTS, (CENTS, NUM)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    falls = "out" in texts and bool(texts & {"drop", "drops", "fall", "falls"})
    named = bool(texts & _CREDIT) or "negative" in texts
    if not (named or ("they" in texts and (texts & _LIMIT or falls))) or not (texts & _FAILS or falls):
        return None
    numbers = frozenset(n for n in (_num(t) for t in toks) if n is not None)

    def test(spec: Spec, seen: View) -> bool:
        rows = [(op, n) for what, op, n in seen.bounds if what == "row:cents"]
        return any(op in ("gt", "ge") and n >= 0 for op, n in rows) and numbers <= {n for _, n in rows}

    return "sign", [_check("a bound on each row lets no amount below 0 through", test)]


def _absent(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    kinds = (ENT, ITEM, ROW, STATE, AREA, ZONE, WINDOW, DATE, FLAG, FLAGADJ)
    if not _fits(toks, _GLUE | _ABSENT, kinds):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    if not any(t.kind == ENT for t in toks) or not any(t.kind in (ITEM, ROW) for t in toks):
        return None
    if not texts & {"no", "without", "zero"}:
        return None
    out = bool(texts & _OUT) or {"left", "out"} <= texts or ("not" in texts and bool(texts & _KEPT))
    out = out or ({"drops", "out"} <= texts or {"drop", "out"} <= texts)
    if not out:
        return None
    full, partial = _days_of(toks)

    def test(spec: Spec, seen: View) -> bool:
        days = {day for _, day in seen.every_day}
        if not full <= days or not partial <= {(int(day[5:7]), int(day[8:10])) for day in days}:
            return False
        return seen.shape == "scalar" or holds(Claim("zero_fails", ()), seen)

    return "absent", [_check("no entity without matching rows is counted", test)]


def _concession(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    opens = (_w(toks, 0, {"even"}) and _w(toks, 1, {"if", "when", "though"})) or (
        _w(toks, 0, {"no"}) and _w(toks, 1, {"matter"})
    )
    opens = opens or (_w(toks, 0, {"however"}) and _w(toks, 1, {"many", "often"}))
    if not opens:
        return None
    if not _fits(toks, _GLUE | _CONCEDE | {"often"}, (ENT, ITEM, ROW, STATE, AREA, DAY), spare=2):
        return None
    if not {t.text for t in toks if t.kind == WORD} & _REPEATS:
        return None
    return "concession", [Reading("repeated rows change no plan", lambda spec, r: spec, statement=True)]


def _duplicates(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    """ "including rows that look like duplicates": rows are counted one by one."""
    if not _fits(toks, _GLUE | _DUPLICATES, (ITEM, ROW, STATE, AREA)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    if not texts & _DOUBLED or texts & {"not", "no", "without"}:
        return None
    return "concession", [_check(_ONE_BY_ONE, lambda spec, seen: _over_rows(seen))]


def _level(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    """ "a total exactly equal to the amount does not count": two quantities of one entity are
    compared strictly (or not, where it counts)."""
    if not _fits(toks, _GLUE | _LEVEL, (ENT, BUDGET, CENTS, UNITS, UNITW)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    if not texts & {"equal", "equals", "equalling"} or not texts & _VERDICT | {"counted"}:
        return None
    if not any(t.kind in (BUDGET, CENTS, UNITS) for t in toks):
        return None
    denied = bool(texts & _DENIED)
    allowed = ("gt", "lt") if denied else ("ge", "le")

    def test(spec: Spec, seen: View) -> bool:
        return bool(seen.versus) and all(op in allowed for op, _ in seen.versus)

    text = "two equal quantities do not count" if denied else "two equal quantities count"
    return "edge", [_check(text, test)]


def _edge(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    numbers = [t for t in toks if t.kind == NUM and _num(t) is not None]
    if len(numbers) != 1:
        return None
    texts = [t.text for t in toks if t.kind == WORD]
    if not set(texts) & _EXACT:
        return None
    words = _GLUE | _EXACT | _set("counts count counted qualifies qualify included excluded not cents")
    words |= _set("doesn't don't isn't aren't does also still")
    if not _fits(toks, words, (ENT, ITEM, ROW, UNITS, CENTS, UNITW, BUDGET, NUM), spare=2):
        return None
    if not set(texts) & _set("counts count counted qualifies qualify included excluded"):
        return None
    denied = bool(set(texts) & _set("not doesn't don't isn't aren't excluded"))
    n = int(_num(numbers[0]) or 0)

    def test(spec: Spec, seen: View) -> bool:
        beside = [(op, m) for _, op, m in seen.bounds if abs(m - n) <= 1]
        return bool(beside) and all(_HOLDS[op](n, m) != denied for op, m in beside)

    text = f"exactly {n} does not count" if denied else f"exactly {n} counts"
    return "edge", [_check(text, test)]


def _each(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    if not _fits(toks, _GLUE | _EACH_WORDS | _DAYS | {"calendar"}, (ENT, ITEM, ROW, DAY)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    if not texts & _EVERY or not texts & _SINGLY:
        return None
    noun = next((DAY if _day(t) else t.kind for t in toks if t.kind in (ENT, ITEM, ROW) or _day(t)), None)
    if noun in (ITEM, ROW):
        return "quantifier", [_check(_ONE_BY_ONE, lambda spec, seen: _over_rows(seen))]
    if noun == ENT:
        return "quantifier", [
            _check("each entity is counted once", lambda spec, seen: seen.unit == "entities")
        ]
    if noun == DAY:
        return "quantifier", [
            _check(
                "each day is counted once",
                lambda spec, seen: seen.unit == "days" or any(what == "days" for what, _, _ in seen.bounds),
            )
        ]
    if "once" in texts:
        return None
    return "quantifier", [_check(_ONE_BY_ONE, lambda spec, seen: _over_rows(seen))]


def _sameness(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    """ "same record": what two rows that look alike share. It is read only beside a remark
    that rows are counted one by one, and says the same."""
    if not _w(toks, 0, {"same", "identical"}) or len(toks) > 6:
        return None
    kinds = (ENT, ITEM, ROW, DAY, CENTS, UNITS, STATUS, AREAN, REGIONN)
    if not _fits(toks, _set("same identical and or the") | _DAYS, kinds):
        return None
    return "likeness", [
        _check("rows that look alike are counted one by one", lambda spec, seen: _over_rows(seen))
    ]


def _ties(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    """ "ties do not matter because only the two totals are compared": the plan picks no one
    group, so no tie needs a rule."""
    if not _fits(toks, _GLUE | _TIES, (AREAN, REGIONN, ENT, ITEM, ROW, UNITW)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    tie = bool(texts & {"tie", "ties", "tied"})
    reason = bool(texts & {"because", "since"}) and "only" in texts
    if not (tie and texts & {"not", "nothing", "no"}) and not reason:
        return None
    return "ties", [_check("the plan picks no single group", lambda spec, seen: seen.tie is None)]


def _open(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    opener = _w(toks, 0, _OPEN) or (_w(toks, 0, {"no"}) and _w(toks, 1, {"matter"}))
    opener = opener or (_w(toks, 0, {"of"}) and _w(toks, 1, {"any"}))
    if not opener or not _fits(toks, _GLUE | _OPEN | _OPEN_GLUE, (STATUS, AREAN, REGIONN, ITEM, ROW)):
        return None
    fields = {t.kind for t in toks if t.kind in (STATUS, AREAN, REGIONN)}
    if not fields:
        return None

    def test(spec: Spec, seen: View) -> bool:
        if STATUS in fields and seen.states:
            return False
        if AREAN in fields and (seen.areas or seen.group == "area"):
            return False
        return not (REGIONN in fields and (seen.zones or seen.group == "region"))

    return "open", [_check("the plan puts no condition on that field", test)]


def _other(toks: list[Tok]) -> tuple[str, list[Reading]] | None:
    words = _GLUE | _set("and no without not none other anywhere elsewhere else under")
    if not _fits(toks, words, (ITEM, ROW, STATUS, AREAN, REGIONN)):
        return None
    texts = {t.text for t in toks if t.kind == WORD}
    if not texts & {"no", "without", "none"} or not any(t.kind in (ITEM, ROW) for t in toks):
        return None
    field = next((t.kind for t in toks if t.kind in (STATUS, AREAN)), None)
    if "other" in texts and field is not None:
        status = field == STATUS
    elif texts & _ELSEWHERE:
        status = False
    else:
        return None

    def test(spec: Spec, seen: View) -> bool:
        for m, op, n in spec.keeps:
            if m[0] != "rows" or op != "eq" or n != 0:
                continue
            rows = m[1]
            if (status and rows.no_states) or (not status and rows.areas is not None):
                return True
        return False

    return "other", [_check("entities with no row outside the condition", test)]
