"""Compile a signed calendar interval over each entity's scoped events."""

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.field_predicates import condition, parse_scalar, predicate
from trial.relation_program import compile_bound
from trial.relation_time import _RESULT, _gap

_FIELDS = {"report", "scope", "target", "anchor", "which", "lower", "upper", "exclude"}


def _offset(text: str) -> int | None:
    if not text:
        return None
    require(re.fullmatch(r"[+-]?[0-9]{1,19}", text) is not None)
    return int(text)


def _sides(lower: int | None, upper: int | None) -> list[tuple[str, str, str]]:
    """Find the nearest obstruction strictly beyond the anchor, allowing a tie at the target."""
    earlier = ("max", "lt", "ge")
    later = ("min", "gt", "le")
    if lower is not None and lower >= 0:
        return [later]
    if upper is not None and upper <= 0:
        return [earlier]
    return [earlier, later]


def interval(release: Release, spec: dict) -> dict:
    """Keep each matching target once, including ties on either endpoint."""
    require(isinstance(spec, dict) and spec.keys() == _FIELDS and all(type(v) is str for v in spec.values()))
    require(spec["report"] in ("rows", "entities", "units", "cents"))
    require(spec["which"] in ("first", "last"))
    lower, upper = _offset(spec["lower"]), _offset(spec["upper"])
    require(lower is not None or upper is not None)
    require(lower is None or upper is None or lower <= upper)

    # Only the shared scope may qualify parents before attaching events.
    steps = predicate(spec["scope"], release)
    target = condition(parse_scalar(spec["target"]), release)
    anchor = spec["anchor"]
    if anchor == "opened":
        require(isinstance(release, RelatedRelease))
    else:
        match = condition(parse_scalar(anchor), release)
        extreme = "min" if spec["which"] == "first" else "max"
        anchor = "v0"
        steps.append(["window", ["entity"], {anchor: [extreme, ["if", match, "day"]]}])

    # The required comparison also drops entities with no matching anchor.
    gap = ["days", anchor, "day"]
    bounds = [["le", gap, upper]] if lower is None else _gap(gap, lower, upper)
    tests = ["and", target, *bounds]
    if spec["exclude"]:
        block = condition(parse_scalar(spec["exclude"]), release)
        outputs = {}
        start = 0 if anchor == "opened" else 1
        for i, (extreme, side, keep) in enumerate(_sides(lower, upper), start):
            key = f"v{i}"
            obstruction = ["and", block, [side, "day", anchor]]
            outputs[key] = [extreme, ["if", obstruction, "day"]]
            tests.append(["or", ["null", key], [keep, "day", key]])
        steps.append(["window", ["entity"], outputs])
    steps.append(["filter", tests])
    plan: dict = {"steps": steps, "result": _RESULT[spec["report"]].copy()}
    if isinstance(release, RelatedRelease):
        plan["grain"] = "detail"
    compile_bound(plan, release)
    return plan
