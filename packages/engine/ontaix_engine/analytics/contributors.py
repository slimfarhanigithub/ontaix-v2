"""An opt-in scalar for the minimum contributors to a share of positive balances."""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.contracts import Contract
from ontaix_engine.analytics.group_ranking import Flag, Measure, _total, _where
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.analytics.scoped_labels import draft_label_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


class _Contributors(Contract):
    kind: Literal["contributors"]
    by: Literal["area", "code", "all"]
    period: Literal["day", "week", "month", "quarter", "year", "all"]
    measure: Measure
    codes: list[str] = Field(max_length=26)
    flag: Flag
    n: int = Field(ge=1, le=1_000_000)
    d: int = Field(ge=1, le=1_000_000)


def compile_contributors(plan: dict, release: Release) -> str:
    """Sum the smallest prefix size reaching the requested share in each group.

    Count a row exactly when its *preceding* cumulative amount is still
    below the target. Ordering ties by entity gives a stable prefix and
    does not affect its size. Domains use calendar periods and Monday weeks.
    """
    approved = _checked(release)
    r = approved.detail if isinstance(approved, RelatedRelease) else approved
    if type(plan) is not dict:
        raise ValueError("Expected one contributors plan")
    p = _Contributors.model_validate(plan)
    if p.n > p.d:
        raise ValueError("Share exceeds the full amount")
    clause = _where(r, p.codes, p.flag)
    where = " WHERE " + clause if clause else ""
    entity = f"e.{r.fields[1]}"
    dimensions = {}
    if p.by != "all":
        dimensions["category_key"] = f"e.{r.fields[7 if p.by == 'area' else 3]}"
    if p.period != "all":
        dimensions["period_key"] = f"date_trunc('{p.period}',e.{r.fields[2]})"
    select = "".join(f"{term} AS {name}, " for name, term in dimensions.items())
    group = ", ".join([*dimensions.values(), entity])
    partition = "PARTITION BY " + ", ".join(dimensions) + " " if dimensions else ""
    # Only the closed vocabulary and checked identifiers enter SQL.
    # DECIMAL(31,0) times a seven-digit factor fits DECIMAL(38,0).
    # Larger totals fail the cast, never round the comparison.
    return f"""WITH per_entity AS (
 SELECT {select}{entity} AS member_key, {_total(r, p.measure)} AS amount
 FROM {r.table} AS e{where}
 GROUP BY {group}
), prefixes AS (
 SELECT amount,
        SUM(amount) OVER ({partition.rstrip()}) AS combined,
        SUM(amount) OVER ({partition}ORDER BY amount DESC, member_key ASC
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
 FROM per_entity
 WHERE amount > 0
)
SELECT COUNT(*) FROM prefixes
WHERE CAST(running_total - amount AS DECIMAL(31,0)) * CAST({p.d} AS DECIMAL(7,0))
    < CAST(combined AS DECIMAL(31,0)) * CAST({p.n} AS DECIMAL(7,0))"""


INSTRUCTIONS = """Sum the fewest entities reaching at least n/d of the positive entity totals
per group. Filter first. Use integers 1<=n<=d<=1000000. Weeks start Monday.
{"kind":"contributors","by":"area|code|all","period":"day|week|month|quarter|year|all",
"measure":"measure","codes":[],"flag":"any","n":1,"d":2}"""


class _Model:
    def __init__(self, model: ChatModel, r: Release):
        self.model = model
        self.release = r

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system + "\n" + INSTRUCTIONS, user)
        return _compile_choice(proposal, self.release, "contributors", compile_contributors)


def _compile_choice(
    proposal: dict, release: Release, kind: str, compile_fn: Callable[[dict, Release], str]
) -> dict:
    """Replace only the selected typed operation in an unambiguous draft."""
    if type(proposal) is not dict:
        return {}
    plan = proposal.get("window")
    if type(plan) is not dict or plan.get("kind") != kind:
        return proposal
    # The downstream ranking wrapper still validates all other fields,
    # including confidence. Never hide contradictory SQL or a refusal.
    if (
        proposal.get("answerable") is not True
        or proposal.get("missing") != []
        or "sql" not in proposal
        or proposal["sql"] is not None
    ):
        return {}
    try:
        sql = compile_fn(plan, release)
    except ValueError:
        return {}
    compiled = dict(proposal, sql=sql)
    del compiled["window"]
    return compiled


def draft_contributor_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Offer one extra plan to an already scoped, metered draft. Never read rows."""
    r = _checked(release)
    return draft_label_report(question, r, _Model(model, r), source)
