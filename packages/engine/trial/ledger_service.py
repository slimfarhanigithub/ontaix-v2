from collections import defaultdict
from datetime import date
from itertools import pairwise
from typing import NamedTuple


class _Entry(NamedTuple):
    entry_id: int
    asset_id: int
    work_day: str
    outcome: str
    labor_minutes: int
    net_cents: int
    note: str | None
    branch: str
    verified_condition: bool


def service(rows: list[tuple]) -> list[int | str]:
    entries = [_Entry(*row) for row in rows]
    by_asset = defaultdict(list)
    restored_by_asset = defaultdict(list)
    restored_branches_by_day = defaultdict(set)
    labor_by_asset_day = defaultdict(int)
    outcomes_by_asset_day = defaultdict(set)
    net_by_day = defaultdict(int)
    branch_labor = defaultdict(int)
    branch_size = defaultdict(int)

    for e in entries:
        by_asset[e.asset_id].append(e)
        if e.outcome == "R":
            restored_by_asset[e.asset_id].append(e)
            restored_branches_by_day[e.work_day].add(e.branch)
        key = (e.asset_id, e.work_day)
        labor_by_asset_day[key] += e.labor_minutes
        outcomes_by_asset_day[key].add(e.outcome)
        net_by_day[e.work_day] += e.net_cents
        branch_labor[e.branch] += e.labor_minutes
        branch_size[e.branch] += 1

    histories = by_asset.values()
    for history in histories:
        history.sort(key=lambda e: (e.work_day, e.entry_id))

    deferred_assets = {e.asset_id for e in entries if e.outcome == "D"}
    restored_assets = set(restored_by_asset)
    latest = max((date.fromisoformat(day) for day in net_by_day), default=None)

    def restored_later(history):
        first_deferred = next((e.work_day for e in history if e.outcome == "D"), None)
        return first_deferred is not None and any(
            e.outcome == "R" and e.work_day > first_deferred for e in history
        )

    return [
        len(entries),
        len({e.asset_id for e in entries if e.branch == "Cedar" and e.outcome == "D"}),
        sum(e.labor_minutes for e in entries if e.branch == "Delta" and e.outcome == "R"),
        "rental",
        sum(e.net_cents for e in entries if e.branch == "Vale" and e.outcome != "C"),
        sum(e.outcome == "D" and e.note is None for e in entries),
        len(restored_assets & deferred_assets),
        "harbor",
        sum(e.outcome == "R" and e.verified_condition for e in entries),
        sum(e.net_cents for e in entries if 30 <= e.labor_minutes <= 90 and not e.verified_condition),
        sum(len(branches) >= 2 for branches in restored_branches_by_day.values()),
        "technician",
        sum(len(h) >= 3 for h in histories),
        len(deferred_assets - restored_assets),
        sum(e.net_cents < 0 and e.labor_minutes >= 1 for e in entries),
        max(labor_by_asset_day.values(), default=0),
        "warranty",
        sum(restored_later(h) for h in histories),
        sum(h[-1].outcome == "D" for h in histories),
        sum("C" in outcomes and len(outcomes) > 1 for outcomes in outcomes_by_asset_day.values()),
        "battery",
        sum(e.note not in (None, "") and not e.verified_condition for e in entries),
        sum(net < 0 for net in net_by_day.values()),
        sum(e.labor_minutes * branch_size[e.branch] > branch_labor[e.branch] for e in entries),
        "waiver",
        sum(e.net_cents for group in restored_by_asset.values() if len(group) >= 2 for e in group),
        sum(latest is not None and (latest - date.fromisoformat(e.work_day)).days < 7 for e in entries),
        sum(len({e.work_day for e in h if e.labor_minutes > 0}) >= 2 for h in histories),
        "referral",
        sum(a.outcome == "D" and b.outcome == "R" for h in histories for a, b in pairwise(h)),
        sum(any(e.verified_condition for e in h) and sum(e.net_cents for e in h) <= 0 for h in histories),
        sum(h[0].branch == "Cedar" and all(e.verified_condition for e in h) for h in histories),
    ]
