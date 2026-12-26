"""Preserve the blind fare trial and its predeclared promotion criteria."""

from __future__ import annotations

import pytest

from trial import route_comparison as study
from trial import route_holdout, route_release


def test_separate_prompt_and_release_hashes_and_identical_inputs() -> None:
    data = study.load()
    summary = study.audit(data)
    assert len(summary) == 8 and len(data["observations"]) == 160
    assert len({r["prompt_sha256"] for r in data["observations"]}) == 80
    assert data["candidate"] == data["system"] + "\n" + data["protocol"][1]
    assert data["glossary_prefix"].startswith(route_release.SUM_RULE)
    assert "Paid = 'P', Voided = 'V'" in data["contexts"][0]
    assert sum(row["n"] for row in data["populations"]) == 1164
    for (arm, part), result in summary.items():
        assert arm in route_release.ARMS and part in ("standard", "boundary")
        totals = result.totals
        assert totals.total == 40
        assert totals.exact == result.first + result.repeat == 2 * result.stable + result.switched
        assert totals.exact + totals.wrong + totals.false_refusals + totals.unavailable == 32
        assert 0 <= totals.terms <= totals.declined <= 8
    unsupported = [r for r in data["observations"] if r["id"] in route_holdout.GAPS]
    assert len(unsupported) == 32 and all(
        r["times"] == r["answers"] == r["boundary"] == [] for r in unsupported
    )


@pytest.mark.parametrize(
    "change",
    [
        "order",
        "catalog",
        "read",
        "arm",
        "gap",
        "scope",
        "status",
        "time",
        "wrong",
        "null",
        "prompt",
        "question",
        "counts",
        "view",
        "token",
        "term",
        "seed",
        "missing",
        "extra",
        "boundary",
        "candidate",
        "rule",
    ],
)
def test_transit_archive_rejects_altered_inputs_and_results(change: str) -> None:
    data = study.load()
    rows = data["observations"]
    gap = next(r for r in rows if r["id"] in route_holdout.GAPS)
    read = next(r for r in rows if r["times"])
    if change == "order":
        rows.reverse()
    elif change == "catalog":
        data["catalogs"][0]["properties"].pop()
    elif change == "read":
        gap["answers"] = [0, 0, 0]
    elif change == "arm":
        gap["arm"] = "new"
    elif change == "gap":
        data["gaps"].pop("R01")
    elif change == "scope":
        read["sql"] = "SELECT COUNT(*) FROM memory.ops.unknown"
    elif change == "status":
        read["status"] = 429
    elif change == "time":
        read["times"][0][0] = True
    elif change == "wrong":
        read["answers"][0] = False
    elif change == "null":
        read["answers"][0] = None
    elif change == "prompt":
        gap["prompt_sha256"] = "f" * 64
    elif change == "question":
        data["questions"]["A01"] += " new definition"
    elif change == "counts":
        data["populations"][0]["counts"][0] += 1
    elif change == "view":
        data["populations"][0]["view_body"] = ""
    elif change == "token":
        read["input"] = 0
    elif change == "term":
        data["definitions"][1][1] = "omit terminal line feeds"
    elif change == "seed":
        data["populations"][1]["seed"] = 42
    elif change == "missing":
        rows.pop()
    elif change == "extra":
        gap["unreviewed"] = False
    elif change == "boundary":
        read["boundary_verdict"] = "altered"
    elif change == "candidate":
        data["candidate"] = data["system"]
    else:
        data["glossary_prefix"] = ""
    with pytest.raises(ValueError):
        study.audit(data)


def test_native_candidate_did_not_clear_every_requirement() -> None:
    data = study.load()
    summary = study.audit(data)
    for part, exact, stable in [("standard", 21, 10), ("boundary", 23, 11)]:
        for arm in route_release.ARMS:
            s = summary[arm, part]
            assert s.totals.exact == (32 if arm == "native_candidate" else exact)
            assert s.stable == (16 if arm == "native_candidate" else stable)
            assert s.totals.false_refusals == (2 if arm == "native" else 0)
            assert (
                s.totals.declined
                == {"native": 8, "native_candidate": 8, "langchain": 2, "llamaindex": 3}[arm]
            )
            assert (
                s.totals.terms == {"native": 8, "native_candidate": 7, "langchain": 2, "llamaindex": 3}[arm]
            )
    checks = study.criteria(data["observations"])
    assert len(checks) == 12
    assert {k for k, v in checks.items() if not v} == {"refusals"}


def test_promotion_checks_pair_provider_time_control_answers_and_strict_refusals() -> None:
    rows = study.load()["observations"]
    candidates = [r for r in rows if r["arm"] == "native_candidate"]
    for row in rows:
        if row["arm"] == "native":
            row["ms"] = 100
        if row["arm"] == "native_candidate":
            row["ms"] = 125
    assert not study.criteria(rows)["time"]
    for r in candidates:
        r["ms"] = 124
    assert study.criteria(rows)["time"]
    control = next(r for r in candidates if r["id"] == "A10")
    control["boundary"][1] += 1
    assert not study.criteria(rows)["boundary_controls"]
    assert study.criteria(rows)["standard_controls"]
    control["verdict"] = "false_refusal"
    assert not study.criteria(rows)["standard_controls"]
    gap = next(r for r in candidates if r["verdict"] == "wrong_gap")
    gap["verdict"] = gap["boundary_verdict"] = "correct"
    gap["gap"] = ["Trip.Driver"]
    assert study.criteria(rows)["refusals"]
    gap["sql"] = "SELECT 1"
    assert not study.criteria(rows)["refusals"]
    for row in candidates:
        if row["id"] in study.WHOLE:
            row["verdict"] = "wrong_value"
    assert not study.criteria(rows)["standard_whole_exact"]
    assert not study.criteria(rows)["standard_whole_stable"]
    assert study.criteria(rows)["boundary_whole_stable"]


def test_separate_multiline_diagnostic_does_not_change_frozen_labels() -> None:
    data = study.load()
    observed = study.load_diagnostic()
    diagnostic = study.diagnostic_results(data, observed)
    supported = [r for r in data["observations"] if r["times"]]
    assert len(diagnostic) == len(supported) == 126
    assert [(r["pass"], r["id"]) for r, ok in diagnostic if r["arm"] == "native_candidate" and not ok] == [
        ("forward", "A09")
    ]
    i = next(i for i, (r, ok) in enumerate(diagnostic) if r["arm"] == "native_candidate" and not ok)
    assert observed["observations"][i][2] == 2 and route_release.diagnostic_expected()["A09"] == 4
    assert supported[i]["verdict"] == supported[i]["boundary_verdict"] == "correct"


@pytest.mark.parametrize("change", ["view", "n", "time", "missing", "order", "answer", "duplicate"])
def test_diagnostic_requires_the_same_scope_and_order(change: str) -> None:
    data = study.load()
    observed = study.load_diagnostic()
    rows = observed["observations"]
    if change == "view":
        observed["view_body"] = ""
    elif change == "n":
        observed["n"] += 1
    elif change == "time":
        rows[1][3][0] = False
    elif change == "missing":
        rows.pop()
    elif change == "order":
        rows.reverse()
    elif change == "answer":
        rows[0][2] += 1
    else:
        rows[1] = rows[0]
    with pytest.raises(ValueError):
        study.diagnostic_results(data, observed)
