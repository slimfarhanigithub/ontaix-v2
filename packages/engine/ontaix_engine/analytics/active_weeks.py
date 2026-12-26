"""Exact comparisons of active-day averages within Monday-based weeks."""

from __future__ import annotations

from typing import Literal

from ontaix_engine.analytics.concise_draft import guidance
from ontaix_engine.analytics.contracts import Contract
from ontaix_engine.analytics.contributors import _compile_choice
from ontaix_engine.analytics.filtered_windows import draft_filtered_report
from ontaix_engine.analytics.group_ranking import Measure, _total
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModel, ChatModelError
from ontaix_engine.native.metadata_source import MetadataSource

INSTRUCTIONS = """Per group and Monday week compare mean active-day score totals, Sat/Sun
vs Mon-Fri. Require both. Sum value for side in matching groups and weeks.
{"kind":"active_week","by":"area|entity","score":"measure","op":"lt|le|gt|ge|eq|ne",
"value":"measure","side":"weekend|weekday|both"}"""


class _Week(Contract):
    kind: Literal["active_week"]
    by: Literal["area", "entity"]
    score: Measure
    op: Literal["lt", "le", "gt", "ge", "eq", "ne"]
    value: Measure
    side: Literal["weekend", "weekday", "both"]


def compile_active_week(plan: dict, release: Release) -> str:
    """Compare exact means and sum a reported measure on qualifying days."""
    approved = _checked(release)
    r = approved.detail if isinstance(approved, RelatedRelease) else approved
    if type(plan) is not dict:
        raise ValueError("Expected one active week plan")
    p = _Week.model_validate(plan)
    key = f"e.{r.fields[7 if p.by == 'area' else 1]}"
    day = f"e.{r.fields[2]}"
    score = _total(r, p.score)
    value = _total(r, p.value)
    predicate = {"lt": "<", "le": "<=", "gt": ">", "ge": ">=", "eq": "=", "ne": "<>"}[p.op]
    amount = {
        "weekend": "CASE WHEN _sat_sun THEN _amount ELSE 0 END",
        "weekday": "CASE WHEN NOT _sat_sun THEN _amount ELSE 0 END",
        "both": "_amount",
    }[p.side]
    # One row per observed date before the split. Zero and negative
    # totals still represent active dates. The largest factor is five.
    return f"""WITH _days AS (
 SELECT {key} AS _key, {day} AS _day, {score} AS _score, {value} AS _amount
 FROM {r.table} AS e GROUP BY {key}, {day}
), _calendar AS (
 SELECT _key, DATE_TRUNC('week', _day) AS _week, DAY_OF_WEEK(_day) >= 6 AS _sat_sun,
        _score, _amount FROM _days
), _weeks AS (
 SELECT SUM(CASE WHEN _sat_sun THEN _score ELSE 0 END) AS _end_sum,
        SUM(CASE WHEN NOT _sat_sun THEN _score ELSE 0 END) AS _work_sum,
        COUNT_IF(_sat_sun) AS _end_days, COUNT_IF(NOT _sat_sun) AS _work_days,
        SUM({amount}) AS _value
 FROM _calendar GROUP BY _key, _week
)
SELECT COALESCE(SUM(_value),0) FROM _weeks
WHERE _end_days > 0 AND _work_days > 0 AND _end_sum * _work_days {predicate} _work_sum * _end_days"""


def week_guidance(release: Release) -> str:
    return guidance(release, entity_ranks=True) + "\n" + INSTRUCTIONS


class _Weekly:
    def __init__(self, model: ChatModel, r: Release):
        self.model = model
        self.release = r

    def complete_json(self, system: str, user: str) -> dict:
        expected = prompts.DRAFT_QUERY + "\n" + guidance(self.release, entity_ranks=True)
        if system != expected:
            raise ChatModelError("Unexpected draft instructions")
        packet = self.model.complete_json(system + "\n" + INSTRUCTIONS, user)
        return _compile_choice(packet, self.release, "active_week", compile_active_week)


def draft_week_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One optional weekly attempt. The caller still enforces access, scope and planning."""
    r = _checked(release)
    return draft_filtered_report(question, r, _Weekly(model, r), source)
