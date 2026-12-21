"""Compile rolling comparisons with an explicit set of ranking candidates."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.contracts import Contract, EventRelease

INSTRUCTIONS = """For this specific pattern you may replace SQL with one window object.
Only use it to pick one best rolling calendar window per group from the full
history, ending on each observed date. Keep even zero-score dates. Sum the
requested window values across winners. No extra filters. Use this response
with all fields and no SQL text.
{"answerable":true,"missing":[],"sql":null,"window":{"group":"area or entity",
"days":1,"score":"quantity or cents or count","score_codes":[],
"value":"quantity or cents or count","value_codes":[],
"best":"max or min","tie":"earliest or latest"}}
Choose one option per field. Days includes the end date, from 1 to 366.
Use arrays of exact listed state codes for each measure separately.
An empty array means all states. For other tasks omit window entirely."""


class _Window(Contract):
    group: Literal["area", "entity"]
    days: int = Field(ge=1, le=366)
    score: Literal["quantity", "cents", "count"]
    score_codes: list[str] = Field(max_length=26)
    value: Literal["quantity", "cents", "count"]
    value_codes: list[str] = Field(max_length=26)
    best: Literal["min", "max"]
    tie: Literal["earliest", "latest"]


def compile_window(spec: dict, release: EventRelease) -> str:
    """One winner per group. Only use a view already scoped by the authorized data plane.

    This compiles SQL, never authorizes or executes it. The caller must enforce the
    release's row and column restrictions before windowing and validate the statement.
    """
    return _compile(checked_release(release), _Window.model_validate(spec), "observed")


type Eligibility = Literal["observed", "events", "positive"]


class _EligibleWindow(_Window):
    eligible: Eligibility


def compile_eligible_window(spec: dict, release: EventRelease) -> str:
    """Rank the selected calendar windows without filtering their underlying events."""
    r = checked_release(release)
    w = _EligibleWindow.model_validate(spec)
    return _compile(r, w, w.eligible)


def _compile(r: EventRelease, w: _Window, eligible: Eligibility) -> str:
    _, entity, day, status, quantity, cents, _, area, _ = r.fields
    codes = {code for _, code in r.states}
    group = area if w.group == "area" else entity

    def total(measure: str, states: list[str]) -> str:
        term = {"quantity": f"e.{quantity}", "cents": f"e.{cents}", "count": "1"}[measure]
        if states:
            if len(set(states)) != len(states) or not set(states) <= codes:
                raise ValueError("Invalid status set")
            # EventRelease validates each mapped code as a single uppercase letter.
            literals = ", ".join(f"'{c}'" for c in states)
            term = f"CASE WHEN e.{status} IN ({literals}) THEN {term} ELSE 0 END"
        return f"SUM(CAST({term} AS DECIMAL(38,0)))"

    frame = (
        f"PARTITION BY _key ORDER BY _day RANGE BETWEEN INTERVAL '{w.days - 1}' DAY PRECEDING AND CURRENT ROW"
    )
    direction = "DESC" if w.best == "max" else "ASC"
    tie = "ASC" if w.tie == "earliest" else "DESC"
    # A window can have matching events whose quantities or net cents sum
    # to zero. Test the count separately when the user asks for activity.
    day_count = window_count = restriction = ""
    if eligible == "events":
        day_count = f", {total('count', w.score_codes)} AS _occurrences"
        window_count = f", SUM(_occurrences) OVER ({frame}) AS _matching"
        restriction = " WHERE _matching > 0"
    elif eligible == "positive":
        restriction = " WHERE _metric > 0"
    return f"""WITH _daily AS (
 SELECT e.{group} AS _key, e.{day} AS _day,
        {total(w.score, w.score_codes)} AS _score,
        {total(w.value, w.value_codes)} AS _amount{day_count}
 FROM {r.table} AS e GROUP BY e.{group}, e.{day}
), _rolling AS (
 SELECT _key, _day, SUM(_score) OVER ({frame}) AS _metric,
        SUM(_amount) OVER ({frame}) AS _value{window_count} FROM _daily
), _ordered AS (
 SELECT _value, ROW_NUMBER() OVER (PARTITION BY _key ORDER BY _metric {direction}, _day {tie}) AS _place
 FROM _rolling{restriction}
)
SELECT COALESCE(SUM(_value),0) FROM _ordered WHERE _place=1"""
