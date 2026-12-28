"""Plain Python reference answers for the four numeric questions of businesses 57, 58 and 59."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

LAUNDRIES = ("Alder", "Briar", "Cobble", "Dunmore")
REGIONS = ("Eastgate", "Millbrook", "Southfield", "Westcliff")
ATELIERS = ("Linnet", "Wren", "Plover", "Siskin", "Finch")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of question `index` of business `domain` on `visible`."""
    handlers = {
        (57, 0): _laundry_excess_above_threshold,
        (57, 1): _laundry_dominant_load_washers,
        (57, 2): _laundry_early_month_pairs,
        (57, 3): _laundry_rewashes_after_first_damage,
        (58, 0): _removal_cost_per_box,
        (58, 1): _removal_same_rank_regions,
        (58, 2): _removal_monthly_rises,
        (58, 3): _removal_top_job_boxes,
        (59, 0): _alteration_sewn_garments_in_range,
        (59, 1): _alteration_fitted_lead,
        (59, 2): _alteration_full_months,
        (59, 3): _alteration_unnoted_fee_of_shared_garments,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown domain {domain!r} or index {index!r}")
    return int(handler(visible))


def _laundry_excess_above_threshold(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    total = 0
    for _, _, _, code, _, cents, _, place, _ in details:
        if code == "W" and place in ("Alder", "Briar") and cents > 4000:
            total += cents - 4000
    return total


def _laundry_dominant_load_washers(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    charges: dict[int, list[int]] = defaultdict(list)
    for _, washer, _, _, _, cents, _, place, _ in details:
        if place in LAUNDRIES:
            charges[washer].append(cents)
    count = 0
    for values in charges.values():
        largest = max(values)
        if largest > sum(values) - largest:
            count += 1
    return count


def _laundry_early_month_pairs(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    pairs: set[tuple[int, int, int]] = set()
    for _, washer, day, code, _, _, _, place, _ in details:
        moment = date.fromisoformat(day)
        if code in ("W", "P") and place in LAUNDRIES and moment.day <= 15:
            pairs.add((washer, moment.year, moment.month))
    return len(pairs)


def _laundry_rewashes_after_first_damage(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    rows = [row for row in details if row[7] in LAUNDRIES]
    first_damage: dict[int, date] = {}
    for _, washer, day, code, _, _, _, _, _ in rows:
        if code == "D":
            moment = date.fromisoformat(day)
            if washer not in first_damage or moment < first_damage[washer]:
                first_damage[washer] = moment
    count = 0
    for _, washer, day, code, _, _, _, _, _ in rows:
        if code == "R" and washer in first_damage and date.fromisoformat(day) > first_damage[washer]:
            count += 1
    return count


def _removal_cost_per_box(visible: tuple[list[tuple], ...]) -> int:
    _, trips = visible
    cents_total = 0
    boxes_total = 0
    for _, _, _, code, boxes, cents, _, depot, _ in trips:
        if depot == "Quarry" and code == "U" and 1 <= boxes <= 40:
            cents_total += cents
            boxes_total += boxes
    if boxes_total == 0:
        return 0
    # Floor division rounds toward the lower number, also for a negative total.
    return cents_total // boxes_total


def _removal_same_rank_regions(visible: tuple[list[tuple], ...]) -> int:
    jobs, trips = visible
    quotes = dict.fromkeys(REGIONS, 0)
    boxes = dict.fromkeys(REGIONS, 0)
    region_of_job: dict[int, str] = {}
    for job_id, _, quote, area in jobs:
        if area in quotes:
            quotes[area] += quote
            region_of_job[job_id] = area
    for _, job_id, _, _, box_count, _, _, _, _ in trips:
        area = region_of_job.get(job_id)
        if area is not None:
            boxes[area] += box_count
    by_quote = sorted(REGIONS, key=lambda region: (-quotes[region], region))
    by_boxes = sorted(REGIONS, key=lambda region: (-boxes[region], region))
    return sum(1 for first, second in zip(by_quote, by_boxes, strict=True) if first == second)


def _removal_monthly_rises(visible: tuple[list[tuple], ...]) -> int:
    _, trips = visible
    totals: dict[tuple[int, int], int] = defaultdict(int)
    for _, _, day, code, box_count, _, _, _, _ in trips:
        if code == "U":
            moment = date.fromisoformat(day)
            totals[(moment.year, moment.month)] += box_count
    if not totals:
        return 0
    first = min(totals)
    last = max(totals)
    months = []
    year, month = first
    while (year, month) <= last:
        months.append((year, month))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    rises = 0
    for previous, current in zip(months, months[1:], strict=False):
        if totals.get(current, 0) > totals.get(previous, 0):
            rises += 1
    return rises


def _removal_top_job_boxes(visible: tuple[list[tuple], ...]) -> int:
    jobs, trips = visible
    ordered = sorted(jobs, key=lambda job: (-job[2], job[0]))
    selected = {job[0] for job in ordered[:10]}
    total = 0
    for _, job_id, _, _, box_count, _, _, _, held in trips:
        if job_id in selected and not held:
            total += box_count
    return total


def _alteration_sewn_garments_in_range(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    fees: dict[int, int] = defaultdict(int)
    for _, garment, _, code, _, cents, _, place, _ in details:
        if code == "W" and place in ATELIERS:
            fees[garment] += cents
    return sum(1 for total in fees.values() if 5000 <= total <= 20000)


def _alteration_fitted_lead(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    garments: dict[str, set[int]] = {atelier: set() for atelier in ATELIERS}
    for _, garment, _, code, _, _, _, place, _ in details:
        if code == "F" and place in garments:
            garments[place].add(garment)
    counts = sorted((len(found) for found in garments.values()), reverse=True)
    return counts[0] - counts[1]


def _alteration_full_months(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    places: dict[tuple[int, int], set[str]] = defaultdict(set)
    for _, _, day, _, _, _, _, place, _ in details:
        if place in ATELIERS:
            moment = date.fromisoformat(day)
            places[(moment.year, moment.month)].add(place)
    return sum(1 for found in places.values() if len(found) == len(ATELIERS))


def _alteration_unnoted_fee_of_shared_garments(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    rows = [row for row in details if row[7] in ATELIERS]
    places: dict[int, set[str]] = defaultdict(set)
    for _, garment, _, _, _, _, _, place, _ in rows:
        places[garment].add(place)
    shared = {garment for garment, found in places.items() if len(found) >= 2}
    total = 0
    for _, garment, _, _, _, cents, _, _, unnoted in rows:
        if garment in shared and unnoted:
            total += cents
    return total
