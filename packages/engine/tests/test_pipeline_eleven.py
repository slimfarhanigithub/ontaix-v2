"""The five configurations of the earlier comparisons on the businesses of the seventh, on a scripted model.

The calls, the markers and the replay are those of the third comparison and are tested there. These
tests show that each configuration reaches the releases 63 to 65: the native route drafts, compiles
and compares on each of them, and a framework receives the schema of the business of its position.
The framework interpreters are read from PIPELINE_SEVEN_MARKET (LangChain and LlamaIndex),
PIPELINE_SEVEN_HAYSTACK and PIPELINE_SEVEN_PYDANTIC, as in the third comparison. A test that needs
a framework is skipped where its interpreter is not given; no framework is imitated.
"""

import inspect
import json
import os
from pathlib import Path

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_eleven_bound, span_draft_name
from trial import pipeline_eleven_inputs as inputs
from trial import pipeline_seven_model as hosted
from trial.end_score import classify
from trial.pipeline_eleven_fixtures import DOMAINS, binding
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route

seven = pipeline_eleven_bound.module("pipeline_seven")
requests = pipeline_eleven_bound.module("portable_requests")
FRAMEWORKS = ("langchain", "llamaindex", "haystack", "pydantic_ai")
# A plain question and a status of each business: what a scripted draft filters on.
CASES = {
    63: ("How many ice sessions were Coached?", "ice_code", "Coached", "H"),
    64: ("How many harbour calls were Overstayed?", "berth_code", "Overstayed", "O"),
    65: ("How many piano tunings were Refused?", "pitch_code", "Refused", "X"),
}


def _reply(text, tokens=(900, 30), finish="stop"):
    return dict(
        choices=[dict(message=dict(role="assistant", content=text), finish_reason=finish)],
        usage=dict(prompt_tokens=tokens[0], completion_tokens=tokens[1]),
    )


def _job(arm, domain, question=None):
    text = question or CASES[domain][0]
    return dict(
        arm=arm,
        domain=domain,
        index=0,
        repeat=False,
        question=text,
        id=f"{domain}-0",
        skip=None,
        effort="low",
    )


def _plan(domain):
    _, column, state, _ = CASES[domain]
    return {
        "plan": {
            "steps": [{"name": "kept", "from": "rows", "do": [{"filter": ["eq", column, state]}]}],
            "answer": ["from", "kept", ["count"]],
            "empty": 0,
        }
    }


@pytest.fixture(scope="module")
def peers():
    names = dict(
        langchain="PIPELINE_SEVEN_MARKET",
        llamaindex="PIPELINE_SEVEN_MARKET",
        haystack="PIPELINE_SEVEN_HAYSTACK",
        pydantic_ai="PIPELINE_SEVEN_PYDANTIC",
    )
    missing = sorted({name for name in names.values() if not os.environ.get(name)})
    if missing:
        pytest.skip("No interpreter given for the frameworks: " + ", ".join(missing))
    with seven.Peers({arm: Path(os.environ[name]) for arm, name in names.items()}) as started:
        yield started


@pytest.fixture(scope="module")
def idle():
    """Framework processes that are never started, for a position of the native route."""
    with seven.Peers(dict.fromkeys(FRAMEWORKS, Path("not-started"))) as group:
        yield group
        assert not group.children


def _run(tmp_path, job, texts, peers):
    """One position on a model that gives `texts` in order, then its saved calls."""
    sent = []
    script = iter(texts)

    def send(request):
        sent.append(request)
        text = next(script)
        if text is None:
            raise hosted.Unanswered("http_429")
        return text if isinstance(text, dict) else _reply(text)

    position = hosted.Position(tmp_path, 0, job, send, hosted.Ledger(1.0))
    position.open()
    result = seven.play(job, position, peers)
    position.close()
    saved = hosted.exchanges(tmp_path, 0, job)
    pin = saved["calls"][0]["request"] if saved["calls"] else "0" * 64
    return sent, result, saved, seven.decide(job, pin, saved, peers)


