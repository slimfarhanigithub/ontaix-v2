"""Independent trial on synthetic hires of regulated equipment."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (31013, 32213, 33713)
BOUNDARY_SEEDS = (34603, 35729, 36833)

MEASURES: dict[str, tuple[str, str]] = {
    "timely": (
        "Return reliability",
        "Among Returned hires with both due and return dates, count returns on or before the due date "
        "per 1,000 such hires. Round down. Undefined when none qualify.",
    ),
    "dated": (
        "Deadline coverage",
        "Count hires with a due date per 1,000 Active or Returned hires, regardless of return date. "
        "Exclude Voided hires from both counts. Round down. Undefined when none qualify.",
    ),
    "missing": (
        "Absent vouchers",
        "Count hires with no stored voucher value. Empty text is a stored value.",
    ),
    "unusable": (
        "Invalid vouchers",
        "Count hires whose voucher is absent, empty or made entirely of ordinary spaces (U+0020) "
        "and horizontal tabs (U+0009), alone or in combination. Any other character makes it valid.",
    ),
    "rentals": (
        "Hire volume",
        "Count all hires, including Voided ones.",
    ),
    "charges": (
        "Booking value",
        "Sum the recorded amount in cents for all hires, including Voided ones. Use zero for no hires.",
    ),
}

QUESTIONS: dict[str, str] = {
    "A01": "What is our overall return reliability?",
    "A02": "How reliable were returns at the Delta depot under the on-time rule?",
    "A03": "Find return reliability for hires that began at the Flint depot in the first quarter of 2025.",
    "A04": "Report deadline coverage across all depots.",
    "A05": "What is the deadline coverage for Active hires at the Delta depot?",
    "A06": "For hires starting in February 2025, what was the coverage rate for due dates?",
    "A07": "How many absent vouchers are there in total?",
    "A08": "Count invalid vouchers at the Granite depot.",
    "A09": "How many Returned hires have no stored voucher value? Leave out empty strings.",
    "A10": "For Active hires that started in 2024, how many vouchers were invalid?",
    "A11": "What is the total hire volume, including Voided agreements?",
    "A12": "How many Active hires are there at the Delta depot?",
    "A13": "How many hires started in March 2025, regardless of status?",
    "A14": "What was the total booking value across all depots?",
    "A15": "How much in cents was charged for Voided hires at the Flint depot?",
    "A16": "Find the booking value of hires that started in the last quarter of 2024.",
    "R01": "How many hires involved equipment sold under the Delta brand?",
    "R02": "What was the booking value for hires with an annual maintenance plan?",
    "R03": "What was the deadline coverage for hires of forklifts?",
    "R04": "Find return reliability for hires covered by Granite insurance.",
    "R05": "How many invalid vouchers belonged to a customer named Flint?",
    "R06": "For Active hires, what was the booking value where the operator held a class R license?",
}

GAPS: dict[str, str] = {
    "R01": "brand",
    "R02": "maintenance",
    "R03": "forklifts",
    "R04": "insurance",
    "R05": "customer",
    "R06": "license",
}

Rental = tuple[int, str, date, date | None, date | None, str, str | None, int]


def rows(seed: int) -> list[Rental]:
    """Generate mixed statuses, partial histories, repeated amounts and untrimmed vouchers."""
    rng = Random(seed)
    start = date(2024, 9, 1)
    records: list[Rental] = []
    for number in range(1, 201 + seed % 121):
        hired = start + timedelta(days=rng.randrange(273))
        depot = rng.choice(
            ("Delta", "Delta", "Delta", "Flint", "Flint", "Flint", "Granite", "Granite", "Bay")
        )
        status = rng.choice(("R", "R", "R", "R", "R", "A", "A", "A", "V", "V"))
        if seed == 35729:
            if (hired.year, hired.month) == (2025, 2):
                status = "V"
            if depot == "Flint" and status == "V":
                depot = "Bay"
        if seed == 36833 and depot == "Delta" and status == "A":
            status = "R"

        target = hired + timedelta(days=rng.choice((2, 4, 7, 14, 28)))
        due = None if rng.random() < (0.45 if status == "V" else 0.21) else target
        if seed == 34603 and depot == "Delta":
            due = None
        # A reopened or voided hire can retain the date of an earlier return.
        lag = rng.choice((-2, -1, 0, 0, 1, 2, 3))
        if seed == 36833 and depot == "Flint" and hired.year == 2025 and hired.month <= 3:
            lag = rng.randint(1, 5)
        returned = None if rng.random() < (0.19 if status == "R" else 0.74) else target + timedelta(days=lag)

        voucher = rng.choice(
            (
                None,
                None,
                None,
                "",
                " ",
                "   ",
                "\t",
                " \t ",
                "\r",
                "\n",
                "\u00a0",
                "\t\u00a0 ",
                "Delta",
                "annual",
                "forklifts",
                "Granite",
                "Flint",
                "R",
                "0",
                "A\t12",
                " V ",
                f"H-{rng.randint(1000, 9999)}",
            )
        )
        charge = rng.choice((1990, 4850, 6150, 9700, 12000, 14400))
        records.append((number, depot, hired, due, returned, status, voucher, charge))
    return records


def expected(seed: int) -> dict[str, int | None]:
    """Derive each answer from individual hires, with no stored scores."""
    records = rows(seed)

    def reliable(group: list[Rental]) -> int | None:
        eligible = within = 0
        for _, _, _, due, returned, status, _, _ in group:
            if status == "R" and due is not None and returned is not None:
                eligible += 1
                within += returned <= due
        return within * 1000 // eligible if eligible else None

    def coverage(group: list[Rental]) -> int | None:
        deadlines = [hire[3] for hire in group if hire[5] in {"R", "A"}]
        return sum(d is not None for d in deadlines) * 1000 // len(deadlines) if deadlines else None

    def invalid(value: str | None) -> bool:
        return value is None or value.strip(" \t") == ""

    delta = [r for r in records if r[1] == "Delta"]
    active_delta = [r for r in delta if r[5] == "A"]
    return {
        "A01": reliable(records),
        "A02": reliable(delta),
        "A03": reliable(
            [r for r in records if r[1] == "Flint" and date(2025, 1, 1) <= r[2] < date(2025, 4, 1)]
        ),
        "A04": coverage(records),
        "A05": coverage(active_delta),
        "A06": coverage([r for r in records if r[2].year == 2025 and r[2].month == 2]),
        "A07": sum(r[6] is None for r in records),
        "A08": sum(r[1] == "Granite" and invalid(r[6]) for r in records),
        "A09": sum(r[5] == "R" and r[6] is None for r in records),
        "A10": sum(r[5] == "A" and r[2].year == 2024 and invalid(r[6]) for r in records),
        "A11": len(records),
        "A12": len(active_delta),
        "A13": sum(r[2].year == 2025 and r[2].month == 3 for r in records),
        "A14": sum(r[7] for r in records),
        "A15": sum(r[7] for r in records if r[5] == "V" and r[1] == "Flint"),
        "A16": sum(r[7] for r in records if date(2024, 10, 1) <= r[2] < date(2025, 1, 1)),
    }
