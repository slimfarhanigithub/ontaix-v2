"""An isolated follow-up after the first ratio compiler returned fractional cells."""

from functools import lru_cache

from ontaix_engine.analytics.precise_draft import precise_ratio
from trial.holdout_policy import screen
from trial.holdout_requests import binding
from trial.postgres_load import _check, _sha
from trial.precision_study import EXTRA, SEEDS, expected, fixture, retained
from trial.suggestion_catalog import compact


def inputs():
    for seed in (*SEEDS, *EXTRA):
        yield 34, seed


@lru_cache
def controls(d: int, extra: bool) -> dict[str, str]:
    _check(d == 34)
    prior = retained()
    raw = prior["34-04"]
    _check(raw.count("100.0") == 1)
    drafts = {"first": raw, "repeat": prior["34-04-repeat"], "basis_points": raw.replace("100.0", "10000.0")}
    output = {}
    for key, sql in drafts.items():
        updated = precise_ratio(sql, binding(d))
        _check(updated != sql and " % " in updated and screen(updated, d) is None)
        output[key] = updated
    return output


def targets(d: int, seed: int) -> dict[str, int]:
    # Set differences implement the condition independently of the SQL plans.
    rows = fixture(d, seed)[0][0]
    collected = {(r[1], r[7]) for r in rows if r[3] == "C"}
    parcels = {p for p, _ in collected}
    annotations = {(r[1], r[7]) for r in rows if "HOLD" in (r[6] or "").split("\n")}
    n = len({p for p, _ in annotations - collected} & parcels)
    denominator = len(parcels)

    def rounded(scale: int) -> int:
        if not denominator:
            return 0
        floor, remainder = divmod(scale * n, denominator)
        return floor + int(2 * remainder >= denominator)

    percent = rounded(100)
    _check(percent == expected(d, seed)["34-04/raw"])
    return dict(first=percent, repeat=percent, basis_points=rounded(10000))


def frozen() -> str:
    return _sha(
        compact(
            [
                dict(seed=s, fixture=fixture(d, s), queries=controls(d, s in EXTRA), expected=targets(d, s))
                for d, s in inputs()
            ]
        )
    )
