"""Entity ranks across categories on authorized event rows, with one result per entity."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.contracts import Contract
from ontaix_engine.analytics.group_ranking import Flag, Measure, _total, _where
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked

INSTRUCTIONS = """Rank entities separately per area or code. Score matching rows by total.
Require a match. Keep places 1 through k. Break ties by smaller entity ID
(id), keep ties with gaps (competition) or without gaps (dense).
Require wins in any, exactly one or multiple categories. Elsewhere requires
a row with that flag outside ALL winning categories, or none for no requirement.
Count selected entities or sum a measure across ALL their rows once.
{"kind":"entity_rank","by":"area|code","score":"measure","codes":[],"flag":"any",
"best":"max|min","tie":"id|competition|dense","k":1,"places":"any|one|multiple",
"elsewhere":"none|any|set|clear","value":"entities|measure"}"""


class _EntityRank(Contract):
    kind: Literal["entity_rank"]
    by: Literal["area", "code"]
    score: Measure
    codes: list[str] = Field(max_length=26)
    flag: Flag
    best: Literal["max", "min"]
    tie: Literal["id", "competition", "dense"]
    k: int = Field(ge=1, le=2**63 - 1)
    places: Literal["any", "one", "multiple"]
    elsewhere: Literal["none", "any", "set", "clear"]
    value: Literal["entities", "quantity", "cents", "count"]


def compile_entity_ranking(plan: dict, release: Release) -> str:
    """Rank eligible entity totals per group. Report once over all rows of qualifying entities."""
    approved = _checked(release)
    r = approved.detail if isinstance(approved, RelatedRelease) else approved
    if type(plan) is not dict:
        raise ValueError("Expected one entity rank plan")
    p = _EntityRank.model_validate(plan)
    entity = f"e.{r.fields[1]}"
    category = f"e.{r.fields[7 if p.by == 'area' else 3]}"
    eligible = _where(r, p.codes, p.flag)
    score = _total(r, p.score, eligible)
    if eligible:
        # Keep the other rows for reporting and for the outside-category
        # condition. A genuine zero must outrank an ineligible group.
        score = f"CASE WHEN COUNT_IF({eligible}) > 0 THEN {score} END"
    other = _where(r, [], p.elsewhere) if p.elsewhere in ("clear", "set") else ""
    presence = f"COUNT_IF({other})" if other else "COUNT(*)"
    amount = "1" if p.value == "entities" else _total(r, p.value)
    function = {"id": "ROW_NUMBER", "competition": "RANK", "dense": "DENSE_RANK"}[p.tie]
    direction = "DESC" if p.best == "max" else "ASC"
    suffix = ", entity_key ASC" if p.tie == "id" else ""
    threshold = {"any": "> 0", "one": "= 1", "multiple": "> 1"}[p.places]
    requirement = "" if p.elsewhere == "none" else " AND other_groups > 0"
    report = "COUNT(*)" if p.value == "entities" else "COALESCE(SUM(all_rows_total),0)"
    return f"""WITH per_category AS (
 SELECT {entity} AS entity_key, {category} AS group_key,
        {score} AS scored, {presence} AS qualifying_rows, {amount} AS reported
 FROM {r.table} AS e GROUP BY {entity}, {category}
), positions AS (
 SELECT entity_key, qualifying_rows, reported,
        scored IS NOT NULL AND {function}() OVER (
            PARTITION BY group_key ORDER BY scored {direction} NULLS LAST{suffix}
        ) <= {p.k} AS selected_here
 FROM per_category
), per_entity AS (
 SELECT entity_key, COUNT_IF(selected_here) AS wins,
        COUNT_IF(NOT selected_here AND qualifying_rows > 0) AS other_groups,
        SUM(reported) AS all_rows_total
 FROM positions GROUP BY entity_key
)
SELECT {report} FROM per_entity WHERE wins {threshold}{requirement}"""
