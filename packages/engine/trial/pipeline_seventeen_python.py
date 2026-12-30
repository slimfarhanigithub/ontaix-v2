"""Plain Python reference answers of the fifteen questions of the seventeenth pipeline study.

Every function reads the rows of the release as tuples and returns a Python int. A detail row is
(id, entity_id, day, code, quantity, cents, note, place, condition); a parent row of business 82 is
(expedition_id, expedition_day, grant_cents, biome).
"""

from collections import defaultdict
from datetime import date, timedelta

POOLS = ("Lido", "Plunge", "Shallows", "Deepend", "Splash")
LESSON_CODES = ("B", "A", "M", "P", "O")
WINDOW_FIRST_START = date(2019, 1, 1)
WINDOW_LAST_START = date(2026, 12, 2)
WINDOW_DAYS = 30


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the rows of `visible`."""
    handlers = {
        (81, 0): _bells_share_of_tower_year,
        (81, 1): _bells_tower_year_shortfall,
        (81, 2): _bells_advent_changes,
        (81, 3): _bells_held_fee_range,
        (82, 0): _seeds_later_year_packets,
        (82, 1): _seeds_best_biome_average,
        (82, 2): _seeds_best_window,
        (82, 3): _seeds_ranking_overlap,
        (83, 0): _swims_charge_band,
        (83, 1): _swims_leading_pools,
        (83, 2): _swims_repeated_dates,
        (83, 3): _swims_last_lesson_missed,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handler(visible))


def _year(day: str) -> int:
    return int(day[:4])


def _bells_share_of_tower_year(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    totals: dict[tuple[str, int], int] = defaultdict(int)
    for row in rows:
        totals[(row[7], _year(row[2]))] += row[5]
    count = 0
    for row in rows:
        if row[3] not in ("C", "R"):
            continue
        total = totals[(row[7], _year(row[2]))]
        if total > 0 and 100 * row[5] >= 15 * total:
            count += 1
    return count


def _bells_tower_year_shortfall(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    largest: dict[tuple[str, int], int] = {}
    for row in rows:
        key = (row[7], _year(row[2]))
        if key not in largest or row[4] > largest[key]:
            largest[key] = row[4]
    return sum(largest[(row[7], _year(row[2]))] - row[4] for row in rows)


def _advent_sunday(year: int) -> date:
    day = date(year, 11, 27)
    # Monday is 0 and Sunday is 6.
    return day + timedelta(days=(6 - day.weekday()) % 7)


def _bells_advent_changes(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    total = 0
    for row in rows:
        if row[3] not in ("C", "R", "B", "E"):
            continue
        day = date.fromisoformat(row[2])
        if _advent_sunday(day.year) <= day <= date(day.year, 12, 24):
            total += row[4]
    return total


def _bells_held_fee_range(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    held_fees: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        if row[8]:
            held_fees[row[7]].append(row[5])
    count = 0
    for row in rows:
        fees = held_fees.get(row[7])
        if row[8] or not fees:
            continue
        if min(fees) <= row[5] <= max(fees):
            count += 1
    return count


def _seeds_later_year_packets(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    expedition_year = {parent[0]: _year(parent[1]) for parent in parents}
    total = 0
    for row in details:
        if row[3] not in ("D", "K") or row[1] not in expedition_year:
            continue
        if _year(row[2]) > expedition_year[row[1]]:
            total += row[4]
    return total


def _seeds_best_biome_average(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    biome_of = {parent[0]: parent[3] for parent in parents}
    expeditions: dict[str, int] = defaultdict(int)
    for parent in parents:
        expeditions[parent[3]] += 1
    packets: dict[str, int] = defaultdict(int)
    for row in details:
        if row[3] == "K" and row[1] in biome_of:
            packets[biome_of[row[1]]] += row[4]
    values = [packets[biome] // count for biome, count in expeditions.items()]
    return max(values) if values else 0


def _seeds_best_window(visible: tuple[list[tuple], ...]) -> int:
    _parents, details = visible
    per_day: dict[int, int] = defaultdict(int)
    for row in details:
        if row[3] == "K":
            per_day[date.fromisoformat(row[2]).toordinal()] += row[4]
    first = WINDOW_FIRST_START.toordinal()
    last = WINDOW_LAST_START.toordinal()
    window = sum(per_day.get(first + offset, 0) for offset in range(WINDOW_DAYS))
    best = window
    for start in range(first + 1, last + 1):
        window += per_day.get(start + WINDOW_DAYS - 1, 0) - per_day.get(start - 1, 0)
        best = max(best, window)
    return best


def _seeds_ranking_overlap(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    grant = {parent[0]: parent[2] for parent in parents}
    storage = dict.fromkeys(grant, 0)
    for row in details:
        if row[1] in storage:
            storage[row[1]] += row[5]
    by_grant = sorted(grant, key=lambda expedition: (-grant[expedition], expedition))[:10]
    by_storage = sorted(storage, key=lambda expedition: (-storage[expedition], expedition))[:10]
    return sum(grant[expedition] for expedition in set(by_grant) & set(by_storage))


def _swims_charge_band(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    return sum(min(max(row[5], 1000), 10000) - 1000 for row in rows if row[3] in ("A", "P"))


def _swims_leading_pools(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    laps: dict[tuple[str, str], int] = defaultdict(int)
    for row in rows:
        laps[(row[3], row[7])] += row[4]
    leaders: set[str] = set()
    for code in LESSON_CODES:
        sums = {pool: laps.get((code, pool), 0) for pool in POOLS}
        top = max(sums.values())
        leaders.update(pool for pool, value in sums.items() if value == top)
    return len(leaders)


def _swims_repeated_dates(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    years: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        years[row[2][5:10]].add(row[2][:4])
    return sum(1 for seen in years.values() if len(seen) >= 2)


def _swims_last_lesson_missed(visible: tuple[list[tuple], ...]) -> int:
    (rows,) = visible
    last: dict[int, tuple] = {}
    for row in rows:
        current = last.get(row[1])
        if current is None or (row[2], row[0]) > (current[2], current[0]):
            last[row[1]] = row
    kept = {swimmer for swimmer, row in last.items() if row[3] in ("M", "O")}
    return sum(row[5] for row in rows if row[1] in kept)
