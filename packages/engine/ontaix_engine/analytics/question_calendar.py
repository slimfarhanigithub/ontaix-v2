"""Inclusive English calendar phrases. Never guess a year, current period or locale."""

from __future__ import annotations

import re
from calendar import monthrange
from datetime import date

_MONTHS = {
    m: i
    for i, m in enumerate(
        "january february march april may june july august september october november december".split(), 1
    )
}
MONTH_NAMES = frozenset(_MONTHS)
type Words = tuple[str, ...]


def _endpoint(words: Words) -> tuple[int, int, int | None, Words]:
    if words and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", words[0]):
        value = date.fromisoformat(words[0])
        return value.month, value.day, value.year, words[1:]
    if len(words) < 2 or words[0].lower() not in _MONTHS or not re.fullmatch(r"[0-9]{1,2}", words[1]):
        raise ValueError("Expected a complete day")
    month, day = _MONTHS[words[0].lower()], int(words[1])
    tail = words[2:]
    if tail[:1] == (",",):
        tail = tail[1:]
    if tail and re.fullmatch(r"[0-9]{4}", tail[0]):
        return month, day, int(tail[0]), tail[1:]
    return month, day, None, words[2:]


def interval(words: Words) -> tuple[str, str, Words] | None:
    if not words:
        return None
    mark = words[0].lower()
    if mark in ("in", "for", "during"):
        tail = words[1:]
        if tuple(w.lower() for w in tail[:4]) == ("the", "full", "month", "of"):
            tail = tail[4:]
        if len(tail) < 2 or tail[0].lower() not in _MONTHS or not re.fullmatch(r"[0-9]{4}", tail[1]):
            return None
        month, year = _MONTHS[tail[0].lower()], int(tail[1])
        return (
            date(year, month, 1).isoformat(),
            date(year, month, monthrange(year, month)[1]).isoformat(),
            tail[2:],
        )
    if mark == "on" and tuple(w.lower() for w in words[1:4]) == ("leap", "day", "in"):
        if len(words) < 5 or not re.fullmatch(r"[0-9]{4}", words[4]):
            raise ValueError("Expected an explicit leap year")
        exact = date(int(words[4]), 2, 29).isoformat()
        return exact, exact, words[5:]
    if mark not in ("on", "from", "between"):
        return None
    month, day, year, tail = _endpoint(words[1:])
    if mark == "on":
        if year is None:
            raise ValueError("Expected a year")
        exact = date(year, month, day).isoformat()
        return exact, exact, tail
    joins = ("and",) if mark == "between" else ("through", "to")
    if not tail or tail[0].lower() not in joins:
        raise ValueError("Expected an inclusive range")
    m, d, y, tail = _endpoint(tail[1:])
    if y is None:
        raise ValueError("Expected an end year")
    start = date(year if year is not None else y, month, day)
    end = date(y, m, d)
    return start.isoformat(), end.isoformat(), tail
