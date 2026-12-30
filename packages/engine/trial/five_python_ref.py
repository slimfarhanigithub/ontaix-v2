"""Integer references over the already scoped tables of the five-way trial."""


def answer(d: int, i: int, rows: tuple) -> int:
    """Evaluate one numerical question using only the supplied population."""
    if d == 38:
        (steps,) = rows
        if i == 0:
            return sum(
                tiles
                for _, _, _, stage, tiles, _, _, kiln, blank in steps
                if kiln in {"Violet", "Snow"} and blank and stage in {"F", "G"}
            )
        if i == 1:
            kilns: dict[int, set[str]] = {}
            for _, lot, _, _, _, _, _, kiln, _ in steps:
                kilns.setdefault(lot, set()).add(kiln)
            return sum(len(sites) >= 2 for sites in kilns.values())
        if i == 2:
            last_day: dict[int, str] = {}
            areas = {"Alto", "Indigo"}
            for _, lot, day, _, _, _, _, kiln, _ in steps:
                if kiln in areas:
                    if lot not in last_day or day > last_day[lot]:
                        last_day[lot] = day
            return sum(
                tiles
                for _, lot, day, stage, tiles, _, _, kiln, _ in steps
                if kiln in areas and day == last_day[lot] and stage in {"R", "W"}
            )
        if i == 3:
            fired = sum(cents for _, _, _, stage, _, cents, *_ in steps if stage == "F")
            dried = sum(cents for _, _, _, stage, _, cents, *_ in steps if stage == "D")
            return fired - dried

    if d == 39:
        consignments, entries = rows
        if i == 0:
            eligible = {cid for cid, _, _, district in consignments if district in {"Canal", "North Shore"}}
            return sum(
                toll for _, cid, _, _, _, toll, _, quay, _ in entries if quay == "Spruce" and cid in eligible
            )
        if i == 1:
            manifested = {cid for _, cid, *_ in entries}
            return sum(cid not in manifested for cid, *_ in consignments)
        if i == 2:
            net = {cid: 0 for cid, *_ in consignments}
            for _, cid, _, action, crates, *_ in entries:
                if action == "L":
                    net[cid] += crates
                elif action == "R":
                    net[cid] -= crates
            return sum(retainer for cid, _, retainer, _ in consignments if net[cid] > 0)
        if i == 3:
            booked = {cid: day for cid, day, _, _ in consignments}
            held = {cid for _, cid, day, *_, hold in entries if hold and day > booked[cid]}
            return len(held)

    if d == 40:
        (sessions,) = rows
        if i == 0:
            return sum(
                minutes
                for _, _, _, category, minutes, _, _, station, hold in sessions
                if station == "Old Mill" and category == "H" and not hold
            )
        if i == 1:
            serviced = {(bike, day) for _, bike, day, code, *_ in sessions if code == "S"}
            tested = {(bike, day) for _, bike, day, code, *_ in sessions if code == "T"}
            return len({bike for bike, _ in serviced & tested})
        if i == 2:
            chosen: dict[int, tuple[int, str, int, int]] = {}
            for sid, bike, day, code, minutes, cents, *_ in sessions:
                if code == "H":
                    candidate = (-minutes, day, sid, cents)
                    if bike not in chosen or candidate[:3] < chosen[bike][:3]:
                        chosen[bike] = candidate
            return sum(cents for _, _, _, cents in chosen.values())
        if i == 3:
            totals: dict[tuple[str, str], int] = {}
            for _, _, day, _, minutes, _, _, station, _ in sessions:
                key = (station, day)
                totals[key] = totals.get(key, 0) + minutes
            return max(totals.values(), default=0)

    raise ValueError(f"No numerical question for domain {d} at index {i}")
