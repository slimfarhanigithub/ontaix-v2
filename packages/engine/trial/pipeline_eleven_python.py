"""Plain Python reference answers of the seventh multistage study, computed over the visible tuples."""

from collections import Counter, defaultdict

ARENAS = ("Glacier", "Frost", "Aurora", "Boreal")
COUNTIES = ("Avonshire", "Brackley", "Cresswell", "Dunholme")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the integer answer of question `index` of business `domain` on the visible rows."""
    handlers = {
        (63, 0): _ice_lower_median_skaters,
        (63, 1): _ice_dominated_arenas,
        (63, 2): _ice_busy_club_day_skaters,
        (63, 3): _ice_away_from_home_cents,
        (64, 0): _harbour_moored_crew_cents,
        (64, 1): _harbour_counties_complete_over_idle,
        (64, 2): _harbour_multi_marina_days,
        (64, 3): _harbour_dues_away_from_holds,
        (65, 0): _piano_mode_string_count,
        (65, 1): _piano_largest_home_count,
        (65, 2): _piano_winter_minus_summer,
        (65, 3): _piano_pianos_above_median,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handler(visible))


def _lower_median(values: list[int]) -> int:
    """Return the value at 1-based position ceil(n/2) of the sorted values, or 0 when empty."""
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[(len(ordered) + 1) // 2 - 1]


def _ice_lower_median_skaters(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    counts = [row[4] for row in details if row[3] == "O" and row[7] == "Aurora" and row[5] >= 5000]
    return _lower_median(counts)


def _ice_dominated_arenas(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    totals: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for row in details:
        if row[3] == "H":
            totals[row[7]][row[1]] += row[5]
    dominated = 0
    for arena in ARENAS:
        kept = sorted((total for total in totals.get(arena, {}).values() if total > 0), reverse=True)
        if len(kept) >= 2 and kept[0] >= 2 * kept[1]:
            dominated += 1
    return dominated


def _ice_busy_club_day_skaters(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    groups: dict[tuple[int, str], list[int]] = defaultdict(list)
    for row in details:
        if row[3] != "N":
            groups[(row[1], row[2])].append(row[4])
    return sum(sum(counts) for counts in groups.values() if len(counts) >= 2)


def _ice_away_from_home_cents(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    totals: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in details:
        totals[row[1]][row[7]] += row[5]
    result = 0
    for by_arena in totals.values():
        top = max(by_arena.values())
        leaders = [arena for arena, total in by_arena.items() if total == top]
        if len(leaders) != 1:
            continue
        result += sum(total for arena, total in by_arena.items() if arena != leaders[0])
    return result


def _harbour_moored_crew_cents(visible: tuple[list[tuple], ...]) -> int:
    _, calls = visible
    return sum(
        row[5] * row[4]
        for row in calls
        if row[3] == "M" and row[7] in ("Puffin", "Gannet") and not row[8] and 3 <= row[4] <= 8
    )


def _harbour_counties_complete_over_idle(visible: tuple[list[tuple], ...]) -> int:
    leases, calls = visible
    marinas_of: dict[int, set[str]] = defaultdict(set)
    for row in calls:
        marinas_of[row[1]].add(row[7])
    complete: Counter[str] = Counter()
    idle: Counter[str] = Counter()
    for lease_id, _, _, county in leases:
        marinas = marinas_of.get(lease_id, set())
        if not marinas:
            idle[county] += 1
        elif {"Gannet", "Puffin", "Cormorant"} <= marinas:
            complete[county] += 1
    return sum(1 for county in COUNTIES if complete[county] > idle[county])


def _harbour_multi_marina_days(visible: tuple[list[tuple], ...]) -> int:
    _, calls = visible
    marinas_of: dict[tuple[int, str], set[str]] = defaultdict(set)
    for row in calls:
        marinas_of[(row[1], row[2])].add(row[7])
    return sum(1 for marinas in marinas_of.values() if len(marinas) >= 2)


def _harbour_dues_away_from_holds(visible: tuple[list[tuple], ...]) -> int:
    _, calls = visible
    held_marinas: dict[int, set[str]] = defaultdict(set)
    for row in calls:
        if row[8]:
            held_marinas[row[1]].add(row[7])
    return sum(row[5] for row in calls if row[1] in held_marinas and row[7] not in held_marinas[row[1]])


def _piano_mode_string_count(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    counts = Counter(
        row[4] for row in details if row[3] == "T" and row[7] in ("Allegro", "Vivace") and row[5] >= 8000
    )
    if not counts:
        return 0
    top = max(counts.values())
    return min(value for value, count in counts.items() if count == top)


def _piano_largest_home_count(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    rows_of: dict[int, Counter[str]] = defaultdict(Counter)
    for row in details:
        rows_of[row[1]][row[7]] += 1
    homes: Counter[str] = Counter()
    for by_studio in rows_of.values():
        top = max(by_studio.values())
        homes[min(studio for studio, count in by_studio.items() if count == top)] += 1
    return max(homes.values(), default=0)


def _piano_winter_minus_summer(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    difference = 0
    for row in details:
        if row[3] in ("T", "V"):
            month = int(row[2][5:7])
            difference += 1 if month >= 10 or month <= 3 else -1
    return difference


def _piano_pianos_above_median(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    tuned = [row for row in details if row[3] == "T"]
    if not tuned:
        return 0
    median = _lower_median([row[5] for row in tuned])
    balance: dict[int, int] = defaultdict(int)
    for row in tuned:
        balance[row[1]] += 1 if row[5] > median else -1
    return sum(1 for value in balance.values() if value > 0)