def _event(domain: int) -> EventRelease:
    release = binding(domain)
    return release.detail if isinstance(release, RelatedRelease) else release


def _rendered(request):
    return "\n".join(m["content"] for m in request["messages"])


@pytest.mark.parametrize("domain", DOMAINS)
def test_the_native_route_drafts_compiles_and_compares_on_each_business(tmp_path, idle, domain):
    job = _job("native", domain)
    texts = [json.dumps(_plan(domain)), json.dumps({"same": True})]
    sent, _, saved, row = _run(tmp_path, job, texts, idle)
    event = _event(domain)
    assert len(sent) == 2 and all(hosted.conforms(r) for r in sent)
    assert all(place in _rendered(sent[0]) for place in event.permitted_areas)
    assert (row["kind"], row["attempted"], row["calls"], row["error"]) == ("sql", True, 2, None)
    column, code = CASES[domain][1], CASES[domain][3]
    assert f"{column} = '{code}'" in row["sql"] and event.table in row["sql"]
    seven.confirmed(row, job)
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }


def test_a_business_of_the_sixth_study_is_not_a_business_of_this_one(tmp_path, idle):
    job = dict(_job("native", 63), domain=60)
    with pytest.raises(ValueError):
        seven.first_request(job, idle)


@pytest.mark.parametrize("domain", DOMAINS)
def test_the_native_route_names_a_missing_fact_in_one_call(tmp_path, idle, domain):
    job = _job("native", domain, "What was the average outside air temperature?")
    sent, _, _, row = _run(tmp_path, job, [json.dumps({"missing": "outside air temperature"})], idle)
    assert len(sent) == 1
    assert (row["kind"], row["attempted"], row["missing"]) == ("gap", False, ["outside air temperature"])


@pytest.mark.parametrize("domain", DOMAINS)
def test_a_framework_packet_holds_the_schema_of_its_business_and_no_row(domain):
    packet = requests.peer(_job("langchain", domain))
    release = binding(domain)
    assert _event(domain).table in packet["context"] and CASES[domain][0] in packet["question"]
    for other in DOMAINS:
        if other != domain:
            assert _event(other).table not in packet["context"]
    if isinstance(release, RelatedRelease):
        assert release.parent_table in packet["context"]


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_accepts_an_admitted_statement_in_one_call(arm, peers, tmp_path):
    table = _event(65).table
    sent, _, _, row = _run(tmp_path, _job(arm, 65), [f"SELECT count(*) FROM {table}"], peers)
    assert len(sent) == 1 and table in _rendered(sent[0])
    assert (row["kind"], row["attempted"], row["calls"]) == ("sql", True, 1)


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_is_told_the_finding_on_its_business(arm, peers, tmp_path):
    table = _event(63).table
    texts = [f"SELECT * FROM {table}"] * 3
    sent, _, _, row = _run(tmp_path, _job(arm, 63), texts, peers)
    assert len(sent) == hosted.CALLS and row["calls"] == hosted.CALLS
    assert row["kind"] == "blocked" and row["attempted"] is True


def test_the_first_requests_of_a_bank_written_here_hold_its_schema_and_no_data(tmp_path, monkeypatch, peers):
    root = tmp_path / "study"
    root.mkdir()
    monkeypatch.setattr(inputs, "ROOT", root)
    known = inputs.history()
    monkeypatch.setattr(inputs, "history", lambda: known)
    bank = [
        dict(
            domain=d, index=i, question=f"For the temporary bank of business {d}, what is figure number {i}?"
        )
        for d in DOMAINS
        for i in range(5)
    ]
    (root / "questions.json").write_text(json.dumps(bank), encoding="utf-8")
    (root / "gaps.json").write_text(json.dumps({"63": ["a"], "64": ["b"], "65": ["c"]}), encoding="utf-8")
    jobs, context = inputs.register(inputs.CANDIDATE)
    order = seven.templates(jobs, peers)
    pins = seven.seal(jobs, order)
    # Haystack and Pydantic AI share a prompt, so their first requests are the same.
    assert pins["jobs"] == context["jobs"] and len(set(order)) == 60


