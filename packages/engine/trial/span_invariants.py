"""Independent invariants of polarity and quantified subject, over the actual lowered steps.

The reader, the frame and the parser build one interpretation; when they agree on a wrong one,
equivalence to that interpretation cannot catch it. These invariants are read separately: from
the linked wording (stage_path tokens, not the reader's spans) and from the typed plan's own
steps (not its normal form), with their own rules. Each is a necessary condition, checked on
every plan of every wire; none of them makes a plan acceptable on its own.

1. Polarity (`zero_without_absence`). "Any qualifying event", "no qualifying event" and "an
   event with a negative attribute" are different conditions. A condition a group with no
   matching rows passes (= 0, <= n, < n on a count or total) states an absence. The wording
   must write one: an absence quantifier (no, none, never, without, not before a verb) or a
   number that admits zero (0, at most, fewer than, ...). A negation written before one value
   ("not at Ridge", "outside Basin") negates that value only, so it never licenses an absence.
2. Per-event subject (`summed_per_event`). "A Leak check costing more than 100 cents" and "any
   Leak check over 100 cents" bound one event: the number may never be compared with a total
   of several events. An explicit total word keeps the total reading.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_chart
from trial.semantic_terms import atom
from trial.span_frame import _OPENERS
from trial.stage_ground import _INCLUDE_START, _INCLUDE_WORDS, PUNCT
from trial.synth_ground import _HEAD_SKIP

_NUMBER = re.compile(r"[+-]?[0-9]+")
_VALUE = re.compile(r"@[sar][0-9]+")
# Words that write an absence or a count that may be zero.
_ABSENCE = frozenset({"no", "none", "never", "without", "zero", "0", "nobody", "neither", "nor"})
_ZERO_PHRASES = (
    ("at", "most"),
    ("fewer", "than"),
    ("less", "than"),
    ("no", "more", "than"),
    ("or", "fewer"),
    ("or", "less"),
    ("up", "to"),
    ("below",),
    ("under",),
    ("exclude",),
    ("excluded",),
    ("ignore",),
)
# A negation of one value, before its closed preposition or article.
_VALUE_NEGATION = frozenset({"not", "non", "excluding", "except", "outside"})
_BEFORE_VALUE = frozenset({"at", "in", "on", "from", "within", "of", "the", "a", "an", "any"})
_EXISTENTIAL = frozenset({"a", "an", "any", "some"})
_TOTAL = frozenset(
    {"total", "combined", "net", "sum", "summed", "totalling", "totaling", "totalled", "totaled"}
)
_AMOUNT = frozenset({"@cents", "@units", "cents", "units"})
_ENDS = frozenset({"and", "or", "but", "that", "which", "who", "whose", "with"})


def _value_negations(t: list[str]) -> set[int]:
    """Positions of negations that negate the value they stand before."""
    out: set[int] = set()
    for k, w in enumerate(t):
        if not _VALUE.fullmatch(w):
            continue
        j = k - 1
        while j >= 0 and t[j] in _BEFORE_VALUE:
            j -= 1
        if j >= 0 and t[j] in _VALUE_NEGATION:
            out.add(j)
    return out


def absence_written(tokens: Sequence[str]) -> bool:
    """Whether the wording writes an absence or a number that admits zero."""
    t = [str(w) for w in tokens]
    owned = _value_negations(t)
    if any(w in _ABSENCE for w in t):
        return True
    if any(w == "not" and k not in owned for k, w in enumerate(t)):
        return True  # "did not have", "not one": a quantifier, not a value's negation
    for phrase in _ZERO_PHRASES:
        n = len(phrase)
        if any(tuple(t[k : k + n]) == phrase for k in range(len(t) - n + 1)):
            return True
    return False


def _outputs(plan: dict, tags: frozenset[str]) -> set[str]:
    out: set[str] = set()
    specs: list[dict] = []
    if isinstance(plan.get("rollup"), dict):
        specs.append(plan["rollup"])
    for key in ("before", "steps"):
        for s in plan.get(key, []) or []:
            if isinstance(s, list) and s and s[0] in ("group", "window") and isinstance(s[-1], dict):
                specs.append(s[-1])
    for spec in specs:
        for name, agg in spec.items():
            if isinstance(agg, list) and agg and agg[0] in tags:
                out.add(name)
    return out


def _atoms(node: object):
    """Every comparison inside a filter predicate, through and / or / not."""
    if isinstance(node, list) and node and node[0] in ("and", "or", "not"):
        for x in node[1:]:
            yield from _atoms(x)
    elif isinstance(node, list) and len(node) == 3:
        yield node


def _comparisons(plan: dict, names: set[str]):
    """(op, int) of every filter comparison of an aggregate output with a written integer."""
    mirror = {"gt": "lt", "lt": "gt", "ge": "le", "le": "ge", "eq": "eq", "ne": "ne"}
    for key in ("before", "steps"):
        for s in plan.get(key, []) or []:
            if not (isinstance(s, list) and len(s) == 2 and s[0] == "filter"):
                continue
            for op, a, b in _atoms(s[1]):
                if op not in mirror:
                    continue
                if isinstance(a, str) and a in names and type(b) is int:
                    yield op, b
                elif isinstance(b, str) and b in names and type(a) is int:
                    yield mirror[op], a


def _admits_zero(op: str, n: int) -> bool:
    return {"ge": 0 >= n, "gt": 0 > n, "le": 0 <= n, "lt": 0 < n, "eq": n == 0, "ne": n != 0}[op]


def zero_without_absence(
    tokens: Sequence[str], plan: object, release: Release | None = None, nominal: bool = False
) -> bool:
    """Whether the plan's absences and the wording's absences fail to match one to one.

    In both directions, each with its owner:
    - a condition a group without matching rows passes (= 0, <= n, < n on a count or total) must
      be licensed by an absence written over its own event phrase ("no Leak check costing more
      than N"), whose values all restrict that condition's aggregate;
    - each such written absence must be stated by one such condition: "no X" read as "some X" is
      the opposite count.
    A negation of one value ("not at Marsh") is consumed by that value and licenses nothing. A
    number that admits zero ("at most 2"), or another zero wording the phrase reader does not
    place ("none", "zero", "exclude ..."), leaves the count unproven in this invariant, which
    then makes no claim (the plan's other obligations still apply).

    `nominal` (off by default) also places an absence over a released status named as a
    countable noun with no event noun ("without a Drift", "did not record a Drift"): the
    status of one event. The guard uses it on the question's own lexical wording, so a reading
    that carried a negation across a contrast is caught even when the restatement and the
    compiled plan share it ("without a Drift but at least one Leak" admits one absence, not two).
    """
    if not isinstance(plan, dict):
        return False
    t = [str(w) for w in tokens]
    phrases = _absence_phrases(t, nominal)
    if phrases is None:
        return False  # a zero wording this reader does not place: no claim either way
    names = _outputs(plan, frozenset({"count", "count_if", "sum"}))
    zeros = [name for name, op, n in _named_comparisons(plan, names) if _admits_zero(op, n)]
    if len(zeros) != len(phrases):
        return True
    if release is None or not zeros:
        return False
    # Ownership: each written absence's own values restrict one zero-admitting aggregate, each
    # with its written sign (a value negated in the phrase is a negated conjunct there).
    preds = {name: _aggregate_scope(plan, name) for name in zeros}
    for values in phrases:
        try:
            tests = [(atom(w, release), negated, alternative) for w, negated, alternative in values]
        except ValueError:
            return True
        owners = [n for n, scope in preds.items() if all(_signed(scope, *x) for x in tests)]
        if not owners:
            return True
        preds.pop(owners[0])
    return False


def _conjuncts_of(pred: object) -> list:
    if isinstance(pred, list) and pred[:1] == ["and"]:
        return [c for x in pred[1:] for c in _conjuncts_of(x)]
    return [pred]


def _signed(scope: list, test: object, negated: bool = False, alternative: bool = False) -> bool:
    """Whether a value restricts the rows as written: a conjunct of its own, its negation as a
    conjunct, or a member of a written alternative. A value found only under another negation,
    inside another alternative or anywhere else in a predicate does not count."""
    for pred in scope:
        for c in _conjuncts_of(pred):
            if negated:
                if c == ["not", test]:
                    return True
            elif c == test:
                return True
            elif alternative and isinstance(c, list) and c[:1] == ["or"] and test in c[1:]:
                return True
    return False


def _negated_positions(t: list[str]) -> set[int]:
    """Positions of the values a negation before their closed preposition or article negates."""
    out: set[int] = set()
    for k, w in enumerate(t):
        if not _VALUE.fullmatch(w):
            continue
        j = k - 1
        while j >= 0 and t[j] in _BEFORE_VALUE:
            j -= 1
        if j >= 0 and t[j] in _VALUE_NEGATION:
            out.add(k)
    return out


def coverage_positions(t: list[str]) -> set[int]:
    """Positions inside a clause that only restates parent coverage: "including orders with no
    operations at all". The released reader removes such a clause as a whole and keeps parents
    without children; it states no second predicate. The same closed rule is read here."""
    out: set[int] = set()
    start = 0
    for end in [*(k for k, w in enumerate(t) if w in PUNCT), len(t)]:
        words = t[start:end]
        lead = words[1:2] if words[:1] == ["and"] else words[:1]
        if (
            words
            and set(lead) & _INCLUDE_START
            and set(words) <= _INCLUDE_WORDS
            and set(words) & {"no", "without", "zero", "0", "none"}
            and "@event" in words
        ):
            out |= set(range(start, end))
        start = end + 1
    return out


def coverage_lost(tokens: Sequence[str], plan: object) -> bool:
    """Whether the wording keeps parents without children and the plan loses them: a detail
    grain plan knows an entity only through its rows."""
    t = [str(w) for w in tokens]
    return isinstance(plan, dict) and plan.get("grain") == "detail" and bool(coverage_positions(t))


def _absence_phrases(t: list[str], nominal: bool = False) -> list[list[tuple[str, bool, bool]]] | None:
    """The (value token, negated, alternative) of each absence quantifier's own event phrase, or
    None when the wording has a zero wording this reader does not place. A coverage clause is
    no predicate and is not read."""
    owned = _value_negations(t)
    negated = _negated_positions(t)
    covered = coverage_positions(t)
    rest = [w for k, w in enumerate(t) if k not in covered]
    if any(w in ("none", "zero", "0", "nobody", "neither", "nor") for w in rest):
        return None
    for phrase in _ZERO_PHRASES:
        n = len(phrase)
        if any(tuple(rest[k : k + n]) == phrase for k in range(len(rest) - n + 1)):
            return None
    out: list[list[tuple[str, bool, bool]]] = []
    for k, w in enumerate(t):
        if k in covered:
            continue
        quantifier = w in ("no", "without", "never") or (w == "not" and k not in owned)
        if not quantifier:
            continue
        values: list[tuple[str, bool, bool]] = []
        event = False
        j = k + 1
        while j < len(t) and t[j] not in PUNCT and t[j] not in _ENDS:
            if t[j] in _EXISTENTIAL | {"no", "without", "never"} and j > k + 2:
                break
            if _VALUE.fullmatch(t[j]):
                alternative = t[j - 1] == "or" or (j + 1 < len(t) and t[j + 1] == "or")
                values.append((t[j], j in negated, alternative))
            elif t[j] == "@event":
                event = True
            j += 1
        if not event and not (nominal and any(re.fullmatch(r"@s[0-9]+", v) for v, _, _ in values)):
            return None  # an absence this reader cannot place on an event phrase
        out.append(values)
    return out


def _named_comparisons(plan: dict, names: set[str]):
    """(output, op, int) of every filter comparison of an aggregate output with an integer."""
    mirror = {"gt": "lt", "lt": "gt", "ge": "le", "le": "ge", "eq": "eq", "ne": "ne"}
    for key in ("before", "steps"):
        for s in plan.get(key, []) or []:
            if not (isinstance(s, list) and len(s) == 2 and s[0] == "filter"):
                continue
            for op, a, b in _atoms(s[1]):
                if op not in mirror:
                    continue
                if isinstance(a, str) and a in names and type(b) is int:
                    yield a, op, b
                elif isinstance(b, str) and b in names and type(a) is int:
                    yield b, mirror[op], a


def _aggregate_scope(plan: dict, name: str) -> list:
    """The predicates that restrict the rows one aggregate output reads: its own condition and
    every row filter before it."""
    scope: list = []
    specs: list[tuple[list, dict]] = []
    rows: list = []
    for key in ("before", "steps"):
        for s in plan.get(key, []) or []:
            if not (isinstance(s, list) and s):
                continue
            if s[0] == "filter" and len(s) == 2:
                rows.append(s[1])
            elif s[0] in ("group", "window") and isinstance(s[-1], dict):
                specs.append((list(rows), s[-1]))
    if isinstance(plan.get("rollup"), dict):
        before = [s[1] for s in plan.get("before", []) or [] if isinstance(s, list) and s[:1] == ["filter"]]
        specs.append((before, plan["rollup"]))
    for filters, outputs in specs:
        spec = outputs.get(name)
        if spec is None:
            continue
        scope += filters
        own = _own_predicate(spec)
        if own is not None:
            scope.append(own)
    return scope


def _own_predicate(spec: object) -> object | None:
    """The row predicate of one aggregate: count_if(P), or sum/min/max/distinct of if(P, ...)."""
    if not (isinstance(spec, list) and len(spec) > 1):
        return None
    if spec[0] == "count_if":
        return spec[1]
    inner = spec[1]
    if isinstance(inner, list) and inner[:1] == ["if"] and len(inner) > 1:
        return inner[1]
    return None


def per_event_numbers(tokens: Sequence[str]) -> set[int]:
    """Numbers written as one event's amount under an existential article."""
    t = [str(w) for w in tokens]
    owned = _value_negations(t)
    out: set[int] = set()
    for k, w in enumerate(t):
        # An existential article or an absence quantifier ("no Leak check costing more than N"):
        # either way the subject is one event and its number bounds that event.
        absence = w in ("no", "without") or (w == "not" and k not in owned)
        if w not in _EXISTENTIAL and not absence:
            continue
        j, event = k + 1, -1
        while j < len(t) and j <= k + 5 and t[j] not in PUNCT and t[j] not in _ENDS:
            if t[j] in _TOTAL:
                break
            if t[j] == "@event":
                event = j
                break
            j += 1
        if event < 0:
            continue
        m = event + 1
        while m < len(t) and m <= event + 7 and t[m] not in PUNCT and t[m] not in _ENDS:
            if t[m] in _TOTAL or t[m] in _EXISTENTIAL:
                break
            if _NUMBER.fullmatch(t[m]) and m + 1 < len(t) and t[m + 1] in _AMOUNT:
                out.add(abs(int(t[m])))
                break
            m += 1
    return out


def _subtrees(node: object):
    yield node
    if isinstance(node, list):
        for x in node:
            yield from _subtrees(x)


# Words that make a unit one group ("the same day", "any one day", "per station", "a single
# network", "each station"), and words after a day that make it a date or a delay instead.
_ONE_GROUP = frozenset({"same", "one", "single", "each", "per", "every", "1"})
_DAY_UNITS = frozenset({"day", "days", "date", "dates"})
_DELAY_AFTER = frozenset(
    {"after", "before", "later", "earlier", "of", "since", "until", "following", "prior"}
)
# Words that open the clause qualifying an entity: relative words, "with", finite verbs of the
# frame's own opener list, and any participle ("stations recording ...", "batches having ...").
_OPENING = frozenset({"that", "which", "who", "whose", "with", "having", "had", "has", "have"}) | _OPENERS
# Words of a peak: the largest or smallest value over groups. "at most" and "at least" are bounds.
_PEAK = frozenset(
    "most largest highest maximum peak busiest greatest biggest fewest least smallest lowest "
    "minimum quietest".split()
)
_ORDINAL = frozenset({"first", "last", "earliest", "latest", "final"})
_UNIT = {"@entity": "entity", "@area": "area", "@region": "region", **dict.fromkeys(_DAY_UNITS, "day")}
_OWN_VALUE = {"@area": re.compile(r"@a[0-9]+"), "@region": re.compile(r"@r[0-9]+")}
_ENTITY_HEAD = re.compile(r"@(?:[sar][0-9]+|d[0-9]+|flag)")


def _peaked(t: Sequence[str]) -> bool:
    return any(w in _PEAK and not (k > 0 and t[k - 1] == "at") for k, w in enumerate(t))


# "-ing" words that are prepositions or cues, never participles opening a qualifier.
_NOT_PARTICIPLE = frozenset(
    "during following including excluding regarding according concerning preceding remaining "
    "costing totalling totaling amounting exceeding".split()
)


def _opener(w: str) -> bool:
    if w in _OPENING:
        return True
    return w.isalpha() and len(w) >= 6 and w.endswith("ing") and w not in _NOT_PARTICIPLE


def _population_at(t: Sequence[str], k: int) -> bool:
    """Whether the entity at k is a qualified population: followed in its own clause by an
    opener, and not itself written as one group ("by one station that ..."). "recorded by
    stations that had ..." names a population."""
    if t[k] != "@entity" or set(t[max(0, k - 2) : k]) & _ONE_GROUP:
        return False
    for j in range(k + 1, min(len(t), k + 6)):
        if t[j] in PUNCT:
            return False
        if _opener(t[j]):
            return True
    return False


def _qualifier_positions(t: Sequence[str]) -> set[int]:
    """Positions inside a clause that qualifies a population entity ("stations with a Drift
    check", "stations recording ..."), from the entity to the end of its clause: punctuation, or
    the head of the question when no punctuation is written ("... with a Drift check what is")."""
    out: set[int] = set()
    for k in range(len(t)):
        if not _population_at(t, k):
            continue
        end = k + 1
        while end < len(t) and t[end] not in PUNCT and not _head_at(t, end):
            end += 1
        out |= set(range(k + 1, end))
    return out


def _head_at(t: Sequence[str], k: int) -> bool:
    """The head of a question starts at k: a question word or a peak word ("at least" and
    "at most" are bounds of a condition, never a head; "which" may open the qualifier)."""
    if t[k] in ("what", "how", "count"):
        return True
    return t[k] in _PEAK and not (k > 0 and t[k - 1] == "at")


def _unit_at(t: Sequence[str], k: int) -> str:
    """The grouping unit a unit noun at k names, or "" when it names none.

    A day after a number is a distance ("within 3 days"), a day before a temporal relation or
    after an ordinal is a date ("the day after", "the first day"), and a place noun after one of
    its own values is that value ("the Ridge network").
    """
    unit = _UNIT.get(t[k], "")
    if not unit:
        return ""
    if unit == "day":
        if k > 0 and (_NUMBER.fullmatch(t[k - 1]) or t[k - 1] in _ORDINAL):
            return ""
        if k + 1 < len(t) and t[k + 1] in _DELAY_AFTER:
            return ""
    own = _OWN_VALUE.get(t[k])
    if own is not None and k > 0 and own.fullmatch(t[k - 1]):
        return ""
    return unit


def report_units(tokens: Sequence[str]) -> list[tuple[int, str]]:
    """(position, unit) of every unit noun the report names, whatever introduces it.

    Every place, day, region or entity noun outside a qualifier ("by network", "in any network",
    "for a network", "on the same day", "per station") is a reporting unit that the plan must
    account for; no list of introducing words decides it. A qualified population entity and the
    units inside its qualifier belong to the qualification.
    """
    t = [str(w) for w in tokens]
    inside = _qualifier_positions(t) | _quantified_positions(t)
    out: list[tuple[int, str]] = []
    for k in range(len(t)):
        if k in inside or _population_at(t, k):
            continue
        unit = _unit_at(t, k)
        if unit:
            out.append((k, unit))
    return out


_WHOLE_PREPS = frozenset({"across", "over", "throughout", "among", "from", "for", "in"})
_WHOLE_LIST = re.compile(r"@(?:[sar][0-9]+|area|entity|event|region)|and|,|all|every")
_VALUE_TOKEN = re.compile(r"@[sar][0-9]+")


def _quantified_positions(t: Sequence[str]) -> set[int]:
    """Unit nouns quantified by "all" or "every" in a whole-population list that holds a value
    ("across all Ridge networks and weather stations"). The lexical front end leaves such a list
    as written (span_normal.whole_list); its nouns still range over every unit and name no
    grouping key, and the value is a condition of its own."""
    out: set[int] = set()
    for k in range(len(t) - 1):
        if t[k] not in _WHOLE_PREPS:
            continue
        j = k + 1 + (t[k + 1] == "the")
        if j >= len(t) or t[j] not in ("all", "every"):
            continue
        j += 1
        units: list[int] = []
        valued = False
        while j < len(t) and _WHOLE_LIST.fullmatch(t[j]):
            if _UNIT.get(t[j]):
                units.append(j)
            valued = valued or _VALUE_TOKEN.fullmatch(t[j]) is not None
            j += 1
        if valued:
            out.update(units)
    return out


def report_keys(tokens: Sequence[str]) -> set[str]:
    """The grouping units the report itself names, apart from any key inside a qualifier."""
    return {unit for _, unit in report_units(tokens)}


def _grouping_keys(t: Sequence[str]) -> set[str]:
    return report_keys(t)


def separate_grain(tokens: Sequence[str]) -> bool:
    """Whether a peak over a qualified population is reported at another grain than its entity.

    "For weather stations with a Drift check, what is the highest number of Leak checks by any
    network?" qualifies stations and then peaks over networks: the rows of the qualifying
    stations regrouped by network. A per-station peak answers another question, and so does a
    per-network peak over all stations. Any reporting unit other than the entity ("by network",
    "in a network", "on the same day", "by one station on the same day") regroups the qualified
    rows; no program form here states that, so the question is refused on every wire. Only the
    population's own grain ("by a single station", or no unit at all) is expressible.
    """
    t = [str(w) for w in tokens]
    if not (_qualified(t) and _peaked(t)):
        return False
    return bool(report_keys(t) - {"entity"})


# A universal day quantifier: the condition must hold on every calendar day, not on one.
_EVERY = frozenset({"each", "every", "all", "per"})
_EVERY_SKIP = frozenset({"single", "calendar", "one", "of", "the", "its", "their", "those", "these"})
_SENTENCE_END = frozenset({".", "?"})


def counts_entities(tokens: Sequence[str]) -> bool:
    """Whether the first head cue counts entities: "how many stations", "the number of
    stations", "count of stations", and a bare imperative "Count stations ...".

    The one entity-count reading of every obligation (the daily guard and the universal-day
    invariant use it alike)."""
    t = [str(w) for w in tokens]
    for i in range(len(t)):
        pair = t[i : i + 2]
        if pair in (["how", "many"], ["number", "of"], ["count", "of"]):
            j = i + 2
        elif t[i] == "count":
            j = i + 1
            for inner in (["the", "number", "of"], ["number", "of"]):
                if t[j : j + len(inner)] == inner:
                    j += len(inner)  # "count the number of stations"
                    break
        else:
            continue
        while j < len(t) and (t[j] in _HEAD_SKIP or _ENTITY_HEAD.fullmatch(t[j])):
            j += 1
        return j < len(t) and t[j] == "@entity"
    return False


def population(tokens: Sequence[str]) -> bool:
    """Whether the question is about entities: it counts them, or qualifies a population."""
    t = [str(w) for w in tokens]
    return counts_entities(t) or _qualified(t)


_FRAMING = frozenset({"for", "on", "in", "during", "within"})


def _universal_at(t: list[str], k: int) -> bool:
    w = t[k]
    if w == "daily":
        return True
    if w not in _EVERY:
        return False
    j, hops = k + 1, 0
    while j < len(t) and t[j] in _EVERY_SKIP and hops < 3:
        j, hops = j + 1, hops + 1
    if j >= len(t) or t[j] not in _DAY_UNITS:
        return False
    if j + 1 < len(t) and t[j + 1] in _DELAY_AFTER:
        return False  # "each day after X" is a delay
    # A sentence-initial framing ("For each day, how many ..."): a per-day report, not a
    # condition of the counted entities.
    lead = k
    while lead > 0 and t[lead - 1] in _FRAMING:
        lead -= 1
    opens = lead == 0 or t[lead - 1] in _SENTENCE_END
    return not (opens and j + 1 < len(t) and t[j + 1] == ",")


def universal_days(tokens: Sequence[str]) -> bool:
    """Whether a question about entities quantifies over every calendar day.

    "Stations that recorded a Drift check at least twice every day", "... more than once, every
    day", "... at least two Drift checks each day", "per day", "daily" require the condition on
    each day of a day domain: an entity observed on two days with two checks on only one of them
    does not qualify. A day quantifier written anywhere in the sentence of such a condition, on
    either side of a comma, constrains it ("every day" after a comma still owns the count). The
    existential reading ("on the same day", "on any one day") is another question, and no
    program form here proves a whole day domain, so such a question is refused on every wire.
    A question about events, not entities ("How many Drift checks were recorded each day?"),
    groups by day and is not universal, and "each day after X" is a delay.
    """
    t = [str(w) for w in tokens]
    if not population(t):
        return False
    for k in range(len(t)):
        if not _universal_at(t, k):
            continue
        lo = k
        while lo > 0 and t[lo - 1] not in _SENTENCE_END:
            lo -= 1
        hi = k
        while hi < len(t) and t[hi] not in _SENTENCE_END:
            hi += 1
        if any(_conditioned(t[i]) for i in range(lo, hi)):
            return True
    return False


_DAY_PREPOSITIONS = frozenset({"on", "in", "during", "within"})
_ONE_DAY = frozenset({"same", "single", "one", "1", "a", "an", "any", "given"})
_ONE_DAY_SKIP = _ONE_DAY | {"the", "calendar", "at", "least"}


def _one_day_at(t: list[str], k: int) -> bool:
    """A day phrase that groups by one calendar day: "on the same day", "in a single day", "on at
    least one day", "in one day". A day before a temporal relation is a date, not a group."""
    if t[k] not in ("day", "date") or (k + 1 < len(t) and t[k + 1] in _DELAY_AFTER):
        return False
    j, seen = k - 1, False
    while j >= 0 and k - j <= 4 and t[j] in _ONE_DAY_SKIP:
        seen = seen or t[j] in _ONE_DAY
        j -= 1
    return seen and j >= 0 and t[j] in _DAY_PREPOSITIONS


_MODIFIERS = frozenset({"with", "that", "which", "who", "whose", "having"})


def _clause_opener(t: list[str], j: int) -> bool:
    """An opener that starts a clause of the population. A relative word or "with" right after
    an event noun or a value modifies that event ("a Leak check with an adjustment of ..."); a
    finite verb or participle always opens a clause."""
    if not _opener(t[j]):
        return False
    after_event = j > 0 and (t[j - 1] == "@event" or _VALUE.fullmatch(t[j - 1]) is not None)
    return not (after_event and t[j] in _MODIFIERS)


def mixed_day_grain(tokens: Sequence[str]) -> bool:
    """Whether a one-day phrase belongs to one clause of a population whose other clause has its
    own conditions at another grain.

    "Stations that had exactly two Drifts recorded three or more Leaks in a single day": the
    Drift count is over the station's whole history, the Leak count over one of its days. A
    plan testing both on one station-day, or both over all days, answers another question; no
    program form here states one condition per grain in one qualification, so the question is
    refused on every wire. The clauses are cut at the population's openers (relative words,
    "with", finite verbs, participles) up to the question's head or the end of its sentence. A
    day phrase that closes a single coordinated clause ("recorded at least 3 Passed checks and a
    Leak check on the same day") is a shared day, and a question with no day phrase keeps one
    all-time grain.
    """
    t = [str(w) for w in tokens]
    if not population(t):
        return False
    for e in range(len(t)):
        if t[e] != "@entity":
            continue
        end = e + 1
        while end < len(t) and t[end] not in _SENTENCE_END and not _head_at(t, end):
            end += 1
        days = [k for k in range(e + 1, end) if _one_day_at(t, k)]
        if not days:
            continue
        cuts = [j for j in range(e + 1, end) if _clause_opener(t, j)]
        if not cuts:
            continue
        clauses = list(zip(cuts, [*cuts[1:], end], strict=True))
        for k in days:
            own = next((a, b) for a, b in clauses if a <= k < b) if k >= cuts[0] else None
            for a, b in clauses:
                if (a, b) == own:
                    continue
                if any(_conditioned(t[i]) for i in range(a, b)):
                    return True
    return False


# A negative operator over the rest of its clause: a verb negation, "without", or "no" / "zero"
# before a counted phrase. Its scope runs to a contrast ("but") or the end of the sentence.
_SCOPE_NEGATIONS = frozenset({"never", "not", "without", "no", "zero"})
_CONTRAST = frozenset({"but", "however", "yet"})


def _negation_scopes(t: list[str]) -> list[tuple[int, int]]:
    """(negation, end) of every negative operator that scopes over what follows it. A negation
    of one value ("not at Marsh") and a written bound ("no more than 3") are not operators."""
    owned = _value_negations(t)
    out: list[tuple[int, int]] = []
    for k, w in enumerate(t):
        if w not in _SCOPE_NEGATIONS or (w == "not" and k in owned):
            continue
        if w == "no" and t[k + 1 : k + 2] in (["more"], ["fewer"], ["less"]):
            continue
        end = k + 1
        while end < len(t) and t[end] not in _SENTENCE_END and t[end] not in _CONTRAST:
            end += 1
        out.append((k, end))
    return out


def negated_daily(tokens: Sequence[str]) -> bool:
    """Whether a negative operator scopes over a one-day phrase in a question about entities.

    "Stations that never recorded fewer than two Drifts in a single day" negates an existential
    over the station's days: no day may have fewer than two. That is a universal over a day
    domain, which no program form here proves; an existential day plan with the complemented
    bound ("a day with at least two") counts a station with two on Monday and one on Tuesday. The
    negative is kept with its whole scope, so such a question is refused on every wire. A
    negation that ends at a contrast ("never recorded a Leak check, but recorded two Drifts on
    one day") does not reach the day.

    An absence coordinated with a positive event on that event's own day is not this: "recorded
    a Passed check at Ridge and no Drift check on the same day" names the day of the Passed
    check, an existential day with an absence inside it, which a day group with any() and
    none() states. It needs a counted absence ("no", "zero") joined by "and" to an earlier event
    that no negative operator reaches, and every day phrase in its scope must be "the same day".
    """
    t = [str(w) for w in tokens]
    if not population(t):
        return False
    scopes = _negation_scopes(t)
    for a, b in scopes:
        days = [k for k in range(a + 1, b) if _one_day_at(t, k)]
        if days and not _anchored_absence(t, a, days, scopes):
            return True
    return False


_COUNTED_ABSENCE = frozenset({"no", "zero"})


def _anchored_absence(t: list[str], a: int, days: list[int], scopes: list[tuple[int, int]]) -> bool:
    """Whether the negation at a is an absence on the day of an earlier positive event."""
    if t[a] not in _COUNTED_ABSENCE or t[a - 1 : a] != ["and"]:
        return False
    if any("same" not in t[max(k - 4, 0) : k] for k in days):
        return False
    start = a
    while start > 0 and t[start - 1] not in _SENTENCE_END:
        start -= 1
    anchors = [k for k in range(start, a) if t[k] == "@event"]
    return bool(anchors) and not any(x < a and any(x < k < y for k in anchors) for x, y in scopes)


def negated_conjunction(tokens: Sequence[str]) -> bool:
    """Whether a negative operator scopes over a written conjunction ("never recorded both a
    Drift check and a Leak check"). The negation of the whole conjunction is an alternative of
    absences (not D, or not W), which no qualification here states, and which is neither a
    conjunction of absences nor any single test: refused on every wire. Independent exclusions
    ("no Drift check and no Leak check") write their own negations and are not this."""
    t = [str(w) for w in tokens]
    return any("both" in t[a + 1 : b] for a, b in _negation_scopes(t))


# Peaks of a signed total: which groups the maximum ranges over must be written.
_TOTAL_WORDS = frozenset({"total", "net", "summed", "combined", "signed", "overall"})
_MEASURE_END = (
    frozenset(
        "on in during within by per for among across over throughout recorded logged each every".split()
    )
    | PUNCT
)
_GROUP_OPENERS = frozenset({"with", "where", "when", "having"})
_QUALIFIER_WORDS = frozenset({"@event", "at", "in", "from", "of", "the", "recorded", "logged", "had"})


def _signed_peak_start(t: list[str]) -> int | None:
    """The position after the amount noun of a peak of a total ("the highest total @cents")."""
    for k, w in enumerate(t):
        if w in _PEAK and not (k > 0 and t[k - 1] == "at"):
            for j in range(k + 1, min(len(t), k + 4)):
                if t[j] == "@cents":
                    return j + 1
                if t[j] not in _TOTAL_WORDS:
                    return None
            return None
    return None


def _group_qualifier(t: list[str]) -> tuple[int, int] | None:
    """The written condition on the groups: "on a day with at least one check at Ridge"."""
    for k in range(len(t) - 1):
        if (t[k] in _DAY_UNITS or t[k] == "@area") and t[k + 1] in _GROUP_OPENERS:
            end = k + 2
            while end < len(t) and t[end] not in PUNCT:
                end += 1
            return k + 2, end
    return None


def _measured_values(t: list[str], start: int) -> bool:
    """Whether the summed rows carry a written condition: a value or a number in the measure
    phrase right after the amount noun ("total adjustment of Drift checks", "at Ridge")."""
    end = start
    while end < len(t) and t[end] not in _MEASURE_END:
        end += 1
    return any(_VALUE.fullmatch(t[i]) or _NUMBER.fullmatch(t[i]) for i in range(start, end))


def signed_peak_scope(tokens: Sequence[str]) -> bool:
    """Whether a peak of a signed total over groups has a row condition and no written group
    condition. "The highest total adjustment of Drift checks on any one day" may range over the
    days with a Drift check (rows filtered first) or over every day, a day without one counting
    zero: with negative totals the two maxima differ, and the wording does not choose. Refused on
    every wire. An unfiltered total ("the highest total adjustment on a single day") and an
    explicitly qualified group ("on a day with at least one check at Ridge") are written."""
    t = [str(w) for w in tokens]
    if _qualified(t):
        return False
    start = _signed_peak_start(t)
    if start is None or _group_qualifier(t) is not None:
        return False
    return _measured_values(t, start)


def _written_eligibility(t: list[str], span: tuple[int, int], release: Release):
    """(atoms, low, high) of the written group condition, or None when it is not this closed
    form: an optional count ("a", "any", "at least N", "more than N", "N or more") of events with
    released values ("check at Ridge")."""
    a, b = span
    words = t[a:b]
    lo, hi, i = 1, None, 0
    if words[:2] == ["at", "least"] and len(words) > 2 and _NUMBER.fullmatch(words[2]):
        lo, i = int(words[2]), 3
    elif words[:2] == ["more", "than"] and len(words) > 2 and _NUMBER.fullmatch(words[2]):
        lo, i = int(words[2]) + 1, 3
    elif words and _NUMBER.fullmatch(words[0]) and words[1:3] == ["or", "more"]:
        lo, i = int(words[0]), 3
    elif words[:1] in (["a"], ["an"], ["any"], ["some"]):
        i = 1
    leaves: list[object] = []
    for w in words[i:]:
        if _VALUE.fullmatch(w):
            try:
                leaves.append(atom(w, release))
            except ValueError:
                return None
        elif w not in _QUALIFIER_WORDS:
            return None
    if "@event" not in words[i:]:
        return None
    return frozenset(json.dumps(x, sort_keys=True) for x in leaves), lo, hi


def signed_peak_broken(tokens: Sequence[str], plan: object, release: Release) -> bool:
    """Whether a peak of a signed total ranges over other groups than the wording's.

    The groups a plan's maximum ranges over: those with a row passing its row filters before
    grouping, then those its filters between the grouping and the peak keep (each a bound on a
    count). The wording's groups: every group (no condition), or the written group condition
    ("days with at least one check at Ridge"). Both are compared as conjunctions of count
    intervals over row atoms, independently of the conditional sum: "every day has at least one
    check" is no condition, and "count(all) >= 1" is not "a check at Ridge"."""
    if not isinstance(plan, dict) or plan.get("grain") == "parent":
        return False
    t = [str(w) for w in tokens]
    if _qualified(t) or _signed_peak_start(t) is None:
        return False
    steps = [s for s in plan.get("steps", []) or [] if isinstance(s, list) and s]
    groups = [i for i, s in enumerate(steps) if s[0] == "group"]
    if len(groups) != 2 or not isinstance(steps[groups[0]][-1], dict):
        return False
    first, second = groups
    outs = steps[first][-1]
    peak = steps[second][-1]
    if not (isinstance(peak, dict) and len(peak) == 1):
        return False
    (spec,) = peak.values()
    if not (isinstance(spec, list) and len(spec) == 2 and spec[0] in ("max", "min")):
        return False
    if span_chart._summed(outs.get(spec[1]), "cents") is None:
        return False  # not a signed total
    prefix: frozenset[str] = frozenset()
    for s in steps[:first]:
        atoms = span_chart._atoms(s[1]) if s[0] == "filter" and len(s) == 2 else None
        if atoms is None:
            return True
        prefix |= atoms
    found: list[tuple[frozenset[str], int, int | None]] = [(prefix, 1, None)] if prefix else []
    for s in steps[first + 1 : second]:
        if s[0] != "filter" or len(s) != 2:
            return True
        bounds = span_chart._bounds(s[1], outs)
        if bounds is None:
            return True
        for name, (lo, hi) in bounds.items():
            atoms = span_chart._counted(outs[name], prefix)
            if atoms is None:
                return True
            found.append((atoms, lo, hi))
    span = _group_qualifier(t)
    written: list[tuple[frozenset[str], int, int | None]] = []
    if span is not None:
        condition = _written_eligibility(t, span, release)
        if condition is None:
            return True  # a group condition this reader does not place: nothing is proven
        written.append(condition)

    def trivial(items: list[tuple[frozenset[str], int, int | None]]) -> dict:
        merged = span_chart._merge(items)
        return {k: v for k, v in merged.items() if not (k == frozenset() and v == (1, None))}

    return trivial(found) != trivial(written)


def _conditioned(w: str) -> bool:
    """An event noun, a released value or a number: the material of a condition."""
    return w == "@event" or _VALUE.fullmatch(w) is not None or _NUMBER.fullmatch(w) is not None


def _qualified(t: Sequence[str]) -> bool:
    """An entity followed in its own clause by a clause opener: a qualified population."""
    return any(_population_at(t, k) for k in range(len(t)))


def peak_rows_broken(tokens: Sequence[str], plan: object, release: Release) -> bool:
    """Whether a peak over groups (a largest or smallest count per day or place) counts rows the
    wording does not describe.

    "The highest number of Tinted treatments recorded on the same day" is the largest count of
    Tinted treatments in one day: every written value restricts the rows each group counts
    (as a conditional count, or as a row filter before grouping). A condition between the
    grouping and the peak would select which groups count, which only a wording that qualifies
    the groups ("days with at least one ...") states. So the largest count of all rows on the
    days that have one Tinted treatment is refused. Values are decoded from the linked tokens
    with the release's own vocabulary, independently of any reading.
    """
    if not isinstance(plan, dict) or plan.get("grain") == "parent":
        return False
    steps = [s for s in plan.get("steps", []) or [] if isinstance(s, list) and s]
    groups = [i for i, s in enumerate(steps) if s[0] == "group"]
    if len(groups) != 2:
        return False
    first, second = groups
    keyed, peak = steps[first], steps[second]
    if not (isinstance(keyed[1], list) and keyed[1]):
        return False
    if not (peak[1] == [] and isinstance(peak[-1], dict) and len(peak[-1]) == 1):
        return False
    t = [str(w) for w in tokens]
    # The exact grouping keys: each unit the wording groups by one ("on the same day", "on any
    # one day", "per station", "by a single network"), in any combination. An entity named as
    # the whole population ("among stations that ...") is no grouping key.
    wanted = _grouping_keys(t)
    if wanted and set(keyed[1]) != wanted:
        return True
    if _qualified(t):
        # A qualified population: the conditions select entities, and the question's own exact
        # reading proves the peaked rows; only the keys are bound here.
        return False
    (spec,) = peak[-1].values()
    if not (isinstance(spec, list) and len(spec) == 2 and spec[0] in ("max", "min")):
        return False
    outputs = keyed[-1] if isinstance(keyed[-1], dict) else {}
    peaked = outputs.get(spec[1])
    if peaked is None:
        return False
    units = ("day", "days", "area", "areas", "@area")
    openers = ("with", "when", "where", "on", "having")
    qualified_groups = any(t[k] in units and t[k + 1] in openers for k in range(len(t) - 1))
    between = [s for s in steps[first + 1 : second] if s[0] == "filter"]
    if between and not qualified_groups:
        return True  # the groups are selected by a condition the wording does not write
    rows = [s[1] for s in steps[:first] if s[0] == "filter" and len(s) == 2]
    # The signed predicate of the peaked rows: the row filters before grouping and the peaked
    # aggregate's own condition, read as conjuncts (a value under a negation is not described).
    own = _own_predicate(peaked)
    scope = [*rows, *([own] if own is not None else [])]
    negated = _negated_positions(t)
    for k, w in enumerate(t):
        if not _VALUE.fullmatch(w):
            continue
        try:
            test = atom(w, release)
        except ValueError:
            return True  # an undecodable value is never assumed to be described
        alternative = (k > 0 and t[k - 1] == "or") or (k + 1 < len(t) and t[k + 1] == "or")
        if not _signed(scope, test, k in negated, alternative):
            return True
    return False


def summed_per_event(tokens: Sequence[str], plan: object) -> bool:
    """Whether a total of several events is compared with a number written for one event."""
    if not isinstance(plan, dict):
        return False
    written = per_event_numbers(tokens)
    if not written:
        return False
    names = _outputs(plan, frozenset({"sum"}))
    # A strict bound may be written closed by one: compare the integer and its neighbours.
    near = {m + d for m in written for d in (-1, 0, 1)}
    return any(abs(n) in near for _, n in _comparisons(plan, names))
