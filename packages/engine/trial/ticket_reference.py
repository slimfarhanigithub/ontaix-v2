"""Synthetic service-desk tickets. For 1-based ticket i, each field takes
entry (i - 1) % len(cycle) from its own zero-based cycle. Repeated entries
give common values more weight. Only None is excluded from the profiles.
"""

from collections import Counter
from functools import cache

FIELDS = (
    ("desk_id", "bigint"),
    ("agent_id", "bigint"),
    ("office", "varchar"),
    ("queue", "varchar"),
    ("priority", "varchar"),
    ("status", "varchar"),
    ("channel", "varchar"),
    ("note", "varchar"),
)
SIZES = (521, 12011, 55003)

_CYCLES = (
    (7, 7, None, 42, 9007199254740993),
    (42, 108, 108, None, 7, 2147483648, 9223372036854775807),
    ("Zürich", "東京", "Québec", None, "Zürich", " O'Brien", "Remote", ""),
    ("Web", "Billing", "Web", "VIP", None, "Unassigned", "Billing ", " IT", "IT"),
    ("High", "HIGH", "Normal", "Normal", "Low", None, "VIP", "", "Low", "Normal"),
    ("Open", "Open", "open", "Closed", "Held", None, " Open", "Open ", "New", "New", "Closed"),
    ("Web", "Phone", "Email", "Web", None, "Chat", "Email", "web", "Remote", "", "Phone", "Web"),
    (
        None,
        "",
        "O'Brien",
        "Unassigned",
        "東京",
        " ",
        "Call back",
        None,
        "Call back ",
        "Call back",
        "VIP",
        "Don't close",
        "Please call the customer after the overnight backup finishes and confirm the ticket number.",
    ),
)


@cache
def reference(size: int) -> tuple[tuple[tuple[str, int], ...], ...]:
    profiles = []
    for cycle in _CYCLES:
        rows = (cycle[(i - 1) % len(cycle)] for i in range(1, size + 1))
        counts = Counter(str(value) for value in rows if value is not None)
        profiles.append(tuple(sorted(counts.items())))
    return tuple(profiles)
