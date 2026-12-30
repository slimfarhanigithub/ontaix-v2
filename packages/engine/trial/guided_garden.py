"""Reference answers for the nursery movement questions."""

from collections import Counter, defaultdict
from datetime import date
from itertools import pairwise
from typing import NamedTuple


class _Movement(NamedTuple):
    movement_id: int
    lot_id: int
    movement_day: str
    action_code: str
    pot_count: int
    value_cents: int
    note: str | None
    nursery: str
    verified_condition: bool

    @property
    def day_number(self) -> int:
        return date.fromisoformat(self.movement_day).toordinal()


def _longest_run(days: set[int]) -> int:
    longest = current = 0
    previous = None
    for day in sorted(days):
        if previous is not None and day == previous + 1:
            current += 1
        else:
            current = 1
        longest = max(longest, current)
        previous = day
    return longest


def garden(rows: list[tuple]) -> list[int | str]:
    movements = sorted(
        (_Movement(*row) for row in rows),
        key=lambda m: (m.movement_day, m.movement_id),
    )
    receipts = [m for m in movements if m.action_code == "R"]
    transplants = [m for m in movements if m.action_code == "T"]
    dispatches = [m for m in movements if m.action_code == "D"]

    histories = defaultdict(list)
    daily_volume = Counter()
    monthly_value = Counter()
    elm_actions = defaultdict(set)
    for m in movements:
        histories[m.lot_id].append(m)
        daily_volume[m.movement_day] += 1
        monthly_value[m.movement_day[:7]] += m.value_cents
        if m.nursery == "Elm":
            elm_actions[m.movement_day].add(m.action_code)

    received_pots = Counter()
    receiving_sites = defaultdict(set)
    ivy_net_dispatches = Counter()
    for m in receipts:
        received_pots[m.lot_id, m.movement_day] += m.pot_count
        receiving_sites[m.movement_day].add(m.nursery)
        if m.nursery == "Ivy":
            ivy_net_dispatches[m.movement_day] -= m.pot_count

    dispatch_values = Counter()
    for m in dispatches:
        dispatch_values[m.nursery, m.lot_id] += m.value_cents
        if m.nursery == "Ivy":
            ivy_net_dispatches[m.movement_day] += m.pot_count

    all_three_sites = rose_and_elm_only = multiple_dispatch_sites = 0
    first_gap_only = all_dispatches_missing_docs = 0
    week_or_more = consecutive_cross_site_receipts = longest_gap = 0
    unreceived_dispatch_pots = transplant_only = same_day_turnaround = 0
    pots_after_transplant = 0

    for history in histories.values():
        sites = {m.nursery for m in history}
        all_three_sites += sites == {"Rose", "Elm", "Ivy"}
        rose_and_elm_only += sites == {"Rose", "Elm"}
        transplant_only += all(m.action_code == "T" for m in history)
        if len(history) > 1 and history[0].verified_condition:
            first_gap_only += not any(m.verified_condition for m in history[1:])

        incoming = [m for m in history if m.action_code == "R"]
        outgoing = [m for m in history if m.action_code == "D"]
        multiple_dispatch_sites += len({m.nursery for m in outgoing}) >= 2
        if outgoing:
            all_dispatches_missing_docs += all(m.verified_condition for m in outgoing)
            if incoming:
                week_or_more += outgoing[0].day_number - incoming[0].day_number >= 7
                arrivals = {(m.nursery, m.movement_day) for m in incoming}
                same_day_turnaround += any((m.nursery, m.movement_day) in arrivals for m in outgoing)
            else:
                unreceived_dispatch_pots += sum(m.pot_count for m in outgoing)

        for earlier, later in pairwise(history):
            longest_gap = max(longest_gap, later.day_number - earlier.day_number)
            if earlier.action_code == later.action_code == "R":
                consecutive_cross_site_receipts += earlier.nursery != later.nursery

        for index, m in enumerate(history):
            if m.action_code == "T":
                pots_after_transplant += sum(x.pot_count for x in history[index + 1 :])
                break

    # For equal movement counts, the earliest ISO date sorts first.
    busiest_day = min(daily_volume, key=lambda d: (-daily_volume[d], d), default=None)
    largest_dispatches = sorted(dispatches, key=lambda m: (-m.pot_count, m.movement_id))[:5]
    rose_transplant_days = {m.day_number for m in transplants if m.nursery == "Rose"}

    return [
        sum(m.pot_count for m in receipts if m.nursery == "Elm"),  # 1
        all_three_sites,  # 2
        "supplier",  # 3
        sum(m.value_cents for m in dispatches),  # 4
        first_gap_only,  # 5
        sum(pots > 0 for pots in ivy_net_dispatches.values()),  # 6
        "humidity",  # 7
        sum(m.pot_count == 0 and m.value_cents != 0 for m in movements),  # 8
        _longest_run(rose_transplant_days),  # 9
        max(received_pots.values(), default=0),  # 10
        "palm",  # 11
        sum(m.verified_condition and m.note not in (None, "") for m in movements),  # 12
        multiple_dispatch_sites,  # 13
        sum(-m.value_cents for m in movements if m.nursery == "Elm" and m.value_cents < 0),  # 14
        week_or_more,  # 15
        "cultivar",  # 16
        sum(m.pot_count for m in transplants if m.verified_condition),  # 17
        consecutive_cross_site_receipts,  # 18
        sum(actions == {"R", "T", "D"} for actions in elm_actions.values()),  # 19
        sum(history[-1].value_cents for history in histories.values()),  # 20
        "employee",  # 21
        unreceived_dispatch_pots,  # 22
        len({m.note for m in dispatches if not m.verified_condition}),  # 23
        sum(value < 0 for value in monthly_value.values()),  # 24
        transplant_only,  # 25
        "orchid",  # 26
        same_day_turnaround,  # 27
        sum(m.pot_count for m in largest_dispatches),  # 28
        "pesticide",  # 29
        sum(m.value_cents == 0 for m in movements),  # 30
        sum(sites == {"Rose", "Ivy"} for sites in receiving_sites.values()),  # 31
        longest_gap,  # 32
        rose_and_elm_only,  # 33
        "truck",  # 34
        sum(value < 0 for value in dispatch_values.values()),  # 35
        sum(m.pot_count for m in receipts if m.movement_day == busiest_day),  # 36
        all_dispatches_missing_docs,  # 37
        pots_after_transplant,  # 38
    ]
