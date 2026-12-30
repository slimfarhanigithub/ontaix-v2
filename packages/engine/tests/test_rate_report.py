"""Offline guards for exact reporting and the new development populations."""

from __future__ import annotations

import json

import pytest

from ontaix_engine.analytics.rate_draft import compile_rates, draft_rate_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.integer_requests import binding, catalog
from trial.threshold_replay import ROOT, replay

SQL = (
    "SELECT SUM(bp) FROM (SELECT ROUND(10000.0 * SUM(CASE WHEN blank_log THEN tile_count ELSE 0 END)"
    " / NULLIF(SUM(tile_count),0),0) AS bp FROM memory.ops.kiln_steps) q"
)


class Model:
    def __init__(self, packet):
        self.packet = packet
        self.calls = 0

    def complete_json(self, system, user):
        self.calls += 1
        return self.packet


class Plane:
    def __init__(self, reason=None, domain=38):
        self.domain = domain
        self.calls = []
        self.reason = reason

    def tables(self, refs):
        return list(catalog(self.domain).tables)

    def plan(self, sql):
        self.calls.append(sql)
        return self.reason

    def profile(self, table):
        pytest.fail("No row profile")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No join profile")


@pytest.mark.parametrize("reason", [None, "Denied"])
def test_scoped_report_gets_one_opportunity(reason):
    model = Model(dict(sql=SQL, answerable=True, missing=[]))
    plane = Plane(reason)
    r = binding(38)
    result = draft_rate_report("Whole basis points for tiles with a blank log across steps", r, model, plane)
    fixed = compile_rates(SQL, r)
    assert model.calls == 1 and plane.calls == [fixed] and fixed != SQL
    if reason:
        assert isinstance(result, DraftRefused)
    else:
        assert isinstance(result, DraftedQuery) and result.sql == fixed and not result.executed_by_engine


def test_scoped_report_preserves_refusal_and_visibility():
    plane = Plane()
    r = binding(38)
    model = Model(dict(sql=None, answerable=False, missing=["electricity"]))
    refused = draft_rate_report("Rate of electricity use", r, model, plane)
    assert isinstance(refused, DraftRefused) and refused.missing == ("electricity",)
    result = draft_rate_report("Tile share for the Cobalt kiln", r, model, plane)
    assert isinstance(result, DraftRefused) and model.calls == 1 and not plane.calls
    model = Model(dict(sql=SQL.replace("kiln_steps", "input_381"), answerable=True, missing=[]))
    assert isinstance(draft_rate_report("Whole basis points", r, model, plane), DraftRefused)
    assert model.calls == 1 and not plane.calls


def test_unseen_populations_and_archived_study_replay():
    result = replay()
    assert result["baseline"]["summary"] == dict(correct=72)
    assert result["stress"]["summary"] == dict(correct=31, wrong_number=17)
    assert result["stress"]["by_arm"]["native"] == dict(correct=13, wrong_number=3)
    assert result["weighted"]["summary"] == dict(correct=144)
    assert result["difference"]["summary"] == dict(correct=48)
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def test_all_accepted_proposals_retain_scope_and_one_model_call():
    from collections import Counter

    from trial.integer_budget import audit
    from trial.integer_policy import screen
    from trial.integer_requests import own
    from trial.integer_score import CALLS, manifest, records
    from trial.meter_reader import Replay

    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=False)
    changes = Counter()
    total = Counter()
    for j, e in jobs:
        if "final_sql" not in e:
            continue
        sql = e["final_sql"]
        d = j["domain"]
        release = binding(d)
        final = compile_rates(sql, release)
        assert screen(final, d) is None and final == compile_rates(final, release)
        if sql != final:
            changes[(j["id"], j["repeat"])] += 1
        total[j["arm"]] += 1
        if j["arm"] == "native":
            guard = Plane(domain=d)
            model = Replay(own(j), e["reply"]["proposal"])
            result = draft_rate_report(j["question"], release, model, guard)
            assert isinstance(result, DraftedQuery) and model.used and result.attempts == 1
            assert result.sql == final and not result.executed_by_engine and guard.calls == [final]
    assert total == dict(native=28, langchain=28, llamaindex=28)
    assert changes == {
        ("38-01", False): 3,
        ("39-01", False): 3,
        ("40-05", False): 3,
        ("39-06", False): 2,
        ("39-01", True): 3,
    }
