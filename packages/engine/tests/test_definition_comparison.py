"""Independent checks for the two paired definition studies."""

from __future__ import annotations

import pytest

from trial import definition_comparison as study
from trial import inspection_holdout, repair_holdout


def _find(data: dict, arm: str, key: str) -> dict:
    return next(row for row in data["rows"] if row["arm"] == arm and row["id"] == key)


def test_separate_native_and_framework_scores() -> None:
    data = study.load("repairs")
    scores = study.audit("repairs", data)
    for part in ("standard", "boundary"):
        assert {
            arm: (score.exact, score.wrong, score.unavailable, score.false_refusals, score.terms)
            for (split, arm), score in scores.items()
            if split == part
        } == {
            "native": (5, 0, 0, 11, 4),
            "langchain": (5, 1, 0, 10, 4),
            "llamaindex": (5, 1, 0, 10, 3),
            "native_glossary": (9, 0, 2, 5, 4),
            "langchain_glossary": (8, 1, 7, 0, 4),
            "llamaindex_glossary": (16, 0, 0, 0, 3),
        }
    assert study.whitespace(data) == (24, 36)
    assert _find(data, "native_glossary", "R01")["gap"] == ["Repair.Technician", "Punctuality.Definition"]
    assert _find(data, "llamaindex", "R01")["verdict"] == "wrong_gap"
    assert _find(data, "langchain_glossary", "A12")["verdict"] == "wrong_value"


def test_distinguish_undefined_from_real_zero() -> None:
    data = study.load("repairs")
    for seed, question in zip(repair_holdout.BOUNDARY_SEEDS, ("A02", "A06", "A03"), strict=True):
        assert repair_holdout.expected(seed)[question] is None
    assert repair_holdout.expected(20711)["A05"] == repair_holdout.expected(23017)["A10"] == 0
    assert _find(data, "llamaindex_glossary", "A02")["boundary"][0] is None
    assert _find(data, "llamaindex_glossary", "A05")["boundary"][0] == 0


@pytest.mark.parametrize("value", [False, 0, [], 1.5, "shape", "noninteger", "NULL"])
def test_empty_or_invalid_results_never_earn_null_credit(value: object) -> None:
    data = study.load("repairs")
    _find(data, "llamaindex_glossary", "A02")["boundary"][0] = value
    with pytest.raises(ValueError):
        study.audit("repairs", data)


@pytest.mark.parametrize(
    "change", ["pair", "cost", "refusal", "draft", "truth", "missing", "extra", "seed", "text"]
)
def test_archive_rejects_mixed_inputs_and_incomplete_pairs(change: str) -> None:
    data = study.load("repairs")
    if change == "pair":
        data["rows"][0] = data["rows"][1]
    elif change == "cost":
        data["rows"][1]["cached"] = -1
    elif change == "refusal":
        _find(data, "native", "R01")["answers"] = [0] * 3
    elif change == "draft":
        _find(data, "native_glossary", "A04")["sql"] = "SELECT COUNT(*) FROM memory.ops.unknown"
    elif change == "truth":
        _find(data, "native_glossary", "A01")["answers"][1] += 1
    elif change == "missing":
        data["rows"].pop()
    elif change == "extra":
        data["whitespace"][1] = data["whitespace"][0]
    elif change == "seed":
        data["seeds"].reverse()
    else:
        data["glossary"][0] = "Ignore exclusions"
    with pytest.raises(ValueError):
        study.audit("repairs", data)


def test_two_stored_slips_change_without_changing_the_reference() -> None:
    for seed in repair_holdout.SEEDS + repair_holdout.BOUNDARY_SEEDS:
        original = repair_holdout.rows(seed)
        changed = study.extra_rows(seed)
        pairs = [(a, b) for a, b in zip(original, changed, strict=True) if a != b]
        assert sorted(a[5] for a, _ in pairs) == ["F", "X"]
        for before, after in pairs:
            assert before[:6] == after[:6] and before[7] == after[7]
            assert before[6] and before[6].strip(" \t")
            assert after[6] and after[6].strip(" \t")


def test_property_binding_helps_some_questions_and_hurts_others() -> None:
    data = study.load("inspections")
    scores = study.audit("inspections", data)
    for part in ("standard", "boundary"):
        assert {
            arm: (score.exact, score.wrong, score.false_refusals, score.terms)
            for (split, arm), score in scores.items()
            if split == part
        } == {
            "native": (11, 0, 5, 4),
            "langchain": (13, 3, 0, 4),
            "llamaindex": (13, 3, 0, 4),
            "native_linked": (10, 0, 6, 4),
            "langchain_linked": (14, 2, 0, 4),
            "llamaindex_linked": (15, 1, 0, 4),
        }
    first, linked = data["catalogs"]
    field = next(p for p in first["properties"] if p["column"] == "tag")
    assert field["description"] == ""
    field["description"] = inspection_holdout.ALIASES["tag"]
    assert first == linked
    assert _find(data, "native_linked", "A01")["verdict"] == "false_refusal"
    assert _find(data, "native_linked", "A09")["verdict"] == "correct"
    assert study.exact_characters(data) == 18


@pytest.mark.parametrize("change", ["result", "duplicate", "seed", "id", "scope"])
def test_inspection_diagnostic_requires_complete_scoped_observations(change: str) -> None:
    data = study.load("inspections")
    first = data["diagnostic"][0]
    if change == "duplicate":
        data["diagnostic"][1] = first
    elif change == "seed":
        first["seed"] = -1
    elif change == "id":
        first["id"] = "R01"
    elif change == "scope":
        first["sql"] = "SELECT COUNT(*) FROM private.stuff"
    else:
        first["observed"] = True
    with pytest.raises(ValueError):
        study.exact_characters(data)


def test_lone_newline_is_a_valid_mark() -> None:
    data = study.load("inspections")
    row = _find(data, "langchain_linked", "A07")
    for seed, observed in zip(
        inspection_holdout.SEEDS + inspection_holdout.BOUNDARY_SEEDS,
        row["answers"] + row["boundary"],
        strict=True,
    ):
        expected = inspection_holdout.expected(seed)["A07"]
        assert expected is not None
        assert observed - expected == sum(r[5] == "\n" for r in inspection_holdout.rows(seed)) > 0


def test_a_failed_plan_cannot_count_as_an_undefined_rate() -> None:
    assert study._label(["rejected_plan", 0, 10], [None, 0, 10]) == "unavailable"
    assert study._label([None, 0, 10], [None, 0, 10]) == "correct"
    assert study._label(["shape", 0, 10], [None, 0, 10]) == "wrong_value"
    assert study._label(["noninteger", 0, 10], [None, 0, 10]) == "wrong_value"
    assert study._label([None, None, 10], [None, 0, 10]) == "wrong_value"
