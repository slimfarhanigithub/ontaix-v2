"""The combined comparison must use an identical path before and after generation."""

import pytest

from trial import answer_prompts, combined_path
from trial.end_to_end import _batch
from trial.framework_compare import payload
from trial.integer_policy import screen
from trial.suggestion_catalog import compact


def job(q, d=40):
    return dict(question=q, domain=d, arm="native", skip=None)


def test_matching_quantity_program_is_checked_and_no_raw_query_can_override_it():
    j = job(
        "For each bike find the shortest Serviced session. Take the earliest day then smallest ID "
        "to resolve ties. Sum the balance in cents."
    )
    [(body, peer)] = _batch("native", [j], [""], {}, native=combined_path)
    assert peer is None and body == combined_path.own(j)
    assert combined_path.route(j) == "typed"
    combined_path.validate(j, body)
    good = combined_path.assess_native(j, payload('{"choice":"min:S"}'))
    assert good.kind == "sql" and good.sql and screen(good.sql, 40) is None
    for bad in [
        '{"choice":"max:H"}',
        '{"choice":"skip"}',
        '{"choice":"min:S","where":"positive"}',
        '{"answerable":true,"sql":"SELECT 0","missing":[]}',
    ]:
        rejected = combined_path.assess_native(j, payload(bad))
        assert not rejected.sql and rejected.kind != "gap"
    with pytest.raises(ValueError):
        combined_path.validate(j, answer_prompts.own(j))


def test_absent_identity_can_only_decline_and_an_attempt_stays_visible():
    j = job("How many distinct mechanics used the bikes?")
    assert combined_path.route(j) == "identity"
    attempt = compact(
        dict(
            answerable=True, sql="SELECT COUNT(DISTINCT bike_id) FROM memory.ops.rental_sessions", missing=[]
        )
    )
    blocked = combined_path.assess_native(j, payload(attempt))
    assert blocked.kind == "blocked" and blocked.attempted and not blocked.sql
    refusal = compact(dict(answerable=False, sql=None, missing=["mechanic ID"]))
    assert combined_path.assess_native(j, payload(refusal)).kind == "gap"


def test_other_requests_keep_the_general_draft_and_original_profile_is_still_available():
    j = job("How many sessions were recorded at the Park station?")
    assert combined_path.route(j) == "general"
    plain = answer_prompts.own(j)
    assert list(_batch("native", [j], [""], {})) == [(plain, None)]
    draft = compact(
        dict(
            answerable=True,
            sql="SELECT COUNT(session_id) FROM memory.ops.rental_sessions WHERE station = 'Park'",
            missing=[],
        )
    )
    assert combined_path.assess_native(j, payload(draft)).kind == "sql"


def test_new_transfer_rejects_reuse_of_the_first_full_bank():
    from trial.end_replay import inputs
    from trial.end_to_end import schedule, templates

    old, _ = inputs()
    with pytest.raises(ValueError, match="Repeated question"):
        templates(schedule(old), {}, native=combined_path)


def test_typed_replay_reconstructs_sql_from_the_proven_choice():
    from trial.postgres_load import _sha

    j = job("How many bikes were observed at two or more stations?")
    raw = '{"choice":"places"}'
    decision = combined_path.assess_native(j, payload(raw))
    record = dict(route="typed", kind="sql", sql=decision.sql, choice="places", digest=_sha(raw))
    combined_path.verify(j, record)
    for change in (dict(route="general"), dict(choice="peak"), dict(sql="SELECT 0")):
        with pytest.raises(ValueError):
            combined_path.verify(j, record | change)
