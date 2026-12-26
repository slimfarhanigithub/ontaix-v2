"""The closed grammar of staged questions: every sentence becomes typed acts, or nothing.

A sentence is read only as a whole. Its parts are release terms (span_staged_terms) and closed
English words; a word outside both stops the sentence, so an unread sentence is never skipped.
Each rule's action builds a typed value and returns None when the words contradict each other
(an inclusive note on a strict bound, "both days included" on "after ... before ...", a unit
that is not the unit of the bounded field).

Values:

    Rows          row conditions (span_staged_spec.Rows)
    RowSet        rows, and whether the wording says they belong to the kept entities
    acts          ("scope", Rows) | ("define", group, measure, qualifiers) | ("ends", Rows, quals)
                  | ("spanref",) | ("keep", measure | None, ref, op, n, unit, late)
                  | ("ask", result, kept, ref) | ("note", kind, payload)

`read(tokens)` returns every distinct tuple of acts one sentence can be read as.
"""

from __future__ import annotations

from dataclasses import dataclass

from trial.span_staged_match import Grammar, Kept, Matcher
from trial.span_staged_spec import ALL, REF, Rows
from trial.span_staged_terms import Tok

_FLIP = {"gt": "le", "ge": "lt", "lt": "ge", "le": "gt"}


@dataclass(frozen=True)
class RowSet:
    rows: Rows
    kept: bool = False


def _merge(parts: list[Rows]) -> Rows | None:
    out: Rows | None = ALL
    for p in parts:
        if out is None:
            return None
        out = out.merge(p)
    return out


# Reusable pattern text.
_KEPT = "kept|retained|remaining|selected|surviving|chosen"
_VSUM = "( add up | add together | sum up | sum | total up | total | tally up | tally | aggregate )"
_VFIND = (
    "( compute | calculate | work out | find | take | get | determine | derive | report | give | return "
    "| tell me | give me | state | show | provide | output | measure | i want | i need | i want to know )"
)
_WHAT = "( what is | what was | what's | whats | what are | what were )"
_MAX = "largest|biggest|highest|greatest|maximum|max|longest|top"
_MIN = "smallest|lowest|least|minimum|min|shortest|fewest|bottom"
_REFNOUN = (
    "( numbers|counts|sums|totals|values|spans|waits|gaps|figures|results|stretches|durations|differences"
    "|intervals|delays|number|count|sum|total|value|span|wait|gap|figure|result|stretch|duration"
    "|difference|interval|delay|tally|tallies )"
)
_HAVE = "( with | having | that has | that have | which has | which have | who has | who have | that had )"
_DAYS = "( days | calendar days | dates | day )"
_ONCE = "( ( only|exactly|just )? once | a single time | one time | only one time )"
_REMAIN = "( that remain | that are left | that were kept | that are kept | which remain | left over )"


def _ref_kind(word: object) -> str:
    w = str(word)
    if w.rstrip("s") in ("count", "tally", "tallie"):
        return "count"
    if w.rstrip("s") in ("sum", "total"):
        return "sum"
    if w.rstrip("s") in ("span", "wait", "gap", "stretch", "duration", "interval", "delay"):
        return "days"
    return "any"


