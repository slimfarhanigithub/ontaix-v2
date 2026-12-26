"""Verify the frozen cross-over of native and framework text drafts offline."""

from __future__ import annotations

import hashlib

import pytest

from trial import mark_comparison as study
from trial import mark_holdout as fixture
from trial import mark_release as release


def test_preserve_full_matrix_and_supported_denominators() -> None:
    data = study.load()
    summary = study.audit(data)
    assert len(data["observations"]) == 384 and len(summary) == 24
    assert len({r["prompt_sha256"] for r in data["observations"]}) == 192
    assert sum(r["n"] for r in data["populations"]) == 1237
    assert [sum(p["counts"][i] for p in data["populations"]) for i in range(4)] == [156, 104, 265, 176]
    assert data["glossary_prefix"].startswith(release.SUM_RULE)
    assert data["protocol"][2] == release.HINT
    for (arm, population), score in summary.items():
        assert arm in release.ARMS and population in ("standard", "boundary")
        totals = score.totals
        assert totals.total == 32
        assert score.first + score.repeat == 2 * score.stable + score.switched == totals.exact
        assert score.stable + score.switched <= 12
        assert totals.exact + totals.wrong + totals.false_refusals + totals.unavailable == 24
        assert 0 <= totals.terms <= totals.declined <= 8
    gaps = [row for row in data["observations"] if row["id"] in fixture.GAPS]
    assert len(gaps) == 96 and all(row["times"] == row["answers"] == row["boundary"] == [] for row in gaps)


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
        "oracle",
        "weights",
        "view",
        "token",
        "term",
        "seed",
        "missing",
        "extra",
        "boundary",
        "instruction",
        "sum_rule",
    ],
)
def test_changed_or_partial_evidence_is_rejected(change: str) -> None:
    data = study.load()
    rows = data["observations"]
    gap = next(r for r in rows if r["id"] in fixture.GAPS)
    read = next(r for r in rows if r["times"])
    if change == "order":
        rows.reverse()
    elif change == "catalog":
        data["catalogs"][0] = data["catalogs"][1]
    elif change == "read":
        gap["answers"] = [0, 0, 0]
    elif change == "arm":
        gap["arm"] = "new"
    elif change == "gap":
        data["gaps"]["native"].pop("R01")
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
        gap["prompt_sha256"] = hashlib.sha256(b"replacement").hexdigest()
    elif change == "oracle":
        data["questions"]["A01"] += " new definition"
    elif change == "weights":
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
    elif change == "instruction":
        data["instructions"]["native_hint"] = ""
    else:
        data["glossary_prefix"] = ""
    with pytest.raises(ValueError):
        study.audit(data)


@pytest.mark.parametrize(
    "change", ["shuffle", "missing", "swap", "wrong", "time", "misread", "flag", "schema"]
)
def test_calendar_measurements_retain_scope_order_and_types(change: str) -> None:
    data = study.load()
    cal = data["calendar"]
    cells = cal["observations"]
    if change == "shuffle":
        cells.reverse()
    elif change == "missing":
        cells.pop()
    elif change == "swap":
        cells[0][1] = "0" * 64
    elif change == "wrong":
        cells[0][2] = True
    elif change == "time":
        cells[0][3][1] = True
    elif change == "misread":
        cells[0][3][1] = 0
    elif change == "flag":
        cal["counts"][1] += 1
    else:
        cal["view_body"] = ""
    with pytest.raises(ValueError):
        study.calendar_results(data)


def test_keep_independent_outcomes_and_unexecuted_guesses() -> None:
    data = study.load()
    summary = study.audit(data)
    calendar = study.calendar_results(data)
    assert len(calendar) == 284 and sum(ok for _, ok in calendar) == 261
    for arm, exact, stable, wrong, guesses, named in (
        ("native", 13, 6, 8, 0, 8),
        ("native_hint", 23, 11, 0, 0, 7),
        ("native_bound", 24, 12, 0, 0, 8),
        ("native_both", 24, 12, 0, 0, 8),
        ("langchain", 17, 8, 7, 6, 2),
        ("langchain_hint", 24, 12, 0, 4, 4),
        ("langchain_bound", 24, 12, 0, 4, 4),
        ("langchain_both", 24, 12, 0, 4, 4),
        ("llamaindex", 16, 7, 8, 4, 2),
        ("llamaindex_hint", 24, 12, 0, 6, 2),
        ("llamaindex_bound", 24, 12, 0, 5, 3),
        ("llamaindex_both", 24, 12, 0, 8, 0),
    ):
        for split in ("standard", "boundary"):
            score = summary[arm, split]
            assert (score.totals.exact, score.stable, score.totals.wrong) == (exact, stable, wrong)
            assert score.totals.terms == named
        assert sum(ok for row, ok in calendar if row["arm"] == arm) == exact
        release_catalog = release.catalogs()[release.release_index(arm)]
        attempts = [
            j["sql"]
            for j in data["observations"]
            if j["arm"] == arm and j["id"] in fixture.GAPS and j.get("sql", "").startswith("SELECT")
        ]
        assert len(attempts) == guesses and all(release.allowed(q, release_catalog) for q in attempts)


def test_calendar_summary_and_guidance_are_literal_and_use_observed_denominators() -> None:
    report = study.FILE.with_suffix(".md").read_text(encoding="utf-8")
    assert "> " + release.HINT in report.splitlines()
    extra = study.calendar_results(study.load())
    assert (
        study.calendar_summary("native", extra)
        == "native calendar exact 13/21 reads, 21/24 supported attempts read"
    )
    assert (
        study.calendar_summary("native_hint", extra)
        == "native_hint calendar exact 23/23 reads, 23/24 supported attempts read"
    )
    assert (
        study.calendar_summary("native_bound", extra)
        == "native_bound calendar exact 24/24 reads, 24/24 supported attempts read"
    )
