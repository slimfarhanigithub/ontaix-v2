"""Offline summaries and paired domain intervals for the T-001 structured trial."""

from collections import Counter, defaultdict
from math import ceil
from random import Random
from statistics import median

_ARMS = ("typed", "native", "langchain", "llamaindex")
_DOMAINS = range(20)
_SUPPORTED = 25
_GAPS = 5
_DRAWS = 10_000


def _timings(values: list[float]) -> dict:
    values.sort()
    return {
        "count": len(values),
        "total": sum(values),
        "median": median(values) if values else None,
        "p95": values[ceil(0.95 * len(values)) - 1] if values else None,
    }


def _accuracy(rows: list[dict]) -> dict:
    correct = sum(row["verdict"] == "correct" for row in rows)
    return {
        "correct": correct,
        "supported": len(rows),
        "accuracy": correct / len(rows) if rows else None,
    }


def _groups(rows: list[dict], field: str) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return {key: _accuracy(groups[key]) for key in sorted(groups)}


def metrics(scores: list[dict], arm: str) -> dict:
    """Summarize one arm. Cost includes all calls. Read timings are per read."""
    if arm not in (*_ARMS, "guided", "composed"):
        raise ValueError(f"Unknown arm {arm!r}")
    rows = [row for row in scores if row["arm"] == arm]
    supported = [row for row in rows if row["supported"]]
    result = _accuracy(supported)
    strict = [row for row in supported if row["strict"] is True]
    gaps = Counter(row["verdict"] for row in rows if not row["supported"])
    refusals = gaps["correct_gap"] + gaps["wrong_gap"]
    calls = [row["metrics"] for row in rows]
    tokens = {key: sum(call[key] for call in calls) for key in ("input", "cached", "output")}
    eur = (
        (tokens["input"] - tokens["cached"]) * 2.187685
        + tokens["cached"] * 0.218769
        + tokens["output"] * 10.938426
    ) / 1_000_000
    return {
        **result,
        "strict": len(strict) if arm in {"typed", "guided"} else None,
        "strict_correct": _accuracy(strict)["correct"] if arm in {"typed", "guided"} else None,
        "unsupported": gaps.total(),
        "refusals": refusals,
        "correct_gap": gaps["correct_gap"],
        "wrong_gap": gaps["wrong_gap"],
        "reason_accuracy": gaps["correct_gap"] / refusals if refusals else None,
        "false_acceptance": gaps["false_acceptance"],
        "verdicts": dict(Counter(row["verdict"] for row in rows)),
        "gap_verdicts": dict(gaps),
        "domains": _groups(supported, "domain"),
        "families": _groups(supported, "family"),
        "provider_ms": _timings([call["ns"] / 1_000_000 for call in calls]),
        "read_ms": _timings([ms for row in rows for ms in row["read_ms"]]),
        "tokens": tokens,
        "eur": eur,
        "eur_per_exact": eur / result["correct"] if result["correct"] else None,
    }


def _paired_counts(scores: list[dict]) -> dict[str, list[int]]:
    questions = {arm: {} for arm in _ARMS}
    counts = {arm: [0] * len(_DOMAINS) for arm in _ARMS}
    for row in scores:
        arm, domain, name = row["arm"], row["domain"], row["id"]
        if arm not in questions or type(domain) is not int or domain not in _DOMAINS:
            raise ValueError("Invalid trial arm or domain")
        if not isinstance(name, str) or not name or type(row["supported"]) is not bool:
            raise ValueError("Invalid question identifier or support flag")
        key = (domain, name)
        if key in questions[arm]:
            raise ValueError(f"Duplicate score for {arm} {key}")
        questions[arm][key] = (row["supported"], row["family"])
        if row["supported"] and row["verdict"] == "correct":
            counts[arm][domain] += 1

    reference = questions["typed"]
    if any(other != reference for other in questions.values()):
        raise ValueError("Arms must match on domain, question, support and family")
    sizes = Counter((d, supported) for (d, _), (supported, _) in reference.items())
    for domain in _DOMAINS:
        if sizes[domain, True] != _SUPPORTED or sizes[domain, False] != _GAPS:
            raise ValueError(f"Incomplete or unbalanced trial domain {domain}")
    return counts


def intervals(scores: list[dict]) -> dict:
    """Nearest-rank 95% percentile intervals in proportions, paired by domain."""
    counts = _paired_counts(scores)
    rng = Random(271828)
    samples = defaultdict(list)
    for _ in range(_DRAWS):
        draw = rng.choices(_DOMAINS, k=len(_DOMAINS))
        totals = {arm: sum(hits[d] for d in draw) for arm, hits in counts.items()}
        for arm, total in totals.items():
            samples[arm].append(total)
            if arm != "typed":
                samples[f"typed_minus_{arm}"].append(totals["typed"] - total)

    denominator = len(_DOMAINS) * _SUPPORTED
    bounds = {}
    for key, values in samples.items():
        values.sort()
        bounds[key] = [values[ceil(q * _DRAWS) - 1] / denominator for q in (0.025, 0.975)]
    return bounds
