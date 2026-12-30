"""Plain Python reference answers of the fifteen questions of the sixteenth pipeline study.

Each question of index 0 to 3 of businesses 78, 79 and 80 is computed directly over the visible tuples.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

TRAM_STOPS = ("Tanner", "Weaver", "Cooper", "Fletcher")
VALLEYS = ("Allendale", "Bowmont", "Coquet", "Derwent")
SHEDS = ("Hilltop", "Lowfold", "Sheepwash")
BRANCHES = ("Northgate", "Southgate", "Eastgate", "Westgate", "Riverside")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact whole-number answer of one question on one population."""
    if domain == 78:
        rows = [row for row in visible[0] if row[7] in TRAM_STOPS]
        handlers = {0: _tram_0, 1: _tram_1, 2: _tram_2, 3: _tram_3}
        if index not in handlers:
            raise ValueError(f"unknown index {index} for domain {domain}")
        return int(handlers[index](rows))
    if domain == 79:
        parents = [row for row in visible[0] if row[3] in VALLEYS]
        details = [row for row in visible[1] if row[7] in SHEDS]
        handlers = {0: _sheep_0, 1: _sheep_1, 2: _sheep_2, 3: _sheep_3}
        if index not in handlers:
            raise ValueError(f"unknown index {index} for domain {domain}")
        return int(handlers[index](parents, details))
    if domain == 80:
        rows = [row for row in visible[0] if row[7] in BRANCHES]
        handlers = {0: _loan_0, 1: _loan_1, 2: _loan_2, 3: _loan_3}
        if index not in handlers:
            raise ValueError(f"unknown index {index} for domain {domain}")
        return int(handlers[index](rows))
    raise ValueError(f"unknown domain {domain}")


def _tram_0(rows: list[tuple]) -> int:
    """Sum the takings of departures within 3 riders of their tramcar's largest rider count."""
    largest: dict[int, int] = {}
    for row in rows:
        tramcar, riders = row[1], row[4]
        if tramcar not in largest or riders > largest[tramcar]:
            largest[tramcar] = riders
    return sum(row[5] for row in rows if row[4] >= largest[row[1]] - 3)


def _tram_1(rows: list[tuple]) -> int:
    """Count departures whose rider count beats every earlier departure of the same stop."""
    by_stop: dict[str, list[tuple]] = defaultdict(list)
    for row in rows:
        by_stop[row[7]].append(row)
    records = 0
    for stop_rows in by_stop.values():
        best: int | None = None
        for row in sorted(stop_rows, key=lambda item: (item[2], item[0])):
            if best is None or row[4] > best:
                records += 1
                best = row[4]
    return records


def _tram_2(rows: list[tuple]) -> int:
    """Sum the rider counts of each stop's last departure day in each calendar month."""
    last_day: dict[tuple[str, str], str] = {}
    for row in rows:
        key = (row[7], row[2][:7])
        if key not in last_day or row[2] > last_day[key]:
            last_day[key] = row[2]
    return sum(row[4] for row in rows if last_day[(row[7], row[2][:7])] == row[2])


def _tram_3(rows: list[tuple]) -> int:
    """Sum the takings of each leading tramcar at the stops it does not lead."""
    totals: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for row in rows:
        totals[row[7]][row[1]] += row[4]
    leader_of: dict[str, int] = {}
    for stop, per_tramcar in totals.items():
        leader_of[stop] = min(per_tramcar, key=lambda tramcar: (-per_tramcar[tramcar], tramcar))
    leaders = set(leader_of.values())
    return sum(row[5] for row in rows if row[1] in leaders and leader_of.get(row[7]) != row[1])


def _sheep_0(parents: list[tuple], details: list[tuple]) -> int:
    """Sum the wool value of non-rejected shearings in the date window with a fleece count divisible by 5."""
    return sum(
        row[5]
        for row in details
        if row[3] in ("P", "S", "G", "B") and "2021-03-01" <= row[2] <= "2025-10-31" and row[4] % 5 == 0
    )


