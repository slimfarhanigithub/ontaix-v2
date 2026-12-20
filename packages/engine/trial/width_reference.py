"""Non-null value frequencies for synthetic inspection profiles."""

from collections import Counter
from functools import cache

FIELDS = (
    ("line_id", "bigint"),
    ("crew_id", "bigint"),
    ("bay", "varchar"),
    ("route", "varchar"),
    ("shift_code", "varchar"),
    ("team", "varchar"),
    ("gate_code", "varchar"),
    ("batch", "varchar"),
)
SIZES = (13017, 38011)
WIDTHS = (8, 96)
LEVELS = (2, 4, 6)


@cache
def reference(size: int, width: int, level: int) -> tuple[tuple[tuple[str, int], ...], ...]:
    """Count each field from zero-based rows and sort by its string value."""
    counts: list[Counter[str]] = [Counter() for _ in FIELDS]
    suffix = "x" * (width - 4)
    for i in range(size):
        if i % 17:
            counts[0][str(i % 7 - 3)] += 1
        if i % 19:
            counts[1][str(9007199254740991 + i % 5)] += 1
        for j, letter in enumerate("ABCDEF", 1):
            if i % (19 + j):
                period = 12 if j <= level else 13
                code = (i + 3 * j) % period
                counts[j + 1][f"{letter}-{code:02d}{suffix}"] += 1
    return tuple(tuple(sorted(field.items())) for field in counts)
