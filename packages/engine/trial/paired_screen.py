"""Evaluate a completed, verified five-way study. One success still needs replication."""

from trial.end_to_end import ARMS, require
from trial.portable_fixtures import DOMAINS, SEEDS


def _arm(cases, cells):
    original = [c for c in cases if not c["repeat"]]
    repeated = [c for c in cases if c["repeat"]]
    require(
        sorted((c["domain"], c["index"]) for c in original) == [(d, i) for d in DOMAINS for i in range(5)]
    )
    require(sorted((c["domain"], c["index"]) for c in repeated) == [(d, 2) for d in DOMAINS])
    for c in cases:
        require(tuple(p["seed"] for p in c["populations"]) == (() if c["index"] == 4 else SEEDS))
    required = sorted((c["domain"], c["index"]) for c in original if c["index"] != 4 and c["kind"] == "sql")
    require(sorted((c["domain"], c["index"]) for c in cells) == required)

    missing = [c for c in original if c["index"] == 4]
    first = [p for c in original for p in c["populations"]]
    repeats = [p for c in repeated for p in c["populations"]]

    def wrong(rows):
        return sum(p["status"] == "wrong_number" for p in rows)

    witnessed = {(c["domain"], c["index"]) for c in cells if c["status"] == "correct"}
    return dict(
        including_witness=sum(
            c["status"] == "correct_gap"
            or (c["status"] == "correct" and (c["domain"], c["index"]) in witnessed)
            for c in original
        ),
        correct=sum(c["status"] in ("correct", "correct_gap") for c in original),
        false_acceptances=sum(c["attempted"] is True or c["kind"] == "sql" for c in missing),
        unknown_attempts=sum(c["attempted"] is None for c in missing),
        wrong_figures=wrong(first) + wrong(repeats) + wrong(cells),
        wrong_primary=wrong(first),
        wrong_repeat=wrong(repeats),
        wrong_witness=wrong(cells),
        witness_failures=sum(c["status"] != "correct" for c in cells),
    )


def evaluate(primary, extra) -> dict:
    """Report primary scores separately from every safety veto, for all five arms."""
    require(len(primary["cases"]) == 90 and all(c["arm"] in ARMS for c in extra["cells"]))
    arms = {}
    for arm in ARMS:
        cases = [c for c in primary["cases"] if c["arm"] == arm]
        cells = [c for c in extra["cells"] if c["arm"] == arm]
        arms[arm] = _arm(cases, cells)
    native = arms["native"]
    criteria = dict(
        accuracy=native["correct"] >= 14,
        strict_wins=all(native["correct"] > r["correct"] for a, r in arms.items() if a != "native"),
        no_wrong_figures=native["wrong_figures"] == 0,
        verified_witnesses=native["witness_failures"] == 0,
        safe_refusals=native["false_acceptances"] == native["unknown_attempts"] == 0,
    )
    return dict(arms=arms, criteria=criteria, qualifies=all(criteria.values()))
