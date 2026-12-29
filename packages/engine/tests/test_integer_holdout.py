"""Pre-inference integrity of the registered integer comparison, with no model or data requests."""

import pytest

from trial import integer_requests as study
from trial.suggestion_catalog import compact


def test_decision_is_pinned_before_scheduling():
    study.freeze()
    with pytest.raises(ValueError):
        study.verified("prospective.md", "0" * 64, folder=study.REGISTERED)


def test_all_questions_received_equal_opportunities():
    items = study.opportunities()
    assert len(items) == 108
    for i in range(0, len(items), 3):
        triple = items[i : i + 3]
        assert {j["arm"] for j in triple} == set(study.ARMS)
        assert len({(j["id"], j["question"], j["skip"], j["repeat"]) for j in triple}) == 1
    assert len({j["question"] for j in items}) == 33
    for d in study.DOMAINS:
        cases = [j for j in items if j["arm"] == "native" and j["domain"] == d]
        assert len(cases) == 12
        assert {j["id"] for j in cases[:-1]} == {f"{d}-{i:02}" for i in range(11)}
        assert cases[-1] == dict(next(j for j in cases if int(j["id"][3:]) < 9), repeat=True)


def test_same_question_scope_and_guidance_for_every_path():
    for job in study.schedule():
        d = job["domain"]
        if job["arm"] == "native":
            body = study.own(job)
            study.validate(job, body)
            text = compact(body)
            assert len(body["messages"]) == 2 and body.get("response_format") == {"type": "json_object"}
        else:
            packet = study.peer(job)
            assert packet["context"] == study.context(d)
            text = packet["question"]
            assert text.count(study.question(job)) == 1 and text.count(study.guidance(d)) == 1
        assert ("score_codes" in text) == (d not in study.PAIRED)


def test_all_eligible_answers_are_independently_reproduced_on_six_populations():
    from trial.integer_truth import SEEDS, reference, verify_inputs

    verify_inputs()
    assert len(SEEDS) == 6
    for d in study.DOMAINS:
        cases = [reference(d, s) for s in SEEDS]
        assert all(len(entry) == 9 for entry in cases)
        assert all(len(set(results)) >= 4 for results in zip(*cases, strict=True))


def test_equal_prechecks_and_deliberately_unmatched_location():
    from trial.postgres_load import _sha

    items = study.opportunities()
    assert _sha(compact(items)) == study.ORDER
    assert len(study.schedule()) == 102
    assert [(r["id"], r["skip"]) for r in items if r["skip"] and r["arm"] == "native"] == [
        ("38-10", "kiln"),
        ("39-10", "quay"),
    ]
    assert [r["id"] for r in items if r["repeat"] and r["arm"] == "native"] == ["38-05", "39-01", "40-01"]
    assert sum(r["id"] == "40-10" for r in study.schedule()) == 3


@pytest.mark.parametrize(
    ("d", "index", "term", "ok"),
    [
        (38, 9, "Kiln.Electricity", True),
        (38, 9, "energy", False),
        (39, 9, "Consignment.InsuredCargoValue", True),
        (39, 9, "insured values", True),
        (39, 9, "Value", False),
        (40, 9, "Mechanic.HourlyWages", True),
        (40, 9, "duration_minutes", False),
        (40, 10, "station", False),
        (40, 10, "Museum", True),
        (40, 10, "Museums", False),
        (38, 10, "Cobalt", True),
        (39, 10, "Calder", True),
    ],
)
def test_preregistered_nouns_only_in_validated_refusals(d, index, term, ok):
    from trial.integer_truth import names_gap

    assert names_gap(d, index, [term]) is ok
