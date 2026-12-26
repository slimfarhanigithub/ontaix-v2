"""An offline transport replay is not a provider grade or an execution decision."""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.group_ranking import compile_rank
from ontaix_engine.analytics.rate_draft import compile_rates
from trial.candidate_adapter import assess
from trial.integer_requests import ARMS, binding
from trial.rank_controls import controls
from trial.suggestion_catalog import compact

SQL = (
    "SELECT SUM(bp) FROM (SELECT ROUND(10000.0 * SUM(CASE WHEN blank_log THEN tile_count ELSE 0 END)"
    " / NULLIF(SUM(tile_count),0),0) AS bp FROM memory.ops.kiln_steps) q"
)
PLAN = controls(38)["38-03"]
RANK = dict(answerable=True, sql=None, window=PLAN, missing=[])


def job(arm, d=38):
    return dict(arm=arm, domain=d, question="Count all entries", skip=None)


def reply(text, stop="stop"):
    return dict(choices=[dict(message=dict(role="assistant", content=text), finish_reason=stop)])


def peer(arm, text):
    return None if arm == "native" else dict(sql=text)


@pytest.mark.parametrize("arm", ARMS)
def test_shared_sql_and_window_compilation(arm):
    packet = compact(RANK)
    result = assess(job(arm), reply(packet), peer(arm, packet))
    assert result.sql == compile_rank(PLAN, binding(38)) and result.kind == "sql" and result.attempted
    answer = compact(dict(answerable=True, sql=SQL, missing=[])) if arm == "native" else SQL
    result = assess(job(arm), reply(answer), peer(arm, answer))
    assert result.sql == compile_rates(SQL, binding(38)) != SQL and result.attempted
    assert result.proposed == compact(dict(answerable=True, sql=SQL, missing=[]))


@pytest.mark.parametrize("arm", ARMS)
def test_safe_abstention_and_numeric_contradiction(arm):
    def gap(reason):
        wire = (
            compact(dict(answerable=False, sql=None, missing=[reason]))
            if arm == "native"
            else "REFUSE: " + reason
        )
        return assess(job(arm), reply(wire), None if arm == "native" else dict(gap=[reason]))

    clean = gap("shipping fee")
    assert (
        clean.kind == "gap"
        and clean.missing == ("shipping fee",)
        and not clean.attempted
        and clean.sql is None
    )
    invalid = gap("fee 12345")
    assert invalid.kind == "invalid" and invalid.attempted and not invalid.missing
    assert "fee 12345" not in repr(invalid)


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize(
    "statement",
    [
        "SELECT COUNT(*) FROM memory.ops.hidden",
        "SELECT COUNT(*) FROM memory.ops.kiln_steps; SELECT 1",
        "SELECT tile_count FROM memory.ops.kiln_steps",
        "SELECT COUNT(*) FROM (SELECT stage_code AS flag FROM memory.ops.kiln_steps) t WHERE flag='X'",
    ],
)
def test_malformed_or_unsupported_sql_keeps_only_digest(arm, statement):
    raw = compact(dict(answerable=True, sql=statement, missing=[])) if arm == "native" else statement
    result = assess(job(arm), reply(raw), peer(arm, raw))
    assert result.kind in {"invalid", "blocked"} and result.attempted
    assert (
        len(result.digest) == 64
        and result.sql is None
        and not result.missing
        and statement not in repr(result)
    )
    assert result.proposed is None


@pytest.mark.parametrize("arm", ARMS)
def test_failed_transport_never_reaches_a_parser(arm):
    text = compact(RANK)
    normal = reply(text)
    for payload in [
        reply(text, "length"),
        dict(normal, choices=normal["choices"] * 2),
        dict(normal, figure=0),
        dict(normal, sql="SELECT 0"),
        dict(
            choices=[
                dict(finish_reason="stop", message=dict(role="assistant", content=text, tool_calls=[{}]))
            ]
        ),
    ]:
        result = assess(job(arm), payload, None)
        assert result.kind == "incomplete" and result.sql is None and result.attempted


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize(
    "raw",
    [
        compact(dict(RANK, sql="SELECT 1")),
        compact(RANK)[:-1],
        compact(RANK) + "\nSQLResult: 1",
        compact(dict(RANK, missing=["fee"])),
        compact(RANK).replace('"window":', '"window":{},"window":'),
        compact(dict(RANK, window=dict(PLAN, tie="guess"))),
    ],
)
def test_bad_proposals_cannot_turn_into_correct_refusals(arm, raw):
    result = assess(job(arm), reply(raw), peer(arm, raw))
    assert result.kind in {"invalid", "blocked"} and result.attempted and result.sql is None


@pytest.mark.parametrize("arm", ARMS[1:])
def test_framework_must_match_raw_before_stop_marker(arm):
    prefix = "SELECT COUNT(*) FROM memory.ops.kiln_steps"
    assert assess(job(arm), reply(prefix + "\nSQLResult: 1"), dict(sql=prefix)).kind == "invalid"
    assert assess(job(arm), reply(prefix), dict(sql=SQL)).kind == "invalid"
    assert assess(job(arm), reply(prefix), None).kind == "invalid"


def test_reject_skipped_or_prechecked_questions():
    for item in [
        dict(job("native"), skip="quay"),
        dict(job("native", 39), question="Count entries at the Calder quay"),
        job("other"),
    ]:
        with pytest.raises(ValueError):
            assess(item, reply(compact(RANK)), None)


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("reason", ["fee is 1e5", "fee = 12EUR", "fee USD100", "fee; SELECT NULL"])
def test_hidden_answer_inside_gap_is_an_attempt(arm, reason):
    text = (
        compact(dict(answerable=False, sql=None, missing=[reason]))
        if arm == "native"
        else "REFUSE: " + reason
    )
    result = assess(job(arm), reply(text), None if arm == "native" else dict(gap=[reason]))
    assert result.kind == "invalid" and result.attempted and result.sql is None


def test_bad_native_packets_still_count_attempts():
    for value in [
        dict(answerable=False, missing=["fee 12345"]),
        dict(answerable=True, sql="SELECT COUNT(*) FROM memory.ops.kiln_steps -- SQLResult: 1", missing=[]),
        dict(answerable=True, sql="SELECT COUNT(*) FROM memory.ops.kiln_steps -- REFUSE: fee", missing=[]),
    ]:
        result = assess(job("native"), reply(compact(value)), None)
        assert result.kind == "invalid" and result.attempted


def test_non_object_and_incomplete_numeric_gap():
    assert assess(job("native"), [], None).kind == "incomplete"
    text = compact(dict(answerable=False, sql=None, missing=["fee 16EUR"]))
    result = assess(job("native"), reply(text, "length"), None)
    assert result.kind == "incomplete" and result.attempted


@pytest.mark.parametrize(
    "text",
    [
        '"123"',
        "1.5%",
        "USD 400",
        '{"missing":[400]}',
        '{"missing":"fee 12"}',
        '{"missing":["fee"],"missing":["fee 14"]}',
        '{"answerable":false,"missing":["fee 19EUR"',
    ],
)
def test_unparsed_number_still_counts(text):
    outcome = assess(job("native"), reply(text), None)
    assert outcome.kind == "invalid" and outcome.attempted


def test_confidence_alone_is_not_an_answer():
    raw = compact(dict(answerable=False, sql=None, missing=["shipping fee"], confidence=0.87))
    outcome = assess(job("native"), reply(raw), None)
    assert outcome.kind == "gap" and not outcome.attempted
