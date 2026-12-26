"""Ground every mention of one question in a checked release for a composed proposal.

Values come only from the release vocabulary and the integers written in the
question. Comparators, negation, ordering and a per-day scope are read from the
wording, never chosen by a model. A word outside the closed vocabulary, a
number without a comparator, an unattached cue or a place outside the release
fails closed. Nothing here selects an operation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_path
from trial.compose_scope import foreign_place
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

MAX_MENTIONS = 8

type Phrases = dict[tuple[str, ...], str]

# Nouns that name a released measure or object. They need no role of their own.
NOUNS = frozenset({"@event", "@entity", "@area", "@units", "@cents", "@region"})
DAY_WORDS = frozenset({"day", "days", "date", "dates"})
MONTH_WORDS = frozenset({"month", "months"})
# Released terms this composer cannot use. They stay with the earlier readers.
_UNSUPPORTED = frozenset({"@note", "@budget", "@opened"})

_BEFORE: Phrases = {
    ("no", "more", "than"): "le",
    ("no", "fewer", "than"): "ge",
    ("no", "less", "than"): "ge",
    ("at", "least"): "ge",
    ("at", "most"): "le",
    ("more", "than"): "gt",
    ("greater", "than"): "gt",
    ("higher", "than"): "gt",
    ("larger", "than"): "gt",
    ("fewer", "than"): "lt",
    ("less", "than"): "lt",
    ("lower", "than"): "lt",
    ("smaller", "than"): "lt",
    ("equal", "to"): "eq",
    ("minimum", "of"): "ge",
    ("maximum", "of"): "le",
    ("over",): "gt",
    ("above",): "gt",
    ("exceeding",): "gt",
    ("exceeded",): "gt",
    ("exceeds",): "gt",
    ("exceed",): "gt",
    ("below",): "lt",
    ("under",): "lt",
    ("exactly",): "eq",
    ("equals",): "eq",
}
_AFTER: Phrases = {("or", "more"): "ge", ("or", "fewer"): "le", ("or", "less"): "le"}
_SIGNS = {"negative": "lt", "positive": "gt"}
_NEGATIONS: Phrases = {
    ("other", "than"): "other than",
    ("not",): "not",
    ("without",): "without",
    ("excluding",): "excluding",
    ("except",): "except",
    ("never",): "never",
    ("outside",): "outside",
    ("non",): "non",
}
_PICKS = {"first": "first", "earliest": "first", "last": "last", "latest": "last"}
# An explicit request to keep ties. Ranking always keeps them, so the clause
# only restates the released semantics. A tie breaker is never consumed.
_TIES = sorted(
    {
        (verb, *quantity, *tied)
        for verb in ("including", "counting", "keeping", "with", "include", "keep")
        for quantity in ((), ("all",), ("every",), ("any",))
        for tied in (("ties",), ("tie",), ("tied", "@event"), ("tied", "day"), ("tied", "days"))
    }
    | {("all", "ties", "included"), ("ties", "included"), ("every", "tie", "included")},
    key=len,
    reverse=True,
)
# "Keep negative values": a released sum is already signed. The phrase restates
# that and never filters. "Keep only negative values" is not consumed.
_SIGNED = sorted(
    {
        (verb, *quantity, *sign, *noun)
        for verb in ("keep", "include", "keeping", "including")
        for quantity in ((), ("all",), ("the",))
        for sign in (
            ("negative",),
            ("negatives",),
            ("negative", "and", "positive"),
            ("positive", "and", "negative"),
        )
        for noun in ((), ("values",), ("amounts",), ("@cents",), ("@units",))
        if sign != ("negatives",) or not noun
    },
    key=len,
    reverse=True,
)
_PERIODS = frozenset({"month", "months", "week", "weeks", "year", "years", "quarter", "quarters"})
# "on one calendar day", "on a single day", "on the same day": one group per calendar day.
# "within" is excluded: "within one day" is a distance, not a calendar group.
_DAILY_PREPOSITIONS = frozenset({"on", "in", "during"})
_DAILY_QUANTIFIERS = (
    ("the", "same"),
    ("a", "single"),
    ("any", "single"),
    ("1", "single"),
    ("a", "1"),
    ("any", "1"),
    ("1",),
    ("a",),
    ("any",),
)
_WEEKDAYS = {
    "weekday": ("le", 5, "weekday (Monday to Friday)"),
    "weekdays": ("le", 5, "weekday (Monday to Friday)"),
    "weekend": ("gt", 5, "weekend (Saturday or Sunday)"),
    "weekends": ("gt", 5, "weekend (Saturday or Sunday)"),
    **{
        name + suffix: ("eq", n, name.capitalize())
        for n, name in enumerate(
            ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"), 1
        )
        for suffix in ("", "s")
    },
}
# What a number counts or totals when the measure is written right after it.
_HINTS = {
    "@cents": "cents",
    "@units": "units",
    "@event": "events",
    "@entity": "entities",
    "@area": "areas",
    **dict.fromkeys(DAY_WORDS, "days"),
}
_ADJECTIVES = frozenset(
    {"different", "distinct", "unique", "separate", "individual", "calendar", "total", "signed", "net"}
)
_LEADING = frozenset(
    {"of", "is", "was", "were", "are", "with", "had", "have", "has", "their", "its", "the", "a", "an"}
    | {"total", "signed", "net", "combined", "whose", "that", "in"}
)
# Between a negation cue and the value it negates.
_BRIDGE = frozenset({"a", "an", "the", "any", "at", "in", "from", "on", "by", "with", "of", "@event"})
_COORDINATION = frozenset({"or", "and", ",", "nor"})
# Function words, neutral verbs and modifiers of a released total. Any other
# word is an unsupported fact or operation.
_ALLOWED = frozenset(
    """
    how many much what is are was were be been being the a an of in at on for from by to with
    across during within among all any only just total sum net combined overall signed number
    count counted counting distinct different unique separate individual had has have having did
    do does that which who whose where there their its it they them those these this and or
    either each every calendar recorded logged registered reported made performed carried out
    done saw received contained hosted involved occurred happened took place listed entered
    filed give me us tell show find compute calculate report value amount altogether together
    entire whole ever records record entries entry rows row grand summed totalled totaled
    totalling totaling add added up . , ? ;
    """.split()
)
_NUMBER = re.compile(r"[+-]?[0-9]+")
_VALUE = re.compile(r"@([sar])(0|[1-9][0-9]{0,4})")


@dataclass(frozen=True)
class Mention:
    key: str
    kind: str  # state, area, region, flag, weekday or number
    value: str | int
    index: int
    op: str = ""
    negated: str = ""
    hint: str = ""
    label: str = ""
    noun: int = -1  # for a number, the position of the noun it counts, or -1


@dataclass(frozen=True)
class Grounding:
    question: str
    text: str
    tokens: tuple[str, ...]
    mentions: tuple[Mention, ...]
    nouns: frozenset[str]
    pick: str
    pick_span: tuple[int, int]
    each: bool
    daily: bool = False
    pick_day: bool = False  # the ranked noun is the day itself: "the first day of each batch"
    ties: bool = False
    signed: bool = False  # an explicit request to keep the sign of a released sum


def _human(name: str) -> str:
    return name.replace("_", " ")


def _phrase(tokens: list[str], at: int, table: Phrases) -> tuple[tuple[str, ...], int] | None:
    """Longest cue ending just before position at."""
    for size in (3, 2, 1):
        words = tuple(tokens[at - size : at])
        if at - size >= 0 and words in table:
            return words, at - size
    return None


def _hint(tokens: list[str], start: int, end: int) -> tuple[str, int]:
    j = end
    while j < len(tokens) and (tokens[j] in _ADJECTIVES or _VALUE.fullmatch(tokens[j])):
        j += 1
    if j < len(tokens) and tokens[j] in _HINTS:
        return _HINTS[tokens[j]], j
    j = start - 1
    while j >= 0 and tokens[j] in _LEADING:
        j -= 1
    # Only a released amount may precede its comparator.
    if j >= 0 and tokens[j] in ("@cents", "@units"):
        return _HINTS[tokens[j]], -1
    return "", -1


def _value(token: str, r: Release) -> tuple[str, str | int, str]:
    """Decode one release token to its kind, typed value and display label."""
    e = r.detail if isinstance(r, RelatedRelease) else r
    if token == "@flag":
        return "flag", "flag", e.flag
    if token in _WEEKDAYS:
        _, n, label = _WEEKDAYS[token]
        return "weekday", n, label
    match = _VALUE.fullmatch(token)
    if match is None:
        raise ValueError("Unknown release token")
    literal = atom(token, r)[2]
    if not isinstance(literal, list) or len(literal) != 2:
        raise ValueError("Unexpected release literal")
    value = literal[1]
    if not isinstance(value, str):
        raise ValueError("Unexpected release literal")
    n = int(match[2])
    if match[1] == "s":
        return "state", value, f"{_human(e.fields[3])} {e.states[n][0]}"
    if match[1] == "a":
        return "area", value, f"{_human(e.fields[7])} {value}"
    if not isinstance(r, RelatedRelease):
        raise ValueError("No released regions")
    return "region", value, f"{_human(r.parent_fields[3])} {value}"


def _continues(tokens: list[str], i: int, kinds: dict[int, str]) -> bool:
    """A negation carries over a coordinated value of the same kind only."""
    j, joined = i + 1, False
    while j < len(tokens) and tokens[j] in _COORDINATION | {"at", "in", "from", "on", "the"}:
        joined |= tokens[j] in _COORDINATION
        j += 1
    return joined and kinds.get(j) == kinds[i]


def _daily(tokens: list[str], used: list[bool]) -> bool:
    """Mark one per-day scope phrase. Its quantifier is not a threshold."""
    found = False
    for i, token in enumerate(tokens):
        if token not in _DAILY_PREPOSITIONS or used[i]:
            continue
        for words in _DAILY_QUANTIFIERS:
            k = i + 1 + len(words)
            if tuple(tokens[i + 1 : k]) != words:
                continue
            if tokens[k : k + 1] == ["calendar"]:
                k += 1
            if k < len(tokens) and tokens[k] in ("day", "date"):
                require(not found)
                for j in range(i, k + 1):
                    used[j] = True
                found = True
            break
    return found


def _glosses(tokens: list[str], used: list[bool], r: Release) -> None:
    """Accept "minutes of labour" for a released "labour minutes" field.

    The words after "of" must be exactly the leading words of the same released
    field whose last word was linked. Any other word stays ungrounded.
    """
    e = r.detail if isinstance(r, RelatedRelease) else r
    for token, field in (("@units", e.fields[4]), ("@cents", e.fields[5].removesuffix("_cents"))):
        words = _human(field).casefold().split()
        if len(words) < 2:
            continue
        lead = words[:-1]
        for i in range(len(tokens) - len(lead) - 1):
            k = i + 2 + len(lead)
            if tokens[i] == token and tokens[i + 1] == "of" and tokens[i + 2 : k] == lead:
                if not any(used[i + 1 : k]):
                    for j in range(i + 1, k):
                        used[j] = True


def _marked(tokens: list[str], used: list[bool], phrases: list[tuple[str, ...]]) -> bool:
    found, i = False, 0
    while i < len(tokens):
        for words in phrases:
            k = i + len(words)
            if tuple(tokens[i:k]) == words and not any(used[i:k]):
                for j in range(i, k):
                    used[j] = True
                found, i = True, k - 1
                break
        i += 1
    return found


def ground(question: str, release: Release) -> Grounding:
    r = _checked(release)
    require(foreign_place(question, r) is None)
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    # A plural possessive ("treatments' cost") names the same noun. Admission sees the original.
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    q = _normalized(q)
    text = link(q, r)
    tokens = text.split()
    require(0 < len(tokens) <= 96)
    require(not set(tokens) & _UNSUPPORTED)
    used = [False] * len(tokens)
    found: dict[int, dict] = {}
    daily = _daily(tokens, used)
    ties = _marked(tokens, used, _TIES)
    # Before signs are read, so "keep negative values" never becomes a filter.
    signed = _marked(tokens, used, _SIGNED)
    _glosses(tokens, used, r)

    # Integers and signs, each with exactly one comparator from the wording.
    for i, token in enumerate(tokens):
        if used[i]:
            continue
        if token in _SIGNS:
            hint, noun = _hint(tokens, i, i + 1)
            found[i] = dict(kind="number", value=0, op=_SIGNS[token], hint=hint, noun=noun, label=token)
            used[i] = True
            continue
        if not _NUMBER.fullmatch(token):
            continue
        n = int(token)
        require(abs(n) <= 2**31 - 1)
        before = _phrase(tokens, i, _BEFORE)
        after = tuple(tokens[i + 1 : i + 3])
        require((before is None) != (after not in _AFTER))
        if before is not None:
            words, start = before
            op, end = _BEFORE[words], i + 1
        else:
            start, op, end = i, _AFTER[after], i + 3
        require(not any(used[start:end]))
        for k in range(start, end):
            used[k] = True
        hint, noun = _hint(tokens, start, end)
        label = " ".join(tokens[start:end])
        found[i] = dict(kind="number", value=n, op=op, hint=hint, noun=noun, label=label)

    # Released values.
    for i, token in enumerate(tokens):
        if token == "@flag" or token in _WEEKDAYS or _VALUE.fullmatch(token):
            kind, value, label = _value(token, r)
            op = _WEEKDAYS[token][0] if kind == "weekday" else ""
            found[i] = dict(kind=kind, value=value, op=op, hint="", noun=-1, label=label)
            used[i] = True

    # At most one negation cue. It binds the next value and its coordinated peers.
    cues: dict[int, tuple[str, int]] = {}
    for i in range(len(tokens) + 1):
        hit = _phrase(tokens, i, _NEGATIONS)
        if hit is not None and not any(used[hit[1] : i]):
            words, start = hit
            cues[start] = (_NEGATIONS[words], i)
            for k in range(start, i):
                used[k] = True
    require(len(cues) <= 1)
    kinds = {i: f["kind"] for i, f in found.items()}
    pending, i = "", 0
    while i < len(tokens):
        if i in cues:
            pending, i = cues[i]
            continue
        if i in found:
            if pending:
                require(found[i]["kind"] != "number")
                found[i]["negated"] = pending
                if not _continues(tokens, i, kinds):
                    pending = ""
            i += 1
            continue
        require(not pending or tokens[i] in _BRIDGE | _COORDINATION)
        i += 1
    require(not pending)

    # One ordering direction, never a relative calendar period.
    pick, span, pick_day = "", (-1, -1), False
    for i, token in enumerate(tokens):
        if token in _PICKS:
            require(not pick and (i + 1 == len(tokens) or tokens[i + 1] not in _PERIODS))
            pick = _PICKS[token]
            j = i + 2 if tokens[i + 1 : i + 2] == ["calendar"] else i + 1
            if j < len(tokens) and tokens[j] in ("day", "date"):
                span, pick_day = (i, j), True
            else:
                noun = next((k for k in range(i + 1, len(tokens)) if tokens[k] == "@event"), -1)
                span = (i, noun)
            used[i] = True
    require(not ties or bool(pick))

    nouns = {t for t in tokens if t in NOUNS}
    if DAY_WORDS & set(tokens):
        nouns.add("day")
    if MONTH_WORDS & set(tokens):
        nouns.add("month")
    if "@region" in nouns:
        require(any(f["kind"] == "region" for f in found.values()))
    known = NOUNS | DAY_WORDS | MONTH_WORDS | _ALLOWED
    for i, token in enumerate(tokens):
        require(used[i] or token in known)

    require(len(found) <= MAX_MENTIONS)
    mentions = []
    for n, i in enumerate(sorted(found), 1):
        f = found[i]
        label = f["label"] + (f" ({f['hint']})" if f["hint"] else "")
        if f.get("negated"):
            label = f["negated"] + " " + label
        mentions.append(
            Mention(
                key=f"m{n}",
                kind=f["kind"],
                value=f["value"],
                index=i,
                op=f["op"],
                negated=f.get("negated", ""),
                hint=f["hint"],
                label=label,
                noun=f["noun"],
            )
        )
    return Grounding(
        question=q,
        text=text,
        tokens=tuple(tokens),
        mentions=tuple(mentions),
        nouns=frozenset(nouns),
        pick=pick,
        pick_span=span,
        each=bool({"each", "every"} & set(tokens)),
        daily=daily,
        pick_day=pick_day,
        ties=ties,
        signed=signed,
    )