def test_the_native_configuration_is_the_route_with_its_current_default(idle):
    # Whatever the route's default request is, the harness builds the route without options.
    route = Route(lambda request: None, CHOSEN, repair=True)
    assert route.naming == inspect.signature(Route).parameters["naming"].default
    for domain in DOMAINS:
        job = _job("native", domain)
        assert seven.first_request(job, idle) == route.request(CASES[domain][0], binding(domain))


@pytest.mark.parametrize("drafted", ["the average puck brand of the sessions", "puck_brand", "brand"])
def test_a_native_refusal_keeps_the_name_of_the_route_and_both_its_readings(tmp_path, idle, drafted):
    question = "Which puck brand did the Opened ice sessions at Glacier use most?"
    job = _job("native", 63, question)
    _, _, _, row = _run(tmp_path, job, [json.dumps({"missing": drafted})], idle)
    release = binding(63)
    name = span_draft_name.fact(drafted, question, release) or drafted
    assert row["kind"] == "gap" and row["missing"] == [name]
    assert row["readings"] == [
        [
            span_draft_name.fact(name, question, release) or name,
            span_draft_name.phrase(name, question, release) or name,
        ]
    ]


@pytest.mark.parametrize(
    "texts",
    [
        # A plan, a comparison that refuses it, then whatever the route asks next.
        [
            json.dumps(_plan(63)),
            json.dumps({"same": False}),
            json.dumps({"same": True}),
            json.dumps({"same": True}),
        ],
        # A plan the platform rejects, its repair, a refused comparison, and nothing more may be sent.
        [
            json.dumps({"plan": {"steps": [], "answer": ["from", "nothing", ["count"]], "empty": 0}}),
            json.dumps(_plan(63)),
            json.dumps({"same": False}),
            json.dumps({"same": True}),
        ],
        [json.dumps(_plan(63)), json.dumps({"same": False})] + ["not a verdict"] * 3,
    ],
)
def test_the_native_route_stays_within_three_calls_and_replays_them(tmp_path, idle, texts):
    job = _job("native", 63)
    sent, _, saved, row = _run(tmp_path, job, texts, idle)
    assert 1 <= len(sent) <= hosted.CALLS and row["calls"] == len(sent) == len(saved["calls"])
    assert row["requests"] == [call["request"] for call in saved["calls"]]
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }
    if row["kind"] == "sql":
        seven.confirmed(row, job)


GROUP_PICK = {
    "plan": {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"filter": ["eq", "ice_code", "Coached"]},
                    {"group": ["arena"], "agg": {"m": ["sum", "ice_cents"]}},
                    {"top": {"order": [["m", "desc"], ["arena", "asc"]], "n": 1}},
                ],
            },
            {"name": "rows_of_it", "from": "rows", "do": [{"filter": ["exists", "s", ["arena"]]}]},
        ],
        "answer": ["from", "rows_of_it", ["count"]],
        "empty": 0,
    }
}
SILENT = (
    "Which arena has the largest total ice charge of its Coached sessions,"
    " and how many sessions does it have?"
)


def test_a_pick_among_groups_the_question_does_not_settle_is_blocked_with_no_figure(tmp_path, idle):
    job = dict(_job("native", 63, SILENT), index=3)
    sent, _, saved, row = _run(tmp_path, job, [json.dumps(GROUP_PICK), json.dumps({"same": True})], idle)
    # The rule of the platform refuses the plan with no repair turn. The route still asks its
    # comparison, which cannot admit the plan: two calls, and no figure.
    assert [r["max_completion_tokens"] for r in sent] == [1600, 400] and row["calls"] == 2
    assert (row["kind"], row["sql"], row["error"], row["missing"]) == ("blocked", None, None, [])
    assert "typed" not in row and row["readings"] == []
    seven.confirmed(row, job)
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }
    # Graded as a blocked calculation: no figure is read, and it is no refusal of a missing fact.
    case = classify(row, ["anything"])
    assert case["status"] == "blocked" and case["missing"] == []
