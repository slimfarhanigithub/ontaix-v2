"""Authored ranking plans for regression tests. No provider answers."""

from __future__ import annotations

AREA = dict(
    kind="area_rate",
    numerator="cents",
    denominator="quantity",
    score_codes=["H"],
    numerator_codes=[],
    score_flag="clear",
    best="max",
    tie="first",
    value="cents",
    value_codes=["R"],
    value_flag="any",
)
PARENTS = dict(
    kind="parent_winners",
    score="quantity",
    score_codes=[],
    score_flag="any",
    best="max",
    value="parent_cents",
)


def controls(d: int) -> dict[str, dict]:
    if d == 38:
        target = dict(
            AREA,
            numerator="quantity",
            numerator_codes=["R"],
            score_codes=[],
            score_flag="any",
            value_codes=[],
        )
        return {
            "38-03": target,
            "filtered_share": dict(
                target, score_codes=["R", "G"], score_flag="clear", value_codes=["F", "D"]
            ),
            "smallest_share": dict(target, best="min", tie="last", value="count", value_flag="set"),
            "mean_net": dict(
                target,
                numerator="cents",
                numerator_codes=[],
                denominator="count",
                value="quantity",
                value_codes=["F", "G"],
            ),
            "volume_per_row": dict(
                target, numerator_codes=[], denominator="count", score_flag="clear", best="min"
            ),
        }
    if d == 39:
        return {
            "39-03": PARENTS,
            "fewest_charges": dict(PARENTS, score="cents", best="min", value="count"),
            "most_checked": dict(PARENTS, score="count", score_flag="set"),
            "fewest_crates": dict(
                PARENTS, best="min", score_codes=["A", "L"], score_flag="clear", value="count"
            ),
            "mean_entry": dict(
                AREA,
                score_codes=[],
                score_flag="any",
                denominator="count",
                value_codes=["I"],
                value="quantity",
                tie="last",
            ),
        }
    if d == 40:
        return {
            "40-03": AREA,
            "last_tie": dict(AREA, tie="last"),
            "lowest": dict(AREA, best="min", tie="last", value="count"),
            "flagged": dict(
                AREA, score_flag="set", score_codes=[], value_codes=[], value_flag="clear", value="quantity"
            ),
            "density": dict(
                AREA,
                numerator="count",
                numerator_codes=["S"],
                score_codes=[],
                score_flag="any",
                value_codes=[],
            ),
        }
    raise ValueError("Invalid trial domain")
