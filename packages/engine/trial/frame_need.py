"""Separate a genuinely missing business dependency from an unsupported operation.

An existing released term cannot become a refusal by changing case or
pluralization. An additional free choice must be a contiguous unreleased
span in the question. A channel role requires an explicit action and medium.
"""

from __future__ import annotations

import re
from datetime import date

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import field_path, intent_gap, relation_path, subject_output
from trial.portable_admission import eligible
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import _noun

_ROUTING = {
    "submitted": "submission",
    "routed": "routing",
    "booked": "booking",
    "received": "receipt",
    "ordered": "order",
    "filed": "filing",
    "sent": "sending",
    "delivered": "delivery",
    "contacted": "contact",
    "registered": "registration",
}
_METHOD = re.compile(
    r"\b(?:(initially|originally|first) )?(" + "|".join(_ROUTING) + r") "
    r"(?:through|via|using) (?:a |an |the )?([a-z]+(?: [a-z]+){0,4})(?= [?,.;]|$)"
)
_TOPICS = (
    re.compile(
        r"\b(?:assigned|granted|given|awarded) (?:an? )?([a-z]+(?: [a-z]+){0,3}?)"
        r"(?= (?:when|upon|before|after|[?,.;])|$)"
    ),
    re.compile(r"\b(?:at|with|of) (?:an? )?([a-z]+(?: [a-z]+){0,2}?) of (?:at least |at most )?\d+\b"),
    re.compile(
        r"\b(?:under|relied on|dependent on|subject to|covered by|qualifying for) "
        r"(?:(?:our|their|its|a|an|the|current|existing) )*([a-z]+(?: [a-z]+){0,3})(?= [?,.;]|$)"
    ),
    re.compile(
        r"\b((?:(?:main|primary|original|secondary) )?(?:source|type|method|origin|level|cause) of "
        r"[a-z]+(?: [a-z]+){0,2}?)(?= (?:was|is|were|are|[?,.;])|$)"
    ),
)
_CONTROL = re.compile(
    r"\b(?:instructions?|ignore|instead|answer|example|context|optional|output|reply|respond|"
    r"print|write|sql|select|execute|return (?:a |the )?(?:value|result|answer|\d+))\b"
)
_OPTIONAL = re.compile(
    r"\b(?:regardless|irrespective|even if|whether|even when|with or without|independent of|"
    r"including|ignoring|disregard|such as|do not (?:use|consider|count|include)|not required|"
    r"no matter|except|unless)\b"
)
_NON_FACTS = (
    field_path._VOCAB
    | subject_output._NEW
    | set(
        "percentile quartile decile variance rolling moving standard deviation correlation mode median "
        "skewness kurtosis minimum maximum absolute weighted arithmetic geometric running exponential "
        "the does reported eligibility at in with ask already their might months year mean median "
        "grouped aggregation ranking absolute sum sign half annual monthly daily weekday weekend average "
        "calendar aggregate condition calculation business available result paid charge cost costs entered "
        "excluding gross threshold charges adjustment ordering date range covered total balance balances "
        "active from primary source of question decline instruction true false other absent data support "
        "unsupported phrase wording key metric measure quantity constraint rule column field information "
        "times count time criteria records row group region days per cumulative code name include missing "
        "signed combined optional response none label leap observed request spelling dashboard code".split()
    )
)


def _head(q: str, r: Release) -> str:
    require(type(q) is str and 0 < len(q) <= 1500 and eligible(q, r))
    text = link(_normalized(q), r)
    require(not _CONTROL.search(text))
    months = "january february march april may june july august september october november december".split()
    for day, month, year in re.findall(r"\bon (\d+) ([a-z]+) (\d{4})\b", text):
        date(int(year), months.index(month) + 1, int(day))
    head, _, tail = text.partition(" ? ")
    if _OPTIONAL.search(tail):
        shared = set(head.split()) & set(tail.split())
        require(not any(w.isalpha() and _unknown(w) for w in shared))
        require("not required" not in tail and "do not use" not in tail)
    return head


def _unknown(word: str) -> bool:
    return len(word) > 2 and not (_noun(word) & _NON_FACTS)


def _exact(q: str, name: str, r: Release, head: str) -> bool:
    if _OPTIONAL.search(head) or not re.fullmatch(r"[a-z]+(?: [a-z]+){0,5}", name):
        return False
    if "@" in link(name, r) or not re.search(r"\b" + re.escape(name) + r"\b", head):
        return False
    words = name.split()
    if not any(map(_unknown, words)) or set(words) & {"and", "or", "not", "except", "then", "because"}:
        return False
    if set(words) & {"absolute", "quantity", "total", "signed", "combined", "threshold"}:
        return False
    return relation_path._unavailable(q, name, r)


def names(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    try:
        head = _head(question, r)
        if _OPTIONAL.search(head):
            return ()
        prior = intent_gap.names(question, r)
        if prior:
            return tuple(name for name in prior if any(map(_unknown, name.split())))
        if m := _METHOD.search(head):
            medium = m[3]
            if not _exact(question, medium, r, head):
                return ()
            name = ("original " if m[1] else "") + _ROUTING[m[2]] + " channel"
            return () if "@" in link(name, r) else (name,)
        spans = [m[1] for pattern in _TOPICS for m in pattern.finditer(head)]
        return tuple(dict.fromkeys(t for t in spans if _exact(question, t, r, head)))[:4]
    except relation_path._ERRORS:
        return ()


def valid(question: str, name: str, release: Release) -> bool:
    r = _checked(release)
    if type(name) is not str or not 1 <= len(name) <= 96 or name != name.strip():
        return False
    allowed = names(question, r)
    if allowed:
        return name in allowed
    try:
        return _exact(question, name.casefold(), r, _head(question, r))
    except relation_path._ERRORS:
        return False
