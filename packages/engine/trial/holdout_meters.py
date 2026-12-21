"""Independent meters references on already authorized inputs."""

from collections import Counter, defaultdict, namedtuple
from datetime import date
from fractions import Fraction


def answers(rows: list[tuple]) -> list:
    Job = namedtuple("Job", "day id meter code minutes cents depot hold month")
    jobs = []
    for ident, meter, iso, code, minutes, cents, _note, depot, hold in rows:
        day = date.fromisoformat(iso)
        month = day.year * 12 + day.month - 1
        jobs.append(Job(day.toordinal(), ident, meter, code, minutes, cents, depot, hold, month))
    jobs.sort()
    result: list = [0] * 20
    result[2] = "technician"
    result[7] = "budget"
    result[12] = "distance"
    result[16] = "slate"

    by_meter = defaultdict(list)
    by_depot = defaultdict(list)
    surveys = set()
    removals = set()
    survey_lengths = defaultdict(list)
    longest_held = {}
    held_at = defaultdict(set)
    for job in jobs:
        by_meter[job.meter].append(job)
        by_depot[job.depot].append(job)
        mq = job.meter, job.month // 3
        if job.code == "S":
            surveys.add(mq)
            if not job.hold:
                survey_lengths[job.day].append(job.minutes)
        if job.code == "R":
            removals.add(mq)
        if job.hold:
            held_at[job.meter].add(job.depot)
            key = job.depot, job.day
            longest_held[key] = max(longest_held.get(key, 0), job.minutes)

    # 7. Filter on the prior quarter before combining durations.
    included = held = 0
    for job in jobs:
        previous = job.meter, job.month // 3 - 1
        if job.code == "A" and previous in surveys and previous not in removals:
            included += job.minutes
            if job.hold:
                held += job.minutes
    if included:
        result[6] = (200 * held + included) // (2 * included)

    # 9. A single benchmark for each date across all depots.
    medians = {d: sorted(vals)[(len(vals) - 1) // 2] for d, vals in survey_lengths.items()}
    for (_, day), duration in longest_held.items():
        if day in medians:
            result[8] += max(0, duration - medians[day])

    routes = defaultdict(list)
    widest = Fraction(0)
    for history in by_meter.values():
        start, end = history[0].depot, history[-1].depot
        # 5. Anchor the return window at the first job away.
        switch = next((j.day for j in history if j.depot != start), None)
        if switch is not None:
            candidates = (j for j in history if j.depot == start and 1 <= j.day - switch <= 30)
            chosen = max(candidates, key=lambda j: (abs(j.cents), j.minutes, -j.id), default=None)
            if chosen is not None:
                result[4] += chosen.cents

        if start != end:
            routes[start, end].append(sum(j.cents for j in history[1:-1]))

        surveyed = False
        cycle_cents = 0
        pending = []
        positives = Counter()
        billed = Counter()
        timed = Counter()
        for j in history:
            # 1 and 11. Only Surveys clear unmatched Adjustments.
            if j.code == "S":
                surveyed = True
                cycle_cents = 0
                pending.clear()
            elif j.code == "A":
                pending.append(j)
                if surveyed and not j.hold:
                    cycle_cents += j.cents
            elif j.code == "R":
                result[0] += cycle_cents
                surveyed = False
                cycle_cents = 0
                if pending:
                    matched = pending.pop()
                    if matched.depot != j.depot:
                        result[10] += abs(matched.minutes - j.minutes)

            # 18. Multiplicities preserve all possible pairings.
            if j.cents > 0:
                positives[j.day, j.cents, j.code] += 1
            elif j.cents < 0:
                result[17] += sum(
                    positives[d, -j.cents, c]
                    for d in range(j.day - 14, j.day)
                    for c in ("S", "A", "R")
                    if c != j.code
                )
            if j.minutes > 0:
                timed[j.depot] += j.minutes
                billed[j.depot] += j.cents

        rates = [Fraction(billed[d], timed[d]) for d in timed]
        if len(rates) >= 2:
            widest = max(widest, max(rates) - min(rates))

    # 14 and 20.
    if routes:
        winner = min(routes, key=lambda pair: (-len(routes[pair]), pair))
        result[13] = sum(routes[winner])
    result[19] = (200 * widest.numerator + widest.denominator) // (2 * widest.denominator)

    placed = defaultdict(set)
    streak_meters = set()
    for depot, history in by_depot.items():
        monthly = defaultdict(Counter)
        credits = defaultdict(set)
        debits = defaultdict(set)
        daily = defaultdict(list)
        adjustment = Counter()
        nonheld = Counter()
        balance = Counter()
        negative_run = Counter()
        for j in history:
            monthly[j.month][j.meter] += j.cents
            if j.cents > 0:
                debits[j.month].add(j.meter)
            elif j.cents < 0:
                credits[j.month].add(j.meter)
            daily[j.day].append(j)
            if j.code == "A":
                adjustment[j.day] += j.minutes
            if not j.hold:
                nonheld[j.meter] += j.minutes

            # 16. The history is already ordered by day and job ID.
            balance[j.meter] += j.cents
            if balance[j.meter] < 0:
                negative_run[j.meter] += 1
            else:
                if negative_run[j.meter] >= 2:
                    result[15] += 1
                negative_run[j.meter] = 0

        # 2. Rank distinct month totals, retaining every tie.
        totals = {m: sum(net.values()) for m, net in monthly.items()}
        levels = sorted(set(totals.values()), reverse=True)
        if len(levels) >= 2:
            for month, total in totals.items():
                if total == levels[1]:
                    result[1] += len(credits[month] & debits[month])

        # 12 and 19. Keep all active meters for the record comparison.
        record = 0
        previous = None
        for month in sorted(monthly):
            net = monthly[month]
            if previous is not None and len(net) > record and totals[month] < previous:
                result[18] += 1
            record = max(record, len(net))
            previous = totals[month]
            amounts = sorted((v for v in net.values() if v > 0), reverse=True)
            threshold = 4 * sum(amounts)
            accumulated = 0
            for value in amounts:
                accumulated += value
                result[11] += 1
                if 5 * accumulated >= threshold:
                    break

        # 4. A zero-minute Adjustment still makes the day active.
        for day, minutes in adjustment.items():
            prior = range(day - 7, day)
            if sum(d in adjustment for d in prior) >= 3 and 7 * minutes > 2 * sum(
                adjustment[d] for d in prior
            ):
                result[3] += 1

        # 6. The third entry's value admits every tie at that place.
        if nonheld:
            ordered = sorted(nonheld.values(), reverse=True)
            cutoff = ordered[min(2, len(ordered) - 1)]
            for meter, duration in nonheld.items():
                if duration >= cutoff:
                    placed[meter].add(depot)

        # 10 and 15. Ordinal day 1 was a Monday.
        weeks = defaultdict(lambda: [0, 0, 0, 0, 0])
        best = (0, 0, 0)
        run_start = 0
        last = None
        run_minutes = 0
        for day in sorted(daily):
            entries = daily[day]
            cents = sum(j.cents for j in entries)
            minutes = sum(j.minutes for j in entries)
            week, weekday = divmod(day - 1, 7)
            stats = weeks[week]
            if weekday < 5:
                stats[0] += cents
                stats[1] += 1
            else:
                stats[2] += cents
                stats[3] += 1
                stats[4] += minutes
            if cents <= 0 or not any(not j.hold for j in entries):
                last = None
                continue
            if last is None or day != last + 1:
                run_start = day
                run_minutes = 0
            last = day
            run_minutes += minutes
            best = max(best, (day - run_start + 1, run_minutes, -run_start))
        length, _, neg_start = best
        for d in range(-neg_start, -neg_start + length):
            streak_meters.update(j.meter for j in daily[d])
        for wd_net, wd_count, we_net, we_count, we_minutes in weeks.values():
            if wd_count and we_count and we_net * wd_count < wd_net * we_count:
                result[14] += we_minutes

    result[5] = sum(1 for m, places in placed.items() if len(places) == 1 and held_at[m] - places)
    result[9] = len(streak_meters)
    return result
