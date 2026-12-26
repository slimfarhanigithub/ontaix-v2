"""Independent inspection reference for the undelayed profiling experiment."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache

FIELDS = (
    ("passed", "boolean"),
    ("inspected_on", "date"),
    ("bay", "integer"),
    ("asset_id", "bigint"),
    ("fee", "decimal(9,2)"),
    ("group", "varchar(12)"),
    ("inspection_note", "varchar"),
    ("review_slot", "timestamp(3)"),
    ("closure_note", "varchar"),
    ("station_code", "integer"),
)
SIZES = (257, 12_000, 120_000)
PERIODS = (17, 19, 23, 29, 31, 37, 41, 43)
SHAPES = {
    "one": (2,),
    "numeric": (2, 3),
    "text": (5, 6),
    "mixed": (0, 1, 4, 6),
    "all": tuple(range(8)),
}


def row(i: int) -> tuple[str | None, ...]:
    block3, pos3 = divmod(i, 3)
    block7, pos7 = divmod(i, 7)
    dollars, cents = divmod(1050 + 25 * ((5 * i + 2) % 9), 100)
    values = (
        "true" if i % 26 < 13 else "false",
        f"2026-03-{1 + (7 * i + 3) % 12:02d}",
        str(10 + (2 * i + 1) % 5),
        str(6_400_000_000 + (3 * i + 1) % 7),
        f"{dollars}.{cents:02d}",
        ("north", "west", "south", "east")[(1 - block3 + 2 * pos3) % 4],
        ("", " fit", "fit ", "fit", "seal's edge", "recheck")[(3 - block7 + 4 * pos7) % 6],
        f"2026-04-01 {7 + (i % 88) // 11:02d}:00:00.125",
    )
    return tuple(value if i % period else None for value, period in zip(values, PERIODS, strict=True)) + (
        None,
        str(1 + 2 * i % 13),
    )


@lru_cache(maxsize=3)
def reference(size: int) -> tuple[tuple[tuple[str, int], ...], ...]:
    if size not in SIZES:
        raise ValueError("Unregistered population.")
    counts: list[Counter[str]] = [Counter() for _ in FIELDS]
    for i in range(1, size + 1):
        for counter, value in zip(counts, row(i), strict=True):
            if value is not None:
                counter[value] += 1
    return tuple(tuple(sorted(c.items())) for c in counts)
