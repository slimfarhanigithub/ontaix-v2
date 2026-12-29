"""Synthetic controls for request identity. No model, source or framework subprocess."""

import json

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.related_planner import glossary
from trial import portable_requests as requests
from trial.answer_prompts import SQL, TASK
from trial.framework_compare import ADDITIONAL, ARMS, body
from trial.portable_admission import context
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_path import request as native_request
from trial.suggestion_catalog import compact

PREVIOUS = frozenset({"older control"})


def sample() -> list[dict]:
    return [
        dict(domain=d, index=i, question=f'Control token "{d}-{i}" at position {i}?')
        for d in DOMAINS
        for i in range(5)
    ]


def job(arm, d) -> dict:
    return dict(domain=d, arm=arm, question=f'Control token "{d}"\nPreserve café?', skip=None)


def test_balanced_rotation_repeats_and_input_order():
    bank = sample()[::-1]
    jobs = requests.schedule(bank, PREVIOUS)
    assert len(ARMS) == 5 and len(jobs) == 90
    expected = bank + [q for q in bank if q["index"] == 2]
    for pos, entry in enumerate(expected):
        part = jobs[5 * pos : 5 * pos + 5]
        start = pos % 5
        assert tuple(j["arm"] for j in part) == ARMS[start:] + ARMS[:start]
        for j in part:
            assert j == dict(
                entry,
                arm=j["arm"],
                repeat=pos >= 15,
                id=f"full-{entry['domain']}-{entry['index']}",
                effort="low",
                skip=None,
            )
    assert bank == sample()[::-1]


def test_reject_duplicate_and_unregistered_questions_before_rendering():
    bank = sample()
    duplicate = "   ".join(bank[0]["question"].upper().split())
    for change in (
        dict(question=duplicate),
        dict(index=False),
        dict(index=1),
        dict(index=5),
        dict(domain=53.0),
        dict(domain=123),
        dict(question=""),
        dict(question="  whitespace"),
        dict(question="control\x00token"),
        dict(question="x" * 1501),
        dict(question=42),
        dict(expected=0),
    ):
        with pytest.raises(ValueError):
            requests.schedule([*bank[:-1], dict(bank[-1], **change)], PREVIOUS)
    for damaged in (bank[:-1], [*bank, bank[0]]):
        with pytest.raises(ValueError):
            requests.schedule(damaged, PREVIOUS)


def test_history_check_normalizes_question_text_without_adding_it_to_requests():
    bank = sample()
    bank[1]["question"] = "OLDER   Control"
    with pytest.raises(ValueError):
        requests.schedule(bank, PREVIOUS)
    with pytest.raises(ValueError):
        requests.schedule(sample(), {"   "})
    with pytest.raises(ValueError):
        requests.schedule(sample(), set())


def test_drift_fails_before_invoking_any_framework():
    jobs = requests.schedule(sample(), PREVIOUS)
    for change in (dict(repeat=False), dict(repeat=1), dict(arm="unknown"), dict(question="different")):
        with pytest.raises(ValueError):
            requests.templates([*jobs[:-1], dict(jobs[-1], **change)], {})
    with pytest.raises(ValueError):
        requests.templates(jobs[:-1], {})
    with pytest.raises(ValueError):
        requests.templates(jobs, {}, previous={jobs[0]["question"].casefold()})


@pytest.mark.parametrize("d", DOMAINS)
def test_native_template_preserves_quoted_question_and_validates_repeats(d):
    j = job("native", d)
    records = list(requests.batch("native", [j, dict(j, repeat=True)], ["", "other"], {}))
    expected = native_request(j["question"], binding(d))
    assert records == [(expected, None), (expected, None)]
    requests.validate(j, expected, weekly=True)
    user = expected["messages"][1]["content"]
    assert json.loads(user.splitlines()[-1])["question"] == j["question"]
    mutated = {"messages": [dict(m) for m in expected["messages"]]}
    mutated["messages"][1]["content"] += "extra"
    with pytest.raises(ValueError):
        requests.validate(j, mutated)


@pytest.mark.parametrize("arm", ARMS[1:])
@pytest.mark.parametrize("d", DOMAINS)
def test_peers_use_the_exact_same_release_facts_and_question(arm, d):
    entry = job(arm, d)
    r = binding(d)
    terms = glossary(r) if isinstance(r, RelatedRelease) else r.glossary()
    packet = requests.peer(entry, weekly=True)
    assert packet == {
        "arm": arm,
        "context": context(r),
        "question": "\n".join((terms, TASK, "Question: " + entry["question"], SQL)),
    }
    if arm in ADDITIONAL:
        rendered = body(entry, profile=requests)
    else:
        text = packet["context"] + "\n" + packet["question"]
        rendered = {"messages": [{"role": "user", "content": text}]}
    requests.validate(entry, rendered)
    assert len(compact(rendered).encode()) <= 8500
    for extra in (terms, TASK, SQL, packet["context"], entry["question"], "é" * 1500):
        altered = {"messages": [dict(m) for m in rendered["messages"]]}
        altered["messages"][-1]["content"] += "\n" + extra
        with pytest.raises(ValueError):
            requests.validate(entry, altered)
    with pytest.raises(ValueError):
        requests.validate(entry, dict(rendered, tools=[]))
    with pytest.raises(ValueError):
        requests.validate(dict(entry, question="different"), rendered)
    with pytest.raises(ValueError):
        requests.validate(dict(entry, domain=52 if d == 51 else 51), rendered)


def test_eligibility_and_batch_pairing_precede_dispatch():
    j = job("native", 51)
    with pytest.raises(ValueError):
        requests.peer(j)
    with pytest.raises(ValueError):
        requests.peer(dict(j, arm="arbitrary"))
    with pytest.raises(ValueError):
        requests.peer(dict(j, arm="langchain", skip="hidden"))
    for arm, part, raw in (
        ("native", [j], []),
        ("native", [dict(j, skip="excluded")], [""]),
        ("haystack", [j], [""]),
        ("unknown", [dict(j, arm="unknown")], [""]),
    ):
        with pytest.raises(ValueError):
            list(requests.batch(arm, part, raw, {}))
