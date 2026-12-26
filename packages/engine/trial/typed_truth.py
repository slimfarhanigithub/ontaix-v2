"""Private benchmark labels, used only in evaluation. Never imported by request construction."""

import json
from functools import lru_cache

from ontaix_engine.analytics import Selection
from trial.postgres_load import _check
from trial.typed_data import rows
from trial.typed_reference import direct, is_flag, sqlite_value
from trial.typed_requests import SEEDS, release, verified

PIN = "2259b361f3b918d02b9c52721bd380e15a851b5c8b6877e26566a07313f90706"


@lru_cache
def annotations() -> list[list]:
    labels = json.loads(verified("annotations.json", PIN))
    _check(len(labels) == 20)
    for group in labels:
        _check(len(group) == 30 and sum(isinstance(t, str) for t in group) == 5)
    return labels


@lru_cache
def extra_labels() -> list[list]:
    labels = json.loads(
        verified("extra-annotations.json", "a1ff6dc66d3b738bb1a91f7f23fd85055bae923d0e49f77fd54ce64f6579d2b0")
    )
    _check(
        len(labels) == 4 and all(len(g) == 40 and sum(isinstance(t, str) for t in g) == 15 for g in labels)
    )
    return labels


def labels_for(d: int) -> list:
    return annotations()[d] if d < 20 else extra_labels()[d - 20]


def label(job: dict):
    d, pos = map(int, job["id"].split("-"))
    _check(d == job["domain"] and 0 <= d < 24 and 0 <= pos < len(labels_for(d)))
    return labels_for(d)[pos]


def intended(domain: int, truth: list[str]) -> Selection:
    """Map hand labels to plans, never to references or model inputs."""
    op, measure, condition, area, other = truth
    r = release(domain)

    def code(c):
        return r.states[int(c)][1] if c.isdigit() else {"*": "any", "F": "flag", "N": "unflagged"}[c]

    kwargs: dict = dict(
        condition=code(condition),
        area="all" if area == "*" else r.areas[int(area)],
        measure={"units": "units", "money": "cents", "count": "events", "entities": "entities"}[measure],
    )
    if op in ("share", "penetration"):
        return Selection(mode="rate", scale=10000, **kwargs)
    if op == "limit":
        return Selection(mode="rows", min_units=10, below_cents=5000, **kwargs)
    if op in ("twice", "once", "every", "days", "both", "same"):
        qualifier = {"every": "all", "days": "two_days", "same": "same_day"}.get(op, op)
        return Selection.model_validate(
            dict(mode="groups", qualify=qualifier, other=None if other == "*" else code(other), **kwargs)
        )
    return Selection.model_validate(
        dict(mode=op.removesuffix("_match"), filter_first=op.endswith("_match"), **kwargs)
    )


def equivalent(domain: int, truth: list[str], plan: Selection) -> bool:
    expected = intended(domain, truth)
    if (
        plan.qualify in {"same_day", "both"}
        and plan.other == expected.condition
        and plan.condition == expected.other
    ):
        plan = plan.model_copy(update={"condition": plan.other, "other": plan.condition})
    return expected == plan


def reference(domain: int, seed: int) -> dict[int, int]:
    data = list(rows(domain, seed))
    r = release(domain)
    _check(all(is_flag(v[6], r.definition) == v[8] for v in data))
    _check(len(set(v[0] for v in data)) == len(data))
    result = {}
    for i, truth in enumerate(labels_for(domain)):
        if isinstance(truth, str):
            continue
        a = direct(data, truth)
        b = sqlite_value(data, truth)
        _check(type(a) is int and a == b)
        result[i] = a
    _check(len(result) == 25)
    return result


if __name__ == "__main__":
    print("Independent reference figures", sum(len(reference(d, s)) for d in range(20) for s in SEEDS))
