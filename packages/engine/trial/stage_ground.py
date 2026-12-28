"""Ground the operands, numbers and side clauses of one question in a checked release.

Values come only from the release vocabulary and integers written in the
question, each integer with exactly one comparator from the wording. Side
clauses that only restate released semantics (a context clause, zero on empty
input, parents with no visible children, kept ties, kept signs) are recognized
as whole clauses and removed from the core tokens, so they never become
filters. Nothing here selects an operation, and any doubt raises.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_path
from trial.compose_mentions import _AFTER, _BEFORE, _SIGNED, _TIES, _WEEKDAYS, _marked, _phrase
from trial.compose_scope import foreign_place
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

MAX_TOKENS = 96
MAX_OPERANDS = 8

PUNCT = frozenset({",", ";", ".", "?"})
DAY_WORDS = frozenset({"day", "days", "date", "dates"})
# Released terms this path cannot use. They stay with the earlier readers.
UNSUPPORTED = frozenset({"@note", "@opened"})
_NUMBER = re.compile(r"[+-]?[0-9]+")
_VALUE = re.compile(r"@([sar])(0|[1-9][0-9]{0,4})")
_SIGNS = {"negative": "lt", "positive": "gt"}

# A context clause may be dropped only when every word of it is a closed purpose
# word: "for our review", "as part of this audit". Any other owner-led clause
# ("for our priority customers", "during this week") may restrict scope or
# period and is refused before any path (see context_hazard).
_FRAME_START = frozenset({"for", "as", "in", "ahead", "regarding", "about"})
_FRAME_OWNER = frozenset({"our", "my", "your", "this", "these"})
INERT = frozenset(
    """
    for as in ahead regarding about part of the a an our my your this these review reviews report
    reports reporting audit audits analysis records dashboard meeting planning summary briefing update
    overview presentation discussion purposes purpose internal file
    """.split()
)
_CONTEXT_LEAD = frozenset(
    """
    for in during within as ahead regarding about across among throughout over at from since until
    before after on under
    """.split()
)
_PERIODS = frozenset(
    """
    week weeks month months quarter quarters year years today yesterday season seasons fiscal ytd
    """.split()
)
_RELATIVE = frozenset({"this", "last", "past", "previous", "current", "next", "recent", "our", "my", "your"})
# Keeping ties restates the released ranking. "With ties" may instead ask for a tie.
KEEP_TIES = [p for p in _TIES if p[0] != "with"]
_KEEP_TIES_TEXT = re.compile(
    r"\b(?:keep|keeping|include|including|counting)\s+(?:all\s+|every\s+|any\s+)?"
    r"(?:ties|tie|tied\s+\w+)\b|\b(?:all\s+|every\s+)?ties?\s+included\b"
)
_DROP_TIES_TEXT = re.compile(
    r"\b(?:leave|leaving|left)\s+out\s+(?:any\s+|all\s+|the\s+)?ties?\b"
    r"|\b(?:exclude|excluding|ignore|ignoring|omit|omitting|disregard|disregarding|drop|dropping)\s+"
    r"(?:any\s+|all\s+|the\s+)?ties?\b"
)
_STRICT = re.compile(
    r"\b(?:greater|higher|more|fewer|less|lower|larger|smaller|bigger|strictly|above|below|over|under"
    r"|exceeds?|exceeded|exceeding)\b"
)


def context_hazard(question: str) -> str | None:
    """A qualifier no released field can express. Raw wording only; it can only refuse.

    Returns "context" for an owner-led clause that is not provably a purpose,
    "period" for a relative calendar period, "tie" for a tie used as a
    condition rather than kept, else None.
    """
    text = question.casefold()
    for clause in re.split(r"[,;.?!:()]", text):
        words = re.findall(r"[a-z0-9]+", clause)
        owned = bool(words) and words[0] in _CONTEXT_LEAD and bool(set(words[1:4]) & _FRAME_OWNER)
        if owned and not set(words) <= INERT:
            return "context"
        for a, b in zip(words, words[1:], strict=False):
            if b in _PERIODS and a in _RELATIVE:
                return "period"
    rest = _KEEP_TIES_TEXT.sub(" ", text)
    if _STRICT.search(rest):
        # "leave out ties" beside a strict comparison restates strictness, not a tie condition.
        rest = _DROP_TIES_TEXT.sub(" ", rest)
    if re.search(r"\b(?:ties|tie|tied)\b", rest):
        return "tie"
    return None


# "including those with no operations": parents without visible children stay in scope.
_INCLUDE_START = frozenset({"including", "include", "includes", "even", "counting"})
_INCLUDE_WORDS = frozenset(
    """
    including include includes even counting those them ones any @entity with without no zero 0 none
    that which who have has had they if there are is were was @event visible recorded logged released
    at all and also as the a
    """.split()
)
_EMPTY_CUES = frozenset({"none", "no", "nothing", "empty", "missing"})
_EMPTY_WORDS = frozenset(
    """
    return returning use using report give answer treat treating count counting as if when where there
    are is were was be none no nothing empty missing any 0 the result with or otherwise else qualify
    qualifies match matches exist exists @event @entity @cents @units @budget @area value values amount
    total sum it that those such and then an a
    """.split()
)
# Release words that describe a released field. A word on this list is never a value.
_NOT_LABELS = frozenset(
    """
    id code name first last earliest latest only all each every per no not without never average mean
    median rate ratio share percent percentage before after since until between within during same
    different distinct unique minus plus less more fewer most least top bottom max min maximum minimum
    """.split()
)


@dataclass(frozen=True)
class Operand:
    """One released value: a status, area, region, the verified flag or a weekday."""

    index: int
    kind: str
    test: object
    label: str


@dataclass(frozen=True)
class Number:
    """One integer and its comparator. Tokens start..end-1 are the whole cue."""

    index: int
    start: int
    end: int
    op: str
    value: int
    label: str


@dataclass(frozen=True)
class Ground:
    question: str
    text: str
    tokens: tuple[str, ...]
    operands: tuple[Operand, ...]
    numbers: tuple[Number, ...]
    labels: frozenset[str]
    include_empty: bool = False
    empty_zero: bool = False
    ties: bool = False
    signed: bool = False


def _spans(tokens: list[str]) -> list[tuple[int, int]]:
    """Clauses as half-open ranges between punctuation."""
    out, start = [], 0
    for i, token in enumerate(tokens):
        if token in PUNCT:
            out.append((start, i))
            start = i + 1
    out.append((start, len(tokens)))
    return [(a, b) for a, b in out if a < b]


def _drop(keep: list[bool], tokens: list[str], start: int, end: int) -> None:
    """Remove a whole side clause and its delimiting commas."""
    for k in range(start, end):
        keep[k] = False
    if start > 0 and tokens[start - 1] == ",":
        keep[start - 1] = False
    if end < len(tokens) and tokens[end] == ",":
        keep[end] = False


def _plain(words: list[str]) -> bool:
    return not any(w.startswith("@") or _NUMBER.fullmatch(w) for w in words)


def _side(tokens: list[str], used: list[bool]) -> tuple[list[bool], bool, bool]:
    keep = [not u for u in used]
    include_empty = empty_zero = False
    spans = _spans(tokens)
    for n, (start, end) in enumerate(spans):
        words = [tokens[k] for k in range(start, end) if keep[k]]
        if not words:
            continue
        edge = n == 0 or n == len(spans) - 1
        if (
            edge
            and len(spans) > 1
            and words[0] in _FRAME_START
            and set(words[1:4]) & _FRAME_OWNER
            and _plain(words)
            and set(words) <= INERT
        ):
            _drop(keep, tokens, start, end)
            continue
        lead = words[1:2] if words[0] == "and" else words[:1]
        if (
            set(lead) & _INCLUDE_START
            and set(words) <= _INCLUDE_WORDS
            and set(words) & {"no", "without", "zero", "0", "none"}
            and "@event" in words
        ):
            _drop(keep, tokens, start, end)
            include_empty = True
            continue
        if "0" in words and set(words) <= _EMPTY_WORDS and set(words) & _EMPTY_CUES:
            _drop(keep, tokens, start, end)
            empty_zero = True
    return keep, include_empty, empty_zero


def _tail_zero(tokens: list[str]) -> tuple[list[str], bool]:
    """ "..., or 0 if none?" at the very end restates zero on empty input."""
    text = " ".join(tokens)
    m = re.search(
        r"(?: ,)? (?:or |else |otherwise )?(?:return |use |report )?0 if (?:there (?:are|is|were|was) )?"
        r"(?:none|nothing|no @event)(?= [?.]$|$)",
        text,
    )
    if m is None:
        return tokens, False
    return (text[: m.start()] + text[m.end() :]).split(), True


def _collapse(tokens: list[str]) -> list[str]:
    """Keep one punctuation mark between clauses and none at the start."""
    out: list[str] = []
    for token in tokens:
        if token in PUNCT:
            if not out:
                continue
            if out[-1] in PUNCT:
                if out[-1] == ",":
                    out[-1] = token
                continue
        out.append(token)
    while out and out[-1] == ",":
        out.pop()
    return out


def _numbers(tokens: list[str]) -> list[Number]:
    out: list[Number] = []
    taken = [False] * len(tokens)
    for i, token in enumerate(tokens):
        if token in _SIGNS:
            require(not taken[i])
            taken[i] = True
            out.append(Number(i, i, i + 1, _SIGNS[token], 0, token))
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
        require(not any(taken[start:end]))
        for k in range(start, end):
            taken[k] = True
        out.append(Number(i, start, end, op, n, " ".join(tokens[start:end])))
    return out


def _operands(tokens: list[str], r: Release) -> list[Operand]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    out = []
    for i, token in enumerate(tokens):
        if token == "@flag":
            out.append(Operand(i, "flag", "flag", e.flag))
        elif token in _WEEKDAYS:
            op, n, label = _WEEKDAYS[token]
            out.append(Operand(i, "weekday", [op, ["weekday", "day"], n], label))
        elif token.startswith("@"):
            match = _VALUE.fullmatch(token)
            if match is None:
                continue
            test = atom(token, r)
            literal = test[2]
            require(isinstance(literal, list) and len(literal) == 2 and isinstance(literal[1], str))
            if match[1] == "s":
                kind, label = "state", e.states[int(match[2])][0]
            elif match[1] == "a":
                kind, label = "area", literal[1]
            else:
                kind, label = "region", literal[1]
            out.append(Operand(i, kind, test, label))
    require(len(out) <= MAX_OPERANDS)
    return out


def _labels(r: Release) -> frozenset[str]:
    """Words of released names that may remain after linking, such as "cost" of "dye_cost_cents".

    The verified condition is a phrase with a meaning of its own, so a part of
    it is never tolerated, and day words must be grounded explicitly.
    """
    e = r.detail if isinstance(r, RelatedRelease) else r
    names = [e.item, e.entity, *e.fields]
    if isinstance(r, RelatedRelease):
        names += list(r.parent_fields)
    words = {w for name in names for w in re.split(r"[_\s-]+", name.casefold()) if w.isalpha()}
    flag = set(re.split(r"[_\s-]+", e.flag.casefold())) | set(e.fields[8].split("_"))
    return frozenset(words - _NOT_LABELS - DAY_WORDS - flag)


def ground(question: str, release: Release) -> Ground:
    r = _checked(release)
    require(foreign_place(question, r) is None and context_hazard(question) is None)
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    # A plural possessive ("treatments' cost") names the same noun. Admission sees the original.
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    q = _normalized(q)
    text = link(q, r)
    raw = text.split()
    require(0 < len(raw) <= MAX_TOKENS)
    require(not set(raw) & UNSUPPORTED)
    used = [False] * len(raw)
    ties = _marked(raw, used, KEEP_TIES)
    # Before signs are read, so "keep negative values" never becomes a filter.
    signed = _marked(raw, used, _SIGNED)
    keep, include_empty, empty_zero = _side(raw, used)
    core, tail = _tail_zero(_collapse([t for t, k in zip(raw, keep, strict=True) if k]))
    tokens = _collapse(core)
    require(bool(tokens) and any(t not in PUNCT for t in tokens))
    return Ground(
        question=q,
        text=text,
        tokens=tuple(tokens),
        operands=tuple(_operands(tokens, r)),
        numbers=tuple(_numbers(tokens)),
        labels=_labels(r),
        include_empty=include_empty,
        empty_zero=empty_zero or tail,
        ties=ties,
        signed=signed,
    )
