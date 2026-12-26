"""Replay all measured cells and guard the predeclared scalar decision."""

import pytest

from trial import scope_comparison as audit
from trial import scope_release as release


def test_separate_prompt_and_population_digests() -> None:
    data = audit.load()
    summary = audit.audit(data)
    assert len(summary) == 24
    calls = []
    for name, fixture in release.FIXTURES.items():
        current = data["sets"][name]
        assert current["candidate"] == current["system"] + "\n" + "\n".join(data["protocol"][1:3])
        assert current["extra"] == release.extra(name, "native")
        assert len(current["populations"]) == 6 and len(current["contexts"]) == 1
        calls.extend(current["observations"])
        for arm in release.arms(name):
            for part in ("standard", "boundary"):
                s = summary[name, arm, part]
                t = s.totals
                assert t.total == 40 and t.exact == s.first + s.repeat == 2 * s.stable + s.switched
                assert t.exact + t.wrong + t.false_refusals + t.unavailable == 32
                assert 0 <= t.terms <= t.declined <= 8
        for row in current["observations"]:
            if row["id"] in fixture.GAPS:
                assert row["times"] == row["answers"] == row["boundary"] == []
    assert len(calls) == 480 and len({r["prompt_sha256"] for r in calls}) == 240
    assert sum(s.totals.estimated_eur for (_, _, part), s in summary.items() if part == "standard") < 4.5


@pytest.mark.parametrize(
    "change",
    [
        "order",
        "release",
        "fixture",
        "question",
        "candidate",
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
    data = audit.load()
    case = data["sets"]["fares"]
    rows = case["observations"]
    gap = next(r for r in rows if r["id"].startswith("R"))
    read = next(r for r in rows if r["times"])
    p = case["populations"][0]
    if change == "order":
        rows.reverse()
    elif change == "release":
        case["catalogs"][0]["properties"].pop()
    elif change == "fixture":
        case["fixture_sha256"] = ""
    elif change == "question":
        case["questions"]["A01"] += " new definition"
    elif change == "candidate":
        case["candidate"] = case["system"]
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
        case["extra"] = ""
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
        del data["sets"]["depot"]
    elif change == "system":
        case["system"] = ""
    elif change == "renamed":
        case["contexts"][0] = "unbound"
    elif change == "diagnostic":
        case["extras"][0]["observations"].pop()
    else:
        case["extras"][0]["observations"][0][3][1] = -1
    with pytest.raises(ValueError):
        audit.audit(data)


def test_decision_checks_have_explicit_adverse_controls() -> None:
    from trial.scope_decision import criteria

    data = audit.load()["sets"]

    def alter(name: str, q: str) -> dict:
        return next(r for r in data[name]["observations"] if r["arm"] == "native_candidate" and r["id"] == q)

    alter("depot", "R03")["sql"] = "SELECT 1"
    alter("repairs", "R03")["sql"] = "SELECT 1"
    alter("depot", "A08")["verdict"] = "false_refusal"
    alter("fares", "A07")["boundary_verdict"] = "unavailable"
    for case in data.values():
        for r in case["observations"]:
            r["ms"] = 125 if r["arm"] == "native_candidate" else 100
    blocked = criteria(data)
    for reason in (
        "provider time",
        "depot named refusals",
        "prior refusals",
        "standard lines",
        "boundary lines",
    ):
        assert not blocked[reason]
    for case in data.values():
        for r in case["observations"]:
            if r["arm"] == "native_candidate":
                r["ms"] = 124
    assert criteria(data)["provider time"]


def test_a_dropped_correct_diagnostic_or_new_false_refusal_cannot_be_ignored() -> None:
    from trial.scope_decision import criteria

    data = audit.load()["sets"]
    case = data["claims"]
    rows = [r for r in case["observations"] if r["times"]]
    cells = case["extras"][0]["observations"]
    for row, cell in zip(rows, cells, strict=True):
        if row["arm"] == "native_candidate":
            cell[2] = -1
    for row in case["observations"]:
        if row["arm"] == "native_candidate" and row["id"].startswith("A"):
            row["verdict"] = "false_refusal"
    blocked = criteria(data)
    assert not blocked["diagnostic preservation"]
    assert not blocked["standard prior false refusals"]


def test_a_tie_cannot_meet_the_trial_thresholds() -> None:
    from trial.scope_decision import criteria

    data = audit.load()["sets"]
    for case in data.values():
        rows = case["observations"]
        old = {(r["pass"], r["id"]): r for r in rows if r["arm"] == "native"}
        for row in rows:
            if row["arm"] == "native_candidate":
                for field in ("verdict", "boundary_verdict"):
                    row[field] = old[row["pass"], row["id"]][field]
    blocked = criteria(data)
    for part in ("standard", "boundary"):
        for group in ("whole", "depot", "prior"):
            for name in ("exact", "stable"):
                assert not blocked[f"{part} {group} {name}"]


@pytest.mark.parametrize(
    "old", ["rejected_plan", "NOT_SUPPORTED", "shape", "noninteger", "DIVISION_BY_ZERO", False]
)
def test_unavailable_cell_is_not_a_previous_wrong_figure(old: object) -> None:
    from trial.scope_decision import no_new_wrong_cell

    assert not no_new_wrong_cell([old, 0, 9], [7, 0, 9], [1, 0, 9])
    assert no_new_wrong_cell([old, 0, 9], [1, 0, 9], [1, 0, 9])
    assert not no_new_wrong_cell([], [7, 0, 9], [1, 0, 9])
    assert no_new_wrong_cell([2, 0, 9], [7, 0, 9], [1, 0, 9])
    assert not no_new_wrong_cell([1, 0, 9], [7, 0, 9], [1, 0, 9])
    assert not no_new_wrong_cell([1, 0, 9], [1, False, 9], [1, 0, 9])
    assert not no_new_wrong_cell([1, 0, 9], [1, 0, None], [1, 0, 9])


def test_measured_results_prevent_promotion_despite_gains() -> None:
    from trial.scope_decision import criteria

    data = audit.load()["sets"]
    assert {k for k, v in criteria(data).items() if not v} == {
        "diagnostic preservation",
        "standard lines",
        "boundary lines",
        "standard depot control",
        "boundary depot control",
    }
    for arm, totals in zip(release.ARMS, ((22, 10, 0), (31, 0, 1), (23, 9, 0), (22, 10, 0)), strict=True):
        rows = [r for r in data["depot"]["observations"] if r["arm"] == arm]
        for field in ("verdict", "boundary_verdict"):
            assert (
                tuple(
                    sum(r[field] == v and r["id"].startswith("A") for r in rows)
                    for v in ("correct", "wrong_value", "unavailable")
                )
                == totals
            )
        assert sum("gap" in r and r["verdict"] == "correct" for r in rows) == 8
