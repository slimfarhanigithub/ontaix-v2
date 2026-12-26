"""Evaluate the frozen scalar requirements only after auditing all five archives."""

from __future__ import annotations

from statistics import median

from trial import placement_comparison
from trial import scope_release as study

ARMS = ("native", "native_candidate")
PRIOR = tuple(name for name in study.FIXTURES if name != "depot")
WHOLE = {f"A{i:02}" for i in range(1, 7)}
LINES = {"A07", "A08", "A09"}
Key = tuple[str, str, str]
Results = dict[Key, dict]


def _group(cases: dict, arm: str) -> Results:
    group = {}
    for name in study.FIXTURES:
        for r in cases[name]["observations"]:
            if r["arm"] == arm:
                k = (name, r["pass"], r["id"])
                if k in group:
                    raise ValueError("Duplicate comparison key.")
                group[k] = r
    expected = {
        (n, p, q) for n, f in study.FIXTURES.items() for p in ("forward", "reverse") for q in f.QUESTIONS
    }
    if set(group) != expected:
        raise ValueError("Incomplete scalar comparison.")
    return group


def _correct_cells(cases: dict, arm: str) -> set[tuple[str, int, str, str]]:
    matches = set()
    for name in PRIOR:
        case = cases[name]
        if not case["extras"]:
            continue
        n = sum(bool(r["times"]) for r in case["observations"])
        for i, (r, ok) in enumerate(placement_comparison.diagnostics(name, case)):
            if r["arm"] == arm and ok:
                matches.add((name, i // n, r["pass"], r["id"]))
    return matches


def _improvement(old: Results, new: Results, field: str, keys: set[Key]) -> tuple[bool, bool]:
    wins = [{k for k in keys if group[k][field] == "correct"} for group in (old, new)]
    stable = [{(name, q) for name, p, q in w if p == "forward" and (name, "reverse", q) in w} for w in wins]
    return len(wins[1]) > len(wins[0]), len(stable[1]) > len(stable[0])


def no_new_wrong_cell(before: list, after: list, gold: list[int]) -> bool:
    """On depot questions an earlier error marker is not a returned number."""
    if not after:
        return True
    for i, (current, wanted) in enumerate(zip(after, gold, strict=True)):
        if type(current) is int and current == wanted:
            continue
        if not before or type(before[i]) is not int or before[i] == wanted:
            return False
    return True


def criteria(cases: dict) -> dict[str, bool]:
    """Every condition must hold. Scores from other domains cannot offset a failed control."""
    old, new = (_group(cases, a) for a in ARMS)
    gaps = {k for k in old if k[2] in study.FIXTURES[k[0]].GAPS}
    known = {k for k in gaps if k[0] in PRIOR}
    prior = {k for k in old if k[0] in PRIOR and k not in gaps}
    depot = set(old) - gaps - prior
    whole = {k for k in depot if k[2] in WHOLE}

    def refusal(r: dict) -> bool:
        return "gap" in r and "sql" not in r and "failed" not in r

    checks = {
        "provider time": median(r["ms"] for r in new.values()) < 1.25 * median(r["ms"] for r in old.values()),
        "depot named refusals": all(refusal(new[k]) and new[k]["verdict"] == "correct" for k in gaps - known),
        "prior refusals": all(refusal(new[k]) for k in known),
        "prior named refusals": sum(new[k]["verdict"] == "correct" for k in known)
        >= sum(old[k]["verdict"] == "correct" for k in known),
        "diagnostic preservation": _correct_cells(cases, ARMS[0]) <= _correct_cells(cases, ARMS[1]),
    }
    for part, field, values, seeds in (
        ("standard", "verdict", "answers", study.depot_holdout.SEEDS),
        ("boundary", "boundary_verdict", "boundary", study.depot_holdout.BOUNDARY_SEEDS),
    ):
        for label, keys in (("depot", depot), ("whole", whole), ("prior", prior)):
            exact, stable = _improvement(old, new, field, keys)
            checks[f"{part} {label} exact"] = exact
            checks[f"{part} {label} stable"] = stable
        checks[f"{part} lines"] = all(
            new[k][field] == "correct" for k in depot | prior if k[0] in ("fares", "depot") and k[2] in LINES
        )
        checks[f"{part} depot control"] = all(
            (old[k][field] != "correct" or new[k][field] == "correct")
            and (new[k][field] != "false_refusal" or old[k][field] == "false_refusal")
            for k in depot
        )
        gold = [study.depot_holdout.expected(seed) for seed in seeds]
        checks[f"{part} depot cells"] = all(
            no_new_wrong_cell(old[k][values], new[k][values], [record[k[2]] for record in gold])
            for k in depot
        )
        for label, verdict in (("wrong", "wrong_value"), ("false refusals", "false_refusal")):
            checks[f"{part} prior {label}"] = all(
                sum(new[k][field] == verdict for k in prior if k[0] == name)
                <= sum(old[k][field] == verdict for k in prior if k[0] == name)
                for name in PRIOR
            )
    return checks
