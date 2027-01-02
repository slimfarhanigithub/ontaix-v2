"""Opt-in eligibility rules outside the frozen ranked-window study."""

from __future__ import annotations

from typing import Literal

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.ranked_window import _Window, compile_window

type Eligibility = Literal["observed", "events", "positive"]


class _EligibleWindow(_Window):
    eligible: Eligibility


def compile_eligible_window(spec: dict, release: EventRelease) -> str:
    """Rank the selected calendar windows without filtering their underlying events."""
    r = checked_release(release)
    w = _EligibleWindow.model_validate(spec)
    if w.eligible == "observed":
        return compile_window(w.model_dump(exclude={"eligible"}), r)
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
    if w.eligible == "events":
        day_count = f", {total('count', w.score_codes)} AS _occurrences"
        window_count = f", SUM(_occurrences) OVER ({frame}) AS _matching"
        restriction = " WHERE _matching > 0"
    else:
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