def _sheep_1(parents: list[tuple], details: list[tuple]) -> int:
    """Sum over the valleys the absolute gap of Shorn and Graded fleeces between Sheepwash and Lowfold."""
    valley_of = {row[0]: row[3] for row in parents}
    sheepwash: dict[str, int] = defaultdict(int)
    lowfold: dict[str, int] = defaultdict(int)
    for row in details:
        if row[3] not in ("S", "G") or row[1] not in valley_of:
            continue
        valley = valley_of[row[1]]
        if row[7] == "Sheepwash":
            sheepwash[valley] += row[4]
        elif row[7] == "Lowfold":
            lowfold[valley] += row[4]
    return sum(abs(sheepwash[valley] - lowfold[valley]) for valley in VALLEYS)


def _sheep_2(parents: list[tuple], details: list[tuple]) -> int:
    """Return the peak number of flocks whose closed active periods share one calendar day."""
    bounds: dict[int, list[str]] = {row[0]: [row[1], row[1]] for row in parents}
    for row in details:
        span = bounds.get(row[1])
        if span is None:
            continue
        span[0] = min(span[0], row[2])
        span[1] = max(span[1], row[2])
    events: list[tuple[date, int]] = []
    for start, end in bounds.values():
        events.append((date.fromisoformat(start), 1))
        events.append((date.fromisoformat(end) + timedelta(days=1), -1))
    events.sort(key=lambda event: (event[0], event[1]))
    current = 0
    peak = 0
    for _, step in events:
        current += step
        peak = max(peak, current)
    return peak


def _sheep_3(parents: list[tuple], details: list[tuple]) -> int:
    """Sum the Shorn and Baled wool value of flocks grazing at least half the top unchecked flock's amount."""
    grazing = {row[0]: row[2] for row in parents}
    unchecked = {row[1] for row in details if row[8] and row[1] in grazing}
    if not unchecked:
        return 0
    top = max(grazing[flock] for flock in unchecked)
    chosen = {flock for flock, amount in grazing.items() if 2 * amount >= top}
    return sum(row[5] for row in details if row[3] in ("S", "B") and row[1] in chosen)


def _loan_0(rows: list[tuple]) -> int:
    """Sum the twelve largest signed fines of Overdue and Lost loans in the date window."""
    fines = sorted(
        (row[5] for row in rows if row[3] in ("O", "L") and "2020-07-01" <= row[2] <= "2025-06-30"),
        reverse=True,
    )
    return sum(fines[:12])


def _loan_1(rows: list[tuple]) -> int:
    """Sum over the branches the absolute difference of their Issued and Returned volume ranks."""
    issued: dict[str, int] = defaultdict(int)
    returned: dict[str, int] = defaultdict(int)
    for row in rows:
        if row[3] == "I":
            issued[row[7]] += row[4]
        elif row[3] == "R":
            returned[row[7]] += row[4]
    rank_issued = _ranks(issued)
    rank_returned = _ranks(returned)
    return sum(abs(rank_issued[branch] - rank_returned[branch]) for branch in BRANCHES)


def _ranks(totals: dict[str, int]) -> dict[str, int]:
    """Rank the five branches by descending total, ties by ascending branch name."""
    ordered = sorted(BRANCHES, key=lambda branch: (-totals[branch], branch))
    return {branch: position + 1 for position, branch in enumerate(ordered)}


def _loan_2(rows: list[tuple]) -> int:
    """Return the winter year 2019 to 2027 with the largest Issued and Renewed volumes, earliest on a tie."""
    totals = {year: 0 for year in range(2019, 2028)}
    for row in rows:
        if row[3] not in ("I", "N"):
            continue
        year, month = int(row[2][:4]), int(row[2][5:7])
        if month in (1, 2):
            winter = year
        elif month == 12:
            winter = year + 1
        else:
            continue
        if winter in totals:
            totals[winter] += row[4]
    return min(totals, key=lambda year: (-totals[year], year))


def _loan_3(rows: list[tuple]) -> int:
    """Sum the Overdue fines of other cards at the branches of the cards with the most Lost loans."""
    lost: dict[int, int] = defaultdict(int)
    for row in rows:
        if row[3] == "L":
            lost[row[1]] += 1
    if not lost:
        return 0
    most = max(lost.values())
    cards = {card for card, count in lost.items() if count == most}
    branches = {row[7] for row in rows if row[3] == "L" and row[1] in cards}
    return sum(row[5] for row in rows if row[3] == "O" and row[7] in branches and row[1] not in cards)
