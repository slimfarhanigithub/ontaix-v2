"""Original opportunities stay in the denominator. Preserve pinned references and decisions."""

import pytest

from trial import group_five_replay as gp
from trial.group_five_inputs import DIAGNOSTIC, SUPPLEMENT, population, targets
from trial.group_five_python import answer as python
from trial.group_five_sqlite import answer as sqlite


def test_the_frozen_study_counts_each_question_once_per_arm():
    bank, gaps = gp.inputs()
    assert len(bank) == 15 and set(gaps) == {"38", "39", "40"}
    jobs = gp.schedule(bank)
    assert len(jobs) == 90 and sum(j["repeat"] for j in jobs) == 15
    for j in jobs:
        if j["arm"] == "native":
            k = gp.group_path.route(j)
            assert k == gp.group_path.route(dict(j, index=4, id="other", repeat=not j["repeat"]))


def test_agreement_and_nonzero_witnesses_are_separate_from_primary_credit():
    original, additional = targets(), targets(True)
    assert len(original) == 72 and len(additional) == 96
    assert {k[2] for k in additional} == {*SUPPLEMENT, DIAGNOSTIC}
    for (d, i, s), (a, b) in (original | additional).items():
        visible, _ = population(d, s)
        rows = tuple(list(reversed(t)) for t in visible)
        assert a == b == python(d, i, rows) == sqlite(d, i, rows)
        if s == DIAGNOSTIC:
            assert a != 0
    assert sum(a > 2**63 - 1 for a, b in additional.values()) >= 2


def test_an_unavailable_request_cannot_be_scored_as_a_number():
    for d in (38, 39, 40):
        for reference in (python, sqlite):
            with pytest.raises(ValueError):
                reference(d, 4, population(d, 0)[0])


def test_a_changed_request_is_rejected_before_observing_results():
    bank, _ = gp.inputs()
    bank[0] = dict(bank[0], question="Different request")
    with pytest.raises(ValueError):
        gp.verify_requests(bank, [])


def test_the_complete_result_and_diagnostic_keep_distinct_denominators():
    result, extra = gp.audit()
    assert (result["events"], extra["events"]) == (343, 456)
    assert (result["populations"], extra["populations"]) == (12, 16)
    assert len(result["cases"]) == 90 and result["actual_reads"] == 66
    assert len(extra["cells"]) == 88
    keys = {
        (c["domain"], c["index"], c["arm"])
        for c in result["cases"]
        if not c["repeat"] and c["kind"] == "sql" and c["index"] != 4
    }
    assert len(keys) == 11
    for seeds, n in ((SUPPLEMENT, 77), ((DIAGNOSTIC,), 11)):
        cells = [c for c in extra["cells"] if c["seed"] in seeds]
        assert len(cells) == n
        assert {(c["domain"], c["index"], c["arm"], c["seed"]) for c in cells} == {
            (*k, seed) for k in keys for seed in seeds
        }
    assert {a: v["correct"] for a, v in result["arms"].items()} == dict(
        native=3, langchain=3, llamaindex=2, haystack=2, pydantic_ai=2
    )
    for arm, values in result["arms"].items():
        assert values["admitted_on_missing"] == int(arm != "native")
        assert values["first_status"]["false_acceptance"] == (1 if arm == "native" else 2)
        assert values["wrong_cells"] == values["correct_twice"] == 0
        assert values["repeat_text"] == values["repeat_status_and_values"] == 3
        assert sum(values["first_status"].values()) == 15
    pairs = gp.pairs(result["cases"])
    assert pairs["langchain"] == dict(native_only=1, peer_only=1, both=2, neither=11)
    assert all(v["native_only"] == 1 for v in pairs.values())
    assert result["arms"]["native"]["numbers"] == 2
    assert result["arms"]["native"]["refusals"] == 1
    assert all(not c["populations"] for c in result["cases"] if c["index"] == 4)
    failures = [c for c in extra["cells"] if c["status"] == "read"]
    assert {c["arm"] for c in failures} == set(result["arms"])
    assert len(failures) == 5 and all(c["expected"] == 2**63 + 1 and c["seed"] == 11 for c in failures)
    wrong = [c for c in extra["cells"] if c["status"] == "wrong_number"]
    assert [(c["seed"], c["expected"], c["observed"]) for c in wrong] == [
        (9, 0, 1),
        (12, 0, 1),
        (DIAGNOSTIC, 2, 1),
    ]
    assert all(c["arm"] == "langchain" for c in wrong)


def test_changes_to_the_locked_request_or_guard_duration_cannot_be_scored():
    import json

    raw = (gp.ROOT / "decisions.jsonl").read_text(encoding="utf-8")
    records = list(map(json.loads, raw.splitlines()))
    bank, _ = gp.inputs()
    first = next(i for i, r in enumerate(records) if r["arm"] == "native")
    native = [r for r in records if r["arm"] == "native" and not r["repeat"]]
    assert sum(r["route"] == "identity" for r in native) == 4
    assert sum(r["route"] == "general" for r in native) == 11
    for changes in (
        dict(request="a" * 64),
        dict(guard_ns=-1),
        dict(route="typed"),
        dict(text_sha="0" * 64),
        dict(digest="malformed"),
        dict(rewritten=not records[first].get("rewritten")),
    ):
        bad = records.copy()
        bad[first] = dict(records[first], **changes)
        with pytest.raises(ValueError):
            gp.verify_requests(bank, bad)
