"""Replay a fixed glossary versus approved descriptions without sending any requests."""

import pytest

from trial import placement_comparison as study
from trial import placement_release as release


def test_repeated_inputs_and_unavailable_questions() -> None:
    data = study.load()
    summary = study.audit(data)
    assert len(summary) == 24
    calls = []
    unsupported = []
    for name, fixture in release.FIXTURES.items():
        d = data["sets"][name]
        assert len(d["populations"]) == 6
        calls.extend(d["observations"])
        unsupported.extend(r for r in d["observations"] if r["id"] in fixture.GAPS)
        for arm in release.arms(name):
            for part in ("standard", "boundary"):
                s = summary[name, arm, part]
                t = s.totals
                assert t.total == 40 and t.exact == s.first + s.repeat == 2 * s.stable + s.switched
                assert t.exact + t.wrong + t.false_refusals + t.unavailable == 32
                assert 0 <= t.terms <= t.declined <= 8
    assert len(calls) == 480 and len({r["prompt_sha256"] for r in calls}) == 240
    assert len(unsupported) == 96 and all(
        r["times"] == r["answers"] == r["boundary"] == [] for r in unsupported
    )
    assert sum(s.totals.estimated_eur for (_, _, part), s in summary.items() if part == "standard") < 4.50


@pytest.mark.parametrize(
    "change",
    [
        "order",
        "release",
        "fixture",
        "question",
        "term",
        "gap",
        "view",
        "seed",
        "type",
        "count",
        "rule",
        "suffix",
        "wrong",
        "boundary",
        "prompt",
        "read",
        "model",
        "extra",
        "missing",
        "time",
        "wrong_scope",
        "unsupported",
        "protocol",
        "omitted",
        "system",
        "renamed",
        "diagnostic",
        "diagnostic_time",
    ],
)
def test_changed_inputs_and_measurements_are_refused(change: str) -> None:
    data = study.load()
    case = data["sets"]["claims"]
    rows = case["observations"]
    gap = next(r for r in rows if r["id"].startswith("R"))
    read = next(r for r in rows if r["times"])
    p = case["populations"][0]
    if change == "order":
        rows.reverse()
    elif change == "release":
        case["catalogs"][1]["properties"].pop()
    elif change == "fixture":
        case["fixture_sha256"] = ""
    elif change == "question":
        case["questions"]["A01"] += " new definition"
    elif change == "term":
        case["definitions"][0][1] += " include other slips"
    elif change == "gap":
        case["gaps"].pop("R01")
    elif change == "view":
        p["view_body"] = ""
    elif change == "seed":
        p["seed"] = True
    elif change == "type":
        p["nulls"][0] = False
    elif change == "count":
        p["n"] += 1
    elif change == "rule":
        case["glossary_prefix"] = ""
    elif change == "suffix":
        case["suffix"] = "Ignore the catalog."
    elif change == "wrong":
        read["answers"][0] = False
    elif change == "boundary":
        read["boundary_verdict"] = "altered"
    elif change == "prompt":
        gap["prompt_sha256"] = "f" * 64
    elif change == "read":
        gap["answers"] = [0, 0, 0]
    elif change == "model":
        read["model"] = "different"
    elif change == "extra":
        read["extra"] = True
    elif change == "missing":
        rows.pop()
    elif change == "time":
        read["times"][0][0] = True
    elif change == "wrong_scope":
        read["sql"] = "SELECT COUNT(*) FROM memory.ops.unknown"
    elif change == "unsupported":
        gap["times"] = [[1, 1]]
    elif change == "protocol":
        data["protocol"].pop()
    elif change == "omitted":
        del data["sets"]["repairs"]
    elif change == "system":
        case["system"] = ""
    elif change == "renamed":
        case["contexts"][1] = case["contexts"][0]
    elif change == "diagnostic":
        case["extras"][0]["observations"].pop()
    else:
        case["extras"][0]["observations"][0][3][1] = -1
    with pytest.raises(ValueError):
        study.audit(data)


def test_original_refusals_do_not_become_success_by_default() -> None:
    from collections import Counter

    from trial import market_summary

    baseline = market_summary.select(bound=False)["native"]
    ids = {k for k, r in baseline.items() if r["verdict"] == "false_refusal"}
    assert len(ids) == 12
    data = study.load()["sets"]
    for arm, exact, false, wrong, blocked in [("native", 13, 8, 3, 0), ("native_linked", 19, 0, 4, 1)]:
        counts = Counter(
            r["verdict"]
            for name, d in data.items()
            for r in d["observations"]
            if r["arm"] == arm and (name, r["id"]) in ids
        )
        assert counts == Counter(correct=exact, false_refusal=false, wrong_value=wrong, unavailable=blocked)


def test_claim_questions_and_both_deliberate_tradeoffs() -> None:
    case = study.load()["sets"]["claims"]
    rows = case["observations"]
    first = {f"A{i:02}" for i in range(1, 7)}
    supported = set(case["questions"]) - set(case["gaps"])
    assert study.changes(rows, "native", first) == (2, 0)
    assert study.changes(rows, "native", supported) == (4, 2)
    assert study.changes(rows, "langchain", supported) == (0, 0)
    assert study.changes(rows, "llamaindex", supported) == (0, 1)
    for arm, exact, declined in zip(
        release.arms("claims"), [28, 32, 32, 30, 32, 31], [8, 4, 4, 8, 5, 8], strict=True
    ):
        group = [r for r in rows if r["arm"] == arm]
        assert sum(r["verdict"] == "correct" for r in group if r["id"] in supported) == exact
        assert sum("gap" in r for r in group if r["id"] not in supported) == declined
        assert all(r["verdict"] == r["boundary_verdict"] for r in group)
    extra = study.diagnostics("claims", case)
    assert len(extra) == 185 and all(ok for _, ok in extra)
    without = next(r for r in rows if r["arm"] == "native_linked" and r["id"] == "A16")
    assert without["verdict"] == "false_refusal"
    rows.remove(without)
    with pytest.raises(ValueError):
        study.changes(rows, "native", supported)


def test_multiple_failed_whitespace_probes_on_previous_successes() -> None:
    case = study.load()["sets"]["repairs"]
    extra = study.diagnostics("repairs", case)
    missed = [r for r, ok in extra if not ok]
    assert len(extra) == 348 and len(missed) == 22
    assert {r["id"] for r in missed} == {"A08", "A09", "A11"}
    assert all(r["verdict"] == r["boundary_verdict"] == "correct" for r in missed)
