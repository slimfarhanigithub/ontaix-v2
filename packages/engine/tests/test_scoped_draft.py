"""Direct scoped drafting exercises the native model and planner without accessing a data source."""

from __future__ import annotations

import pytest

from ontaix_engine.models.draft import DraftedQuery, DraftRefused


class Model:
    def __init__(self, sql):
        self.calls = []
        self.sql = sql

    def complete_json(self, system, user):
        self.calls.append((system, user))
        return {"answerable": True, "sql": self.sql, "missing": []}


class Source:
    def __init__(self, d):
        from trial.effort_requests import catalog

        self.listing = list(catalog(d).tables)
        self.calls = []
        self.plans = []

    def tables(self, refs):
        self.calls.append(refs)
        return self.listing

    def plan(self, sql):
        self.plans.append(sql)
        return None

    def profile(self, table):
        pytest.fail("No source samples in a release-only request")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No relationship discovery")


@pytest.mark.parametrize(
    ("d", "question"),
    [
        (32, "How many visits were in the Fig orchard?"),
        (33, "How many sessions were held for West campus courses?"),
        (33, "Total attendance at the 'Oak' studio?"),
        (33, 'How many sessions in studio "Ivy"?'),
        (33, "Funding for Lake Side campus courses?"),
        (32, "How many visits in the Other Place orchard?"),
    ],
)
def test_explicit_outside_locations_stop_before_metadata_or_a_model(d, question):
    from ontaix_engine.analytics.scoped_draft import draft_scalar
    from trial.effort_requests import binding

    source = Source(d)
    model = Model("SELECT COUNT(*) FROM memory.ops.sessions")
    draft = draft_scalar(question, binding(d), model, source)
    assert isinstance(draft, DraftRefused) and draft.attempts == 0 and draft.missing
    assert not model.calls and not source.calls and not source.plans


@pytest.mark.parametrize(
    ("d", "question", "sql"),
    [
        (
            32,
            "How many visits at the Apple orchard?",
            "SELECT COUNT(*) FROM memory.ops.field_visits WHERE orchard='Apple'",
        ),
        (
            32,
            "How many visits have log entry 'Fig'?",
            "SELECT COUNT(*) FROM memory.ops.field_visits WHERE log_entry='Fig'",
        ),
        (
            33,
            "Total funding for East campus courses?",
            "SELECT SUM(funding_cents) FROM memory.ops.courses WHERE campus='East'",
        ),
        (33, "Total for each studio taken together?", "SELECT SUM(fee_cents) FROM memory.ops.sessions"),
    ],
)
def test_release_only_one_attempt_and_no_profiles(d, question, sql):
    from ontaix_engine.analytics.scoped_draft import draft_scalar
    from trial.effort_requests import binding

    source = Source(d)
    model = Model(sql)
    draft = draft_scalar(question, binding(d), model, source)
    assert isinstance(draft, DraftedQuery) and draft.sql == sql and not draft.executed_by_engine
    assert source.plans == [sql] and len(source.calls) == len(model.calls) == 1
    text = model.calls[0][1]
    assert "COALESCE(SUM(...),0)" in text and "zero denominator" in text
    assert text.count(question) == 1 and "West" not in text and "Oak" not in text


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) FROM memory.ops.courses WHERE campus='West'",
        "SELECT COUNT(*) FROM memory.ops.courses WHERE 'West'=campus",
        "SELECT COUNT(*) FROM memory.ops.courses WHERE campus IN ('North','West')",
        "SELECT COUNT(*) FROM memory.ops.sessions WHERE lower(studio)='oak'",
        "SELECT COUNT(*) FROM memory.ops.sessions WHERE format_code='X'",
        "SELECT COUNT(*) FROM memory.ops.input_660",
        "SELECT COUNT(*) FROM sessions",
        "SELECT session_id FROM memory.ops.sessions",
        "SELECT COUNT(*) FROM memory.ops.sessions s JOIN memory.ops.sessions t ON s.studio=t.studio",
    ],
)
def test_wrong_values_and_wrong_shapes_never_reach_the_data_plane(sql):
    from ontaix_engine.analytics.scoped_draft import draft_scalar
    from trial.effort_requests import binding

    source = Source(33)
    model = Model(sql)
    result = draft_scalar("How many sessions?", binding(33), model, source)
    assert isinstance(result, DraftRefused) and result.failed and result.attempts == 1
    assert len(model.calls) == 1 and not source.plans


def test_binding_drift_and_malformed_releases_are_not_forwarded():
    from ontaix_engine.analytics.scoped_draft import draft_scalar
    from ontaix_engine.engine import EngineUnavailableError
    from trial.effort_requests import binding

    source = Source(33)
    model = Model("SELECT COUNT(*) FROM memory.ops.sessions")
    source.listing.pop()
    with pytest.raises(EngineUnavailableError):
        draft_scalar("Total sessions?", binding(33), model, source)
    with pytest.raises(ValueError):
        draft_scalar("Total sessions?", binding(33).model_copy(update={"scope": ""}), model, source)
    assert not model.calls and not source.plans


def test_quoted_notes_and_closed_locations_are_distinct():
    from ontaix_engine.analytics.scoped_draft import location_gap
    from trial.effort_requests import linked

    for question in (
        "How many sessions have remarks equal to 'at Oak studio'?",
        'How many North courses have remarks containing "from West campus"?',
        'How many sessions have remarks equal to "at “Oak” studio"?',
        "How many sessions in studio Pine?",
        "Total fees for sessions held in ‘Pine’ studio?",
    ):
        assert location_gap(question, linked()) is None
    assert location_gap("How many sessions in studio Oak?", linked()) == "studio"
    assert location_gap("How many sessions at ‘Oak’ studio?", linked()) == "studio"
    assert location_gap("Filter remarks 'at Pine studio' in studio Oak", linked()) == "studio"


def test_conflicting_declared_source_keys_stop_even_if_column_lists_match():
    from ontaix_engine.analytics.scoped_draft import draft_scalar
    from ontaix_engine.engine import EngineUnavailableError
    from trial.effort_requests import linked

    source = Source(33)
    model = Model("SELECT COUNT(*) FROM memory.ops.sessions")
    source.listing[0] = source.listing[0].model_copy(update={"key": ("campus",)})
    with pytest.raises(EngineUnavailableError):
        draft_scalar("Total sessions?", linked(), model, source)
    assert not model.calls and not source.plans


def test_closed_value_review_handles_case_functions_on_both_arguments():
    from ontaix_engine.analytics.scoped_draft import direct_checks
    from trial.effort_requests import linked

    raw = "SELECT COUNT(*) FROM memory.ops.sessions WHERE lower(studio)=lower('{}')"
    assert not direct_checks(raw.format("Oak"), linked())
    assert direct_checks(raw.format("Pine"), linked())
