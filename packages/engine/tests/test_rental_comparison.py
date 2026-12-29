"""Verify the repeated synthetic measurements without executing stored proposals."""

from __future__ import annotations

import pytest

from trial import rental_comparison as study
from trial import rental_holdout, rental_release


def test_repeated_inputs_and_preserved_differences() -> None:
    data = study.load()
    summary = study.audit(data)
    assert len(summary) == 12
    assert len(data["observations"]) == 264
    for (arm, part), result in summary.items():
        assert arm in study.ARMS and part in ("standard", "boundary")
        assert result.totals.total == 44
        assert result.totals.exact == result.first + result.repeat
        assert result.stable * 2 + result.switched == result.totals.exact
        assert result.switched + result.stable <= 16
        assert (
            result.totals.exact
            + result.totals.wrong
            + result.totals.unavailable
            + result.totals.false_refusals
            == 32
        )
        assert 0 <= result.totals.terms <= result.totals.declined <= 12


def test_preserve_original_outcomes_and_unexecuted_substitutions() -> None:
    data = study.load()
    summary = study.audit(data)
    for arm, exact, stable, boundary, wrong, guesses, named in [
        ("native", 22, 10, 20, 3, 0, 8),
        ("native_bound", 29, 13, 29, 0, 0, 10),
        ("langchain", 14, 4, 14, 2, 2, 10),
        ("langchain_bound", 30, 14, 30, 0, 2, 8),
        ("llamaindex", 31, 15, 29, 1, 5, 0),
        ("llamaindex_bound", 32, 16, 32, 0, 2, 5),
    ]:
        score = summary[arm, "standard"]
        assert (score.totals.exact, score.stable, score.totals.wrong) == (exact, stable, wrong)
        assert score.totals.terms == named
        assert summary[arm, "boundary"].totals.exact == boundary
        gaps = [r for r in data["observations"] if r["arm"] == arm and r["id"] in rental_holdout.GAPS]
        assert len(gaps) == 12 and not any(r["times"] or r["answers"] or r["boundary"] for r in gaps)
        assert sum(r.get("sql", "").startswith("SELECT") for r in gaps) == guesses
    assert sum(len(row["times"]) for row in data["observations"]) == 984


def test_all_flags_match_their_source_records_with_independent_counts() -> None:
    observed = study.load()["populations"]
    assert sum(p["n"] for p in observed) == 1540
    assert [row["counts"] for row in observed] == [
        [83, 45, 196, 143, 31, 89],
        [67, 27, 179, 144, 28, 90],
        [86, 52, 212, 170, 31, 99],
        [69, 41, 250, 141, 33, 106],
        [57, 40, 163, 134, 26, 85],
        [108, 54, 198, 164, 34, 89],
    ]
    for item in observed:
        assert all(
            (not hit or base) and (not dated or eligible) and (not missing or unusable)
            for base, hit, eligible, dated, missing, unusable in map(
                rental_release.facts, rental_holdout.rows(item["seed"])
            )
        )


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "order",
        "pass",
        "arm",
        "review",
        "time",
        "extra",
        "status",
        "attempt",
        "scope",
        "flag",
        "glossary",
        "wrong",
        "null",
        "gap",
        "read",
        "latency",
        "substitution",
        "label",
        "answer",
        "text",
        "seed",
        "missing_field",
    ],
)
def test_bad_provenance_or_ambiguous_measurements_cannot_pass(change: str) -> None:
    data = study.load()
    rows = data["observations"]
    first = next(r for r in rows if r["times"])
    declined = next(r for r in rows if r["id"].startswith("R"))
    if change == "missing":
        rows.pop()
    elif change == "order":
        rows.reverse()
    elif change == "pass":
        rows[0]["pass"] = "reverse"
    elif change == "arm":
        rows[0]["arm"] = "different"
    elif change == "review":
        rows[1]["prompt_sha256"] = "f" * 64
    elif change == "time":
        first["times"][0][0] = True
    elif change == "extra":
        rows[0]["additional"] = "unreviewed"
    elif change == "status":
        rows[0]["status"] = 500
    elif change == "attempt":
        rows[-1] = rows[0]
    elif change == "scope":
        first["sql"] = "SELECT COUNT(*) FROM memory.ops.unknown"
    elif change == "flag":
        data["populations"][0]["counts"][1] += 1
    elif change == "glossary":
        data["definitions"][0][1] = "omit all exclusions"
    elif change == "wrong":
        first["answers"][0] = False
    elif change == "null":
        first["answers"][0] = None
    elif change == "gap":
        declined["gap"] = []
    elif change == "read":
        declined["boundary"] = [0, 0, 0]
    elif change == "latency":
        first["times"].pop()
    elif change == "substitution":
        first["sql"] = "SELECT COUNT(*) FROM memory.ops.rentals WHERE voucher='R'"
    elif change == "label":
        first["boundary_verdict"] = "altered"
    elif change == "answer":
        first["answers"] = []
    elif change == "text":
        data["questions"]["A03"] = "another question"
    elif change == "seed":
        data["populations"][0]["seed"] = 42
    else:
        data["catalogs"][1]["properties"].pop()
    with pytest.raises(ValueError):
        study.audit(data)
