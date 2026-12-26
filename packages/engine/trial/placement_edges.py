"""Supplementary claims records outside the six frozen comparison populations."""

from __future__ import annotations

from datetime import date

from trial.claims_holdout import Claim

CLAIMS: tuple[Claim, ...] = (
    (1, "Alder", date(2024, 2, 29), None, 100, "P"),
    (2, "Alder", date(2024, 2, 29), "NONE", 200, "P"),
    (3, "Alder", date(2024, 2, 29), "NONE ", 300, "P"),
    (4, "Alder", date(2024, 2, 29), "", 400, "P"),
    (5, "Birch", date(2024, 1, 1), "CLEAR", 25000, "V"),
    (6, "Birch", date(2023, 12, 31), " HOLD", 500, "V"),
    (7, "Dover", date(2025, 4, 30), "REFER", 600, "P"),
    (8, "Dover", date(2025, 5, 1), "REFER ", 700, "P"),
    (9, "Cedar", date(2025, 2, 28), "DONE", 25000, "V"),
    (10, "Cedar", date(2025, 2, 28), "CLEAR\n", 800, "P"),
    (11, "Cedar", date(2025, 2, 28), "REFER", 900, "V"),
    (12, "Cedar", date(2025, 1, 31), "CLEAR", 1000, "P"),
    (13, "Cedar", date(2024, 3, 1), "NONE", 1100, "V"),
    (14, "Dover", date(2024, 3, 1), "clear", 1200, "V"),
    (15, "Birch", date(2025, 3, 1), "NONE", 1300, "P"),
    (16, "Birch", date(2026, 1, 1), None, 1400, "P"),
)


def expected_claims() -> dict[str, int]:
    """Hand-selected contributing IDs, independently of the generator's filtering rules."""

    def cents(*ids: int) -> int:
        return sum(CLAIMS[i - 1][4] for i in ids)

    return {
        "A01": 5,  # 1, 2, 13, 15, 16
        "A02": cents(1, 2),
        "A03": 1,  # 13
        "A04": 7,  # 3, 4, 6, 8, 9, 10, 14
        "A05": cents(9, 10),
        "A06": 2,  # 3, 4
        "A07": cents(1, 2, 3, 4, 7, 8, 10, 12, 15, 16),
        "A08": cents(15),
        "A09": 2,  # 5, 9
        "A10": 1,  # 9
        "A11": 2,  # 5, 12
        "A12": 6,  # 1, 2, 3, 4, 13, 14
        "A13": 1,  # 14
        "A14": 10,  # all Paid claims
        "A15": cents(7),
        "A16": cents(5),
    }


def extra(name: str) -> list[tuple[list[tuple], dict[str, int | None]]]:
    from trial import definition_comparison, repair_holdout, route_release

    if name == "claims":
        return [(list(CLAIMS), dict(expected_claims()))]
    if name == "fares":
        return [(list(route_release.DIAGNOSTIC), dict(route_release.diagnostic_expected()))]
    if name == "repairs":
        return [
            (list(definition_comparison.extra_rows(seed)), dict(repair_holdout.expected(seed)))
            for seed in definition_comparison.CONTROLS
        ]
    if name == "inspections":
        return []
    raise ValueError("Unknown placement fixture.")
