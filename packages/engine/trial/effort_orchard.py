"""Independent orchard references on authorized rows."""

from collections import defaultdict, deque
from datetime import date
from itertools import groupby


def orchard(visits: list[tuple]) -> list:
    ordered = sorted(visits, key=lambda row: (row[2], row[0]))
    runs = {}
    plot_days = defaultdict(dict)
    orchard_days = defaultdict(dict)
    balances = defaultdict(int)
    peaks = defaultdict(int)
    drops = defaultdict(int)
    harvests = defaultdict(list)
    totals = defaultdict(lambda: defaultdict(int))
    run_crates = 0

    # A run contributes its signed crate count only when closed and eligible.
    for vid, plot, day, action, crates, net, _, site, hold in ordered:
        ordinal = date.fromisoformat(day).toordinal()
        key = (site, plot)
        last, has_harvest, blocked, signed = runs.get(key, (ordinal, False, False, 0))
        if ordinal - last > 14:
            if has_harvest and not blocked:
                run_crates += signed
            has_harvest, blocked, signed = False, False, 0
        if action == "H":
            has_harvest = True
            signed += crates
            harvests[plot].append((crates, day, vid, net))
            totals[site][plot] += crates
        elif action == "D":
            signed -= crates
        runs[key] = (ordinal, has_harvest, blocked or hold, signed)

        # The two daily summaries use different groupings and measures.
        pday = plot_days[plot].setdefault(day, [0, 0])
        pday[0] += net
        pday[1] += crates
        sday = orchard_days[site].setdefault(day, [0, 0])
        sday[0] += crates
        sday[1] += net if action == "H" else -net

        balances[site] += net
        peaks[site] = max(peaks[site], balances[site])
        drops[site] = max(drops[site], peaks[site] - balances[site])

    run_crates += sum(s for _, h, b, s in runs.values() if h and not b)

    ending_crates = 0
    for days in plot_days.values():
        previous = None
        best_drop = chosen = 0
        # Insertion order is chronological. Keep the first occurrence of a tie.
        for net, crates in days.values():
            if previous is not None and previous - net > best_drop:
                best_drop = previous - net
                chosen = crates
            previous = net
        ending_crates += chosen

    ranked_net = 0
    for days in orchard_days.values():
        top = sorted({c for c, _ in days.values()}, reverse=True)[:2]
        ranked_net += sum(n for c, n in days.values() if c in top)

    inspected_crates = 0
    following = {}
    for _, plot, _, action, crates, _, _, site, hold in reversed(ordered):
        if action == "I":
            following[plot] = (site, hold)
        elif action == "H" and plot in following:
            inspection_site, inspection_hold = following[plot]
            if inspection_hold or inspection_site != site:
                inspected_crates += crates

    selected_net = 0
    for rows in harvests.values():
        target = 3 * sum(row[0] for row in rows)
        taken = 0
        for crates, _, _, net in sorted(rows, key=lambda r: (-r[0], r[1], r[2])):
            if 5 * taken >= target:
                break
            taken += crates
            selected_net += net

    # Maintain totals for only the plots with a positive net in the window.
    window = deque()
    net_by_plot = defaultdict(int)
    crates_by_plot = defaultdict(int)
    positive_count = positive_crates = 0

    def adjust(plot, net, crates):
        nonlocal positive_count, positive_crates
        if net_by_plot[plot] > 0:
            positive_count -= 1
            positive_crates -= crates_by_plot[plot]
        net_by_plot[plot] += net
        crates_by_plot[plot] += crates
        if net_by_plot[plot] > 0:
            positive_count += 1
            positive_crates += crates_by_plot[plot]

    best_count = -1
    window_crates = 0
    for day, rows in groupby(ordered, key=lambda row: row[2]):
        end = date.fromisoformat(day).toordinal()
        while window and window[0][0] < end - 6:
            _, plot, net, crates = window.popleft()
            adjust(plot, -net, -crates)
        for _, plot, _, _, crates, net, _, _, _ in rows:
            window.append((end, plot, net, crates))
            adjust(plot, net, crates)
        if positive_count > best_count:
            best_count = positive_count
            window_crates = positive_crates

    pair_difference = 0
    for plots in totals.values():
        prefix = 0
        for i, crates in enumerate(sorted(plots.values())):
            pair_difference += i * crates - prefix
            prefix += crates

    return [
        run_crates,
        ending_crates,
        "workers",
        ranked_net,
        inspected_crates,
        "fig",
        sum(drops.values()),
        selected_net,
        "rainfall",
        window_crates,
        pair_difference,
    ]
