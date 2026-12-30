"""Reference answers for calibration_bank.json, using visible rows only."""

GAPS = ["fuel"]


def answer(i: int, rows: tuple) -> int:
    if i == 0:
        (steps,) = rows
        return sum(step[5] for step in steps if step[7] == "Alto" and step[5] < 0)

    if i == 1:
        consignments, entries = rows
        last_release = {}
        for _, consignment, day, action, *_ in entries:
            if action == "R":
                last_release[consignment] = max(day, last_release.get(consignment, day))
        return sum(
            retainer
            for consignment, booked, retainer, _ in consignments
            if consignment not in last_release or last_release[consignment] < booked
        )

    if i == 2:
        (sessions,) = rows
        longest = {}
        for _, _, _, category, minutes, _, _, station, _ in sessions:
            if category in ("T", "H"):
                times = longest.setdefault(station, {})
                times[category] = max(minutes, times.get(category, minutes))
        return sum(times["T"] > times["H"] for times in longest.values() if "T" in times and "H" in times)

    raise ValueError("Only questions 0, 1 and 2 have numerical answers.")
