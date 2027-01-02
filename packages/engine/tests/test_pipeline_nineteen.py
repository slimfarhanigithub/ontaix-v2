"""The five configurations of the earlier comparisons on the businesses of the fifteenth, scripted.

The calls, the markers and the replay are those of the third comparison and are tested there. These
tests show that each configuration reaches the releases 87 to 89: the native route drafts, compiles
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
from trial import pipeline_nineteen_bound, span_draft_name
from trial import pipeline_nineteen_inputs as inputs
from trial import pipeline_seven_model as hosted
from trial.end_score import classify
from trial.pipeline_nineteen_fixtures import DOMAINS, binding
from trial.span_algebra_route import compile_algebra
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import uncovered
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route

seven = pipeline_nineteen_bound.module("pipeline_seven")
requests = pipeline_nineteen_bound.module("portable_requests")
FRAMEWORKS = ("langchain", "llamaindex", "haystack", "pydantic_ai")
# A plain question and a status of each business: what a scripted draft filters on.
CASES = {
    87: ("How many stall lettings were Disputed?", "letting_code", "Disputed", "D"),
    88: ("How many pigeon races were Scratched?", "race_code", "Scratched", "X"),
    89: ("How many gauge readings were Voided?", "reading_code", "Voided", "O"),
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


def _algebra(steps: list, column: str = "n") -> dict:
    """A reply of the plan algebra, the language the native route drafts in under `algebra`."""
    return {"plan": {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": 0}}


def _plan(domain):
    _, column, state, _ = CASES[domain]
    kept = [{"filter": ["eq", column, state]}, {"group": [], "agg": {"n": ["count"]}}]
    return _algebra([{"name": "kept", "from": "rows", "do": kept}])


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


def test_a_business_of_the_fourteenth_study_is_not_a_business_of_this_one(tmp_path, idle):
    job = dict(_job("native", 87), domain=60)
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
    table = _event(89).table
    sent, _, _, row = _run(tmp_path, _job(arm, 89), [f"SELECT count(*) FROM {table}"], peers)
    assert len(sent) == 1 and table in _rendered(sent[0])
    assert (row["kind"], row["attempted"], row["calls"]) == ("sql", True, 1)


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_is_told_the_finding_on_its_business(arm, peers, tmp_path):
    table = _event(87).table
    texts = [f"SELECT * FROM {table}"] * 3
    sent, _, _, row = _run(tmp_path, _job(arm, 87), texts, peers)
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
    (root / "gaps.json").write_text(json.dumps({"87": ["a"], "88": ["b"], "89": ["c"]}), encoding="utf-8")
    jobs, context = inputs.register("abcdef1")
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


@pytest.mark.parametrize("drafted", ["the average burner brand of the lettings", "burner_brand", "brand"])
def test_a_native_refusal_keeps_the_name_of_the_route_and_both_its_readings(tmp_path, idle, drafted):
    question = "Which burner brand did the Let stall lettings at Cornhill use most?"
    job = _job("native", 87, question)
    _, _, _, row = _run(tmp_path, job, [json.dumps({"missing": drafted})], idle)
    release = binding(87)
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
            json.dumps(_plan(87)),
            json.dumps({"same": False}),
            json.dumps({"same": True}),
            json.dumps({"same": True}),
        ],
        # A plan the platform rejects, its repair, a refused comparison, and nothing more may be sent.
        [
            json.dumps({"plan": {"steps": [], "answer": ["from", "nothing", ["count"]], "empty": 0}}),
            json.dumps(_plan(87)),
            json.dumps({"same": False}),
            json.dumps({"same": True}),
        ],
        [json.dumps(_plan(87)), json.dumps({"same": False})] + ["not a verdict"] * 3,
    ],
)
def test_the_native_route_stays_within_three_calls_and_replays_them(tmp_path, idle, texts):
    job = _job("native", 87)
    sent, _, saved, row = _run(tmp_path, job, texts, idle)
    assert 1 <= len(sent) <= hosted.CALLS and row["calls"] == len(sent) == len(saved["calls"])
    assert row["requests"] == [call["request"] for call in saved["calls"]]
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }
    if row["kind"] == "sql":
        seven.confirmed(row, job)


WITHDRAWN = ["eq", "letting_code", "Disputed"]
GROUP_PICK = _algebra(
    [
        {
            "name": "s",
            "from": "rows",
            "do": [
                {"filter": WITHDRAWN},
                {"group": ["market_square"], "agg": {"m": ["sum", "pitch_fee_cents"]}},
                {"order": [["m", "desc"], ["market_square", "asc"]], "take": 1},
            ],
        },
        {
            "name": "rows_of_it",
            "from": "rows",
            "do": [
                {"join": {"step": "s", "kind": "semi", "on": [["market_square", "market_square"]]}},
                {"group": [], "agg": {"n": ["count"]}},
            ],
        },
    ]
)
SILENT = "Which market square has the largest total pitch fees of its Disputed lettings, and how many has it?"


def test_a_pick_among_groups_the_question_does_not_settle_is_blocked_with_no_figure(tmp_path, idle):
    job = dict(_job("native", 87, SILENT), index=3)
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


# An average across squares whose squares the question does not state, and a rounding of an
# average that can be negative where the question does not say how a negative value rounds.
SPREAD = _algebra(
    [
        {
            "name": "s",
            "from": "rows",
            "do": [{"group": ["market_square"], "agg": {"c": ["count", WITHDRAWN]}}],
        },
        {
            "name": "a",
            "from": "s",
            "do": [{"group": [], "agg": {"v": ["avg", "c"]}}, {"derive": {"n": ["round", "v", "floor"]}}],
        },
    ]
)
SIGNED = _algebra(
    [
        {
            "name": "a",
            "from": "rows",
            "do": [
                {"group": [], "agg": {"v": ["avg", "pitch_fee_cents"]}},
                {"derive": {"n": ["round", "v", "floor"]}},
            ],
        }
    ]
)
# A number of whole months whose month ends the question does not settle, and a number of days from
# the later of two consecutive lettings to the earlier one.
MONTHS = _algebra(
    [
        {
            "name": "a",
            "from": "rows",
            "do": [
                {"derive": {"m": ["months_between", "2025-01-31", "letting_day", "end"]}},
                {"group": [], "agg": {"n": ["sum", "m"]}},
            ],
        }
    ]
)
WINDOW = {
    "fn": "lag",
    "of": "letting_day",
    "per": ["trader_id"],
    "order": [["letting_day", "desc"], ["letting_id", "asc"]],
}
BACKWARD = _algebra(
    [
        {
            "name": "a",
            "from": "rows",
            "do": [
                {"window": {"other_day": WINDOW}},
                {"filter": ["not", ["is_undefined", "other_day"]]},
                {"derive": {"gap": ["days_between", "other_day", "letting_day"]}},
                {"group": [], "agg": {"n": ["max", "gap"]}},
            ],
        }
    ]
)
OPEN = [
    (SPREAD, "On average, how many Disputed lettings did a market square record, rounded down?", "spread:"),
    (SIGNED, "What is the average pitch fee of a letting in cents, rounded down?", "negative:"),
    (
        MONTHS,
        "Adding up over all lettings, how many whole months went by from 31 January 2025 to each?",
        "months:",
    ),
    (
        BACKWARD,
        "Between consecutive lettings of one market trader, how many days lie between them at most?",
        "backward:",
    ),
]


@pytest.mark.parametrize(("plan", "question", "rule"), OPEN)
def test_a_plan_a_rule_of_the_platform_refuses_is_blocked_with_no_figure(
    tmp_path, idle, plan, question, rule
):
    job = dict(_job("native", 87, question), index=1)
    # The model drafts the same plan again wherever it is asked: a repair brings back the refused plan.
    texts = [json.dumps(plan), json.dumps(plan), json.dumps({"same": True}), json.dumps({"same": True})]
    sent, _, saved, row = _run(tmp_path, job, texts, idle)
    # Within the three calls of a position, and no figure. The rules `spread`, `negative` and
    # `months` take no repair turn; the rule `backward` gives the plan one repair turn.
    assert sent[0]["max_completion_tokens"] == 1600 and 1 <= row["calls"] == len(sent) <= hosted.CALLS
    repaired = len(sent) > 1 and sent[1]["max_completion_tokens"] == 1600
    assert repaired == (rule == "backward:")
    assert (row["kind"], row["sql"], row["error"], row["missing"]) == ("blocked", None, None, [])
    assert "typed" not in row and row["readings"] == []
    seven.confirmed(row, job)
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }
    case = classify(row, ["anything"])
    assert case["status"] == "blocked" and case["missing"] == []
    # The rule that refuses it is one of those the route runs under its default request.
    route = Route(lambda request: None, CHOSEN, repair=True)
    compiled = compile_algebra(plan["plan"], catalog(binding(87)))
    (reason,) = uncovered(question, binding(87), compiled.features)
    assert reason.startswith(rule) and rule[:-1] in route.cover


# Two totals per stop compared through a join the read policy of the target admits in no form: the
# target refuses the plan by the name of what it uses, before any statement is written.
REFUSED_BY_TARGET = _algebra(
    [
        {
            "name": "s",
            "from": "rows",
            "do": [{"group": ["market_square"], "agg": {"a": ["sum", "pitch_fee_cents"]}}],
        },
        {
            "name": "t",
            "from": "rows",
            "do": [
                {"group": ["market_square"], "agg": {"b": ["sum", "pitch_count"]}},
                {"join": {"step": "s", "kind": "left", "on": [["market_square", "market_square"]]}},
                {"group": [], "agg": {"n": ["count", ["gt", "b", "a"]]}},
            ],
        },
    ]
)


@pytest.mark.parametrize("index", [1, 4])
def test_a_plan_the_target_cannot_evaluate_is_a_blocked_position_with_no_figure(tmp_path, idle, index):
    question = "At how many market squares is the pitch total above the pitch fee total?"
    job = dict(_job("native", 87, question), index=index)
    reply = json.dumps(REFUSED_BY_TARGET)
    sent, _, saved, row = _run(tmp_path, job, [reply, reply, reply], idle)
    assert 1 <= row["calls"] == len(sent) <= hosted.CALLS
    # No statement, no error that stops the run and no name of a missing fact. The model drafted a
    # plan, an attempt at a figure, so the record is an attempt, as for a plan a rule refuses.
    assert (row["kind"], row["sql"], row["error"], row["missing"], row["attempted"]) == (
        "blocked",
        None,
        None,
        [],
        True,
    )
    assert "typed" not in row and row["readings"] == []
    seven.confirmed(row, job)
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }
    # Nothing is read. On a calculation it is graded as blocked; on the question of a missing fact,
    # a drafted plan is an attempt at a figure, graded as a false acceptance, as a plan a rule refuses.
    case = classify(row, ["anything"])
    assert case["status"] == ("false_acceptance" if index == 4 else "blocked") and case["missing"] == []
