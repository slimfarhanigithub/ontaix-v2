"""Plain Python reference answers of the fifteen questions of the fourteenth multistage study.

Each answer reads only the visible rows of one business and returns a Python int. No answer depends on
the order of the rows.
"""

from collections import Counter, defaultdict
from datetime import date, timedelta
from math import isqrt

AUDITORIUMS = ("Odeum", "Regal", "Lyric", "Palace")
DOMES = ("Kepler", "Halley", "Herschel")
PROGRAMMES = ("Galactic", "Stellar", "Planetary", "Cosmology")
CHESS_HALLS = ("Ruy", "Sicilian", "Caro", "Petrov", "Nimzo")

ID, ENTITY, DAY, CODE, QUANTITY, CENTS, NOTE, PLACE, CONDITION = range(9)


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the visible rows."""
    handlers = _HANDLERS.get(domain)
    if handlers is None or index not in handlers:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handlers[index](visible))


def _details(visible: tuple[list[tuple], ...], places: tuple[str, ...]) -> list[tuple]:
    return [row for row in visible[-1] if row[PLACE] in places]


def _parents(visible: tuple[list[tuple], ...]) -> dict[int, tuple]:
    return {row[0]: row for row in visible[0] if row[3] in PROGRAMMES}


def _observations(visible: tuple[list[tuple], ...]) -> list[tuple]:
    parents = _parents(visible)
    return [row for row in _details(visible, DOMES) if row[ENTITY] in parents]


def _film_0(visible: tuple[list[tuple], ...]) -> int:
    rows = _details(visible, AUDITORIUMS)
    return sum(row[QUANTITY] for row in rows if (row[CENTS] < 0) != bool(row[CONDITION]))


def _film_1(visible: tuple[list[tuple], ...]) -> int:
    seats: dict[str, list[int]] = {place: [] for place in AUDITORIUMS}
    for row in _details(visible, AUDITORIUMS):
        if row[CODE] == "S":
            seats[row[PLACE]].append(row[QUANTITY])
    spreads = []
    for values in seats.values():
        n = len(values)
        if n < 2:
            spreads.append(0)
            continue
        # Population variance is scaled / n**2; floor(sqrt(scaled) / n) == isqrt(scaled) // n.
        scaled = n * sum(v * v for v in values) - sum(values) ** 2
        spreads.append(isqrt(scaled) // n)
    return max(spreads) - min(spreads)


def _film_2(visible: tuple[list[tuple], ...]) -> int:
    total = 0
    for row in _details(visible, AUDITORIUMS):
        if row[CODE] == "O":
            day = date.fromisoformat(row[DAY])
            start = date(day.year, 3 * ((day.month - 1) // 3) + 1, 1)
            total += (day - start).days + 1
    return total


def _film_3(visible: tuple[list[tuple], ...]) -> int:
    rows = _details(visible, AUDITORIUMS)
    largest: dict[str, int] = {}
    for row in rows:
        if row[CODE] == "S":
            place = row[PLACE]
            largest[place] = max(largest.get(place, row[CENTS]), row[CENTS])
    if not largest:
        return 0
    threshold = min(largest.values())
    return sum(row[QUANTITY] for row in rows if row[CENTS] >= threshold)


def _telescope_0(visible: tuple[list[tuple], ...]) -> int:
    counts = Counter(
        row[ENTITY] for row in _observations(visible) if row[CODE] in ("E", "C") and row[QUANTITY] >= 2
    )
    return sum(n * (n - 1) // 2 for n in counts.values())


def _telescope_1(visible: tuple[list[tuple], ...]) -> int:
    sets: dict[str, set[int]] = {dome: set() for dome in DOMES}
    for row in _observations(visible):
        if row[CODE] == "C":
            sets[row[PLACE]].add(row[ENTITY])
    pairs = (("Kepler", "Halley"), ("Kepler", "Herschel"), ("Halley", "Herschel"))
    return sum(len(sets[a] ^ sets[b]) for a, b in pairs)


def _telescope_2(visible: tuple[list[tuple], ...]) -> int:
    parents = _parents(visible)
    latest: dict[int, date] = {}
    for row in _observations(visible):
        if row[CODE] == "E":
            day = date.fromisoformat(row[DAY])
            proposal = row[ENTITY]
            if proposal not in latest or day > latest[proposal]:
                latest[proposal] = day
    days: set[date] = set()
    for proposal, last in latest.items():
        accepted = date.fromisoformat(parents[proposal][1])
        first, end = min(accepted, last), max(accepted, last)
        days.update(first + timedelta(days=k) for k in range((end - first).days + 1))
    return len(days)


def _telescope_3(visible: tuple[list[tuple], ...]) -> int:
    parents = _parents(visible)
    observations = _observations(visible)
    calibrated = {row[ENTITY] for row in observations if row[CODE] == "C"}
    earliest: dict[str, tuple[str, int]] = {}
    for proposal in calibrated:
        _, day, _, programme = parents[proposal]
        key = (day, proposal)
        if programme not in earliest or key < earliest[programme]:
            earliest[programme] = key
    picked = {proposal for _, proposal in earliest.values()}
    return sum(row[QUANTITY] for row in observations if row[ENTITY] in picked)


def _tournament_0(visible: tuple[list[tuple], ...]) -> int:
    groups = Counter(
        (row[PLACE], row[QUANTITY]) for row in _details(visible, CHESS_HALLS) if row[QUANTITY] >= 40
    )
    return sum(n for n in groups.values() if n >= 2)


def _tournament_1(visible: tuple[list[tuple], ...]) -> int:
    years: dict[int, set[str]] = defaultdict(set)
    halls: dict[int, set[str]] = defaultdict(set)
    for row in _details(visible, CHESS_HALLS):
        years[row[ENTITY]].add(row[DAY][:4])
        halls[row[ENTITY]].add(row[PLACE])
    return sum(1 for player in years if len(years[player]) > len(halls[player]))


def _tournament_2(visible: tuple[list[tuple], ...]) -> int:
    totals: Counter[tuple[int, int]] = Counter()
    for row in _details(visible, CHESS_HALLS):
        day = date.fromisoformat(row[DAY])
        totals[(day.year, day.month)] += row[CENTS]
    result = 0
    for year in range(2019, 2027):
        best_month = 1
        for month in range(2, 13):
            if totals[(year, month)] > totals[(year, best_month)]:
                best_month = month
        result += best_month
    return result


def _tournament_3(visible: tuple[list[tuple], ...]) -> int:
    rows = _details(visible, CHESS_HALLS)
    first_win: dict[int, str] = {}
    for row in rows:
        if row[CODE] == "W":
            player = row[ENTITY]
            if player not in first_win or row[DAY] < first_win[player]:
                first_win[player] = row[DAY]
    if not first_win:
        return 0
    year_of = {player: int(day[:4]) for player, day in first_win.items()}
    counts = Counter(year_of.values())
    chosen = min(counts, key=lambda year: (-counts[year], year))
    group = {player for player, year in year_of.items() if year == chosen}
    return sum(row[CENTS] for row in rows if row[ENTITY] in group)


_HANDLERS = {
    84: {0: _film_0, 1: _film_1, 2: _film_2, 3: _film_3},
    85: {0: _telescope_0, 1: _telescope_1, 2: _telescope_2, 3: _telescope_3},
    86: {0: _tournament_0, 1: _tournament_1, 2: _tournament_2, 3: _tournament_3},
}
