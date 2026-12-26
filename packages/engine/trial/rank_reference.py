"""Independent ranking reference over already visible parent and detail rows."""

from collections import defaultdict
from fractions import Fraction
from typing import NamedTuple


class _Detail(NamedTuple):
    row_id: int
    entity: int
    day: str
    code: str
    quantity: int
    cents: int
    note: str | None
    area: str
    flagged: bool

    def matches(self, codes: list[str], flag: str) -> bool:
        if codes and self.code not in codes:
            return False
        return {"any": True, "set": self.flagged, "clear": not self.flagged}[flag]

    def amount(self, measure: str) -> int:
        return {"quantity": self.quantity, "cents": self.cents, "count": 1}[measure]


def _area_rate(spec: dict, areas: dict[str, list[_Detail]]) -> int:
    rates = {}
    codes = spec["numerator_codes"]
    for area, details in areas.items():
        scoring = [r for r in details if r.matches(spec["score_codes"], spec["score_flag"])]
        denominator = sum(r.amount(spec["denominator"]) for r in scoring)
        if denominator > 0:
            # A zero-quantity row can still contribute cents or one event.
            numerator = sum(r.amount(spec["numerator"]) for r in scoring if not codes or r.code in codes)
            rates[area] = Fraction(numerator, denominator)
    if not rates:
        return 0
    best = {"min": min, "max": max}[spec["best"]](rates.values())
    choose = {"first": min, "last": max}[spec["tie"]]
    winner = choose(area for area, rate in rates.items() if rate == best)
    return sum(
        r.amount(spec["value"]) for r in areas[winner] if r.matches(spec["value_codes"], spec["value_flag"])
    )


def _parent_winners(spec: dict, areas: dict[str, list[_Detail]], parents: list[tuple]) -> int:
    best = {"min": min, "max": max}[spec["best"]]
    winners = set()
    for details in areas.values():
        scores: dict[int, int] = defaultdict(int)
        for row in details:
            if row.matches(spec["score_codes"], spec["score_flag"]):
                scores[row.entity] += row.amount(spec["score"])
        if scores:
            target = best(scores.values())
            winners.update(entity for entity, score in scores.items() if score == target)
    if spec["value"] == "count":
        return len(winners)
    if spec["value"] == "parent_cents":
        return sum(cents for entity, _, cents, _ in parents if entity in winners)
    raise ValueError("Unknown parent measure")


def expected(spec: dict, rows: tuple) -> int:
    """Rank the visible input using exact sums and rational comparisons."""
    areas: dict[str, list[_Detail]] = defaultdict(list)
    for raw in rows[-1]:
        detail = _Detail(*raw)
        areas[detail.area].append(detail)
    if spec["kind"] == "area_rate":
        return _area_rate(spec, areas)
    if spec["kind"] == "parent_winners" and len(rows) == 2:
        return _parent_winners(spec, areas, rows[0])
    raise ValueError("Unsupported ranking or missing parent rows")
