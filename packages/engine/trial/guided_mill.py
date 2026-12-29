"""Reference answers for the production posting questions."""

from collections import Counter, defaultdict
from datetime import date
from typing import NamedTuple


class _Posting(NamedTuple):
    posting_id: int
    batch_id: int
    production_day: str
    activity: str
    sheet_count: int
    cost_cents: int
    note: str | None
    mill: str
    verified_condition: bool


def _longest_run(days: set[str]) -> int:
    previous = None
    length = longest = 0
    for day in sorted(days):
        current = date.fromisoformat(day)
        length = length + 1 if previous and (current - previous).days == 1 else 1
        longest = max(longest, length)
        previous = current
    return longest


def mill(rows: list[tuple]) -> list[int | str]:
    """Return one integer or unavailable attribute name per question, in order."""
    postings = [_Posting(*row) for row in rows]
    batches = defaultdict(list)
    inspecting_mills = defaultdict(set)
    birch_costs = Counter()
    scrap_difference = Counter()
    ash_days = set()
    daily_peak = Counter()
    latest_day = max((p.production_day for p in postings), default=None)

    for p in postings:
        day = p.production_day
        batches[p.batch_id].append(p)
        if p.mill == "Birch":
            birch_costs[day] += p.cost_cents
        if p.activity == "I":
            inspecting_mills[day].add(p.mill)
        elif p.activity == "P":
            daily_peak[day] = max(daily_peak[day], p.sheet_count)
            if p.mill == "Ash":
                ash_days.add(day)
        elif p.activity == "S":
            if p.mill == "Lake":
                scrap_difference[day] += p.sheet_count
            elif p.mill == "Ash":
                scrap_difference[day] -= p.sheet_count

    held_batches = scrap_after_inspection = multiple_producers = 0
    peak_inspection = opening_cost = all_activities_without_hold = 0
    new_holds = high_scrap = lake_inspection_without_production = 0
    different_endpoints = repeat_scrap = first_hold_day_cost = 0
    excess_inspection = same_day_pairs = inspected_after_production = 0
    week_span = sheets_after_scrap = 0

    for batch in batches.values():
        batch.sort(key=lambda p: (p.production_day, p.posting_id))
        first, last = batch[0], batch[-1]
        opening_cost += first.cost_cents
        different_endpoints += first.mill != last.mill
        start = date.fromisoformat(first.production_day)
        end = date.fromisoformat(last.production_day)
        week_span += (end - start).days >= 7

        for previous, current in zip(batch, batch[1:], strict=False):
            if current.verified_condition and not previous.verified_condition:
                new_holds += 1
            if previous.activity == "S":
                sheets_after_scrap += current.sheet_count

        held_day = next((p.production_day for p in batch if p.verified_condition), None)
        if held_day is not None:
            held_batches += 1
            first_hold_day_cost += sum(p.cost_cents for p in batch if p.production_day == held_day)
        elif {p.activity for p in batch} == {"P", "I", "S"}:
            all_activities_without_hold += 1

        totals = Counter()
        inspections = Counter()
        scrap_events = Counter()
        first_produced = {}
        production_dates = set()
        inspection_dates = set()
        for p in batch:
            day = p.production_day
            totals[p.activity] += p.sheet_count
            if p.activity == "P":
                first_produced.setdefault(p.mill, day)
                production_dates.add((p.mill, day))
            elif p.activity == "I":
                inspections[day] += p.sheet_count
                inspection_dates.add((p.mill, day))
                if p.mill in first_produced and first_produced[p.mill] < day:
                    inspected_after_production += 1
            elif p.activity == "S":
                scrap_events[p.mill, day] += 1

        if inspections:
            first_inspection = min(inspections)
            scrap_after_inspection += sum(
                p.sheet_count for p in batch if p.activity == "S" and p.production_day > first_inspection
            )
            peak_inspection = max(peak_inspection, max(inspections.values()))
        multiple_producers += len(first_produced) > 1
        if totals["P"] > 0 and 20 * totals["S"] >= totals["P"]:
            high_scrap += 1
        if "Lake" not in first_produced and any(m == "Lake" for m, _ in inspection_dates):
            lake_inspection_without_production += 1
        repeat_scrap += any(count >= 2 for count in scrap_events.values())
        excess_inspection += totals["I"] > totals["P"]
        same_day_pairs += len({m for m, _ in production_dates & inspection_dates})

    return [
        sum(p.sheet_count for p in postings if p.mill == "Ash" and p.activity == "P"),
        held_batches,
        sum(p.cost_cents for p in postings if p.mill == "Lake"),
        "machine",
        sum({"Ash", "Lake", "Birch"} <= mills for mills in inspecting_mills.values()),
        sum(p.activity == "S" and p.cost_cents > 0 and p.sheet_count == 0 for p in postings),
        scrap_after_inspection,
        "stone",
        multiple_producers,
        peak_inspection,
        "supplier",
        opening_cost,
        sum(cost < 0 for cost in birch_costs.values()),
        all_activities_without_hold,
        "shift",
        new_holds,
        sum(p.sheet_count for p in postings if p.activity == "P")
        - sum(p.sheet_count for p in postings if p.activity == "S"),
        high_scrap,
        "customer",
        sum(-p.cost_cents for p in postings if p.activity == "P" and p.cost_cents < 0),
        lake_inspection_without_production,
        different_endpoints,
        sum(difference > 0 for difference in scrap_difference.values()),
        _longest_run(ash_days),
        "grade",
        sum(bool(p.note) and not p.verified_condition for p in postings),
        repeat_scrap,
        sum(p.sheet_count for p in postings if p.production_day == latest_day and p.activity == "P"),
        first_hold_day_cost,
        "westport",
        excess_inspection,
        same_day_pairs,
        sum(daily_peak.values()),
        sum(p.verified_condition and p.note == "HOLD" for p in postings),
        inspected_after_production,
        "operator",
        week_span,
        sheets_after_scrap,
    ]
