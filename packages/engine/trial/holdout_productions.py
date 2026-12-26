"""Independent productions references on already authorized inputs."""

from collections import Counter, defaultdict
from datetime import date


def answers(parents: list[tuple], rows: list[tuple]) -> list:
    premiere = {}
    subsidy = {}
    circuit = {}
    circuit_productions = defaultdict(list)
    cohorts = defaultdict(list)
    for production, day, cents, region in parents:
        d = date.fromisoformat(day)
        premiere[production] = d.toordinal()
        subsidy[production] = cents
        circuit[production] = region
        circuit_productions[region].append(production)
        cohorts[region, d.year, (d.month - 1) // 3].append(production)

    opening = Counter()
    early_previews = defaultdict(set)
    last_preview = {}
    first_evening = {}
    before_opening = set()
    played_premiere = set()
    shows = defaultdict(list)
    daily_audience = defaultdict(Counter)
    daily_receipts = defaultdict(Counter)
    blank_days = set()
    venue_audience = defaultdict(Counter)
    venue_receipts = defaultdict(Counter)
    venue_production_receipts = Counter()
    month_sales = defaultdict(Counter)
    month_audience = defaultdict(Counter)
    matinee_receipts = defaultdict(Counter)
    matinee_audience = Counter()
    evening_audience = Counter()
    local_attendance = defaultdict(Counter)
    local_evenings = set()
    brief_status = defaultdict(dict)
    circuit_sales = defaultdict(Counter)
    circuit_attendance = defaultdict(Counter)

    for event, production, day, slot, people, cents, _, venue, blank in rows:
        d = date.fromisoformat(day)
        when = d.toordinal()
        offset = when - premiere[production]
        region = circuit[production]
        month = (venue, d.year * 12 + d.month - 1)
        if offset < 0:
            before_opening.add(production)
            if slot == "P":
                early_previews[production].add(venue)
                last_preview[production] = max(last_preview.get(production, when), when)
        if offset == 0:
            played_premiere.add(production)
        if 0 <= offset < 14:
            opening[production] += people

        shows[production].append((when, event, venue, slot, people, cents))
        daily_audience[production][when] += people
        daily_receipts[production][when] += cents
        if blank:
            blank_days.add((production, when))
        brief_status[production][venue] = brief_status[production].get(venue, True) and bool(blank)
        venue_audience[venue][when] += people
        venue_receipts[venue][when] += cents
        venue_production_receipts[venue, when, production] += cents
        month_sales[month][production] += cents
        month_audience[month][production] += people
        if slot == "M":
            matinee_receipts[production][when] += cents
            matinee_audience[production, when] += people
        if slot == "E":
            evening_audience[production, when] += people
            local_evenings.add((production, venue, when))
            if offset >= 0:
                first_evening[production] = min(first_evening.get(production, when), when)
        local_attendance[production, venue][when] += people
        circuit_sales[region, venue][production] += cents
        circuit_attendance[region, venue][production] += people

    # 1. Include idle productions in opening ranks.
    selected = set()
    for group in circuit_productions.values():
        leaders = set(sorted({opening[p] for p in group}, reverse=True)[:2])
        selected.update(p for p in group if opening[p] in leaders)
    one = sum(
        cents
        for p in selected
        for when, _, venue, slot, _, cents in shows[p]
        if slot == "E" and 14 <= when - premiere[p] <= 27 and venue in early_previews[p]
    )

    # 2. Compare only dates that pass both requirements.
    participants = Counter((v, d) for v, d, p in venue_production_receipts)
    two = 0
    for venue, sales in venue_receipts.items():
        prev = None
        for when in sorted(sales):
            if participants[venue, when] < 2 or sales[when] <= 0:
                continue
            audience = venue_audience[venue]
            if prev is not None and audience[when] > audience[prev] and sales[when] < sales[prev]:
                two += 1
            prev = when

    # 4. Each performed date contributes one observation.
    four = 0
    for p, attendance in daily_audience.items():
        if len(attendance) >= 3:
            median = sorted(attendance.values())[(len(attendance) - 1) // 2]
            four += sum(a > median and (p, d) in blank_days for d, a in attendance.items())

    # 5. Only closing balances count.
    five = 0
    for p, sales in daily_receipts.items():
        balance = subsidy[p]
        if balance >= 0:
            continue
        first = None
        for when in sorted(sales):
            balance += sales[when]
            if first is None and balance >= 0:
                first = when
        if first is not None and first >= premiere[p] and balance < 0:
            five += 1

    # 6. A serial calendar month index also covers year boundaries.
    winners = {}
    for key, sales in month_sales.items():
        winners[key] = min(sales, key=lambda p: (-sales[p], -month_audience[key][p], p))
    six = sum((v, m - 1) in winners and winners[v, m - 1] != winner for (v, m), winner in winners.items())

    # 7. Round the pooled signed ratio exactly.
    numerator = denominator = 0
    for key, people in matinee_audience.items():
        if evening_audience[key] > people:
            p, when = key
            numerator += matinee_receipts[p][when]
            denominator += people
    seven = 0
    if denominator:
        magnitude = (2 * abs(numerator) + denominator) // (2 * denominator)
        seven = -magnitude if numerator < 0 else magnitude

    # 9. Count the whole positive run, including days before its first evening.
    nine = 0
    for (p, venue), attendance in local_attendance.items():
        prev = None
        length, evening = 0, False
        for when in sorted(d for d, a in attendance.items() if a > 0):
            if prev is None or when != prev + 1:
                length = 0
                evening = False
            length += 1
            evening = evening or (p, venue, when) in local_evenings
            if evening:
                nine = max(nine, length)
            prev = when

    ten = 0
    for group in circuit_productions.values():
        ordered = sorted(group, key=lambda p: (premiere[p], p))
        for a, b, p in zip(ordered, ordered[1:], ordered[2:], strict=False):
            if 2 * subsidy[p] > subsidy[a] + subsidy[b] and p not in before_opening:
                ten += 1

    eleven = 0
    for sales in circuit_sales.values():
        if len(sales) >= 2:
            total = sum(sales.values())
            eleven += sum(x > 0 and x > total - x for x in sales.values())

    gaps = sorted({first_evening[p] - last_preview[p] for p in first_evening if p in last_preview})
    thirteen = gaps[-2] if len(gaps) >= 2 else 0
    fourteen = sum(len(venues) >= 2 and sum(venues.values()) == 1 for venues in brief_status.values())

    fifteen = 0
    by_region = defaultdict(list)
    for (region, venue), values in circuit_attendance.items():
        by_region[region].append((sum(values.values()), len(values), venue))
    for region, options in by_region.items():
        total, _, venue = min(options, key=lambda item: (-item[0], -item[1], item[2]))
        if total > 0:
            fifteen += sum(4 * a >= total for a in circuit_attendance[region, venue].values())

    seventeen = 0
    for sales in matinee_receipts.values():
        for when, cents in sales.items():
            if when - 7 in sales:
                seventeen = max(seventeen, cents - sales[when - 7])

    eighteen = 0
    for events in shows.values():
        ordered = sorted(events)
        initial = {event[2] for event in ordered[:3]}
        eighteen += sum(event[5] for event in ordered[3:] if event[2] not in initial)

    nineteen = 0
    first_loss = {}
    for venue, sales in venue_receipts.items():
        losses = [d for d, x in sales.items() if x < 0]
        if losses:
            first_loss[venue] = min(losses)
    for (p, v), attendance in local_attendance.items():
        if v in first_loss:
            start = first_loss[v]
            if venue_production_receipts[v, start, p] < 0:
                nineteen += sum(a for d, a in attendance.items() if 1 <= d - start <= 7)

    twenty = max(
        (
            10000 * sum(p in played_premiere for p in group) // len(group)
            for group in cohorts.values()
            if len(group) >= 3
        ),
        default=0,
    )

    return [
        one,
        two,
        "director",
        four,
        five,
        six,
        seven,
        "duration",
        nine,
        ten,
        eleven,
        "northern",
        thirteen,
        fourteen,
        fifteen,
        "commission",
        seventeen,
        eighteen,
        nineteen,
        twenty,
    ]
