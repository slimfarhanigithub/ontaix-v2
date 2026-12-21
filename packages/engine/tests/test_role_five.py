"""Protocol controls with fabricated decisions. These are never scored as inference."""

import pytest

from trial import role_five as run
from trial.grounded_five import grammar_pin, seal
from trial.portable_requests import schedule
from trial.suggestion_catalog import compact


def test_native_input_only_depends_on_text_and_authorized_binding():
    job: dict = dict(
        question="How many distinct stations had a leak check?", domain=53, arm="native", skip=None
    )
    body = run.native(job)
    assert body == run.native(dict(job, index=4, id="other", repeat=True, answer=99999))
    assert body["grammar_sha"] == grammar_pin(body["response_schema"])
    assert "accept" in str(body["response_schema"])
    assert "sql" not in str(body["response_schema"])
    assert job["question"] in compact(body)
    assert len(compact(body).encode()) <= 8500
    assert "accept" not in str(
        run.native(dict(job, question="How many distinct borrowers?"))["response_schema"]
    )
    with pytest.raises(ValueError):
        run.native(dict(job, arm="haystack"))


def test_same_release_and_position_for_every_repeat():
    bank = [
        dict(domain=d, index=n, question=f"Diagnostic {d} item {n}. How many events?")
        for d in (51, 52, 53)
        for n in range(5)
    ]
    jobs = schedule(bank, {"other"})
    bodies = [run.native(dict(j, arm="native")) for j in jobs]
    assert len(seal(jobs, bodies)["order"]) == 90
    bodies[-1] = bodies[0]
    with pytest.raises(ValueError):
        seal(jobs, bodies)


def test_packet_binds_grain_and_terms_but_not_row_order():
    question = (
        "At Pulley, add up the signed charges from operations. "
        "Use only operations with more than 22 labour minutes per operation."
    )
    job = dict(question=question, domain=52, arm="native", skip=None)
    base = run.native(job)
    assert base == run.native(dict(job, answer=77, position=10, index=0))
    assert "rows" in str(base["response_schema"])
    assert "SELECT " not in str(base)


def test_typed_input_is_rebuilt_from_the_validated_private_reply():
    from trial.framework_compare import payload
    from trial.portable_fixtures import binding
    from trial.role_path import decide

    question = (
        "At Pulley, add up the signed charges from operations. "
        "Use only operations with more than 22 labour minutes per operation."
    )
    job = dict(question=question, domain=52, arm="native", skip=None)
    packet = payload(compact({"rows": "area='Pulley' AND units>22"}))
    result = decide(question, packet, binding(52))
    assert result.sql
    entry = run.typed(job, packet, result.sql)
    assert entry["operation"] == "rows" and entry["typed"]["grain"] == "detail"
    assert "Pulley" in compact(entry)
    assert "SELECT" not in compact(entry)
    with pytest.raises(ValueError):
        run.typed(job, packet, result.sql + " ")
