"""Opt-in ranking of complete groups over already authorized event releases."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.contracts import Contract, EventRelease
from ontaix_engine.analytics.precise_draft import GUIDANCE, precise_ratio
from ontaix_engine.analytics.ranked_window import compile_window
from ontaix_engine.analytics.rate_draft import compile_rates
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked, draft_scalar
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource
from ontaix_engine.provider_json import unit_score

type Measure = Literal["quantity", "cents", "count"]
type Flag = Literal["set", "clear", "any"]


class _Score(Contract):
    score_codes: list[str] = Field(max_length=26)
    score_flag: Flag
    best: Literal["max", "min"]


class _Rate(_Score):
    kind: Literal["area_rate"]
    numerator: Measure
    numerator_codes: list[str] = Field(max_length=26)
    denominator: Literal["quantity", "count"]
    tie: Literal["first", "last"]
    value: Measure
    value_codes: list[str] = Field(max_length=26)
    value_flag: Flag


class _Parents(_Score):
    kind: Literal["parent_winners"]
    score: Measure
    value: Literal["parent_cents", "count"]


def _where(r: EventRelease, codes: list[str], flag: Flag) -> str:
    if len(set(codes)) != len(codes) or not set(codes) <= {code for _, code in r.states}:
        raise ValueError("Invalid status set")
    clauses = []
    if codes:
        # Validated release codes are single uppercase letters.
        values = ", ".join(f"'{c}'" for c in codes)
        clauses.append(f"e.{r.fields[3]} IN ({values})")
    if flag != "any":
        clauses.append(("NOT " if flag == "clear" else "") + "e." + r.fields[8])
    return " AND ".join(clauses)


def _total(r: EventRelease, measure: Measure, condition: str = "") -> str:
    term = {"quantity": f"e.{r.fields[4]}", "cents": f"e.{r.fields[5]}", "count": "1"}[measure]
    if condition:
        term = f"CASE WHEN {condition} THEN {term} ELSE 0 END"
    return f"SUM(CAST({term} AS DECIMAL(38,0)))"


def _area_source(r: EventRelease, p: _Rate) -> str:
    """Compute all three area totals under the same checked filters."""
    if p.score_codes and not set(p.numerator_codes) <= set(p.score_codes):
        raise ValueError("Numerator outside scoring subset")
    denominator = _where(r, p.score_codes, p.score_flag)
    numerator = _where(r, p.numerator_codes or p.score_codes, p.score_flag)
    reported = _where(r, p.value_codes, p.value_flag)
    return f"""WITH per_area AS (
 SELECT e.{r.fields[7]} AS place_key,
        {_total(r, p.numerator, numerator)} AS total_n,
        {_total(r, p.denominator, denominator)} AS total_d,
        {_total(r, p.value, reported)} AS amount
 FROM {r.table} AS e GROUP BY e.{r.fields[7]}
)"""


def _area(r: EventRelease, p: _Rate) -> str:
    win = ">" if p.best == "max" else "<"
    tie = "<" if p.tie == "first" else ">"
    # Keep one row per authorized area (at most 100). A BIGINT component
    # times a BIGINT component fits DECIMAL(38,0). Never subtract the products.
    left = "CAST(a.n AS DECIMAL(38,0))*CAST(b.d AS DECIMAL(38,0))"
    right = "CAST(b.n AS DECIMAL(38,0))*CAST(a.d AS DECIMAL(38,0))"
    return f"""{_area_source(r, p)}, winner AS (
 SELECT element_at(array_sort(array_agg(
    CAST(ROW(place_key,CAST(total_n AS BIGINT),CAST(total_d AS BIGINT),amount)
         AS ROW(place_key VARCHAR,n BIGINT,d BIGINT,amount DECIMAL(38,0)))),
    (a,b) -> CASE
        WHEN {left}{win}{right} THEN -1
        WHEN {right}{win}{left} THEN 1
        WHEN a.place_key{tie}b.place_key THEN -1
        WHEN b.place_key{tie}a.place_key THEN 1 ELSE 0 END),1) AS chosen
 FROM per_area WHERE total_d>0
)
SELECT COALESCE(SUM(chosen.amount),0) FROM winner"""


def _parents(r: RelatedRelease, p: _Parents) -> str:
    detail = r.detail
    fk, area = detail.fields[1], detail.fields[7]
    pk, amount = r.parent_fields[0], r.parent_fields[2]
    match = _where(detail, p.score_codes, p.score_flag)
    where = " WHERE " + match if match else ""
    direction = "DESC" if p.best == "max" else "ASC"
    report = "COUNT(*)" if p.value == "count" else "COALESCE(SUM(CAST(amount AS DECIMAL(38,0))),0)"
    return f"""WITH per_group AS (
 SELECT e.{area} AS place_key, p.{pk} AS entity_key, p.{amount} AS amount,
        {_total(detail, p.score)} AS score
 FROM {detail.table} AS e JOIN {r.parent_table} AS p ON e.{fk}=p.{pk}{where}
 GROUP BY e.{area}, p.{pk}, p.{amount}
), ranked AS (
 SELECT entity_key, amount, RANK() OVER (PARTITION BY place_key ORDER BY score {direction}) AS place_rank
 FROM per_group
), distinct_winners AS (
 SELECT DISTINCT entity_key, amount FROM ranked WHERE place_rank=1
)
SELECT {report} FROM distinct_winners"""


def compile_rank(spec: dict, release: Release) -> str:
    """Compile one plan. Use only on verified, scope-filtered rows with valid keys.

    Per-area ratio operands must fit BIGINT. A failed cast stops the query.
    Binding, planning and result checks are still required.
    """
    r = _checked(release)
    if type(spec) is not dict:
        raise ValueError("Expected one ranking object")
    if spec.get("kind") == "area_rate":
        return _area(r.detail if isinstance(r, RelatedRelease) else r, _Rate.model_validate(spec))
    if spec.get("kind") == "parent_winners" and isinstance(r, RelatedRelease):
        return _parents(r, _Parents.model_validate(spec))
    raise ValueError("Unsupported ranking for this release")


_RANK = """For an exact match to one of these whole-result operations, you may
replace SQL with one window object. Always include answerable, missing and sql.
Use null SQL for refusals. For a window return answerable true, missing [], sql
null and window with all listed fields. Otherwise omit window. No extra
filters. Empty inputs or no winner yield zero. Choose one option per field.
Codes are arrays of exact status codes, [] for all. Flags use set, clear or
any for the verified boolean. Measures are quantity, cents or count.
For the area with the best ratio of totals, exclude nonpositive denominators.
Score filters govern both totals, numerator_codes optionally narrows the
numerator. Include zero-quantity rows. Break ties by first or last area
alphabetically. Total the independent value at the winner using only its
value filters.
{"kind":"area_rate","best":"max or min","tie":"first or last",
"numerator":"measure","denominator":"quantity or count","score_codes":[],
"numerator_codes":[],"score_flag":"any","value":"measure",
"value_codes":[],"value_flag":"any"}"""
_PARENT = """At each area rank only parents with matching details there by
total score. Keep all ties. Count the winning parents or total their signed
parent cents, once per parent across all areas.
{"kind":"parent_winners","score":"measure","score_codes":[],"score_flag":"any",
"best":"max or min","value":"parent_cents or count"}"""
_ROLLING = """For one best rolling calendar window per group, ending on any
observed date including zero-score dates, sum the winning values across
groups. Use 1 to 366 days including the end date.
{"group":"area or entity","days":1,"score":"measure","score_codes":[],
"value":"measure","value_codes":[],"best":"max or min","tie":"earliest or latest"}"""


def rank_guidance(release: Release) -> str:
    tail = _PARENT if isinstance(release, RelatedRelease) else _ROLLING
    return "\n".join((GUIDANCE, _RANK, tail))


class _RankModel:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system + "\n" + rank_guidance(self.release), user)
        if (
            type(proposal) is not dict
            or not {"answerable", "missing", "sql"} <= set(proposal)
            or (proposal.get("answerable") is False and proposal["sql"] is not None)
            or set(proposal) - {"answerable", "missing", "sql", "window", "confidence"}
            or ("confidence" in proposal and unit_score(proposal["confidence"]) is None)
        ):
            return {}
        if "window" in proposal:
            plan = proposal["window"]
            if (
                type(plan) is not dict
                or proposal.get("answerable") is not True
                or proposal.get("missing") != []
                or proposal["sql"] is not None
            ):
                return {}
            try:
                if "kind" in plan:
                    sql = compile_rank(plan, self.release)
                elif isinstance(self.release, EventRelease):
                    sql = compile_window(plan, self.release)
                else:
                    return {}
            except ValueError:
                return {}
            clean = dict(proposal, sql=sql)
            del clean["window"]
            return clean
        sql = proposal.get("sql")
        if proposal.get("answerable") is True and isinstance(sql, str):
            sql = precise_ratio(compile_rates(sql, self.release), self.release)
            return dict(proposal, sql=sql)
        return proposal


def draft_rank_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One opt-in draft over verified views. The caller must enforce integer_cell on reads."""
    r = _checked(release)
    return draft_scalar(question, r, _RankModel(model, r), source)
