"""Plain Python reference answers of the fifteen questions of the ninth multistage study."""

import calendar
import datetime
from fractions import Fraction

Rows = tuple[list[tuple], ...]


def answer(domain: int, index: int, visible: Rows) -> int:
    """Return the exact answer of question ``index`` of business ``domain`` on ``visible``."""
    handlers = _HANDLERS.get(domain)
    if handlers is None or index not in handlers:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handlers[index](visible))


def _year(day: str) -> int:
    return int(day[:4])


def _round_half_away(value: Fraction) -> int:
    magnitude = abs(value)
    rounded = (magnitude.numerator * 2 + magnitude.denominator) // (magnitude.denominator * 2)
    return -rounded if value < 0 else rounded


def _b69_q0(visible: Rows) -> int:
    (details,) = visible
    total = 0
    for _id, _balloon, day, code, passengers, gas, _note, site, _cond in details:
        if site != "Stratus" or code not in ("L", "H") or _year(day) != 2022:
            continue
        total += passengers if gas >= 30000 else -passengers
    return total


def _b69_q1(visible: Rows) -> int:
    (details,) = visible
    cumulus = dict.fromkeys(range(2019, 2027), 0)
    others = dict.fromkeys(range(2019, 2027), 0)
    for _id, _balloon, day, code, passengers, _gas, _note, site, _cond in details:
        year = _year(day)
        if code != "L" or year not in cumulus:
            continue
        if site == "Cumulus":
            cumulus[year] += passengers
        elif site in ("Cirrus", "Stratus"):
            others[year] += passengers
    return sum(1 for year in cumulus if cumulus[year] > others[year])


def _b69_q2(visible: Rows) -> int:
    (details,) = visible
    weeks: set[int] = set()
    for _id, _balloon, day, code, _passengers, _gas, _note, _site, _cond in details:
        if code != "H" or not "2024-12-30" <= day <= "2025-12-28":
            continue
        iso = datetime.date.fromisoformat(day).isocalendar()
        if iso.year == 2025:
            weeks.add(iso.week)
    return len(weeks)


def _b69_q3(visible: Rows) -> int:
    (details,) = visible
    excluded = {
        balloon
        for _id, balloon, day, code, _passengers, _gas, _note, _site, _cond in details
        if code in ("G", "V") and _year(day) == 2022
    }
    return sum(
        passengers
        for _id, balloon, day, code, passengers, _gas, _note, _site, _cond in details
        if code == "L" and _year(day) == 2023 and balloon not in excluded
    )


def _b70_q0(visible: Rows) -> int:
    parents, details = visible
    rent = {tenancy: rent_cents for tenancy, _day, rent_cents, _parish in parents}
    whole = 0
    part = 0
    for _id, tenancy, day, code, kilos, _cents, _note, field, _cond in details:
        if code != "K" or field != "Spring" or _year(day) != 2023:
            continue
        whole += kilos
        if tenancy in rent and rent[tenancy] >= 10000:
            part += kilos
    if whole <= 0:
        return 0
    return _round_half_away(Fraction(100 * part, whole))


def _b70_q1(visible: Rows) -> int:
    parents, details = visible
    parish_of = {tenancy: parish for tenancy, _day, _rent, parish in parents}
    totals = dict.fromkeys(("Ashcombe", "Burleigh", "Copthorne", "Dunstan"), 0)
    for _id, tenancy, _day, code, kilos, _cents, _note, _field, _cond in details:
        parish = parish_of.get(tenancy)
        if code == "K" and parish in totals:
            totals[parish] += kilos
    return 1 + sum(1 for total in totals.values() if total > totals["Dunstan"])


def _anniversary(start: datetime.date, years: int) -> datetime.date:
    year = start.year + years
    if start.month == 2 and start.day == 29 and not calendar.isleap(year):
        return datetime.date(year, 3, 1)
    return datetime.date(year, start.month, start.day)


def _b70_q2(visible: Rows) -> int:
    parents, details = visible
    start_of = {tenancy: datetime.date.fromisoformat(day) for tenancy, day, _rent, _parish in parents}
    total = 0
    for _id, tenancy, day, code, kilos, _cents, _note, _field, _cond in details:
        if code != "K" or tenancy not in start_of:
            continue
        start = start_of[tenancy]
        if _anniversary(start, 1) <= datetime.date.fromisoformat(day) < _anniversary(start, 2):
            total += kilos
    return total


def _b70_q3(visible: Rows) -> int:
    _parents, details = visible
    value_22 = 0
    kilos_22 = 0
    kilos_23 = 0
    for _id, _tenancy, day, code, kilos, cents, _note, _field, _cond in details:
        if code != "K":
            continue
        year = _year(day)
        if year == 2022:
            value_22 += cents
            kilos_22 += kilos
        elif year == 2023:
            kilos_23 += kilos
    if kilos_22 <= 0:
        return 0
    return _round_half_away(Fraction(kilos_23 * value_22, kilos_22))


def _b71_q0(visible: Rows) -> int:
    (details,) = visible
    weight = {"N": 1, "R": 2}
    return sum(
        weight.get(code, 0) * pages
        for _id, _box, day, code, pages, _cents, _note, room, _cond in details
        if room == "Quarto" and "2024-03-01" <= day <= "2025-02-28"
    )


def _b71_q1(visible: Rows) -> int:
    (details,) = visible
    boxes: dict[str, set[int]] = {
        room: set() for room in ("Vellum", "Folio", "Quarto", "Octavo", "Parchment")
    }
    for _id, box, day, code, _pages, _cents, _note, room, _cond in details:
        if code == "I" and _year(day) == 2024 and room in boxes:
            boxes[room].add(box)
    benchmark = len(boxes["Parchment"])
    return sum(len(boxes[room]) - benchmark for room in ("Vellum", "Folio", "Quarto", "Octavo"))


def _b71_q2(visible: Rows) -> int:
    (details,) = visible
    end = datetime.date(2024, 12, 31)
    return sum(
        (end - datetime.date.fromisoformat(day)).days
        for _id, _box, day, code, _pages, _cents, _note, room, _cond in details
        if code == "Q" and room == "Folio" and _year(day) == 2024
    )


def _b71_q3(visible: Rows) -> int:
    (details,) = visible
    totals = dict.fromkeys(range(2019, 2027), 0)
    for _id, _box, day, code, _pages, cents, _note, _room, _cond in details:
        year = _year(day)
        if code == "D" and year in totals:
            totals[year] += cents
    best = max(totals.values())
    chosen = min(year for year, total in totals.items() if total == best)
    return len(
        {
            box
            for _id, box, day, code, _pages, _cents, _note, room, _cond in details
            if code == "R" and room == "Octavo" and _year(day) == chosen
        }
    )


_HANDLERS = {
    69: {0: _b69_q0, 1: _b69_q1, 2: _b69_q2, 3: _b69_q3},
    70: {0: _b70_q0, 1: _b70_q1, 2: _b70_q2, 3: _b70_q3},
    71: {0: _b71_q0, 1: _b71_q1, 2: _b71_q2, 3: _b71_q3},
}
