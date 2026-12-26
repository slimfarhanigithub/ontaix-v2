"""Protocol tests with fabricated envelopes, never scored as model outputs."""

import pytest

from trial import frame_path as policy
from trial import grounded_five as peers
from trial import op_five as run
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

COUNT = "Please count operations with at least 3 and under 10 minutes."
MISSING = "How many managers signed work orders?"


def _job(question=COUNT):
    return dict(domain=52, question=question, arm="native", skip=None, index=0, repeat=False)


def _report(role):
    return next(k for k, v in policy.labels(binding(52)).items() if v == role)


def test_native_request_is_the_frozen_operation_adapter_without_any_case_information():
    job = _job()
    body = run.native(job)
    assert body == peers._locked(policy.request(COUNT, binding(52)))
    assert body == run.native(dict(job, index=4, id="different", repeat=True, answer=23))
    assert body["messages"][-1]["content"].endswith(COUNT)
    assert "sql" not in compact(body["response_schema"])
    assert _report("rows") in compact(body["response_schema"])
    assert "managers" in compact(run.native(_job(MISSING))["response_schema"])
    with pytest.raises(ValueError):
        run.native(dict(job, arm="langchain"))


def _native(job, message) -> dict:
    reply = payload(compact(message))
    row = dict(
        job=_sha(compact(job)),
        request=_sha(compact(run.native(job))),
        text_sha=_sha(compact(message)),
        arm="native",
        domain=52,
    )
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    return row


def test_another_offered_gap_cannot_reuse_the_first_selection():
    job = _job("How many distinct officers worked on completed operations?")
    assert isinstance(job["question"], str)
    original, alternative = policy.unresolved(job["question"], binding(52))
    row = _native(job, dict(missing=original))
    assert row["kind"] == "gap"
    with pytest.raises(ValueError):
        run.confirmed(dict(row, missing=[alternative]), job)


def test_rebuild_approved_typed_query_and_reject_substitutions():
    job = _job()
    row = _native(job, dict(report=_report("rows"), roles={"scope": "as described"}))
    assert row["kind"] == "sql" and row["attempted"]
    assert row["selection"] == row["report"] == "rows"
    plan = policy.candidate(COUNT, binding(52))
    assert plan is not None and row["typed"] == plan["typed"]
    assert row["draft_sha"] == _sha(row["sql"]) and not row["rewritten"]
    for change in (
        dict(report="areas"),
        dict(selection="areas"),
        dict(roles={"scope": "invented"}),
        dict(selection_sha="0" * 64),
        dict(typed=dict(row["typed"], result=["sum", "v0"])),
        dict(sql=row["sql"] + " ", rewritten=True),
        dict(draft_sha="a" * 64, rewritten=True),
        dict(request="0" * 64),
        dict(text_sha="0" * 64),
        dict(operation="accept"),
    ):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)


def test_named_refusal_has_no_program_and_must_follow_released_span_rules():
    job = _job(MISSING)
    row = _native(job, dict(missing="managers"))
    assert row["kind"] == "gap" and row["selection"] == "gap"
    assert not row["attempted"] and "typed" not in row
    for change in (dict(missing=["customers"]), dict(attempted=True), dict(typed={}), dict(selection="skip")):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)


@pytest.mark.parametrize("role,attempted", [("entities", True), ("skip", False), ("invalid", True)])
def test_wrong_or_invented_measure_does_not_authorize_any_query(role, attempted):
    message = (
        dict(missing="")
        if role == "skip"
        else dict(report="fiction" if role == "invalid" else _report(role), roles={"scope": "as described"})
    )
    row = _native(_job(), message)
    assert row["attempted"] is attempted and row["selection"] == role
    assert row["sql"] is None and not {"report", "typed", "draft_sha", "rewritten"} & row.keys()


@pytest.mark.parametrize("arm", [a for a in peers.ARMS if a != "native"])
def test_peer_named_refusal_still_depends_on_actual_transport_parsing(arm):
    job = dict(_job(MISSING), arm=arm)
    reply = payload(compact(dict(missing="managers")))
    for reason in ("managers", "editors"):
        row: dict = dict(job=_sha(compact(job)), arm=arm, domain=52)
        run._parse(job, row, reply, dict(gap=[reason]))
        run.confirmed(row, job)
        assert row["kind"] == ("gap" if reason == "managers" else "invalid")
        assert "selection" not in row and "typed" not in row


@pytest.mark.parametrize("arm", peers.ARMS)
def test_one_answer_channel_before_installed_handler(arm):
    job = dict(_job(), arm=arm)
    reply = payload(compact(dict(report=_report("rows"), roles={"scope": "as described"})))
    reply["usage"] = {"result": "55"}
    assert run._peer_text(reply) is None
    row = dict(job=_sha(compact(job)), request=_sha(compact(run.native(_job()))), arm=arm, domain=52)
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    assert row["kind"] == "incomplete" and row["attempted"] and row["sql"] is None


def test_roles_must_agree_with_the_direction_of_the_question():
    q = (
        "On how many work orders did Spindle log strictly more net labour minutes than Pulley "
        "while posting a strictly lower net charge? Compare only Completed operations and "
        "require at least one at each of the two workshops on the same order. "
        "Include signed adjustments in both comparisons."
    )
    plan = policy.candidate(q, binding(52))
    assert plan is not None
    data = dict(report=_report("entities"), roles=plan["roles"])
    job = _job(q)
    ok = _native(job, data)
    assert ok["kind"] == "sql" and ok["selection_sha"] == _sha(compact(data))
    roles = plan["roles"].copy()
    roles["first"], roles["second"] = roles["second"], roles["first"]
    bad = _native(job, dict(data, roles=roles))
    assert bad["attempted"] and bad["kind"] == "blocked" and bad["sql"] is None
    with pytest.raises(ValueError):
        run.confirmed(dict(ok, roles=roles), job)


def test_open_gap_stays_bound_to_the_actual_selection():
    job = _job("How many work orders had a broken cable?")
    row = _native(job, dict(missing="broken cable"))
    assert row["kind"] == "gap"
    with pytest.raises(ValueError):
        run.confirmed(dict(row, missing=["cable"]), job)
    with pytest.raises(ValueError):
        run.confirmed(dict(row, missing=["work orders"]), job)
