import functools


def repair(parents, details):
    """Return one exact answer per question, in file order."""
    from collections import defaultdict, namedtuple
    from datetime import date

    @functools.cache
    def ordinal(day):
        return date.fromisoformat(day).toordinal()

    Task = namedtuple("Task", "id rid day kind pieces charge memo bay missing")
    intake, allowance, district, work = {}, {}, {}, {}
    in_district = defaultdict(list)
    cohorts = defaultdict(list)
    for rid, day, cents, area in parents:
        intake[rid] = day
        allowance[rid] = cents
        district[rid] = area
        work[rid] = []
        in_district[area].append(rid)
        cohorts[area, day].append(rid)

    by_day = defaultdict(list)
    for row in details:
        t = Task(*row)
        work[t.rid].append(t)
        by_day[t.day].append(t)
    for tasks in work.values():
        tasks.sort(key=lambda t: (t.day, t.id))

    # One-based positions match the numbered questions.
    a: list = [0] * 41
    a[3], a[9], a[15], a[20] = "mechanic", "coast", "color", "weight"
    a[25], a[30], a[35], a[39] = "model", "tin", "duration", "owner"
    net = {r: sum(t.charge for t in tasks) for r, tasks in work.items()}
    pieces = {r: sum(t.pieces for t in tasks) for r, tasks in work.items()}
    balances = defaultdict(int)
    bay_sets = {}
    areas_using = defaultdict(set)
    first_gaps = []

    for r, tasks in work.items():
        balance = allowance[r] - net[r]
        a[4] += max(0, balance)
        balances[intake[r]] += balance
        if not tasks:
            continue

        fittings = [t for t in tasks if t.kind == "F"]
        testing = [t for t in tasks if t.kind == "T"]
        returns = [t for t in tasks if t.kind == "R"]
        if fittings:
            last = fittings[-1].day
            after = next((t.day for t in returns if t.day > last), None)
            if after is not None and not any(last < t.day < after for t in testing):
                a[2] += 1
        if tasks[0].missing:
            a[6] += allowance[r]
        if testing:
            first = ordinal(testing[0].day)
            a[10] += sum(t.pieces for t in fittings if 1 <= first - ordinal(t.day) <= 7)

        positive = defaultdict(set)
        for t in tasks:
            if t.charge > 0:
                positive[t.charge].add((t.day, t.bay))
        if any(
            day != t.day and bay != t.bay
            for t in tasks
            if t.charge < 0
            for day, bay in positive.get(-t.charge, ())
        ):
            a[12] += 1
        a[16] += sum(prev.bay != curr.bay for prev, curr in zip(tasks, tasks[1:], strict=False))
        a[17] += sum(t.charge for t in tasks if t.day > tasks[0].day and not t.missing)
        bay_sets[r] = frozenset(t.bay for t in tasks)
        areas_using[bay_sets[r]].add(district[r])
        if returns and (not testing or testing[0].day > returns[0].day):
            a[21] += 1
        if any(x.kind == y.kind == z.kind for x, y, z in zip(tasks, tasks[1:], tasks[2:], strict=False)):
            a[26] += 1
        start = ordinal(intake[r])
        first_gaps.append(ordinal(tasks[0].day) - start)
        if all(not t.missing and t.day[:7] == intake[r][:7] for t in tasks):
            a[29] += 1
        a[32] += next((t.charge for t in reversed(tasks) if t.missing), 0)

        daily_net = defaultdict(int)
        for t in tasks:
            daily_net[ordinal(t.day)] += t.charge
        if any(cents > 0 and daily_net.get(d + 1, 0) < 0 for d, cents in daily_net.items()):
            a[34] += 1
        dates = [d for d in daily_net if d >= start]
        if dates and len(dates) == max(dates) - start + 1:
            a[36] += 1
        if returns and sum(t.pieces for t in testing) == sum(t.pieces for t in fittings):
            a[37] += allowance[r]

    a[19] = sum(len(areas_using[bays]) > 1 for bays in bay_sets.values())
    a[24] = max(balances.values(), default=0)
    a[28] = max(first_gaps, default=0)

    for ids in in_district.values():
        earliest = sorted(ids, key=lambda r: (intake[r], r))[:3]
        a[1] += sum(t.pieces for r in earliest for t in work[r] if t.kind == "T" and t.day > intake[r])
        active = [r for r in ids if work[r]]
        idle = [r for r in ids if not work[r]]
        if active:
            first_day = min(work[r][0].day for r in active)
            a[13] += sum(intake[r] < first_day for r in idle)
        a[14] += max(net[r] for r in ids) - min(net[r] for r in ids)
        if len(ids) >= 2:
            second = sorted(ids, key=lambda r: (-pieces[r], r))[1]
            a[18] += allowance[second]
        if len(active) >= 2:
            total = sum(net[r] for r in active)
            a[23] += sum(net[r] * (len(active) - 1) > total - net[r] for r in active)
        if idle:
            first_idle = min(intake[r] for r in idle)
            a[40] += sum(allowance[r] for r in idle if intake[r] == first_idle)

    for ids in cohorts.values():
        empty = sum(not work[r] for r in ids)
        a[8] += empty * (len(ids) - empty)
        if not empty and not any(t.missing for r in ids for t in work[r]):
            a[38] += 1

    # For each repair, each bit denotes one other repair sharing a bay.
    # Combine the bays within a day before checking for repeat dates.
    slot = {r: i for i, r in enumerate(bay_sets)}
    seen = defaultdict(int)
    repeated = defaultdict(int)
    for tasks in by_day.values():
        bay_pieces, bay_charges = defaultdict(int), defaultdict(int)
        repair_pieces, missing, counts = defaultdict(int), defaultdict(int), defaultdict(int)
        area_bays = defaultdict(lambda: defaultdict(set))
        at_bay = defaultdict(set)
        for t in tasks:
            bay_pieces[t.bay] += t.pieces
            bay_charges[t.bay] += t.charge
            repair_pieces[t.rid] += t.pieces
            counts[t.rid] += 1
            missing[t.rid] += int(t.missing)
            area_bays[district[t.rid]][t.rid].add(t.bay)
            at_bay[t.bay].add(t.rid)
        for groups in area_bays.values():
            if len(set().union(*groups.values())) >= 2 and all(len(b) == 1 for b in groups.values()):
                a[5] += 1
        if len(bay_pieces) == 3 and bay_pieces["Copper"] > bay_pieces["Steel"] + bay_pieces["Zinc"]:
            a[7] += 1
        high = max(bay_charges.values())
        if sum(v == high for v in bay_charges.values()) > 1:
            a[11] += 1
        a[22] += sum(2 <= missing[r] < counts[r] for r in counts)
        if len(area_bays) == 3:
            a[27] += sum(t.pieces for t in tasks if t.charge <= 0)
        high = max(repair_pieces.values())
        winners = [r for r, v in repair_pieces.items() if v == high]
        if len(winners) == 1 and district[winners[0]] == "Heights":
            a[31] += 1
        today = defaultdict(int)
        for ids in at_bay.values():
            mask = sum(1 << slot[r] for r in ids)
            for r in ids:
                today[r] |= mask ^ (1 << slot[r])
        for r, others in today.items():
            repeated[r] |= seen[r] & others
            seen[r] |= others
    a[33] = sum(bits.bit_count() for bits in repeated.values()) // 2

    return a[1:]
