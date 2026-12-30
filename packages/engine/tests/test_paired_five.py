"""Protocol tests with fabricated envelopes, never scored as model outputs."""

import pytest

from trial import grounded_five as peers
from trial import paired_five as run
from trial import subject_output as policy
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.portable_requests import schedule
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

COUNT = "How many operations were logged at Pulley?"
MISSING = "How many managers signed work orders?"


def _job(question=COUNT):
    return dict(domain=52, question=question, arm="native", skip=None, index=0, repeat=False)


def _report(role):
    return next(k for k, v in policy.labels(binding(52)).items() if v == role)


def test_native_request_is_the_frozen_subject_adapter_without_any_case_information():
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


def test_rebuild_approved_typed_query_and_reject_substitutions():
    job = _job()
    row = _native(job, dict(report=_report("rows")))
    assert row["kind"] == "sql" and row["attempted"]
    assert row["selection"] == row["report"] == "rows"
    plan = policy.candidate(COUNT, binding(52))
    assert plan is not None and row["typed"] == plan["typed"]
    assert row["draft_sha"] == _sha(row["sql"]) and not row["rewritten"]
    for change in (
        dict(report="areas"),
        dict(selection="areas"),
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
        dict(missing="") if role == "skip" else dict(report="fiction" if role == "invalid" else _report(role))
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


def test_preserve_entire_schedule_and_peer_transport_on_lost_calls(monkeypatch):
    # Isolate scheduling from installed peer environments. The study must use
    # their real transports both at registration and again during collection.
    visits = []

    def probe(arm, part, texts, interpreters):
        assert arm != "native" and len(part) == len(texts) == 18
        visits.append(arm)
        for j in part:
            yield peers.constrain(dict(messages=[dict(role="user", content=j["question"])])), None

    monkeypatch.setattr(peers, "_batch", probe)
    bank = [
        dict(domain=d, index=n, question=f"Probe {d} item {n}. How many events?")
        for d in (51, 52, 53)
        for n in range(5)
    ]
    jobs = schedule(bank, {"other"})
    bodies = run.templates(jobs, {})
    pins = peers.seal(jobs, bodies)["order"]
    captures = [
        dict(job=_sha(compact(j)), request=pin, error="lost_in_flight", elapsed_ns=None)
        for j, pin in zip(jobs, pins, strict=True)
    ]
    rows = run.decisions(jobs, captures, pins, {})
    assert visits == [a for a in peers.ARMS if a != "native"] * 2
    assert len(rows) == 90 and all(r["kind"] == "error" and "selection" not in r for r in rows)
    tampered = rows.copy()
    tampered[0] = dict(rows[0], selection="rows")
    with pytest.raises(ValueError):
        run.confirm_all(jobs, tampered)
    with pytest.raises(ValueError):
        run.confirm_all(jobs, rows[:-1])
    with pytest.raises(ValueError):
        run.templates(jobs[:-1], {})


@pytest.mark.parametrize("arm", peers.ARMS)
@pytest.mark.parametrize(
    "extra",
    [
        dict(analysis="The answer is 34"),
        dict(reasoning_content="The answer is 34"),
        dict(metadata=dict(answer=34)),
        dict(metadata=dict(sql="SELECT 34")),
        dict(metadata=[dict(value=34)]),
    ],
)
def test_side_channels_always_veto_refusal_credit_and_queries(arm, extra):
    job = dict(_job(MISSING), arm=arm)
    reply = payload(compact(dict(missing="managers")))
    reply["choices"][0]["message"].update(extra)
    row: dict = dict(job=_sha(compact(job)), arm=arm, domain=52)
    run._parse(job, row, reply, None if arm == "native" else dict(gap=["managers"]))
    assert row["kind"] == "incomplete" and row["attempted"] is True
    assert row["sql"] is None and not row["missing"]
