"""The colours a domain may take: the design system's categorical palette, in its order.

The palette is the `domain` group of `contracts/design-tokens.json`: accent, link, good, human,
text-3, violet, teal, orange, olive. A domain takes one of these nine and no other colour; a new
one takes the first its ontology does not use. Pure constants and functions.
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


NOT_CATEGORICAL = "a domain takes one of the nine categorical colours: " + ", ".join(
    CATEGORICAL_COLORS
)


def is_categorical_color(color: str) -> bool:
    """Whether `color` is one of the nine categorical colours, in the lower-case hex form."""
    return color in CATEGORICAL_COLORS


def next_domain_color(used: Collection[str]) -> str:
    """The first colour of the palette no domain uses; once all are used, the palette again
    from the start, one colour per domain already there."""
    taken = {c.lower() for c in used}
    for color in CATEGORICAL_COLORS:
        if color not in taken:
            return color
    return CATEGORICAL_COLORS[len(used) % len(CATEGORICAL_COLORS)]
