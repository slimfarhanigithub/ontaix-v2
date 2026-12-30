"""Trial-only alternative for the frequency statement in a native discovery profile."""

from __future__ import annotations

from ontaix_engine.models.catalog import TableRef
from trial.trino_source import MAX_VALUES, _qualified, quote_identifier, quote_literal


def grouped_frequencies(ref: TableRef, eligible: dict[str, tuple[int, int]]) -> str:
    """Group typed values once, then release only complete groups matching the profile."""
    if not 1 <= len(eligible) <= 8 or len({c.casefold() for c in eligible}) != len(eligible):
        raise ValueError("Invalid group width or ambiguous fields.")
    keys = [quote_identifier(c) for c in eligible]
    width = len(keys)
    grouping = f"GROUPING({', '.join(keys)})"
    fields = []
    values = []
    allow = []
    for i, (name, (filled, distinct)) in enumerate(eligible.items()):
        if (
            not name.strip()
            or type(filled) is not int
            or type(distinct) is not int
            or not 0 < distinct <= min(filled, MAX_VALUES)
        ):
            raise ValueError("Invalid frequency evidence.")
        # One zero bit indicates the only included key. The last field has bit zero.
        mask = (1 << width) - 1 - (1 << (width - 1 - i))
        label = quote_literal(name)
        fields.append(f"WHEN {mask} THEN {label}")
        values.append(f"WHEN {mask} THEN CAST({keys[i]} AS varchar)")
        allow.append(f"(col = {label} AND cardinality_seen = {distinct} AND filled_seen = {filled})")
    sets = ", ".join(f"({col})" for col in keys)
    return (
        "SELECT col, val, n FROM (SELECT col, val, n, "
        "count(*) OVER (PARTITION BY col) AS cardinality_seen, "
        "sum(n) OVER (PARTITION BY col) AS filled_seen FROM ("
        f"SELECT CASE {grouping} {' '.join(fields)} END AS col, "
        f"CASE {grouping} {' '.join(values)} END AS val, count(*) AS n "
        f"FROM {_qualified(ref)} GROUP BY GROUPING SETS ({sets})"
        ") grouped_values WHERE val IS NOT NULL) checked_values WHERE " + " OR ".join(allow)
    )
