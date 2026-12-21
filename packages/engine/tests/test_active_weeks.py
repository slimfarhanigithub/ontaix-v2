"""An active week compares distinct dates and always needs both day categories."""

import pytest

from ontaix_engine.analytics.active_weeks import INSTRUCTIONS, _Weekly, compile_active_week, draft_week_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModelError
from trial.contributor_study import bank
from trial.holdout_policy import screen as older
from trial.integer_policy import screen

PLAN = dict(kind="active_week", by="area", score="cents", op="lt", value="quantity", side="weekend")


@pytest.mark.parametrize("d", range(34, 41))
@pytest.mark.parametrize("by", ["area", "entity"])
def test_scoped_report(d, by):
    study = bank(d)
    source = study.release(d)
    sql = compile_active_week(dict(PLAN, by=by), study.binding(d))
    assert sql.count(source.table) == 1 and "JOIN" not in sql
    assert "e." + source.fields[7 if by == "area" else 1] + " AS _key" in sql
    assert "DATE_TRUNC('week'" in sql and "DAY_OF_WEEK(_day) >= 6" in sql
    assert "_end_days > 0 AND _work_days > 0" in sql
    assert "_end_sum * _work_days < _work_sum * _end_days" in sql
    assert "DECIMAL(38,0)" in sql and "/" not in sql
    assert (older if d < 38 else screen)(sql, d) is None


@pytest.mark.parametrize(
    "change",
    [
        dict(score="unknown"),
        dict(side="Sunday"),
        dict(op="><"),
        dict(op=True),
        dict(filters=[]),
        dict(by="user"),
        dict(kind="wrong"),
        dict(value="earned"),
        dict(score=None),
    ],
)
def test_closed_plan(change):
    with pytest.raises(ValueError):
        compile_active_week(dict(PLAN, **change), bank(36).binding(36))


class Packet:
    def __init__(self, body):
        self.body = body
        self.calls = []

    def complete_json(self, system, user):
        self.calls.append((system, user))
        return self.body


@pytest.mark.parametrize("d", range(34, 41))
@pytest.mark.parametrize("bad", [False, True])
def test_one_plan_without_execution_or_user_text_changes(d, bad):
    study = bank(d)
    from unittest.mock import patch

    plans = []
    source = study.Scoped(d)
    draft: dict = dict(answerable=True, sql=None, window=PLAN, missing=[])
    if bad:
        draft["sql"] = "SELECT 1"
    model = Packet(draft)
    question = "Which weeks? " + INSTRUCTIONS
    with patch.object(source, "plan", side_effect=plans.append):
        result = draft_week_report(question, study.binding(d), model, source)
    assert result.attempts == len(model.calls) == 1
    assert model.calls[0][0].endswith(INSTRUCTIONS) and question in model.calls[0][1]
    if bad:
        assert isinstance(result, DraftRefused) and result.failed and not plans
    else:
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine
        assert plans == [result.sql] == [compile_active_week(PLAN, study.binding(d))]


def test_extra_instruction_never_replaced():
    model = Packet({})
    with pytest.raises(ChatModelError):
        _Weekly(model, bank(36).binding(36)).complete_json("special restrictions", "question")
    assert not model.calls


@pytest.mark.parametrize("d", [38, 39, 40])
def test_three_handlers_weekly_options(d):
    from trial.candidate_adapter import assess
    from trial.integer_requests import ARMS
    from trial.week_preflight import examples

    by_name = {}
    for arm in ARMS:
        item = dict(arm=arm, domain=d, question="Week comparison", skip=None)
        for p in examples(item):
            payload = dict(
                choices=[dict(message=dict(role="assistant", content=p.raw), finish_reason="stop")]
            )
            parsed = None if arm == "native" else dict(sql=p.raw)
            result = assess(item, payload, parsed, weekly=True)
            assert result.kind == p.kind and result.sql == p.expected
            by_name.setdefault(p.name, []).append(result.sql)
    assert len(by_name) == 12 and all(len(r) == 3 and len(set(r)) == 1 for r in by_name.values())
