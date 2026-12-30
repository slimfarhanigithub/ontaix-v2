"""Independent agreements references on already authorized inputs."""

from collections import Counter, defaultdict, namedtuple
from datetime import date
from itertools import combinations


def answers(parents: list[tuple], rows: list[tuple]) -> list:
    branches = ("Coral", "Elm", "Fir", "Granite")
    Event = namedtuple("Event", "day mid code tools fee branch absent")
    by_agreement = defaultdict(list)
    checkout_by_day = defaultdict(Counter)
    return_by_day = defaultdict(Counter)
    active_days = set()
    for mid, aid, day, code, tools, fee, _text, branch, absent in rows:
        day_number = date.fromisoformat(day).toordinal()
        event = Event(day_number, mid, code, tools, fee, branch, absent)
        by_agreement[aid].append(event)
        active_days.add(day_number)
        if code == "C":
            checkout_by_day[day_number][branch] += tools
        elif code == "R":
            return_by_day[day_number][branch] += tools

    result: list = [0] * 20
    result[2] = "customer"
    result[6] = "weight"
    result[10] = "rail"
    result[14] = "manufacturer"

    branch_scores = Counter()
    return_ids = defaultdict(set)
    exchange_ids = defaultdict(set)
    qualified_tools = total_tools = 0
    peak = None
    monthly_levels = defaultdict(Counter)
    mixed_totals = []
    pair_counts = Counter()
    pair_deposits = Counter()
    division_stats = defaultdict(list)
    branch_sets = defaultdict(Counter)

    for aid, start, deposit, division in parents:
        start_day = date.fromisoformat(start).toordinal()
        events = sorted(by_agreement[aid], key=lambda e: (e.day, e.mid))
        returns = [e for e in events if e.code == "R"]
        writeoff_days = {e.day for e in events if e.code == "W"}
        daily_fees = Counter()
        for e in events:
            daily_fees[e.day] += e.fee
        days = sorted(daily_fees)
        total_fee = sum(daily_fees.values())

        # 1. Both boundaries refer to days, regardless of same-day ordering.
        if division in ("Rural", "Industrial"):
            first = next(
                (e.day for e in events if e.day >= start_day and e.code == "C" and e.tools > 0), None
            )
            if first is not None:
                later = sorted({e.day for e in returns if e.tools > 0 and e.day > first})
                if len(later) >= 2:
                    result[0] += sum(daily_fees[d] for d in days if first < d < later[1])

        # 2. Track event presence separately from the branch tool counts.
        if deposit >= 0:
            for e in events:
                if e.code == "R":
                    branch_scores[e.branch] += e.tools
                    return_ids[e.branch].add(aid)
                elif e.code == "E":
                    branch_scores[e.branch] -= e.tools
                    exchange_ids[e.branch].add(aid)

        # 4. A movement of any type can interrupt a pair.
        for left, right in zip(events, events[1:], strict=False):
            if left.code in ("C", "E") and right.code in ("R", "W") and left.branch != right.branch:
                result[3] += abs(left.tools - right.tools)

        # 5. Only the checkout totals are restricted to two branches.
        checked = sum(e.tools for e in events if e.code == "C" and e.branch in ("Fir", "Granite"))
        total_tools += checked
        if not writeoff_days and len({e.day for e in returns}) >= 2:
            qualified_tools += checked

        # 6. Maintain a trailing seven-day sum, including all fees on its last day.
        endpoints = {e.day for e in returns if e.branch in ("Elm", "Coral")}
        head = running = 0
        for d in days:
            running += daily_fees[d]
            while days[head] < d - 6:
                running -= daily_fees[days[head]]
                head += 1
            if d in endpoints and (peak is None or running > peak):
                peak = running

        # 8. Retain the level even if its agreements all fail the activity test.
        monthly_levels[start[:7]][deposit] += deposit if not days or days[0] >= start_day else 0

        # 9. Include idle branches.
        balances = dict.fromkeys(branches, 0)
        for e in events:
            if e.code == "C":
                balances[e.branch] += e.tools
            elif e.code in ("R", "W"):
                balances[e.branch] -= e.tools
        low, high = min(balances.values()), max(balances.values())
        if low < 0 < high:
            result[8] += high - low

        # 10. Only a null comment is absent.
        if len({e.absent for e in events}) == 2:
            mixed_totals.append(total_fee)

        # 12. A gap or a day with a writeoff breaks the streak.
        previous = None
        streak = 0
        for d in days:
            if d in writeoff_days:
                streak = 0
            elif previous == d - 1:
                streak += 1
            else:
                streak = 1
            previous = d
            result[11] = max(result[11], streak)

        # 13. Stop at the first excess, whatever the event type.
        cumulative = 0
        for e in events:
            cumulative += e.fee
            if cumulative > deposit:
                if e.code in ("C", "E"):
                    result[12] += cumulative - deposit
                break

        # 16. A given agreement can contribute once to each pair.
        used = sorted({e.branch for e in events if e.code == "C" and e.tools > 0})
        for pair in combinations(used, 2):
            pair_counts[pair] += 1
            pair_deposits[pair] += deposit

        # 17. This includes agreements without events.
        division_stats[division].append((total_fee, deposit))

        # 18. Compare with earlier agreements of the opposite sign, grouped by branch set.
        if total_fee:
            sign = 1 if total_fee > 0 else -1
            touched = frozenset(e.branch for e in events)
            result[17] += sum(
                count for other, count in branch_sets[division, -sign].items() if len(touched & other) == 1
            )
            branch_sets[division, sign][touched] += 1

        # 19. Resolve ties before testing for a writeoff.
        if len(days) >= 2:
            first, last = max(zip(days, days[1:], strict=False), key=lambda p: (p[1] - p[0], -p[0]))
            if last in writeoff_days:
                result[18] += last - first

        # 20. A writeoff anywhere on a given day at that branch blocks the whole day.
        blocked_from = {}
        for e in events:
            if e.code == "W":
                blocked_from.setdefault(e.branch, e.day)
        credit = sum(
            3 * e.tools for e in returns if e.branch not in blocked_from or e.day < blocked_from[e.branch]
        )
        result[19] += min(credit, max(0, deposit))

    second = sorted(branches, key=lambda b: (-branch_scores[b], b))[1]
    result[1] = len(return_ids[second] - exchange_ids[second])
    if total_tools:
        result[4] = (2 * 10000 * qualified_tools + total_tools) // (2 * total_tools)
    result[5] = peak if peak is not None else 0
    for levels in monthly_levels.values():
        if len(levels) >= 2:
            result[7] += levels[sorted(levels, reverse=True)[1]]
    if mixed_totals:
        mixed_totals.sort()
        result[9] = mixed_totals[(len(mixed_totals) - 1) // 2]

    # 14. Even a date with no checkouts or returns can be the next active date.
    dates = sorted(active_days)
    for d, following in zip(dates, dates[1:], strict=False):
        checkouts = checkout_by_day[d]
        most = max(checkouts.values(), default=0)
        if most > 0:
            result[13] += sum(return_by_day[following][b] for b in branches if checkouts[b] == most)

    winner = min(combinations(branches, 2), key=lambda p: (-pair_counts[p], p))
    result[15] = pair_deposits[winner]
    for stats in division_stats.values():
        n = len(stats)
        if n >= 2:
            fees = sum(f for f, _ in stats)
            deposits = sum(d for _, d in stats)
            result[16] += sum(1 for f, d in stats if f * (n - 1) > fees - f and d * n <= deposits)
    return result
