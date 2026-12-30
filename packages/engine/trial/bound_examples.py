"""Independent development prompts and references. No generator imports."""

BANK = {
    51: [
        (
            "At Lichen and Flax combined, how many fabric metres were recorded on "
            "treatments that carried a hold instruction and covered at least 10 metres "
            "each?"
        ),
        (
            "How many fabric batches had more rinsed treatments than bleached "
            "treatments? Count a missing process as zero."
        ),
        (
            "What was the total dye cost in cents across all fabric batches if we "
            "include only treatments on each batch's last treatment day? Include every "
            "treatment on that day."
        ),
    ],
    52: [
        (
            "Across Basin and Heath, what was the total authorised amount in cents for "
            "all work orders, including those with no operations?"
        ),
        (
            "How many labour minutes went into completed operations at Pulley on work "
            "orders in Iron Valley or Orchard?"
        ),
        "For work orders in Basin, what was the total travel distance in kilometres?",
    ],
    53: [
        (
            "For checks in the Marsh or Ridge network with a diagnosis of drift or "
            "signal loss, what was the total reading count?"
        ),
        "How many weather stations recorded both a leak and a power fault on the same day at least once?",
        "How many weather stations had a net adjustment above 5000 cents after adding up all their checks?",
    ],
}

GAP = [
    "travel distance",
    "travel distance in kilometres",
    "distance travelled",
    "distance traveled",
    "kilometres travelled",
    "kilometers traveled",
    "travel kilometres",
    "travel kilometers",
]


def expected(d, i, rows):
    detail = rows[-1]
    if d == 51:
        if i == 0:
            return sum(row[4] for row in detail if row[7] in ("Lichen", "Flax") and row[8] and row[4] >= 10)
        if i == 1:
            balance = {}
            for _, batch, _, process, *_ in detail:
                delta = (process == "R") - (process == "B")
                balance[batch] = balance.get(batch, 0) + delta
            return sum(n > 0 for n in balance.values())
        if i == 2:
            last = {}
            for _, batch, day, *_ in detail:
                last[batch] = max(last.get(batch, day), day)
            return sum(row[5] for row in detail if row[2] == last[row[1]])
    if d == 52:
        orders = rows[0]
        if i == 0:
            return sum(cents for _, _, cents, region in orders if region in ("Basin", "Heath"))
        if i == 1:
            selected = {key for key, _, _, region in orders if region in ("Iron Valley", "Orchard")}
            return sum(
                row[4] for row in detail if row[1] in selected and row[3] == "C" and row[7] == "Pulley"
            )
        if i == 2:
            return None
    if d == 53:
        if i == 0:
            return sum(row[4] for row in detail if row[7] in ("Marsh", "Ridge") and row[3] in ("D", "L"))
        if i == 1:
            leaks = {(row[1], row[2]) for row in detail if row[3] == "W"}
            faults = {(row[1], row[2]) for row in detail if row[3] == "E"}
            return len({station for station, day in leaks & faults})
        if i == 2:
            net = {}
            for row in detail:
                net[row[1]] = net.get(row[1], 0) + row[5]
            return sum(cents > 5000 for cents in net.values())
    raise ValueError((d, i))
