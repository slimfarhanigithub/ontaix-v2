"""Post hoc coverage check. No fitting, calls or changes to registered outcomes."""

from __future__ import annotations

from itertools import combinations
from math import comb

from trial import write_paths as paths
from trial.suggestion_catalog import check
from trial.write_path_score import labels


def stress(domain: str, raw: list[str], relevant: set[int], occupied: set[int]) -> dict:
    """All masks of six locations in one domain. Unknown and conflict have equal priority."""
    n = len(raw)
    check(n == 16 and len(relevant) == 8 and len(occupied) == 14)
    # Compare only the first six nonempty locations in each control prefix.
    orders = (list(range(n)), list(reversed(range(n))))
    baseline = [set([i for i in order if i in occupied][:6]) - relevant for order in orders]
    scores: list[int] = []
    no_new = both_orders = 0
    for masked in combinations(range(n), 6):
        flags = raw.copy()
        for i in masked:
            flags[i] = "unknown"
        counts: list[int] = []
        new_wrong = False
        for order, wrong in zip(orders, baseline, strict=True):
            ids = paths.tiers([flags[i] for i in order])
            selected = {order[i] for i in ids[:6]}
            counts.append(len(selected & relevant))
            new_wrong |= bool((selected - relevant) - wrong)
        scores.append(sum(counts))
        no_new += not new_wrong
        both_orders += all(c > 6 - len(w) for c, w in zip(counts, baseline, strict=True))
    check(len(scores) == comb(16, 6))
    return dict(
        domain=domain,
        masks=len(scores),
        hits=sum(scores),
        minimum=min(scores),
        maximum=max(scores),
        no_new=no_new,
        both_orders=both_orders,
    )


def all_masks() -> list[dict]:
    truth, other = labels()
    check(truth == other)
    readers = paths.verified("readers.json", paths.READERS)
    specs = paths.verified("catalogs.json", paths.SCHEMAS)
    results = []
    for domain in sorted({s[0] for s in specs}):
        rows = [s for s in specs if s[0] == domain]
        observed = [(a, b) for d, t, a, b in readers if d == domain]
        check(all(a != "unclear" for a, _ in observed))
        raw = [paths.consensus(a, b) for a, b in observed]
        wanted = {i for i, s in enumerate(rows) if truth[domain, s[1]]}
        occupied = {i for i, s in enumerate(rows) if s[2] > 0}
        results.append(stress(domain, raw, wanted, occupied))
    return results


if __name__ == "__main__":
    for result in all_masks():
        print(result)
