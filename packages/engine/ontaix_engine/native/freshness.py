"""Lossless day comparisons for aggregate observations, independent of the host time zone."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DAY = 86400 * 10**12
_TEMPORAL = re.compile(
    r"(?:date|(?:timestamp|datetime2?)(?:\((?:[0-9]|1[0-2])\))?(?: with(?:out)? time zone)?)", re.I | re.ASCII
)
_MOMENT = re.compile(
    r"(?P<stamp>\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2}(?:\.(?P<fraction>\d{1,12}))?"
    r"(?:Z| ?[+-]\d{2}:[0-5]\d)?)?)(?: (?P<zone>[A-Za-z][A-Za-z0-9_+/-]*))?",
    re.ASCII,
)


def ticks(moment: datetime) -> int:
    """Picoseconds from 0001-01-01. Use the UTC comparison clock for unzoned fields."""
    delta = moment.replace(tzinfo=None) - datetime.min
    offset = moment.utcoffset()
    if offset is not None:
        delta -= offset
    return delta.days * DAY + delta.seconds * 10**12 + delta.microseconds * 10**6


def parse(kind: str, value: str | None) -> int | None:
    """Unresolved wall times at a clock change cannot establish a freshness observation."""
    if not isinstance(value, str) or not _TEMPORAL.fullmatch(kind.strip()):
        return None
    match = _MOMENT.fullmatch(value)
    if not match or (kind.strip().lower() == "date" and len(value) != 10):
        return None
    try:
        # Trino inserts a space before a fixed offset when casting to varchar.
        stamp = datetime.fromisoformat(match["stamp"].replace(" +", "+").replace(" -", "-"))
        zone = match["zone"]
        if zone:
            if len(match["stamp"]) == 10 or stamp.tzinfo is not None:
                return None
            stamp = stamp.replace(tzinfo=UTC if zone == "UTC" else ZoneInfo(zone))
            if stamp.utcoffset() != stamp.replace(fold=1).utcoffset():
                return None
        if kind.strip().lower().endswith(" with time zone") and stamp.tzinfo is None:
            return None
        # datetime retains the first six fractional digits. Trino can return twelve.
        remainder = (match["fraction"] or "").ljust(12, "0")[6:]
        return ticks(stamp) + int(remainder)
    except (OSError, ValueError, ZoneInfoNotFoundError):
        return None
