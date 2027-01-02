def archive(rows):
    """Return one reference result for each question in the archive bank."""
    from collections import Counter, defaultdict, namedtuple
    from datetime import date

    Scan = namedtuple("Scan", "id volume day op pages cents note room held")
    scans = sorted(
        (Scan(*row) for row in rows),
        key=lambda s: (s.day, s.id),
    )
    out: list = [0] * 41  # Use one-based question numbers internally.
    out[4] = "operator"
    out[8] = "quartz"
    out[11] = "duration"
    out[15] = "scanner"
    out[20] = "language"
    out[24] = "onyx"
    out[27] = "weight"
    out[33] = "temperature"
    if not scans:
        return out[1:]

    volumes = defaultdict(list)
    rooms = defaultdict(list)
    daily = defaultdict(lambda: defaultdict(list))
    monthly = defaultdict(Counter)
    number = {s.day: date.fromisoformat(s.day).toordinal() for s in scans}
    last_week = number[scans[-1].day] - 6
    recent = defaultdict(set)
    for s in scans:
        volumes[s.volume].append(s)
        rooms[s.room].append(s)
        daily[number[s.day]][s.room].append(s)
        monthly[s.day[:7]][s.volume] += s.pages
        if number[s.day] >= last_week:
            recent[s.op].add(s.volume)
        if "HOLD" in (s.note or "") and not s.held:
            out[13] += 1
    out[17] = len(recent["K"] - recent["C"])

    final_rooms = defaultdict(Counter)
    for history in volumes.values():
        first, last = history[0], history[-1]
        if (
            first.op == "C"
            and last.op == "K"
            and first.room != last.room
            and any(s.op == "R" for s in history[1:-1])
        ):
            out[1] += 1
        held = [s for s in history if s.held]
        if held:
            out[3] += held[0].cents
            last_hold = held[-1].day
            if last.day > last_hold and not any(s.op == "K" and s.day > last_hold for s in history):
                out[35] += 1

        room_days = defaultdict(set)
        op_days = defaultdict(set)
        day_scans = defaultdict(list)
        counts = Counter()
        captures = Counter()
        balance = 0
        negative = False
        for s in history:
            d = number[s.day]
            room_days[s.room].add(d)
            op_days[s.op].add(d)
            day_scans[d].append(s)
            counts[s.room] += 1
            balance += s.cents
            if balance < 0:
                negative = True
            if s.op == "C":
                captures[d, s.room] += 1
            elif s.op == "K":
                for gap in (1, 2, 3):
                    for room in ("Juniper", "Maple", "Slate"):
                        if room != s.room:
                            out[28] += captures[d - gap, room]

        if len(room_days) == 3:
            starts = [min(days) for days in room_days.values()]
            out[29] += max(starts) - min(starts)
        if any(
            d + 1 in room_days["Juniper"] and d not in room_days["Slate"] and d + 1 not in room_days["Slate"]
            for d in room_days["Maple"]
        ):
            out[5] += 1
        for prev, cur in zip(history, history[1:], strict=False):
            if prev.room != cur.room:
                out[9] = max(out[9], prev.pages - cur.pages)
            if prev.day == cur.day and not prev.held and cur.held:
                out[19] += 1
        if op_days["K"] and op_days["K"].isdisjoint(op_days["R"]):
            out[10] += 1
        if first.day != last.day:
            out[14] += abs(first.pages - last.pages)
        for group in day_scans.values():
            if len(group) >= 2 and len({s.room for s in group}) == 1 and sum(s.cents for s in group) < 0:
                out[16] += 1
        if len(counts) >= 2:
            busiest = min(counts, key=lambda room: (-counts[room], room))
            out[18] += sum(s.pages for s in history if s.room != busiest)
        if op_days["C"] and op_days["K"] and min(op_days["K"]) < min(op_days["C"]):
            out[22] += 1
        final_rooms[first.day, first.room][last.room] += 1
        if negative and balance >= 0:
            out[26] += 1

        for i, s in enumerate(history):
            if s.op == "K" and not s.held:
                out[32] += sum(t.pages for t in history[:i] if t.room == s.room)
                break
        distinct = sorted({s.pages for s in history}, reverse=True)
        if len(distinct) >= 2:
            out[34] += distinct[1]
        if any(s.cents > 0 for s in history) and any(s.cents < 0 for s in history):
            out[38] += abs(balance)
        maple = counts["Maple"]
        if 0 < maple < len(history) and all(s.room == "Maple" for s in history[:maple]):
            out[39] += 1

    for counts in final_rooms.values():
        prior = 0
        for total in counts.values():
            out[23] += prior * total
            prior += total

    reworked = {}
    totals = {}
    prior_pages = {}
    last_lead = None
    run = 0
    for d in sorted(daily):
        pages = {}
        cents = {}
        rework_rooms = set()
        held_rework = False
        reworked[d] = 0
        for room, group in daily[d].items():
            pages[room] = sum(s.pages for s in group)
            cents[room] = sum(s.cents for s in group)
            if room in prior_pages and pages[room] > prior_pages[room]:
                out[30] += 1
            prior_pages[room] = pages[room]
            captured = [s for s in group if s.op == "C"]
            checked = [s for s in group if s.op == "K"]
            if captured and checked:
                diff = sum(s.pages for s in captured) - sum(s.pages for s in checked)
                out[2] += max(0, diff)
            if checked:
                best = min(checked, key=lambda s: (-s.pages, s.id))
                if best.note is None:
                    out[21] += best.cents
            for s in group:
                if s.op == "R":
                    rework_rooms.add(room)
                    reworked[d] += s.pages
                    if s.held:
                        held_rework = True

            in_window = {s.volume for end in (d - 2, d - 1, d) for s in daily.get(end, {}).get(room, ())}
            out[36] = max(out[36], len(in_window))

        totals[d] = sum(pages.values())
        if len(set(cents.values())) == 3:
            out[7] += 1
        if len(pages) >= 2 and min(pages, key=lambda r: (-pages[r], r)) == "Maple":
            out[12] += 1
        if pages.get("Juniper", 0) > pages.get("Slate", 0):
            run = run + 1 if last_lead == d - 1 else 1
            last_lead = d
            out[25] = max(out[25], run)
        if len(rework_rooms) == 2 and not held_rework:
            out[31] += 1
    ranking = sorted(reworked, key=lambda d: (-reworked[d], d))
    if len(ranking) >= 2:
        out[6] = totals[ranking[1]]

    for history in rooms.values():
        for a, b, c in zip(history, history[1:], history[2:], strict=False):
            if len({a.volume, b.volume, c.volume}) == 3 and len({a.op, b.op, c.op}) == 3:
                out[37] += 1
    winners = {min(pages, key=lambda v: (-pages[v], v)) for pages in monthly.values()}
    out[40] = len(winners)
    return out[1:]