def _build() -> Grammar:
    g = Grammar()
    rule = g.rule

    # Determiners and politeness: words that add nothing.
    # "those", "such": the noun was named before. A row noun after one of them means the rows of
    # the quantity defined last; an entity noun means the kept entities.
    rule("anaph", "( these|those|such|said )", lambda k: True)
    rule(
        "d",
        "( all|each|every|any|both )* of? ( ( the|a|an|its|their|that|this|some ) | <anaph> )? "
        "( matching|qualifying|relevant|corresponding|respective|individual )?",
        lambda k: "ref" if k.has("anaph") else True,
    )
    rule(
        "polite",
        "( please | kindly | just | now | so | and | also )* "
        "( i'd like you to | i would like you to | i want you to | i need you to | could you | can you "
        "| we want you to | we need you to "
        "| would you | i want to know | i'd like to know | i would like to know | tell me | give me "
        "| show me | let me know | i want | i need )? ( please | kindly | just | first | then | simply )*",
        lambda k: True,
    )

    # --- row conditions -------------------------------------------------------------------------
    rule("states", "$STATE ( ( and|or )? $STATE )*", lambda k: frozenset(k.all("state")))
    rule("areas", "$AREA ( ( and|or )? $AREA )*", lambda k: frozenset(k.all("area")))
    rule("zones", "$ZONE ( ( and|or )? $ZONE )*", lambda k: frozenset(k.all("zone")))
    rule("itemnoun", "( $ITEM $ROW? | $ROW )", lambda k: True)
    rule("be", "( that|which|who )? ( are|is|were|was|being )", lambda k: True)

    rule(
        "cstate",
        "( <be>? ( with|having|whose|where )? <d> $STATUS ( is | was | of | equal to | equals | being | = "
        ")? <states> "
        "| <be> <states> "
        "| <be>? ( coded|marked|labelled|labeled|classified|recorded|logged ) as <states> "
        "| ( in|with ) ( state|status ) <states> )",
        lambda k: Rows(states=k.get("states")),
    )

    def cflag(k: Kept) -> Rows:
        return Rows(flag=not (k.has("neg")))

    rule("neg", "( not | n't | never )", lambda k: True)
    rule(
        "cflag",
        "( <be>? <neg>? ( marked|flagged|tagged|placed|put|held ) ( with|for|as|by|on|under )? <d> $FLAG "
        "| <be>? ( with|having|under|carrying|bearing|on ) <d> $FLAG "
        "| ( that|which ) ( have|has|had|carry|carries|carried ) <d> $FLAG "
        "| <neg:nofl> <d> $FLAG "
        "| ( that|which ) ( do|does|did ) <neg> ( have|carry ) <d> $FLAG "
        "| <be> <neg>? ( under | on | subject to ) <d> $FLAG "
        "| <be> <neg>? $FLAGADJ "
        "| ( where|with|whose )? <d> $FLAG ( is|= ) ( true|set|yes ) "
        "| ( where|with|whose )? <d> $FLAG ( is|= ) <neg:unset> )",
        cflag,
    )
    rule(
        "nofl",
        "( without | lacking | with no | not under | not on | not having | not carrying | free of | free "
        "from )",
        lambda k: True,
    )
    rule("unset", "( false | not set | unset | no )", lambda k: True)
    rule(
        "carea",
        "( ( in|at|from|within|of|for ) <d> <areas> $AREAN? "
        "| ( in|at|from|within|of|for ) <d> $AREAN of? <areas> "
        "| ( whose|where|with ) <d> $AREAN ( is|= ) <areas> )",
        lambda k: Rows(areas=k.get("areas")),
    )
    rule(
        "czone",
        "( ( in|at|from|within|of|for ) <d> <zones> $REGIONN? "
        "| ( in|at|from|within|of|for ) <d> $REGIONN of? <zones> "
        "| ( whose|where|with ) <d> $REGIONN ( is|= ) <zones> )",
        lambda k: Rows(zones=k.get("zones")),
    )

    # A stated inclusion or exclusion of the end days of a window.
    rule(
        "incl",
        "with? ( ( both ( of ( those|these|the ) )? ( days | dates | ends | endpoints | end dates | bounds "
        "| limits | end days ) "
        "| the two ( end )? ( days|dates ) ) ( are|being )? ( included|inclusive|counted|count|in ) "
        "| inclusive ( ( at|of|on ) both ( ends|sides|days ) )? | including both ( "
        "days|ends|dates|endpoints ) "
        "| both inclusive | inclusive of both ( days|ends|dates ) )",
        lambda k: "incl",
    )
    rule(
        "excl",
        "with? ( ( both ( of ( those|these|the ) )? ( days | dates | ends | endpoints | end dates | bounds "
        "| limits | end days ) "
        "| the two ( end )? ( days|dates ) ) ( are|being )? ( excluded | exclusive | not counted | not "
        "included | out ) "
        "| exclusive ( ( at|of|on ) both ( ends|sides|days ) )? | excluding both ( "
        "days|ends|dates|endpoints ) "
        "| both exclusive | exclusive of both ( days|ends|dates ) )",
        lambda k: "excl",
    )
    rule(
        "wverb",
        "<be>? ( made | recorded | dated | logged | taken | done | performed | registered | entered | held "
        "| occurring | falling | happening | occurred | happened | fell | completed | carried out | took "
        "place "
        "| taking place | ( whose|where|with ) <d> $DAY ( is|was|falls|fell )? )",
        lambda k: True,
    )

    def side(op: str):
        return lambda k: (op, k.get("date"))

    rule(
        "s_ge",
        "( on or after | no earlier than | not before | starting | starting on | from ) $DATE",
        side("ge"),
    )
    rule("s_ge2", "from $DATE ( onward|onwards|on )", side("ge"))
    rule(
        "s_le",
        "( on or before | no later than | not after | up to and including | through ) $DATE",
        side("le"),
    )
    rule("s_gt", "strictly? ( after | later than ) $DATE", side("gt"))
    rule("s_lt", "strictly? ( before | earlier than | prior to ) $DATE", side("lt"))
    rule("s_eq", "( on | = ) $DATE", side("eq"))
    rule("side", "( <s:s_ge> | <s:s_ge2> | <s:s_le> | <s:s_gt> | <s:s_lt> | <s:s_eq> )", lambda k: k.get("s"))

    def window(k: Kept) -> Rows | None:
        stated = "incl" if k.has("incl") else "excl" if k.has("excl") else None
        if k.has("a"):
            a, b = str(k.get("a")), str(k.get("b"))
            if a > b:
                return None
            if k.has("between") and stated is None:
                return None  # "between A and B" does not say whether its end days count
            if stated == "excl":
                return Rows(days=(("gt", a), ("lt", b)))
            return Rows(days=(("ge", a), ("le", b)))
        sides = k.all("side")
        ops = [op for op, _ in sides]
        if stated == "incl" and any(op in ("gt", "lt") for op in ops):
            return None
        if stated == "excl" and any(op in ("ge", "le", "eq") for op in ops):
            return None
        days: list[tuple[str, str]] = []
        for op, day in sides:
            if op == "eq":
                if len(sides) != 1:
                    return None
                days += [("ge", str(day)), ("le", str(day))]
            else:
                days.append((op, str(day)))
        if len(sides) == 2:
            lows = [d for op, d in days if op in ("ge", "gt")]
            highs = [d for op, d in days if op in ("le", "lt")]
            if len(lows) != 1 or len(highs) != 1 or lows[0] > highs[0]:
                return None
        elif stated is not None and len(sides) == 1 and "both" in str(k.get("incl", k.get("excl"))):
            return None
        return Rows(days=tuple(sorted(days)))

    rule("between", "between", lambda k: True)
    rule(
        "cday",
        "( <wverb>? from $a:DATE ( to | through | until | till | up to ) ( and including )? $b:DATE ( "
        "<incl> | <excl> )? "
        "| <wverb>? <between> $a:DATE and $b:DATE ( <incl> | <excl> )? "
        "| <wverb>? <side> ( ( and|but )? also? <side> )? ( <incl> | <excl> )? )",
        window,
    )

    # A bound: comparison, number, optional unit, and an optional note on the number itself.
    def cmp_action(op: str):
        def act(k: Kept) -> tuple | None:
            if k.has("strict") and op not in ("gt", "lt"):
                return None
            return (op, k.get("num"), k.get("unitw"))

        return act

    rule("strict", "strictly", lambda k: True)
    rule(
        "c_gt",
        "<strict>? ( ( greater|more|higher|larger|bigger ) than | above | over | exceeding | exceeds | "
        "exceed "
        "| beyond | > | in excess of ) $NUM",
        cmp_action("gt"),
    )
    rule(
        "c_lt",
        "<strict>? ( ( less|fewer|lower|smaller ) than | below | under | beneath | < ) $NUM",
        cmp_action("lt"),
    )
    rule(
        "c_ge",
        "( ( at least | no less than | no fewer than | not less than | not below | not under | a minimum of "
        "| minimum | >= | ( greater|more|higher|larger ) than or equal to | equal to or ( "
        "greater|more|higher ) than "
        ") $NUM | $NUM $UNITW? or ( more|above|higher|greater|over|larger ) )",
        cmp_action("ge"),
    )
    rule(
        "c_le",
        "( ( at most | no more than | not more than | no greater than | not above | not over | a maximum of "
        "| maximum | <= | ( less|fewer|lower|smaller ) than or equal to | equal to or ( less|fewer|lower ) "
        "than "
        ") $NUM | $NUM $UNITW? or ( less|fewer|below|lower|under|smaller ) )",
        cmp_action("le"),
    )
    rule("c_eq", "( exactly | equal to | equals | = ) $NUM", cmp_action("eq"))
    rule("c_pos", "<strict>? ( positive | above zero )", lambda k: ("gt", 0))
    rule("c_neg", "<strict>? ( negative | below zero )", lambda k: ("lt", 0))
    rule("c_nonneg", "( non-negative | nonnegative | not negative )", lambda k: ("ge", 0))
    rule(
        "counts",
        "( counts | qualifies | is included | included | is kept | is in | also counts | still counts | "
        "passes "
        "| is counted | is fine | is allowed | is enough | stays in | stays ) ( too | as well )?",
        lambda k: True,
    )
    rule(
        "nocount",
        "( does not count | doesn't count | is excluded | excluded | is not included | does not qualify "
        "| is out | fails | is not counted | is not enough | does not pass | is left out | is dropped | is "
        "ignored "
        "| stays out | is not kept | is skipped )",
        lambda k: True,
    )
    rule(
        "itself",
        "( so | ie | meaning | that is | where | and | note )* "
        "( exactly? $NUM itself? <counts> | exactly? $NUM itself? <nocount> "
        "| <inc:incw> ( so? exactly? $NUM <counts> )? | <exc:excw> ( so? exactly? $NUM <nocount> )? )",
        lambda k: (
            "excl" if k.has("nocount") or k.has("exc") else "incl",
            k.get("num"),
        ),
    )
    rule("incw", "inclusive", lambda k: True)
    rule("excw", "( exclusive | strictly )", lambda k: True)

    def bound(k: Kept) -> tuple | None:
        c = k.get("c")
        assert isinstance(c, tuple)
        op, n = c[0], c[1]
        note = k.get("itself")
        if isinstance(note, tuple):
            how, m = note
            if m is not None and m != n:
                return None
            if how == "incl" and op not in ("ge", "le", "eq"):
                return None
            if how == "excl" and op not in ("gt", "lt"):
                return None
        return (op, n, k.get("unitw") or (c[2] if len(c) > 2 else None))

    rule(
        "cmpn",
        "( <c:c_gt> | <c:c_lt> | <c:c_ge> | <c:c_le> | <c:c_eq> | <c:c_pos> | <c:c_neg> | <c:c_nonneg> ) "
        "$UNITW? <itself>?",
        bound,
    )
    rule("mf", "( $UNITS | $CENTS )", lambda k: "units" if k.has("units") else "cents")

    def rowbound(k: Kept) -> Rows | None:
        op, n, unit = k.get("cmpn")
        field = k.get("mf") or unit
        if field is None or (unit is not None and unit != field):
            return None
        return Rows(bounds=((str(field), op, n),))

    # "carry more than 3 parcels", "taking fewer than 30 reviewer_minutes": the bound first, then
    # the field or its unit.
    _bverb = (
        "( with | having | have | has | had | that have | which have | that has | which has | carry | "
        "carries "
        "| carrying | carried | that carry | hold | holds | holding | that hold | contain | contains | "
        "containing "
        "| take | takes | taking | took | that take | that took | lasting | of | showing | recording )"
    )

    rule(
        "cbound",
        "( whose | with | having | where | have | has | had | that have | which have | that has | which has "
        "| for which | and whose )? <d> <mf> "
        "( is | was | are | were | of | being | that is | which is | equal to | at | value is | value of )? "
        "<cmpn>",
        rowbound,
    )
    rule(
        "cbound2",
        f"{_bverb}? <cmpn> <mf>?",
        rowbound,
    )
    rule(
        "cond",
        "( <c:cstate> | <c:cflag> | <c:carea> | <c:czone> | <c:cday> | <c:cbound> | <c:cbound2> )",
        lambda k: k.get("c"),
    )
    rule(
        "conds",
        "<cond> ( ( and | but | and also | also )? <cond> )*",
        lambda k: _merge(k.all("cond")),
    )
    rule(
        "owner",
        "( of | for | from | at | in | on | belonging to | among | across | within | that belong to ) "
        f"( <d> ( {_KEPT} ) $ENT | <anaph> $ENT | <d> $ENT {_REMAIN} )",
        lambda k: True,
    )

    def rowset(k: Kept) -> RowSet | None:
        parts: list[Rows] = []
        if k.has("states"):
            parts.append(Rows(states=k.get("states")))
        if k.has("flagadj"):
            parts.append(Rows(flag=not k.has("non")))
        parts += k.all("conds")
        if k.get("d") == "ref":
            parts.append(Rows(bounds=(REF,)))
        rows = _merge(parts)
        return None if rows is None else RowSet(rows, k.has("owner"))

    rule("non", "( non | not | non- )", lambda k: True)
    rule(
        "rowset",
        "<d> ( $STATUS? <states> | <non>? $FLAGADJ )* <itemnoun> <owner>? <conds>? <owner>?",
        rowset,
    )
    # "them", "the ones where ...": the rows already in scope, with further conditions.
    rule(
        "pronrows",
        "( them | those | these | the ones | ones | the rows | those rows | these rows ) <conds>?",
        lambda k: RowSet(k.get("conds", ALL)),
    )

    # --- aggregates over rows ---------------------------------------------------------------------
    rule(
        "over",
        "( ( of | over | across | for | from | on | in | among | within ) ( <rowset> | <pronrows> ) "
        "| ( over | across | for | of | from ) ( all of )? ( them | those | these ) )",
        lambda k: k.get("rowset", k.get("pronrows", RowSet(ALL))),
    )

    def msum(k: Kept) -> tuple:
        rs = k.get("over", RowSet(ALL))
        assert isinstance(rs, RowSet)
        return (("sum", k.get("mf"), rs.rows), rs.kept)

    rule(
        "msum",
        "( <d> ( sum | total | grand total | overall total | combined total | aggregate | summed | combined "
        "| overall sum | net total | net sum ) of? <d> <mf> <over>? "
        "| <d> <mf> ( sum | total ) <over>? )",
        msum,
    )

    def mcount(k: Kept) -> tuple:
        rs = k.get("rowset")
        assert isinstance(rs, RowSet)
        return (("rows", rs.rows), rs.kept)

    rule("mcount", "<d> ( number | count | total number | tally | total count ) of <rowset>", mcount)
    rule("vsum", f"( {_VSUM} <d> <mf> <over>? | {_VFIND} <m:msum> )", lambda k: k.get("m") or msum(k))
    rule(
        "vcount",
        "( ( count | tally | count up ) ( how many )? <rowset> ( it has | they have | there are | it holds "
        ")? "
        f"| {_VFIND} <m:mcount> )",
        lambda k: k.get("m") or mcount(k),
    )

    # --- quantities per entity ---------------------------------------------------------------------
    rule(
        "quant1",
        "( at least one | at least 1 | one or more | 1 or more | any | a | an | some | at least a )",
        lambda k: True,
    )

    def entqual(k: Kept) -> tuple | None:
        rs = k.get("rowset")
        if rs is None:
            # "with at least two different scan days": the days of the rows named last.
            op, n, unit = k.get("cmpn")
            return None if unit is not None else (("days", Rows(bounds=(REF,))), op, n)
        assert isinstance(rs, RowSet)
        if rs.kept:
            return None
        if k.has("days"):
            op, n, unit = k.get("cmpn")
            return None if unit is not None else (("days", rs.rows), op, n)
        if k.has("cmpn"):
            op, n, unit = k.get("cmpn")
            return None if unit is not None else (("rows", rs.rows), op, n)
        return (("rows", rs.rows), "ge", 1)

    rule("days", f"( different|distinct|separate|unique )? {_DAYS}", lambda k: True)
    rule(
        "entqual",
        f"{_HAVE} ( <quant1> <rowset> | <rowset> on <cmpn> <days> | <cmpn> <rowset> "
        "| <cmpn> ( different|distinct|separate|unique )? ( $DAY | days | dates ) )",
        entqual,
    )
    rule(
        "perent",
        "( for | per | within | in | by | take | consider | looking at )? <d> $ENT <entqual>?",
        lambda k: None if k.get("d") == "ref" else (k.get("entqual"),),
    )

    def dayref(k: Kept) -> Rows | None:
        parts: list[Rows] = []
        if k.has("states"):
            parts.append(Rows(states=k.get("states")))
        if k.has("flagadj"):
            parts.append(Rows(flag=True))
        parts += k.all("conds")
        return _merge(parts)

    rule(
        "dayref",
        "( <states> | $FLAGADJ )* ( $DAY | <itemnoun> ( $DAY | day | date )? ) <conds>?",
        dayref,
    )
    _span_noun = (
        "<d> ( number of days | days | day count | count of days | span in days | gap in days | time in days "
        "| elapsed days | length in days | stretch in days | span | gap | stretch | duration | interval "
        "| wait in days | delay in days | wait | delay | time ) ( in days )?"
    )

    def span(k: Kept) -> tuple | None:
        refs = k.all("dayref")
        if not refs:
            return ("spanref",)
        if len(refs) == 2 and refs[0] != refs[1]:
            return None
        return ("span", refs[-1])

    rule(
        "spanexpr",
        f"( {_span_noun} ( from | between | separating ) <d> ( 's )? ( first | earliest ) <dayref>? "
        "( to | and | until ) <d> ( last | latest | final | most recent ) ( <dayref> | one )? "
        "| <d> ( last | latest | final ) <dayref> minus <d> ( first | earliest ) <dayref> ( in days )? )",
        span,
    )
    rule(
        "waitexpr",
        f"{_span_noun} ( from | between ) <d> $OPENED ( to | and | until ) <d> ( first | earliest ) <dayref>",
        lambda k: ("wait", k.get("dayref")),
    )

    def define(k: Kept) -> tuple | None:
        (qual,) = k.get("perent")
        quals = () if qual is None else (qual,)
        if k.has("ends"):
            rs = k.get("ends")
            assert isinstance(rs, RowSet)
            return None if rs.kept else (("ends", rs.rows, quals),)
        found = k.get("vsum") or k.get("vcount") or k.get("msum") or k.get("mcount")
        if found is not None:
            m, kept = found
            return None if kept else (("define", "entity", m, quals),)
        m = k.get("spanexpr") or k.get("waitexpr")
        if m is None or m == ("spanref",):
            return None
        return (("define", "entity", m, quals),)

    rule(
        "ends",
        "( find | take | get | determine | note | identify | look up | record | compute )? <d> ( first | "
        "earliest ) "
        "( $DAY | day | date )? and <d> ( last | latest ) ( $DAY | day | date ) "
        "( over | across | of | among | for | from ) ( <rowset> | <pronrows> )",
        lambda k: k.get("rowset", k.get("pronrows")),
    )
    _verb = "( take | compute | calculate | find | work out | measure | get | determine | derive )?"
    rule(
        "define",
        f"( <perent> <polite> and? ( <vsum> | <vcount> | <msum> | <mcount> | <ends> "
        f"| {_verb} <spanexpr> | {_verb} <waitexpr> ) "
        f"| ( <vsum> | <vcount> ) <perent> "
        f"| {_VFIND} <perent> ( <msum> | <mcount> | <spanexpr> | <waitexpr> ) )",
        define,
    )

    # "work out each route's total surcharge": the quantity as a possession of the entity.
    def define_own(k: Kept) -> tuple | None:
        m, kept = k.get("msum") or k.get("mcount")
        return None if kept or k.get("d") == "ref" else (("define", "entity", m, ()),)

    rule("define_own", f"{_VFIND} <d> $ENT 's ( <msum> | <mcount> )", define_own)
    rule(
        "spanref",
        f"{_verb} <spanexpr>",
        lambda k: (("spanref",),) if k.get("spanexpr") == ("spanref",) else None,
    )

    # --- keeping entities --------------------------------------------------------------------------
    rule(
        "mref",
        "( ( that|this|the|its|their|whose|a|an )? ( "
        "sum|total|count|number|figure|value|result|amount|tally ) "
        "| it | that | this )",
        lambda k: True,
    )

    def entcond(k: Kept) -> tuple | None:
        op, n, unit = k.get("cmpn")
        found = k.get("msum") or k.get("mcount")
        if found is not None:
            m, kept = found
            return None if kept else (m, "any", op, n, unit)
        return (None, _ref_kind(k.get("refword", "it")), op, n, unit)

    rule(
        "entcond",
        "( whose | where | with | having | for which | that have | which have | when | if )? "
        "( ( that|this|the|its|their|a|an )? $refword:w | <msum> | <mcount> ) "
        "( is | was | are | comes to | came to | adds up to | add up to | reaches | equals | stands at | "
        "being "
        "| of )? <cmpn>",
        lambda k: (
            entcond(k)
            if k.has("msum")
            or k.has("mcount")
            or str(k.get("refword"))
            in (
                "sum",
                "total",
                "count",
                "number",
                "figure",
                "value",
                "result",
                "amount",
                "tally",
                "it",
                "that",
                "this",
            )
            else None
        ),
    )
    _keepv = (
        "( keep | retain | select | choose | pick | take | consider | use | include | keep hold of | need | "
        "want "
        "| find | identify )"
    )
    _dropv = "( drop | discard | exclude | remove | ignore | filter out | leave out | throw out | eliminate )"

    def keep(k: Kept) -> tuple | None:
        if k.has("entqual"):
            m, op, n = k.get("entqual")
            if k.has("drop"):
                if op not in _FLIP:
                    return None
                op = _FLIP[op]
            return (("keep", m, "any", op, n, None, False),)
        m, ref, op, n, unit = k.get("entcond") or k.get("entsum")
        if k.has("drop"):
            if op not in _FLIP:
                return None
            op = _FLIP[op]
        return (("keep", m, ref, op, n, unit, False),)

    rule("drop", _dropv, lambda k: True)
    rule(
        "keep",
        f"( ( we | i )? {_keepv} ( only | just )? <d> ( $ENT | ones ) ( <entcond> | <entqual> | <entsum> ) "
        "| <drop> <d> ( $ENT | ones ) ( <entcond> | <entqual> | <entsum> ) "
        "| <d> $ENT ( <entcond> | <entsum> ) ( are | is | get | gets | should be | must be | will be ) "
        f"( {_KEPT} ) )",
        keep,
    )

    # "applications whose review steps add up to less than 300 fee cents": the bounded quantity
    # stated inside the condition.
    def entsum(k: Kept) -> tuple | None:
        rs = k.get("rowset")
        assert isinstance(rs, RowSet)
        op, n, unit = k.get("cmpn")
        return None if rs.kept else (("sum", k.get("mf"), rs.rows), "any", op, n, unit)

    rule(
        "entsum",
        "( whose | where | for which ) <rowset> ( add up to | adds up to | sum to | sums to | total | totals "
        "| come to | comes to | amount to | amounts to ) <cmpn> <mf> ( in total | altogether | overall | in "
        "all )?",
        entsum,
    )

    def late_keep(k: Kept) -> tuple:
        m, op, n = k.get("entqual")
        return (("keep", m, "any", op, n, None, True),)

    # "Only routes with ... qualify": a qualifier stated after the quantity it restricts.
    rule(
        "qualify",
        "( only <d> $ENT <entqual> ( qualify | qualifies | count | counts | are considered | are included "
        "| are eligible | matter ) "
        "| ( use | consider | include | count | take ) only <d> $ENT <entqual> )",
        late_keep,
    )

    # --- the answer --------------------------------------------------------------------------------
    rule(
        "keptent",
        f"( <d> ( {_KEPT} ) $ENT | <anaph> $ENT {_REMAIN}? | <d> $ENT {_REMAIN} )",
        lambda k: True,
    )
    rule(
        "among",
        "( among | for | across | over | within | in | of | on | out of | from | considering | looking at ) "
        "<keptent> "
        "only?",
        lambda k: True,
    )
    _tail = (
        "( are there | were there | was there | exist | there are | are recorded | were recorded | do they "
        "have "
        "| do those have "
        "| have they | are present | were made | are found | in all | in total | altogether | overall "
        "| do <keptent> have | does <keptent> have | <keptent> have | <keptent> has | they have | are left "
        "| remain | belong to <keptent> | are counted )*"
    )

    def ask_rows(k: Kept) -> tuple | None:
        rs = k.get("rowset") or k.get("pronrows")
        assert isinstance(rs, RowSet)
        kept = rs.kept or k.has("among") or k.has("keptent")
        rows = _merge([rs.rows, *k.all("p2"), *k.all("conds")])
        return None if rows is None else (("ask", ("rows", rows), kept, "any"),)

    rule(
        "ask_rows",
        f"( <among>? ( {_VFIND}? how many | count | {_VFIND}? <d> ( number | count ) of ) ( <rowset> | "
        "<pronrows> ) "
        f"<p2:prest>? {_tail} <conds>? <among>? "
        "| <among>? how many ( of them | of these | of those )? <p:prest> )",
        lambda k: (("ask", ("rows", k.get("p")), k.has("among"), "any"),) if k.has("p") else ask_rows(k),
    )
    rule(
        "prest",
        "( <be> <states> | <be> <neg>? $FLAGADJ | <conds> )",
        lambda k: (
            Rows(states=k.get("states"))
            if k.has("states")
            else Rows(flag=not k.has("neg"))
            if k.has("flagadj")
            else k.get("conds")
        ),
    )

    def ask_sum(k: Kept) -> tuple:
        m, kept = k.get("msum") or k.get("vsum")
        return (("ask", m, kept or k.has("among"), "any"),)

    rule(
        "ask_sum",
        f"<among>? ( ( {_WHAT} | {_VFIND} )? <msum> | <vsum> ) <among>?",
        ask_sum,
    )
    rule(
        "once",
        f"( counting | with | taking | where | and | when )? <d> $ENT ( is|are|being )? ( counted )? {_ONCE}",
        lambda k: True,
    )
    rule(
        "ask_budget",
        f"<among>? ( {_WHAT} | {_VFIND} | {_VSUM} )? <d> ( sum | total )? of? <d> $BUDGET "
        "( of | for | over | across | among | from ) ( <keptent> | <d> $ENT <q:entqual> ) <once>?",
        lambda k: (
            *(
                (("keep", k.get("q")[0], "any", k.get("q")[1], k.get("q")[2], None, False),)
                if k.has("q")
                else ()
            ),
            ("ask", ("budget",), True, "any"),
            *((("note", "entity_once", None),) if k.has("once") else ()),
        ),
    )

    # "how many applications have no review step at all": entities without one matching row.
    def ask_none(k: Kept) -> tuple | None:
        rs = k.get("rowset")
        assert isinstance(rs, RowSet)
        if rs.kept:
            return None
        return (("keep", ("rows", rs.rows), "any", "eq", 0, None, False), ("ask", ("groups",), True, "any"))

    rule(
        "ask_none",
        f"( how many | count | count how many | {_VFIND}? <d> number of ) <d> $ENT "
        "( have | has | had | with | having | show | recorded | that have ) ( no | zero | 0 ) <rowset> "
        "( at all | whatsoever )?",
        ask_none,
    )
    rule(
        "ask_groups",
        f"( how many ( of <d> )? ( {_KEPT} )? $ENT ( are kept | were kept | remain | are left | survive "
        f"| are retained | got kept | get kept | stay | are still kept ) "
        f"| how many ( {_KEPT} ) $ENT ( are there | exist | there are )? "
        f"| ( {_WHAT} | {_VFIND} ) <d> ( number | count ) of ( {_KEPT} ) $ENT )",
        lambda k: (("ask", ("groups",), True, "any"),),
    )

    def ask_with(k: Kept) -> tuple | None:
        rs = k.get("rowset")
        assert isinstance(rs, RowSet)
        if rs.kept:
            return None
        return (("ask", ("entities", rs.rows), k.has("kw"), "any"),)

    rule("kw", f"( {_KEPT} )", lambda k: True)
    rule(
        "ask_with",
        "( how many | count | count how many ) ( of <d> )? <d> <kw>? $ENT "
        "( have | has | had | with | having | contain | show | include | recorded | record | carry | that "
        "have ) "
        "<quant1> <rowset>",
        ask_with,
    )

    def peak(which: str):
        return lambda k: (("ask", ("peak", which), k.has("among"), _ref_kind(k.get("noun", "any"))),)

    for which, words in (("max", _MAX), ("min", _MIN)):
        rule(
            "ask_peak_" + which,
            f"( {_WHAT} | {_VFIND} )? <d> ( {words} ) ( one | value )? "
            f"( ( of | among ) ( these|those|the|such|all )+ $noun:w ( in days )? "
            f"| such $noun:w ( in days )? | of ( these|those|them ) | $noun:w ( in days )? )? <among>?",
            lambda k, which=which: (
                peak(which)(k) if not k.has("noun") or _is_refnoun(k.get("noun")) else None
            ),
        )
    rule("ask_peak", "( <a:ask_peak_max> | <a:ask_peak_min> )", lambda k: k.get("a"))

    # "the longest stretch in days between a route's first X and its last X": the span per entity
    # and its peak in one clause.
    def peakspan(k: Kept) -> tuple | None:
        refs = k.all("dayref")
        if not refs or (len(refs) == 2 and refs[0] != refs[1]) or not k.has("ent"):
            return None
        which = "max" if k.has("mx") else "min"
        return (("define", "entity", ("span", refs[-1]), ()), ("ask", ("peak", which), False, "any"))

    rule("mx", f"( {_MAX} )", lambda k: True)
    rule("mn", f"( {_MIN} )", lambda k: True)
    rule(
        "ask_peakspan",
        f"( {_WHAT} | {_VFIND} | which is | which was )? <d> ( <mx> | <mn> ) "
        "( stretch | span | gap | wait | delay | interval | duration | time | number of days ) ( in days )? "
        "( from | between | separating ) <d> ( $ENT ( 's )? )? ( first | earliest ) <dayref>? ( to | and | "
        "until ) "
        "<d> ( $ENT 's )? ( last | latest | final ) <dayref>? "
        "( ( of | for | per | within ) ( one | a | any | each | a single | the same ) $ENT )?",
        peakspan,
    )

    def spread(k: Kept) -> tuple | None:
        nouns = [n for n in k.all("noun")]
        if any(not _is_refnoun(n) for n in nouns):
            return None
        kinds = {_ref_kind(n) for n in nouns} - {"any"}
        if len(kinds) > 1:
            return None
        adjectives = set(k.all("groupadj"))
        adjectives |= {"area"} if k.has("arean") else set()
        adjectives |= {"region"} if k.has("regionn") else set()
        if len(adjectives) > 1:
            return None
        return (
            (
                "ask",
                ("spread", adjectives.pop() if adjectives else None),
                False,
                kinds.pop() if kinds else "any",
            ),
        )

    _mx = f"<d> ( {_MAX} ) ( $GROUPADJ | $AREAN | $REGIONN )? ( $noun:w )?"
    _mn = f"<d> ( {_MIN} ) ( $GROUPADJ | $AREAN | $REGIONN )? ( $noun:w )?"
    _of = "( ( of | among ) ( these|those|the|all )+ $noun:w )?"
    rule(
        "ask_spread",
        f"( ( {_WHAT} | {_VFIND} )? <d> ( gap | difference | spread | range | distance ) between "
        f"( {_mx} and {_mn} | {_mn} and {_mx} ) {_of} "
        f"| ( {_WHAT} | {_VFIND} )? {_mx} minus {_mn} "
        f"| subtract {_mn} from {_mx} "
        f"| ( {_WHAT} | {_VFIND} )? <d> ( gap | difference | spread ) between <d> ( $AREAN | $REGIONN ) "
        "with <d> most "
        f"and <d> ( one | $AREAN | $REGIONN ) with <d> ( fewest | least ) "
        "| how many more ( does | do | has | have )? <d> ( $AREAN | $REGIONN ) with <d> most ( have | has "
        "| hold | holds )? "
        f"than <d> ( one | $AREAN | $REGIONN ) with <d> ( fewest | least ) )",
        spread,
    )

    # The quantity and its spread in one clause: "how many more X does the network with the most
    # have than the one with the fewest", "the gap between the region with the highest total
    # amount and the one with the lowest".
    def inline_spread(k: Kept) -> tuple | None:
        group = "area" if k.has("arean") else "region"
        if k.has("arean") and k.has("regionn"):
            return None
        if k.has("budget"):
            m: tuple = ("budget",)
        elif k.has("mf"):
            m = ("sum", k.get("mf"), ALL)
        else:
            m = k.get("areaobj")
            if m is None:
                return None
            if m == ("anyent",):
                m = ("parents",) if group == "region" else ("entities", ALL)
        return (("define", group, m, ()), ("ask", ("spread", None), False, "any"))

    _place = "( $AREAN | $REGIONN )"
    _other = "( one | $AREAN | $REGIONN )"
    _aggn = (
        "( ( total | sum of | summed | combined )? <d> ( $BUDGET | <mf> ) | ( number | count ) of <areaobj> )"
    )
    rule(
        "ask_spread_inline",
        f"( how many more <areaobj> ( does | do ) <d> {_place} with <d> most ( have | has | hold | holds )? "
        f"than <d> {_other} with <d> ( fewest | least ) "
        f"| ( {_WHAT} | {_VFIND} )? <d> ( gap | difference | spread ) between <d> {_place} with <d> ( "
        f"{_MAX} ) {_aggn} "
        f"and <d> {_other} with <d> ( {_MIN} ) ( {_aggn} )? "
        f"| ( {_WHAT} | {_VFIND} )? <d> ( spread | range | gap | difference ) ( across | between | over | "
        "among ) <d> "
        f"{_place} ( of | in ) <d> ( ( number | count ) of <areaobj> "
        "| ( total | sum | summed | combined ) of? <d> ( $BUDGET | <mf> ) ) )",
        inline_spread,
    )
    rule(
        "ask_span",
        f"( {_WHAT} | {_VFIND} )? <spanexpr> ( overall | in all | across all <d> <itemnoun> )?",
        lambda k: (
            None
            if k.get("spanexpr") == ("spanref",) or k.get("spanexpr") is None
            else (("ask", k.get("spanexpr"), False, "any"),)
        ),
    )

    # --- quantities per area or parent region ------------------------------------------------------
    rule(
        "pergroup",
        "( for | per | by | in | at | within | across ) <d> ( $AREAN | $REGIONN )",
        lambda k: "area" if k.has("arean") else "region",
    )
    rule(
        "there",
        "( there | at that $AREAN | in that $AREAN | in it | at it | in that $REGIONN | within it | within "
        "that $AREAN "
        "| it has | it holds | they have | it contains | it recorded )",
        lambda k: True,
    )

    def areaobj(k: Kept) -> tuple | None:
        rs = k.get("rowset")
        if isinstance(rs, RowSet) and rs.kept:
            return None
        if k.has("ent"):
            if isinstance(rs, RowSet):
                return ("entities", rs.rows)
            return ("anyent",)
        assert isinstance(rs, RowSet)
        return ("rows", rs.rows)

    rule(
        "areaobj",
        f"( <d> ( distinct|different|unique )? $ENT {_HAVE} <quant1> <rowset> <there>? "
        "| <rowset> <there>? "
        "| <d> ( distinct|different|unique )? $ENT <there>? )",
        areaobj,
    )

    def definearea(k: Kept) -> tuple | None:
        group = str(k.get("pergroup"))
        notes: tuple = ()
        if k.has("budget"):
            m: tuple = ("budget",)
            if k.has("once"):
                notes = (("note", "entity_once", None),)
        elif k.has("areaobj"):
            m = k.get("areaobj")
            if m == ("anyent",):
                m = ("parents",) if group == "region" else ("entities", ALL)
        else:
            found = k.get("vsum") or k.get("msum") or k.get("mcount")
            m, kept = found
            if kept:
                return None
        return (("define", group, m, ()), *notes)

    _areadef = (
        f"( ( count | tally | total | total up | add up | {_VFIND} <d> ( number | count ) of ) ( how many "
        ")? <areaobj> "
        f"| <vsum> | {_VFIND} <mcount> "
        f"| ( {_VSUM} | {_VFIND} <d> ( sum | total ) of ) <d> $BUDGET <once>? )"
    )
    rule(
        "definearea",
        f"( <pergroup> <polite> {_areadef} "
        f"| {_areadef} <pergroup> <once>? "
        f"| ( count | tally ) <pergroup> <areaobj> "
        f"| {_VFIND} <pergroup> ( <msum> | <mcount> ) )",
        definearea,
    )

    # --- scope -------------------------------------------------------------------------------------
    def scope(k: Kept) -> tuple | None:
        rs = k.get("rowset") or k.get("pronrows")
        assert isinstance(rs, RowSet)
        if rs.kept:
            return None
        rows = rs.rows
        if k.has("drop"):
            negated = rows.negated()
            if negated is None:
                return None
            rows = negated
        return (("scope", rows),)

    rule(
        "scopepre",
        "( ( looking | considering | counting | using | taking | focusing | restricting | restricted | "
        "limited "
        "| keeping | given | with ) ( only | just | solely )? ( at | to | on )? ( only | just )? <rowset> "
        "| ( among | of | out of | from | for | over | across | within | in ) ( only | just )? <rowset> "
        "| ( i only care about | i only want | only consider | only keep | keep only | restrict to | i care "
        "only about "
        "| only look at | consider only ) <pronrows> )",
        scope,
    )
    rule(
        "scopesent",
        "( ( among them | of these | of those | from these | from them | among these | among those )? "
        "( consider | use | look at | keep | take | include | restrict to | limit to | focus on | select | "
        "retain "
        "| start with | start from ) ( only | just )? ( <rowset> | <pronrows> ) "
        "| ( among them | of these | of those | from these | from them | among these | among those )? <drop> "
        "<pronrows> "
        "| <drop> <rowset> )",
        scope,
    )

    # --- clarifications ----------------------------------------------------------------------------
    def note(kind: str, payload: object = None):
        return lambda k: (("note", kind, payload),)

    rule(
        "n_rows",
        "( count ( each | every ) <d> ( <itemnoun> | matching <itemnoun> ) ( exactly )? once? "
        "| ( each | every ) <d> ( <itemnoun> ) ( is counted | counts | is counted once | counts once | gets "
        "counted ) "
        "| count ( all | every | each ) <d> ( <itemnoun> ) "
        "| count <itemnoun> not <d> $ENT )",
        note("rows_once"),
    )
    rule(
        "n_included",
        "( each | every | all ) <d> <itemnoun> ( is | are ) ( included | used | summed | added | considered "
        ")",
        note("rows_included"),
    )
    rule(
        "n_entity",
        "( count ( each | every ) <d> $ENT ( only | exactly )? once "
        "| ( each | every ) <d> $ENT ( is counted | counts ) ( only | exactly )? once "
        f"| ( each | every ) <d> $ENT {_ONCE} "
        f"| ( counting | with | taking ) ( each | every ) <d> $ENT {_ONCE} )",
        note("entity_once"),
    )
    rule(
        "n_sign",
        "( ( $noun:w | $noun:UNITW ) ( are | is | count as | counts as ) negative "
        "( and | so | which | that | and so | and they | they )* )? "
        "( negative ( $noun:w | $noun:UNITW ) )? ( lower | lowers | reduce | reduces | decrease | decreases "
        "| pull | pulls | bring "
        "| brings | subtract from | count against | counts against | are subtracted from | is subtracted "
        "from ) "
        "<d> ( sum | total | result | figure ) ( down )?",
        lambda k: (("note", "sign_raw", tuple(str(n) for n in k.all("noun"))),) if k.has("noun") else None,
    )
    rule(
        "n_single",
        "( return | give | report | answer with | provide | output | i want | i need | give me | reply with "
        "| respond with | the answer is | the result is | answer as )? ( one | a | a single | one single ) "
        "( single )? ( whole )? ( integer | number | whole number | figure | value )",
        note("single"),
    )
    rule("n_ties", "ties ( do not | don't | never ) matter here?", note("ties"))
    # "a scan with exactly 3 is not counted": whether a value on a bound passes it.
    rule(
        "n_edge",
        "( <d> ( <itemnoun> | $ENT | one | value | total | sum | count | figure )? "
        "( with | of | at | equal to | that is | having | taking | lasting )? )? exactly? $NUM $UNITW? "
        "itself? "
        "( <counts> | <nocount> )",
        lambda k: (("note", "edge", ("excl" if k.has("nocount") else "incl", k.get("num"))),),
    )
    # "an application without any review step has a total of 0".
    rule(
        "n_empty",
        "<d> $ENT ( without | with no | that has no | having no | lacking | with zero ) any? <rowset> ( at "
        "all )? "
        "( has | have | gets | get | counts as | is given | scores | is ) ( a|an )? ( total | sum | count "
        ")? of? 0",
        lambda k: (("note", "empty_zero", k.get("rowset").rows),),
    )
    _zero_lead = (
        "( answer | give | return | report | use | say | output | it is | the answer is | the result is "
        "| that is | this is | or | and )*"
    )
    rule(
        "n_zero",
        f"( {_zero_lead} 0 ( if | when | where | in case | whenever ) <z:zcase> "
        f"| ( if | when ) <z:zcase> {_zero_lead} 0 )",
        lambda k: (("note", "zero_if_none", k.get("z")),),
    )
    rule(
        "zcase",
        "( ( no | none of <d> ) ( $ENT | <itemnoun> ) ( is | are | was | were | gets | get )? "
        "( <zk:zkept> | <zq:zqual> | <ze:zexist> ) "
        "| ( none | nothing | no one ) ( is | are | was | were )? ( <zk:zkept> | <zq:zqual> | <ze:zexist> | "
        "do | does ) "
        "| there ( is | are ) ( no | none ) ( $ENT | <itemnoun> )? "
        "| it has none | they have none )",
        lambda k: "kept" if k.has("zk") else "qualifies" if k.has("zq") else "any",
    )
    rule("zkept", "( kept | retained | left | remains | remain | selected )", lambda k: True)
    rule("zqual", "( qualifies | qualify | qualified | passes | pass )", lambda k: True)
    rule("zexist", "( matches | match | exists | exist | found | applies | apply )", lambda k: True)
    _zero_tail = (
        "( when | for | if | where ) <d> ( it | one | they | $AREAN | $REGIONN ) ( that | which )? "
        "( has | have | with | having | holds )? ( none | no | nothing | zero ) ( such )? "
        "( $ENT | <itemnoun> )? ( there | at all )?"
    )
    rule(
        "n_fill",
        "( include ( every | each | all ) <d> ( $AREAN | $REGIONN ) ( ( with | using | counting | as )? 0 "
        f"{_zero_tail} )? "
        "| ( every | each | all ) <d> ( $AREAN | $REGIONN ) ( must | should | has to | is to | are to | is "
        "| are ) be? "
        f"included ( ( with | using | counting | as )? 0 {_zero_tail} )? "
        "| ( count | treat | take | use )? <d> ( $AREAN | $REGIONN ) "
        "( with | that has | that have | having | without | lacking ) ( none | no | any | zero )? "
        "( <rowset> | such? $ENT )? ( of them | at all )? "
        "( count | counts | counting | is counted | are counted | gets | get | is | are | has | have | is "
        "given "
        "| are given | scores | score )? ( as | a count of | a total of | a sum of )? 0 "
        "| ( all | every | each ) $NUM? <d> ( $AREAN | $REGIONN ) "
        "( count | counts | are included | is included | are counted | is counted ) even? "
        "( ( with | when | if | at ) ( zero | 0 | none | empty ) )? )",
        lambda k: (("note", "zero_fill", (k.get("rowset").rows if k.has("rowset") else None, k.get("num"))),),
    )
    rule(
        "note",
        "( <n:n_rows> | <n:n_included> | <n:n_entity> | <n:n_sign> | <n:n_single> | <n:n_ties> | <n:n_zero> "
        "| <n:n_fill> | <n:n_edge> | <n:n_empty> )",
        lambda k: k.get("n"),
    )
    rule(
        "notes",
        "<polite> <note> ( ( and | or | when | while | where | with )* <polite> <note> )*",
        lambda k: tuple(a for n in k.all("note") for a in n),
    )

    # --- sentences ---------------------------------------------------------------------------------
    rule(
        "main",
        "( <m:define> | <m:define_own> | <m:definearea> | <m:keep> | <m:qualify> | <m:ask_rows> | "
        "<m:ask_sum> "
        "| <m:ask_budget> | <m:ask_none> "
        "| <m:ask_groups> | <m:ask_with> | <m:ask_peak> | <m:ask_peakspan> | <m:ask_spread> | "
        "<m:ask_spread_inline> "
        "| <m:ask_span> | <m:scopesent> "
        "| <m:spanref> )",
        lambda k: k.get("m"),
    )

    def sentence(k: Kept) -> tuple:
        acts: list[tuple] = []
        for name, value in k.caps:
            if name in ("scopepre", "main", "notes"):
                assert isinstance(value, tuple)
                acts += list(value)
        return tuple(acts)

    rule(
        "sentence",
        "( <polite> <scopepre>* <polite> <main> ( ( and | or | when | while | where | with )* <notes> )? | "
        "<notes> )",
        sentence,
    )
    g.check()
    return g


_REFNOUNS = frozenset(_REFNOUN.strip("( )").split("|"))


def _is_refnoun(word: object) -> bool:
    return str(word) in _REFNOUNS


_GRAMMAR = _build()
_VOCABULARY: list[frozenset[str]] = []


def read(tokens: tuple[Tok, ...]) -> list[tuple[tuple, ...]]:
    """Every distinct tuple of acts the sentence states, read as a whole. Empty: unread."""
    found = Matcher(_GRAMMAR, tokens).parse("sentence")
    return [f for f in found if isinstance(f, tuple) and f]


def vocabulary() -> frozenset[str]:
    """Every closed word the grammar reads."""
    if not _VOCABULARY:
        out: set[str] = set()
        for node, _ in _GRAMMAR.rules.values():
            _words(node, out)
        _VOCABULARY.append(frozenset(out))
    return _VOCABULARY[0]


def _words(node: object, out: set[str]) -> None:
    out.update(getattr(node, "words", ()))
    for part in getattr(node, "parts", ()):
        _words(part, out)
