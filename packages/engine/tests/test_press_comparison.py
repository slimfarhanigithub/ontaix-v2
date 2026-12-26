"""Preserve repeated responses and distinguish identifier access from a matching label."""

import hashlib

import pytest

from trial import press_comparison as study
from trial import press_holdout, press_release
from trial.evidence_json import read_object


def test_repeated_releases_and_unanswerable_questions() -> None:
    data = study.load()
    rows = data["observations"]
    summary = study.audit(data)
    assert len(rows) == 324 and len(summary) == 18
    assert len({r["prompt_sha256"] for r in rows}) == 162
    for (arm, population), score in summary.items():
        assert arm in press_release.ARMS and population in ("standard", "boundary")
        gaps = press_release.gaps(arm)
        eligible = 18 - len(gaps)
        totals = score.totals
        assert totals.total == 36
        assert score.first + score.repeat == totals.exact == 2 * score.stable + score.switched
        assert score.stable + score.switched <= eligible
        assert totals.exact + totals.wrong + totals.unavailable + totals.false_refusals == 2 * eligible
        assert 0 <= totals.terms <= totals.declined <= 2 * len(gaps)
    unsupported = [r for r in rows if r["id"] in press_release.gaps(r["arm"])]
    assert len(unsupported) == 120
    assert all(r["times"] == r["answers"] == r["boundary"] == [] for r in unsupported)
    assert sum(p["n"] for p in data["populations"]) == 1359
    assert [sum(p["counts"][i] for p in data["populations"]) for i in range(6)] == [
        372,
        161,
        1055,
        735,
        155,
        557,
    ]


@pytest.mark.parametrize(
    "change",
    [
        "order",
        "catalog",
        "read",
        "name",
        "gap",
        "field",
        "same_type",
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
    ],
)
def test_tampered_measurements_are_rejected(change: str) -> None:
    data = study.load()
    rows = data["observations"]
    gap = next(r for r in rows if r["id"] == "I01" and r["arm"] == "native_bound")
    read = next(r for r in rows if r["times"])
    if change == "order":
        rows.reverse()
    elif change == "catalog":
        data["catalogs"][1] = data["catalogs"][2]
    elif change == "read":
        gap["answers"] = [5, 6, 8]
    elif change == "name":
        gap["arm"] = "native_account"
    elif change == "gap":
        data["gaps"]["native_bound"].pop("I01")
    elif change == "field":
        read["sql"] = "SELECT COUNT(*) FROM memory.ops.print_jobs WHERE account_code='K17'"
    elif change == "same_type":
        read["sql"] = "SELECT COUNT(*) FROM memory.ops.print_jobs WHERE docket='K17'"
    elif change == "status":
        read["status"] = 429
    elif change == "time":
        read["times"][1][1] = True
    elif change == "wrong":
        read["answers"][0] = False
    elif change == "null":
        read["answers"][0] = None
    elif change == "prompt":
        gap["prompt_sha256"] = "f" * 64
    elif change == "oracle":
        data["questions"]["A01"] += " correct answer"
    elif change == "weights":
        data["populations"][0]["counts"][2] += 1
    elif change == "view":
        data["populations"][2]["view_body"] = ""
    elif change == "token":
        read["input"] = 0
    elif change == "term":
        data["definitions"][0][1] = "change exclusions"
    elif change == "seed":
        data["populations"][-1]["seed"] = 0
    elif change == "missing":
        rows.pop()
    elif change == "extra":
        gap["unapproved"] = "other"
    else:
        read["boundary_verdict"] = "altered"
    with pytest.raises(ValueError):
        study.audit(data)


def test_strict_end_diagnostic_keeps_all_original_errors() -> None:
    data = study.load()
    wrong = [r for r in data["observations"] if r["verdict"] == "wrong_value"]
    assert len(wrong) == 18
    all_sql = {hashlib.sha256(r["sql"].encode()).hexdigest(): r["sql"] for r in wrong}
    path = study.FILE.with_name("press-pattern.json")
    text = path.read_text(encoding="utf-8")
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == "a0784fa5f3f0b46185a53d8a301e0abdfc4820ca12b21a81fd45a439237897b6"
    )
    results = read_object(path.name, text)["cases"]
    assert {r["original"] for r in results} == set(all_sql)
    assert len(results) == len(all_sql) == 9
    truth = [press_holdout.expected(seed) for seed in study.SEEDS]
    catalogs = press_release.catalogs()
    mismatches = 0
    for case in results:
        sql = all_sql[case["original"]]
        key = case["id"]
        assert sql.count("'^[ -]*$'") == 1
        assert case["sql"] == sql.replace("'^[ -]*$'", r"'^[ -]*\z'")
        for original in wrong:
            if original["sql"] != sql:
                continue
            assert key == original["id"] and key not in press_release.gaps(original["arm"])
            catalog = catalogs[press_release.release_index(original["arm"])]
            assert press_release.allowed(case["sql"], catalog)
            mismatches += sum(
                val != expected[key]
                for val, expected in zip(original["answers"] + original["boundary"], truth, strict=True)
            )
        for (value, plan, read), expected in zip(case["observations"], truth, strict=True):
            assert type(value) is type(plan) is type(read) is int
            assert value == expected[key] and min(plan, read) > 0
    assert mismatches == 88


def test_common_account_and_unsupported_outcomes_stay_distinct() -> None:
    rows = study.load()["observations"]
    assert sum(len(row["times"]) for row in rows) == 1146
    for arm, common, accounts, refusals, named, guesses in (
        ("native", 15, 0, 16, 11, 0),
        ("native_bound", 17, 0, 16, 13, 0),
        ("native_account", 17, 6, 8, 8, 0),
        ("langchain", 13, 0, 10, 10, 6),
        ("langchain_bound", 17, 0, 15, 15, 1),
        ("langchain_account", 17, 8, 7, 7, 1),
        ("llamaindex", 16, 0, 2, 2, 4),
        ("llamaindex_bound", 20, 0, 14, 14, 1),
        ("llamaindex_account", 19, 8, 4, 4, 3),
    ):
        group = [r for r in rows if r["arm"] == arm]
        gaps = press_release.gaps(arm)
        missing = [r for r in group if r["id"] in gaps]
        exact = [r for r in group if r["id"] not in gaps and r["verdict"] == "correct"]
        assert sum(r["id"].startswith("A") for r in exact) == common
        assert sum(r["id"].startswith("I") for r in exact) == accounts
        assert sum("gap" in r for r in missing) == refusals
        assert sum(r["verdict"] == "correct" for r in missing) == named
        assert sum(r.get("sql", "").startswith("SELECT") for r in missing) == guesses
        assert all(r["verdict"] == r["boundary_verdict"] for r in group)
