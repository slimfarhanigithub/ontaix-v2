"""Independent parcels references on already authorized inputs."""

from collections import defaultdict, deque, namedtuple
from datetime import date
from itertools import groupby


def answers(rows: list[tuple]) -> list:
    Event = namedtuple("Event", "eid parcel day kind pieces cents note hub hold")
    events = sorted((Event(*r) for r in rows), key=lambda e: (e.day, e.eid))
    ordinal = {day: date.fromisoformat(day).toordinal() for day in {e.day for e in events}}

    def grouped(items, key):
        groups = defaultdict(list)
        for item in items:
            groups[key(item)].append(item)
        return groups

    # Insertion order preserves the date and ID ordering within every group.
    parcels = grouped(events, lambda e: e.parcel)
    hubs = grouped(events, lambda e: e.hub)
    daily = {h: grouped(log, lambda e: e.day) for h, log in hubs.items()}
    out = []

    # 1. The first load or return after inspection ends the search either way.
    pieces = 0
    for log in parcels.values():
        inspected = False
        for e in log:
            if inspected and e.kind in ("L", "R"):
                if e.kind == "R" or e.cents < 0:
                    pieces += e.pieces
                break
            if e.kind == "I":
                inspected = True
    out.append(pieces)

    # 2. Ordinal day 1 was a Monday.
    weeks = grouped(
        (e for e in events if e.kind in ("L", "C")),
        lambda e: (e.hub, (ordinal[e.day] - 1) // 7),
    )
    cents = 0
    for log in weeks.values():
        per_day = grouped(log, lambda e: e.day)
        totals = {d: sum(e.pieces for e in items) for d, items in per_day.items()}
        levels = sorted(set(totals.values()), reverse=True)
        if len(levels) >= 2:
            cents += sum(e.cents for e in log if totals[e.day] == levels[1])
    out.append(cents)

    # 3.
    out.append("carrier")

    # 4.
    deficits = 0
    for days in daily.values():
        balance = lowest = 0
        for log in days.values():
            balance += sum(e.pieces for e in log if e.kind == "C")
            balance -= sum(e.pieces for e in log if e.kind == "L")
            lowest = min(lowest, balance)
        deficits -= lowest
    out.append(deficits)

    # 5. Integer arithmetic rounds an exact half upward.
    collected = flagged = 0
    for log in parcels.values():
        sites = {e.hub for e in log if e.kind == "C"}
        if sites:
            collected += 1
            if any(e.hold and e.hub not in sites for e in log):
                flagged += 1
    out.append((200 * flagged + collected) // (2 * collected) if collected else 0)

    # 6. Keep the earliest endpoint whenever the best volume recurs.
    total = 0
    for days in daily.values():
        window = deque()
        volume = cents = chosen = 0
        best = -1
        for d, log in days.items():
            n = ordinal[d]
            while window and window[0][0] < n - 2:
                _, old_volume, old_cents = window.popleft()
                volume -= old_volume
                cents -= old_cents
            incoming = sum(e.pieces for e in log if e.kind in ("L", "C"))
            adjustment = sum(e.cents for e in log if e.kind in ("I", "R"))
            window.append((n, incoming, adjustment))
            volume += incoming
            cents += adjustment
            if volume > best:
                best = volume
                chosen = cents
        total += chosen
    out.append(total)

    # 7.
    count = 0
    for log in hubs.values():
        local = grouped(log, lambda e: e.parcel)
        totals = {p: sum(e.cents for e in items) for p, items in local.items()}
        median = sorted(totals.values())[(len(totals) - 1) // 2]
        count += sum(
            1
            for p, amount in totals.items()
            if amount > median and any(e.kind in ("L", "C") for e in local[p])
        )
    out.append(count)

    # 8.
    out.append("summit")

    # 9.
    pieces = 0
    for log in grouped(events, lambda e: e.day[:7]).values():
        seen = defaultdict(set)
        visited = defaultdict(set)
        for e in log:
            seen[e.hub].add(e.parcel)
            visited[e.parcel].add(e.hub)
        peak = max(map(len, seen.values()), default=0)
        pieces += sum(e.pieces for e in log if len(seen[e.hub]) == peak and len(visited[e.parcel]) == 1)
    out.append(pieces)

    # 10.
    pieces = 0
    for h in ("Beacon", "Oriole"):
        longest = chosen = 0
        for _, sequence in groupby(hubs.get(h, ()), key=lambda e: e.kind):
            run = list(sequence)
            if len(run) > longest:
                longest = len(run)
                chosen = sum(e.pieces for e in run)
        pieces += chosen
    out.append(pieces)

    # 11.
    out.append("weight")

    # 12.
    decline = 0
    for log in parcels.values():
        first, last = log[0].day, log[-1].day
        if first != last:
            opening = sum(e.cents for e in log if e.day == first)
            closing = sum(e.cents for e in log if e.day == last)
            decline += max(0, opening - closing)
    out.append(decline)

    # 13.
    count = 0
    for log in grouped(events, lambda e: (e.parcel, e.hub, e.day)).values():
        selected = min(log, key=lambda e: (-abs(e.cents), e.cents, -e.eid))
        if selected.pieces == 0 or selected.hold:
            count += 1
    out.append(count)

    # 14. Both denominators must be positive before cross multiplication.
    river = daily.get("River Gate", {})
    oriole = daily.get("Oriole", {})
    count = 0
    for d in river.keys() & oriole.keys():
        rp = sum(e.pieces for e in river[d])
        op = sum(e.pieces for e in oriole[d])
        if 0 < rp < op:
            rc = sum(e.cents for e in river[d])
            oc = sum(e.cents for e in oriole[d])
            if rc * op > oc * rp:
                count += 1
    out.append(count)

    # 15.
    canceled = 0
    for log in grouped(events, lambda e: (e.day[:7], e.hub, e.kind)).values():
        positive = sum(e.cents for e in log if e.cents > 0)
        negative = sum(-e.cents for e in log if e.cents < 0)
        canceled += min(positive, negative)
    out.append(canceled)

    # 16.
    out.append("driver")

    # 17.
    above, below = set(), set()
    for days in daily.values():
        for d, log in days.items():
            net = sum(e.cents for e in log)
            if net > 0:
                above.add(ordinal[d])
            elif net < 0:
                below.add(ordinal[d])
    longest = current = 0
    previous = None
    for n in sorted(above & below):
        current = current + 1 if previous == n - 1 else 1
        longest = max(longest, current)
        previous = n
    out.append(longest)

    # 18.
    selected_parcels = set()
    for log in grouped(events, lambda e: e.kind).values():
        volumes = defaultdict(int)
        for e in log:
            volumes[e.parcel] += e.pieces
        ranked = sorted(volumes, key=lambda p: (-volumes[p], p))
        selected_parcels.update(ranked[:3])
    out.append(sum(e.cents for e in events if e.parcel in selected_parcels))

    # 19. A new review can only extend the latest closing date.
    cents = 0
    for days in daily.values():
        end = 0
        for d, log in days.items():
            if any(e.hold for e in log):
                end = ordinal[d] + 2
            if ordinal[d] <= end:
                cents += sum(e.cents for e in log if not e.hold)
    out.append(cents)

    # 20.
    pieces = 0
    for log in hubs.values():
        positive_events = sorted((e for e in log if e.cents > 0), key=lambda e: (-e.cents, e.eid))
        target = 3 * sum(e.cents for e in positive_events)
        running = 0
        for e in positive_events:
            running += e.cents
            pieces += e.pieces
            if 4 * running >= target:
                break
    out.append(pieces)
    return out
