from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby, pairwise
from typing import NamedTuple


class _Stop(NamedTuple):
    stop_id: int
    bin_id: int
    stop_day: str
    outcome: str
    kilograms: int
    fee_cents: int
    note: str | None
    district: str
    verified_condition: bool


def bins(rows: list[tuple]) -> list[int | str]:
    stops = [_Stop(*row) for row in rows]
    history = defaultdict(list)
    emptied_districts = defaultdict(set)
    dates_by_month = defaultdict(set)
    blocked_bins = defaultdict(set)
    daily_fees = Counter()
    district_fees = Counter()
    district_counts = Counter()

    for stop in stops:
        history[stop.bin_id].append(stop)
        dates_by_month[stop.bin_id, stop.stop_day[:7]].add(stop.stop_day)
        daily_fees[stop.district, stop.stop_day] += stop.fee_cents
        district_fees[stop.district] += stop.fee_cents
        district_counts[stop.district] += 1
        if stop.outcome == "E":
            emptied_districts[stop.stop_day].add(stop.district)
        elif stop.outcome == "B":
            blocked_bins[stop.district, stop.stop_day].add(stop.bin_id)

    daily_peaks = {}
    for (district, _), total in daily_fees.items():
        daily_peaks[district] = max(total, daily_peaks.get(district, total))

    blocked_never_emptied = 0
    latest_blocked = 0
    more_blocks = 0
    immediate_recoveries = 0
    skip_streaks = 0
    elapsed_days = 0
    recovered_in_week = 0
    fees_before_emptying = 0

    for visits in history.values():
        visits.sort(key=lambda s: (s.stop_day, s.stop_id))
        outcomes = [s.outcome for s in visits]
        counts = Counter(outcomes)
        blocked_never_emptied += counts["B"] > 0 and counts["E"] == 0
        latest_blocked += outcomes[-1] == "B"
        more_blocks += counts["B"] > counts["E"]
        immediate_recoveries += sum(pair == ("B", "E") for pair in pairwise(outcomes))
        skip_streaks += any(code == "S" and len(list(run)) >= 3 for code, run in groupby(outcomes))

        if not counts["E"]:
            continue
        empty_days = [date.fromisoformat(s.stop_day).toordinal() for s in visits if s.outcome == "E"]
        elapsed_days += empty_days[-1] - empty_days[0]
        fees_before_emptying += sum(s.fee_cents for s in visits[: outcomes.index("E")])
        for stop in visits:
            if stop.outcome == "B":
                day = date.fromisoformat(stop.stop_day).toordinal()
                next_index = bisect_right(empty_days, day)
                if next_index < len(empty_days) and empty_days[next_index] <= day + 7:
                    recovered_in_week += 1

    ridge_fees = Counter()
    for stop in stops:
        if stop.district == "Ridge":
            ridge_fees[stop.outcome] += stop.fee_cents

    return [
        len(stops),
        len({s.bin_id for s in stops if s.district == "Docks" and s.outcome == "B"}),
        sum(s.fee_cents for s in stops if s.district == "Orchard" and s.outcome == "E"),
        "capacity",
        sum(s.verified_condition for s in stops if s.outcome == "S"),
        sum(s.kilograms for s in stops if s.outcome == "E" and s.fee_cents == 0),
        sum(len(districts) == 3 for districts in emptied_districts.values()),
        "truck",
        blocked_never_emptied,
        ridge_fees["B"] - ridge_fees["S"],
        len({bin_id for (bin_id, _), days in dates_by_month.items() if len(days) >= 3}),
        "driver",
        len(stops) - len({(s.bin_id, s.stop_day) for s in stops}),
        latest_blocked,
        sum(daily_peaks.values()),
        "duration",
        more_blocks,
        immediate_recoveries,
        sum(len(ids) * (len(ids) - 1) // 2 for ids in blocked_bins.values()),
        "fuel",
        skip_streaks,
        elapsed_days,
        sum(s.fee_cents * district_counts[s.district] > district_fees[s.district] for s in stops),
        "route",
        recovered_in_week,
        fees_before_emptying,
    ]
