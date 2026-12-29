"""Shortening the shared plan guide may never change the user's text or authority."""

import pytest

from ontaix_engine.analytics.concise_draft import _Concise, draft_concise_report, guidance
from ontaix_engine.analytics.contributors import INSTRUCTIONS, compile_contributors
from ontaix_engine.analytics.group_ranking import rank_guidance
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModelError
from trial import concise_requests, contributor_preflight
from trial.candidate_adapter import assess
from trial.contributor_study import controls
from trial.integer_requests import ARMS, DOMAINS, binding
from trial.rank_preflight import Capture, Guard
from trial.suggestion_catalog import compact


def job(d, arm):
    return dict(domain=d, arm=arm, skip=None, question="Count all entries")


def reply(raw):
    return dict(choices=[dict(message=dict(role="assistant", content=raw), finish_reason="stop")])


@pytest.mark.parametrize("d", DOMAINS)
def test_preserve_text_even_with_embedded_guide(d):
    r = binding(d)
    old = rank_guidance(r) + "\n" + INSTRUCTIONS
    item = dict(job(d, "native"), question="Review this text verbatim. " + old)
    before = contributor_preflight.own(item)
    after = concise_requests.own(item)
    assert before["messages"][1] == after["messages"][1]
    assert old in after["messages"][1]["content"]
    assert after["messages"][0] == dict(role="system", content=prompts.DRAFT_QUERY + "\n" + guidance(r))
    assert len(compact(after)) < len(compact(before))
    for arm in ARMS[1:]:
        item["arm"] = arm
        peer = concise_requests.peer(item)
        assert peer["question"].startswith(item["question"])
        assert peer["context"] == contributor_preflight.peer(item)["context"]


@pytest.mark.parametrize("d", DOMAINS)
def test_expose_only_supported_plans(d):
    guide = guidance(binding(d))
    assert ('"kind":"parent_winners"' in guide) == (d == 39)
    assert ('"group":"area|entity"' in guide) == (d != 39)
    assert guide.count('"kind":"contributors"') == guide.count('"kind":"area_rate"') == 1
    assert "DECIMAL(38,0)" in guide and "10000.0" in guide
    assert len(guide) < len(rank_guidance(binding(d)) + INSTRUCTIONS)


def test_extra_instruction_never_removed():
    r = binding(40)
    expected = "\n".join((prompts.DRAFT_QUERY, rank_guidance(r), INSTRUCTIONS))
    for system in (
        "restricted\n" + expected,
        expected + "\nrestricted",
        expected.removeprefix(prompts.DRAFT_QUERY),
    ):
        model = Capture()
        with pytest.raises(ChatModelError):
            _Concise(model, r).complete_json(system, "question")
        assert model.body is None


def test_precheck_is_before_the_model():
    model = Capture()
    guard = Guard(39)
    result = draft_concise_report("Count entries at the Calder quay", binding(39), model, guard)
    assert result.attempts == 0 and model.body is None and not guard.plans


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("d", DOMAINS)
def test_common_response_handler_retains_proposal_and_sql(d, arm):
    p = controls(d)["monthly"]
    raw = compact(dict(answerable=True, sql=None, missing=[], window=p))
    peer = None if arm == "native" else dict(sql=raw)
    result = assess(job(d, arm), reply(raw), peer, concise=True)
    assert result.kind == "sql" and result.attempted and result.proposed == raw
    assert result.sql == compile_contributors(p, binding(d))
    previous = assess(job(d, arm), reply(raw), peer)
    assert previous.kind == "blocked" and previous.sql is None


@pytest.mark.parametrize("arm", ARMS)
def test_conflicting_outputs_do_not_plan(arm):
    p = controls(38)["monthly"]
    for raw in [
        compact(dict(answerable=True, sql="SELECT 0", missing=[], window=p)),
        compact(dict(answerable=True, sql=None, missing=[], window=dict(p, n=0))),
        compact(dict(answerable=True, sql=None, missing=[], window=p)) + "\nSQLResult: 1",
    ]:
        parsed = None if arm == "native" else dict(sql=raw)
        result = assess(job(38, arm), reply(raw), parsed, concise=True)
        assert result.attempted and result.kind in {"invalid", "blocked"}
        assert result.sql is None and result.proposed is None


@pytest.mark.parametrize("d", range(34, 38))
def test_preserve_earlier_declarations(d):
    from trial.holdout_requests import context, question

    item = job(d, "native")
    body = concise_requests.own(item)
    concise_requests.validate(item, body)
    assert question(item) in body["messages"][1]["content"]
    assert context(d) in body["messages"][1]["content"]


def test_all_templates_keep_user_catalog_and_authority():
    from trial.integer_requests import schedule

    for j in schedule():
        r = binding(j["domain"])
        old = rank_guidance(r) + "\n" + INSTRUCTIONS
        if j["arm"] == "native":
            before, after = contributor_preflight.own(j), concise_requests.own(j)
        else:
            before, after = contributor_preflight.peer(j), concise_requests.peer(j)
        raw = compact(before)
        guide = compact(old)[1:-1]
        assert raw.count(guide) == 1
        assert raw.replace(guide, compact(guidance(r))[1:-1]) == compact(after)
        assert len(compact(after)) < len(raw)
