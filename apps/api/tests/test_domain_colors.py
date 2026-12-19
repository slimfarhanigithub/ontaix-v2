"""The colour of a new domain: the categorical palette of the design tokens, in its order."""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.utilities.domain_colors import CATEGORICAL_COLORS, next_domain_color

CONTRACTS = Path(
    os.environ.get("ONTAIX_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts"
)


# proves: FR-MOD-16 [part]
def test_the_palette_is_the_domain_group_of_the_design_tokens() -> None:
    tokens = json.loads((CONTRACTS / "design-tokens.json").read_text(encoding="utf-8"))
    group = tokens["domain"]
    values = tuple(v["$value"] for k, v in group.items() if not k.startswith("$"))
    assert CATEGORICAL_COLORS == values[: len(CATEGORICAL_COLORS)]
    assert len(CATEGORICAL_COLORS) == 9


# proves: FR-MOD-16 [part]
# proves: FR-MOD-12
def test_a_new_domain_takes_the_first_colour_no_domain_uses() -> None:
    assert next_domain_color([]) == "#d30c55"
    assert next_domain_color(["#D30C55", "#0e8a6a"]) == "#2563eb"
    assert next_domain_color(list(CATEGORICAL_COLORS)) == CATEGORICAL_COLORS[0]
    assert next_domain_color([*CATEGORICAL_COLORS, "#123456"]) == CATEGORICAL_COLORS[1]
