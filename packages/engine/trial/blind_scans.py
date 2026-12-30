from collections import Counter, defaultdict
from datetime import date
from typing import NamedTuple


class _Attempt(NamedTuple):
    manuscript: int
    day: date
    result: str
    pages: int
    charge: int
    note: str | None
    studio: str
    hold: bool


def _changed_studio_on_consecutive_days(group: list[_Attempt]) -> bool:
    studios: dict[int, set[str]] = defaultdict(set)
    for a in group:
        studios[a.day.toordinal()].add(a.studio)
    return any(studios.get(a.day.toordinal() - 1, set()) - {a.studio} for a in group)


def scans(rows: list[tuple]) -> list[int | str]:
    attempts = [
        _Attempt(mid, date.fromisoformat(day), result, pages, charge, note, studio, hold)
        for _, mid, day, result, pages, charge, note, studio, hold in rows
    ]
    manuscripts: dict[int, list[_Attempt]] = defaultdict(list)
    months: dict[tuple[int, int], list[_Attempt]] = defaultdict(list)
    daily_results: dict[date, Counter[str]] = defaultdict(Counter)
    daily_charges: Counter[tuple[int, date]] = Counter()
    studio_visits: Counter[tuple[int, str]] = Counter()
    outcomes: dict[tuple[int, date, str], set[str]] = defaultdict(set)
    studio_cost: Counter[str] = Counter()
    studio_count: Counter[str] = Counter()
    for a in attempts:
        manuscripts[a.manuscript].append(a)
        months[a.day.year, a.day.month].append(a)
        daily_results[a.day][a.result] += 1
        daily_charges[a.manuscript, a.day] += a.charge
        studio_visits[a.manuscript, a.studio] += 1
        outcomes[a.manuscript, a.day, a.studio].add(a.result)
        studio_cost[a.studio] += a.charge
        studio_count[a.studio] += 1

    results = [Counter(a.result for a in group) for group in manuscripts.values()]
    first_scan = {mid: min(a.day for a in group) for mid, group in manuscripts.items()}
    first_acceptance = {
        mid: min((a.day for a in group if a.result == "A"), default=date.max)
        for mid, group in manuscripts.items()
    }
    accepted_after_damage = sum(
        min((a.day for a in group if a.result == "D"), default=date.max)
        < max((a.day for a in group if a.result == "A"), default=date.min)
        for group in manuscripts.values()
    )
    retry_and_acceptance = {(mid, day) for (mid, day, _), codes in outcomes.items() if {"R", "A"} <= codes}
    amber_pages: Counter[str] = Counter()
    for a in attempts:
        if a.studio == "Amber":
            amber_pages[a.result] += a.pages

    return [
        sum(a.pages for a in attempts if a.studio == "Jade" and a.result == "A"),
        sum(r["D"] > 0 and r["A"] == 0 for r in results),
        "operator",
        sum(a.charge for a in attempts if a.result == "R" and a.note is None),
        sum(1 for a in attempts if a.result == "A" and a.hold),
        sum(len({a.studio for a in group}) == 3 for group in manuscripts.values()),
        "collection",
        sum(r["R"] > r["A"] for r in daily_results.values()),
        max(daily_charges.values(), default=0),
        accepted_after_damage,
        "scanner",
        sum(count - 1 for count in studio_visits.values()),
        sum(1 for a in attempts if "HOLD" in (a.note or "") and not a.hold),
        amber_pages["A"] - amber_pages["R"],
        "language",
        sum(len(group) >= 2 and all(a.hold for a in group) for group in manuscripts.values()),
        len(retry_and_acceptance),
        sum(a.charge for a in attempts if a.day == first_scan[a.manuscript]),
        "binding",
        sum(a.charge * studio_count[a.studio] > studio_cost[a.studio] for a in attempts),
        sum(_changed_studio_on_consecutive_days(group) for group in manuscripts.values()),
        sum(a.day.weekday() >= 5 for a in attempts),
        "sponsor",
        sum(r["A"] == 1 and r["R"] >= 1 and r["D"] == 0 for r in results),
        sum(
            len({a.studio for a in group}) == 3 and all(a.result != "D" for a in group)
            for group in months.values()
        ),
        sum(a.charge for a in attempts if a.day > first_acceptance[a.manuscript]),
    ]
