"""The colour a new domain receives: the design system's categorical palette, in its order.

The palette is the `domain` group of `contracts/design-tokens.json`: accent, link, good, human,
text-3, violet, teal, orange, olive. Pure constants and functions.
"""

from __future__ import annotations

from collections.abc import Collection

CATEGORICAL_COLORS: tuple[str, ...] = (
    "#d30c55",
    "#2563eb",
    "#0e8a6a",
    "#a07621",
    "#6f6a64",
    "#7c3aed",
    "#0e7490",
    "#c2410c",
    "#4d7c0f",
)


def next_domain_color(used: Collection[str]) -> str:
    """The first colour of the palette no domain uses; once all are used, the palette again
    from the start, one colour per domain already there."""
    taken = {c.lower() for c in used}
    for color in CATEGORICAL_COLORS:
        if color not in taken:
            return color
    return CATEGORICAL_COLORS[len(used) % len(CATEGORICAL_COLORS)]
