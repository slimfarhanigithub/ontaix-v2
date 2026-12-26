"""An explicit choice is required to narrow the days eligible for ranking."""

import pytest

from ontaix_engine.analytics.eligible_window import compile_eligible_window
from ontaix_engine.analytics.ranked_window import compile_window
from trial.contributor_study import bank
from trial.holdout_policy import screen
from trial.holdout_requests import release
from trial.integer_policy import screen as current
from trial.rolling_eligibility import DOMAINS, controls


@pytest.mark.parametrize("d", DOMAINS)
def test_all_eligible_shapes_must_bind_and_score_before_ranking(d):
    r = bank(d).release(d)
    gate = current if d == 40 else screen
    for p in controls(d).values():
        old = compile_window(p, r)
        observed, events, positive = [
            compile_eligible_window(dict(p, eligible=x), r) for x in ("observed", "events", "positive")
        ]
        assert observed == old and len(set((events, positive, observed))) == 3
        assert all(gate(sql, d) is None for sql in (observed, events, positive))
        assert "FROM _rolling WHERE _matching > 0" in events
        assert "FROM _rolling WHERE _metric > 0" in positive
        assert "_matching" not in positive and "FROM _rolling WHERE" not in observed
        assert all(sql.endswith("FROM _ordered WHERE _place=1") for sql in (events, positive))


@pytest.mark.parametrize("value", ["", "idle", "positive OR 1 = 1", None, False, 3, {}])
def test_bad_choice_cannot_relax_existing_contract(value):
    plan = dict(controls(34)["volume"], eligible=value)
    for compile_sql in [compile_window, compile_eligible_window]:
        with pytest.raises(ValueError):
            compile_sql(plan, release(34))


def test_original_window_is_closed_and_explicit_choice_is_required():
    p = controls(34)["volume"]
    with pytest.raises(ValueError):
        compile_eligible_window(p, release(34))
    with pytest.raises(ValueError):
        compile_window(dict(p, eligible="observed"), release(34))
    for changes in (dict(days=367), dict(score_codes=["X"]), dict(value_codes=["R", "R"]), dict(extra=1)):
        with pytest.raises(ValueError):
            compile_eligible_window(dict(p, eligible="events", **changes), release(34))
